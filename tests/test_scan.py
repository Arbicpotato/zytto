import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from zytto import adapters, privacy, scan
from bench.through import anonymize_request
from zytto.engine import Engine, SpanCache
from zytto.spans import Span


class Finds:
    def __init__(self, **words):
        self.words = words

    def detect(self, text):
        return [Span(text.index(w), text.index(w) + len(w), label, "rizzo", 0.9) for w, label in self.words.items() if w in text]


class Tests(unittest.TestCase):
    def test_chosen_values_are_hidden_from_the_first_request(self):
        e = Engine([], b"k" * 32)
        e.hide_always({"Testelli": "PERSON", "Banca Rossa": "ORG", "2031_AB_004711": "ID"})
        text = "Relazione_Testelli.pdf TESTELLI banca\n rossa 2031_AB_004711_e, Testellis"
        e.name_score["relazione"] = -9
        sent = e.anonymize_many([(text, True)])[0]
        for word in ("Testelli.", "TESTELLI", "rossa", "004711"):
            self.assertNotIn(word, sent)
        self.assertIn("Testellis", sent)
        self.assertRegex(sent, r"Relazione_PERSON_\w{8}\.pdf PERSON_\w{8} ORG_\w{8} ID_\w{8}_e")
        self.assertEqual(e.restore(sent), text)

    def test_no_part_of_a_chosen_value_stays(self):
        e = Engine([Finds(**{"di Roma": "ADDRESS"})], b"k" * 32)
        e.hide_always({"Anna Verdi": "PERSON", "Banca di Roma": "ORG", "Testelli": "USERNAME", "Rossi": "PERSON", "12345678": "ID"})
        for text in ("Testelli2024.pdf", "ProfRossi_x.pdf", "/home/Anna Verdi/report.pdf", "Banca di Roma", "Anna   Verdi.pdf", "MarioRossi.pdf",
                     'password="Testelli"\nTESTELLI'):
            for models in (True, False):
                sent = e.anonymize_many([(text, models)])[0]
                self.assertNotRegex(sent, r"(?i)testelli|rossi|verdi|banca|roma", text)
                self.assertEqual(e.restore(sent, secrets_too=True, also=set(e.by_tag)), text)
        self.assertEqual(e.anonymize_many([("Rossini grossi", True)])[0], "Rossini grossi")
        tag = e.by_value["Testelli"]
        self.assertEqual(e.restore(f"curl x/{tag}", {"USERNAME"}), f"curl x/{tag}")
        body = {"messages": [{"role": "assistant", "content": [{"type": "tool_use", "id": "t", "name": "x", "input": {"customer": 12345678, "n": 5}}]}]}
        anonymize_request(body, e, False)
        sent = body["messages"][0]["content"][0]["input"]
        self.assertRegex(sent["customer"], r"^ID_\w{8}$")
        self.assertEqual(sent["n"], 5)

    def test_asks_before_sending_tool_results(self):
        def request(text, result):
            return {"messages": [{"role": "user", "content": [{"type": "text", "text": text}]},
                                 {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "t", "content": result}]}]}
        with tempfile.TemporaryDirectory() as d:
            store = Path(d, "known.json")
            e = Engine([Finds(**{"Esempio": "ORG", "Ancona": "CITY"})], b"k" * 32)
            asked = []

            def window(items, env):
                asked.append([c["value"] for c in items])
                return None if len(asked) == 1 else [c for c in items if c["value"] == "Testelli"]

            with mock.patch.object(scan, "STORE", store), mock.patch.object(scan.load, "__defaults__", (store,)), \
                    mock.patch.object(scan.save, "__defaults__", (store,)), mock.patch.object(scan, "window", window):
                e.ask = scan.asker({})
                text = "Studio Esempio, vedi Relazione_Testelli.pdf, Testelli, Ferretti"
                with self.assertRaises(scan.Refused):  # window closed: nothing may leave
                    anonymize_request(request("Bilancio_Ferretti.pdf", text), e)
                with self.assertRaises(scan.Refused):  # a retry by the CLI does not open it again
                    anonymize_request(request("Bilancio_Ferretti.pdf", text), e)
                self.assertEqual(len(asked), 1)
                body = request("Bilancio_Ferretti.pdf", text)
                with mock.patch.object(scan.time, "monotonic", lambda: 1e9):
                    anonymize_request(body, e)
                self.assertEqual(asked[0], asked[1])  # asked again after a refusal
                self.assertIn("Testelli", asked[1])
                self.assertIn("Ferretti", asked[1])  # user text shares the review with tool output
                self.assertFalse({"Bilancio", "Relazione"} & {*asked[1]})
                self.assertNotIn("Testelli", str(body))
                body = request("Testelli", text + " Testelli")
                anonymize_request(body, e)
                self.assertEqual(len(asked), 2)
                self.assertNotIn("Testelli", str(body))

    def test_words_in_file_names_are_hidden_there_without_a_question(self):
        text = "Referto_Visentin.pdf\nFATTURA-ZORZAN_2026.docx\nAllergology Visentin2.pdf\nThe allergology report. Allergology is on the first floor."
        got = scan.candidates(Engine([], b"k" * 32), [text], [])
        self.assertEqual([c["value"] for c in got if scan._to_ask(c)], [])
        whole = Finds(Referto_Visentin="PERSON")
        got = scan.candidates(Engine([whole], b"k" * 32), ["Referto_Visentin.pdf"], ["Referto_Visentin"])
        self.assertEqual([c["value"] for c in got if scan._to_ask(c)], [])
        for models in (True, False):
            e = Engine([], b"k" * 32)
            sent = e.anonymize_many([(text, models)])[0]
            self.assertNotRegex(sent, "(?i)visentin|zorzan")
            self.assertRegex(sent, r"^REF_\w{8}_REF_\w{8}\.pdf\nREF_\w{8}-REF_\w{8}_2026\.docx\n")
            self.assertEqual(e.restore(sent), text)  # the client opens the files
            later = "Allergology: see Allergology.pdf"
            self.assertRegex(e.anonymize_many([(later, True)])[0], r"^Allergology: see REF_\w{8}\.pdf$")
            # A name that the text confirms is hidden everywhere.
            e.detectors = [Finds(**{"Dario Visentin": "PERSON"})]
            self.assertRegex(e.anonymize_many([("Dario Visentin came. Visentin left.", True)])[0], r"^PERSON_\w{8} came\. PERSON_\w{8} left\.$")
            again = e.anonymize_many([("Lettera_Visentin.pdf", True)])[0]
            self.assertRegex(again, r"^REF_\w{8}_PERSON_\w{8}\.pdf$")
            self.assertEqual((e.restore(again), e.restore(sent)), ("Lettera_Visentin.pdf", text))
        e = Engine([], b"k" * 32)
        e.shown.add("visentin")  # not ticked by the user
        self.assertEqual(e.anonymize_many([("Referto_Visentin.pdf", True)])[0].split("_", 2)[2], "Visentin.pdf")

    def test_the_model_tells_names_from_words_in_file_names(self):
        class Judge(Finds):
            asked = []

            def name_scores(self, words):
                self.asked += words
                return [-9 if w in ("Referto", "Visita") else 2 for w in words]
        with tempfile.TemporaryDirectory() as d:
            for _ in range(2):  # the second session has the answers in the cache
                e = Engine([Judge()], b"k" * 32, SpanCache(Path(d, "s.sqlite"), b"k" * 32))
                text = "Referto_Visentin.pdf VISITA_ZORZAN.pdf. Visita di Rossi"
                self.assertRegex(e.anonymize_many([(text, True)])[0], r"^Referto_REF_\w{8}\.pdf VISITA_REF_\w{8}\.pdf\. Visita di Rossi$")
                got = scan.candidates(e, [text], ["Referto_Visentin", "VISITA_ZORZAN"])
                e.cache.db.close()  # Windows deletes no folder with an open file
                self.assertEqual([c["value"] for c in got if scan._to_ask(c)], [])
        self.assertEqual(Judge.asked, ["Referto", "Visentin", "Visita", "Zorzan"])

    def test_a_title_with_a_dot_is_no_file_name(self):
        for name in ("Dr.ssa Zorzanelli", "Dott.ssa Zorzanelli", "Prof.ssa Zorzanelli", "Sig.ra Zorzanelli", "D.ssa Anna Zorzanelli", "Dr. Zorzanelli"):
            text = f"19/07/2023 FORNITURA {name} 450,00. Zorzanelli"
            engine = Engine([Finds(**{name: "PERSON"})], b"k" * 32)
            self.assertEqual([c["value"] for c in scan.candidates(engine, [text], []) if scan._to_ask(c) and name in c["value"]], [])
            self.assertRegex(engine.anonymize_many([(text, True)], documents={text})[0], r"^19/07/2023 FORNITURA PERSON_\w{8} 450,00\. PERSON_\w{8}$")
        for name in ("app.py", "Main.kt", "console.log Verdi"):
            text = f"see {name} now"
            self.assertEqual(Engine([Finds(**{name: "PERSON"})], b"k" * 32).anonymize_many([(text, True)])[0].count("PERSON_"), 0, name)

    def test_asks_only_about_what_would_be_sent(self):
        text = "paziente Giorgia Pavanellato, GIORGIA PAVANELLATO, foto MarioTonellotto_CI_fronte.jpg, Ferretti e Zanella, poi studio-Ferretti"
        found = Finds(**{"Giorgia Pavanellato": "PERSON", "Giorgia": "PERSON", "MarioTonellotto_CI_fronte": "PERSON"})
        doubt = mock.Mock(detect=lambda t: [Span(t.index(w), t.index(w) + 8, "PERSON", "doubt", .4) for w in ("Ferretti", "Zanella,") if w in t], spec=["detect"])
        with tempfile.TemporaryDirectory() as d:
            store, asked = Path(d, "known.json"), []
            with mock.patch.object(scan.load, "__defaults__", (store,)), mock.patch.object(scan.save, "__defaults__", (store,)), mock.patch.object(scan, "STORE", store), \
                    mock.patch.object(scan, "window", lambda items, env: asked.extend(c["value"] for c in items) or []):
                e = Engine([found, doubt], b"k" * 32)
                e.name_score |= {"mario": 3, "tonellotto": 3, "fronte": -2.9}
                e.ask = scan.asker({})
                sent = e.anonymize_many([(text, True)], documents={text})[0]
        self.assertEqual(asked, ["Ferretti"])  # a doubt is hidden in the whole text, but not joined to another word
        self.assertNotRegex(sent, "(?i)giorgia|pavanellato|mario|tonellotto|zanella")
        self.assertIn("Ferretti", sent)  # left unticked

    def test_a_trial_changes_nothing(self):
        e, text = Engine([Finds(Zorzanelli="PERSON")], b"k" * 32), "Zorzanelli e Brugnaro"
        before = {k: v.copy() for k, v in vars(e).items() if isinstance(v, (dict, set)) and k != "_recent_models"}
        self.assertRegex(e.trial([text], {"Brugnaro": "PERSON"}, set())[0], r"^PERSON_\w{8} e PERSON_\w{8}$")
        self.assertEqual(before, {k: getattr(e, k) for k in before})
        self.assertRegex(e.trial([text], {}, {"zorzanelli"})[0], "e Brugnaro$")

    def test_file_names_do_not_change_other_texts(self):
        e = Engine([Finds(Milano="CITY")], b"k" * 32)
        self.assertRegex(e.anonymize_many([("Referto_Milano.pdf", True)])[0], r"^REF_\w{8}_REF_\w{8}\.pdf$")
        self.assertEqual(e.anonymize_many([("The office in Milano is open.", True)])[0], "The office in Milano is open.")

    def test_a_folder_with_thousands_of_files(self):
        class Judge(Finds):
            asked = 0

            def name_scores(self, words):
                self.asked += len(words)
                return [-9] * len(words)
        letters = "bcdfghlm"
        names = [f"{a.upper()}{b}{c}{d}" for a in letters for b in letters for c in letters for d in "ae"]
        judge = Judge()
        e = Engine([judge], b"k" * 32)
        sent = e.anonymize_many([("\n".join(f"{n}.pdf" for n in names), True)])[0].split("\n")
        self.assertEqual((judge.asked, sum(s.startswith("REF_") for s in sent)), (300, len(names) - 300))

    def test_file_names_in_any_alphabet(self):
        words = lambda text, small=False: [w for w, _ in privacy.filename_words(text, small)]
        self.assertEqual(words("Şahin_ReferToVisentin_PDFRossi_ČAPEK.pdf Отчет_Иванов.pdf"), ["Şahin", "Refer", "Visentin", "PDF", "Rossi", "ČAPEK", "Отчет", "Иванов"])
        self.assertEqual(words("Mu\u0308ller.pdf"), ["Mu\u0308ller"])
        self.assertEqual((words("referto_visentin.pdf"), words("referto_visentin.pdf", True)), ([], ["referto", "visentin"]))
        e = Engine([], b"k" * 32)
        self.assertEqual(e.anonymize_many([("hero_banner.png", True)])[0], "hero_banner.png")
        e.name_score |= {"visentin": 1, "referto": -9, "nota": -3}
        self.assertEqual(e.anonymize_many([("nota.png", True)])[0], "nota.png")
        self.assertRegex(e.anonymize_many([("see nota.pdf", True)])[0], r"^see REF_\w{8}\.pdf$")
        text = "referto_visentin.pdf nota.png Nota.png"  # hidden with a capital, so also without in the same text
        sent = e.anonymize_many([(text, True)])[0]
        self.assertRegex(sent, r"^referto_REF_\w{8}\.pdf REF_\w{8}\.png REF_\w{8}\.png$")
        self.assertEqual(e.restore(sent), text)

    def test_asks_only_what_changes_something(self):
        found = Finds(**{"via dei Glicini": "STREET", "via dei Glicini 14": "ADDRESS", "Verdi": "PERSON", "Ltd": "ORG", "Claude Opus 5.6": "PERSON", "Ancona": "CITY", "Banca Rossa": "ORG"})
        with tempfile.TemporaryDirectory() as d:
            store, asked = Path(d, "known.json"), []

            def window(items, env):
                asked.extend(c["value"] for c in json.loads(json.dumps(items)))  # the real one is another process
                return []
            with mock.patch.object(scan.load, "__defaults__", (store,)), mock.patch.object(scan.save, "__defaults__", (store,)), mock.patch.object(scan, "STORE", store), mock.patch.object(scan, "window", window):
                e = Engine([found], b"k" * 32)
                e.ask = scan.asker({})
                first = "Verdi, via dei Glicini 14, Ancona\nthe word Ltd\nClaude Opus 5.6"
                sent = e.anonymize_many([(first, True)], documents={first})[0]
                self.assertEqual(asked, [])
                self.assertNotRegex(sent, "Verdi|Glicini|Ancona")
                e.detectors = []
                later = "torna in Via dei  Glicini domani"
                self.assertNotIn("Glicini", e.anonymize_many([(later, True)], documents={later})[0])  # no model saw it here
                self.assertEqual(scan.load()["hide"], {})  # for this session only
        ask = lambda value, label, masked=True: scan._to_ask({"value": value, "label": label, "masked": masked, "sure": False, "labels": [label]})
        for value, label in (("James May", "PERSON"), ("Banca Rossa S.r.l.", "ORG"), ("02 55550123", "PHONE")):
            self.assertFalse(ask(value, label))
            self.assertTrue(ask(value, label, False))
        for value, label in (("Ancona", "CITY"), ("2026-01-31", "BIRTHDATE"), ("$1,150,000", "ID"), ("Ltd", "ORG")):
            self.assertFalse(ask(value, label, False))
        part = lambda value, label: scan._part({"value": value, "label": label, "masked": True, "sure": False, "labels": [label]})
        self.assertEqual([part(*x) for x in (("via dei Glicini", "ADDRESS"), ("02 55550123", "PHONE"), ("James May", "PERSON"), ("Law Firm", "ORG"), ("Zanotti", "ORG"))], [True, True, False, False, False])
        self.assertTrue(ask("PharmaNord", "ORG", False))
        odd = Engine([Finds(**{"Weiß & Co": "ORG", "Weiß & Co KG": "ORG"})], b"k" * 32)
        self.assertFalse(next(c for c in scan.candidates(odd, ["Weiß & Co KG", "WEISS & CO"], []) if c["value"] == "Weiß & Co")["masked"])
        # One place that stays visible is enough to ask.
        for text, masked in (("via dei Glicini 14", True), ("via dei Glicini 14, poi via  dei glicini", False)):
            got = scan.candidates(Engine([found], b"k" * 32), [text], [])
            self.assertEqual(next(c for c in got if c["value"] == "via dei Glicini")["masked"], masked)

    def test_the_window_gets_what_is_asked(self):
        """The items go to another process as a file."""
        e = Engine([], b"k" * 32)
        e.hide_always({"BERLINER STRASSE 12": "ADDRESS", "Weiß & Co": "ORG"})
        self.assertNotRegex(e.anonymize_many([("Berliner Straße 12, WEISS & CO, Weiß & Co", True)])[0], "(?i)berliner|wei")
        loud = Engine([Finds(**{"Bianchi Rossi": "ORG"})], b"k" * 32)
        self.assertNotRegex(loud.anonymize_many([("Bianchi Rossi, BIANCHI ROSSI", True)])[0], "(?i)bianchi")
        items = [c for c in scan.candidates(Engine([], b"k" * 32), ["Bilancio_Ferretti.pdf, Ferretti"], []) if c["value"] == "Ferretti" and scan._to_ask(c)]
        shown = []

        def run(command, env, folder):
            path = Path(command[-1])
            shown.extend(json.loads(path.read_text(encoding="utf-8")))
            return "test"
        with mock.patch.object(scan.system, "run_in_window", run), self.assertRaises(RuntimeError):  # nobody answered
            scan.window(items, {})
        self.assertEqual([c["value"] for c in shown], ["Ferretti"])

    def test_hidden_without_a_question(self):
        words = {"via Roma 1": "ADDRESS", "20146": "ZIPCODE", "Milano": "CITY", "Ancona": "CITY", "Elena Rossi": "PERSON", "3 May 1980": "BIRTHDATE", "3 May 2026": "BIRTHDATE"}

        def sent(text, prompts=(), shown=(), engine=None):
            e = engine or Engine([Finds(**words)], b"k" * 32)
            e.prompted = {text: text.casefold() for text in prompts}
            e.shown |= {*shown}
            return e.anonymize_many([(text, True)], documents={text})[0]
        self.assertNotRegex(sent("abita in via Roma 1, 20146 Milano"), "Roma|20146|Milano")
        self.assertNotRegex(sent("Milano (20146)\nvia Roma 1"), "Roma|20146|Milano")  # in any order
        self.assertEqual(sent("Milano is 600 km from Ancona"), "Milano is 600 km from Ancona")  # nothing private
        self.assertNotRegex(sent("Elena Rossi, Ancona"), "Rossi|Ancona")
        self.assertRegex(sent("Elena Rossi, Ancona", prompts=["who lives in Ancona?"]), "^PERSON_[0-9a-f]{8}, Ancona$")  # the AI must find it
        self.assertNotRegex(sent("Elena Rossi, Ancona", prompts=["the anconaline"]), "Ancona")  # another word
        self.assertRegex(sent("Elena Rossi, Ancona", shown=["ancona"]), "Ancona$")  # unticked once
        self.assertNotRegex(sent("Elena Rossi, ELENA ROSSI"), "(?i)rossi")
        mine = "Elena Rossi wants a hotel in Ancona"
        self.assertRegex(sent(mine, prompts=[mine]), "hotel in Ancona")
        e = Engine([Finds(**words)], b"k" * 32)
        tag = sent("Elena Rossi, Ancona", engine=e)[-16:]
        later = "who lives in Ancona?"
        self.assertEqual(sent(later, prompts=[later], engine=e), f"who lives in {tag}?")  # hidden before: the AI knows it by this name
        e = Engine([Finds(**{"20146": "ZIPCODE", "Milano": "CITY"})], b"k" * 32)
        e.hide_always({"via Roma 1": "ADDRESS"})
        self.assertNotRegex(sent("via Roma 1, 20146 Milano", engine=e), "Roma|20146|Milano")
        e = Engine([Finds(Ancona="CITY")], b"k" * 32)
        e.hide_always({"Belloni": "PERSON"})
        self.assertNotRegex(sent("Belloni, Ancona", engine=e), "Belloni|Ancona")
        notes = "<notes>Elena Rossi, Ancona</notes>Summarize"
        e = Engine([Finds(**words)], b"k" * 32)
        e.prompted = {notes: "summarize"}
        self.assertNotIn("Ancona", e.anonymize_many([(notes, True)], documents={notes})[0])
        e = Engine([Finds(**{"Elena Rossi": "PERSON", "14/07/82": "BIRTHDATE"})], b"k" * 32)
        self.assertNotIn("82", sent("Elena Rossi, 14/07/82", engine=e).split(", ")[1][:9])
        pasted = "Elena Rossi, Ancona" + " x" * 3000
        e = Engine([Finds(**words)], b"k" * 32)
        e.prompted = {pasted: ""}
        self.assertNotIn("Ancona", e.anonymize_many([(pasted, True)], documents={pasted})[0])
        once = Finds(Rossi="PERSON")
        once.detect = lambda text, find=once.detect: find(text) if text == "Rossi" else []  # and misses the other one
        got = scan.candidates(Engine([once], b"k" * 32), ["Rossi", "Rossi2024 here"], [])
        self.assertEqual([c["value"] for c in got if scan._to_ask(c)], ["Rossi"])
        e = Engine([Finds(**{"via roma 3": "ADDRESS", "cantù domani": "CITY"})], b"k" * 32)
        self.assertRegex(sent("sono in via roma 3 a cantù domani.", engine=e), r"^sono in [^c]*ADDRESS_\w{8} domani\.$")
        self.assertRegex(sent("3 May 1980, 3 May 2026"), "^BIRTHDATE_[0-9a-f]{8}, 3 May 2026$")
        self.assertEqual([privacy._long_ago(d) for d in ("14/07/82", "1/2/2026", "01-02-26", "1982-07-14", "Dec 1")], [True, False, False, True, False])
        name = Finds(Ferri="PERSON")
        name.detect = lambda text, find=name.detect: find(text) if "\n" not in text and text.startswith("Ferri") else []  # only in the list of names
        got = scan.candidates(Engine([name], b"k" * 32), ["see Ferri.pdf"], ["Ferri"])
        self.assertEqual([c["value"] for c in got if scan._to_ask(c)], [])
        got = scan.candidates(Engine([name], b"k" * 32), ["see Ferri.pdf of Ferri"], ["Ferri"])
        self.assertEqual([c["value"] for c in got if scan._to_ask(c)], ["Ferri"])

        class Doubts:
            def detect(self, text):
                return [Span(text.index(w), text.index(w) + len(w), label, "doubt", .4) for w, label in (("Samsung", "ORG"), ("84213", "ACCOUNT"), ("555 01829", "PHONE"), ("14/07/1982", "BIRTHDATE"), ("756.1234.5678.97", "NATIONAL_ID"), ("James May", "PERSON"), ("20.000,00", "ACCOUNT")) if w in text]
        e = Engine([Doubts()], b"k" * 32)
        self.assertRegex(sent("Samsung 84213 555 01829. Samsung", engine=e), r"^(ORG_\w{8}) 84213 PHONE_\w{8}\. \1$")
        self.assertNotRegex(sent("DOB: 14/07/1982, id 756.1234.5678.97, James May", engine=e), r"1982|756|May")
        self.assertEqual(sent("20.000,00 on 14/07/1982", engine=Engine([Doubts()], b"k" * 32)), "20.000,00 on 14/07/1982")
        e.detectors = []
        self.assertEqual(sent("a Samsung phone may ring", engine=e), "a Samsung phone may ring")  # only where it was doubtful

    def test_only_what_the_user_typed_stays(self):
        words = {"Ancona": "CITY", "Elena Rossi": "PERSON"}
        for typed, by_user, visible in (("who is from Ancona?", True, True), ("who is from Ancona?", False, False), ("<notes>We are in Ancona</notes>who is it?", True, False), ("x " * 3000 + "Ancona", True, False)):
            with self.subTest(typed[:30], by_user=by_user):
                e = Engine([Finds(**words)], b"k" * 32)
                body = {"messages": [{"role": "user", "content": typed}, {"role": "assistant", "content": [{"type": "tool_use", "id": "t", "name": "x", "input": {}}]},
                                     {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "t", "content": "Elena Rossi, Ancona"}]}]}
                adapters.load("claude").format.anonymize(body, e, by_user=by_user)
                self.assertEqual("Ancona" in body["messages"][2]["content"][0]["content"], visible)

    def test_values_picked_late_are_hidden_everywhere(self):
        def request(result, typed="Find ROSSI"):
            return {"messages": [{"role": "user", "content": typed},
                                 {"role": "assistant", "content": [{"type": "tool_use", "id": "t", "name": "x", "input": {"customer": 12345678, "n": 5}}]},
                                 {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "t", "content": result}]}]}
        e, asked = Engine([], b"k" * 32), []
        e.anonymize_many([("Find ROSSI", True), ("CVRossi.pdf", True), ("/home/Rossi /home/ROSSI", True)])

        def ask(engine, texts):
            asked.append(texts)
            return {"Rossi": "PERSON", "12345678": "ID"}
        e.ask = ask
        for _ in range(2):
            body = request("CVRossi.pdf")
            anonymize_request(body, e)
            self.assertNotRegex(str(body), "(?i)rossi|12345678")
            self.assertEqual(body["messages"][1]["content"][0]["input"]["n"], 5)
        self.assertEqual(asked, [["Find ROSSI", "CVRossi.pdf"]])  # asked although the text was scanned before, and only once
        e.anonymize_many([("/home/Rossi /home/ROSSI", True)])
        for tag in [t for t in e.by_tag if "rossi" in e.by_tag[t].lower()]:
            self.assertEqual(e.restore(tag, {"USERNAME"}), tag)
        self.assertEqual(e.anonymize_many([("GROSSI Grossi", True)])[0], "GROSSI Grossi")

    def test_scan_remembers(self):
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d, "docs")
            folder.mkdir()
            (folder / "Lettera_Testelli.txt").write_text("Dott.ssa Anna Verdi, Este. Esempio")
            (folder / "a.xyz").write_text("x")
            store = Path(d, "known.json")
            e = Engine([Finds(**{"Anna Verdi": "FULLNAME", "Este": "CITY", "Esempio": "ORG"})], b"k" * 32)
            said, shown = [], []

            def pick(items):
                shown.append({c["value"]: c["sure"] for c in items})
                return [c for c in items if c["value"] in ("Anna Verdi", "Testelli")]

            with mock.patch.object(scan, "STORE", store), mock.patch.object(scan.load, "__defaults__", (store,)), \
                    mock.patch.object(scan.save, "__defaults__", (store,)), mock.patch.object(scan, "pick", pick):
                self.assertTrue(scan.scan(e, [folder], b"k" * 32, said.append))
                self.assertTrue(shown[0]["Anna Verdi"])
                self.assertEqual([shown[0][v] for v in ("Este", "Esempio", "Testelli")], [False] * 3)
                self.assertEqual(scan.load()["hide"], {"Testelli": "FILE NAME", "Anna Verdi": "PERSON"})
                self.assertIn("Este", scan.load()["skip"])
                if os.name == "posix":
                    self.assertEqual(store.stat().st_mode & 0o777, 0o600)
                self.assertTrue(any("a.xyz" in s for s in said))
                scan.scan(e, [folder], b"k" * 32, said.append)
                self.assertEqual(len(shown), 1)  # nothing new: no list
                scan.scan(e, [folder], b"k" * 32, said.append, again=True)
                self.assertFalse(shown[1]["Este"])
                self.assertTrue(shown[1]["Testelli"])


if __name__ == "__main__":
    unittest.main()


class SharedChoices(unittest.TestCase):
    def test_persisted_choices_across_clients(self):
        from bench.through import agy_request
        with tempfile.TemporaryDirectory() as d:
            store = Path(d, "known.json")
            scan.save({"hide": {"Anna Verdi": "PERSON", "Dr.ssa Rossi": "PERSON"}, "skip": ["Verdi", "Rossi"], "files": []}, store)
            text = "Documento_Verdi.pdf ROSSI.pdf Anna Verdi Dr.ssa Rossi, Rossini"
            for client in ("agy", "claude"):
                engine = Engine([], b"k" * 32)
                engine.hide_always(scan.load(store)["hide"])
                if client == "agy":
                    part = {"text": text}
                    agy_request({"contents": [{"parts": [part]}]}, engine)
                    sent = part["text"]
                else:
                    body = {"messages": [{"role": "user", "content": text}]}
                    anonymize_request(body, engine)
                    sent = body["messages"][0]["content"]
                self.assertNotRegex(sent, r"(?i)verdi|rossi(?!ni)")
                self.assertIn("Rossini", sent)
                self.assertEqual(engine.restore(sent), text)

    def test_unticked_values_are_never_shown_again(self):
        with tempfile.TemporaryDirectory() as d:
            store = Path(d, "known.json")
            with mock.patch.object(scan, "STORE", store), mock.patch.object(scan.load, "__defaults__", (store,)), \
                    mock.patch.object(scan.save, "__defaults__", (store,)), mock.patch.object(scan, "window") as window:
                window.side_effect = lambda items, env: [i for i in items if i["value"] == "Verdi"]
                for _ in range(2):
                    e = Engine([], b"k" * 32)
                    e.hide_always(scan.load()["hide"])
                    e.ask = scan.asker({})
                    for prefix in ("first", "second"):
                        text = prefix + " Verdi.pdf · Rossi.pdf, Verdi and Rossi"
                        sent = e.anonymize_many([(text, True)], documents={text})[0]
                        self.assertNotIn("Verdi", sent)
                self.assertEqual(window.call_count, 1)

    def test_prompt_review_both_clients(self):
        from bench.through import agy_request
        text = "Pasted text\nDr. Verdi"
        for mode in ("agy", "claude", "claude_blocks"):
            e = Engine([], b"k"*32)
            e.remember_reply(text, text)
            def send():
                if mode == "agy":
                    body = {"contents": [{"role": "user", "parts": [{"text": text}]}]}
                    agy_request(body, e)
                else:
                    content = text if mode == "claude" else [{"type": "text", "text": text}]
                    body = {"messages": [{"role": "user", "content": content}]}
                    anonymize_request(body, e)
                return str(body)
            e.ask = mock.Mock(side_effect=scan.Refused("cancel"))
            with self.assertRaises(scan.Refused):
                send()
            e.ask = mock.Mock(return_value={"Verdi": "PERSON"})
            self.assertNotIn("Verdi", send())
            self.assertNotIn("Verdi", send())
            e.ask.assert_called_once_with(e, [text])

    def test_filename_suffix_and_mistyped_extensions(self):
        from bench.through import agy_request
        e = Engine([], b"k"*32)
        e.hide_always({"Rossi_p2": "PERSON"})
        for ext in (".pd", ".pdfù", ".pdf"):
            text = "/home/demo/Private/Report" + ext + "\nRossi.pdf"
            part = {"text": text}
            agy_request({"contents": [{"role":"user","parts":[part]}]}, e)
            self.assertNotRegex(part["text"], "Private|Report|Rossi")
            self.assertEqual(e.restore(part["text"]), text)
