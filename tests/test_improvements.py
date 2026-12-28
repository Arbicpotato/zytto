import json
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from zytto import rules, scan, watch
from bench.through import agy_request, anonymize_request
from zytto.engine import Engine
from bench import corpus


class RegressionTests(unittest.TestCase):
    def test_sure_doubtful_or_ignored(self):
        from zytto.detectors import judge
        from zytto.policy import filter_spans
        from zytto.scan import candidates
        from zytto.spans import Span

        def verdict(value, label, score):
            text = f"with {value} today"
            got = judge(text, Span(5, 5 + len(value), label, "gliner", score))
            return got and {"gliner": "sure", "doubt": "ask"}[got.source]
        for value, label, score, wanted in (
                ("Bianchi & Verdi Law Firm", "ORG", .6, "sure"), ("Falegnameria Zanotti S.r.l.", "ORG", .55, "sure"), ("Zahra Products", "ORG", .95, "sure"),
                ("Zahra Products", "ORG", .6, "ask"), ("Samsung", "ORG", .95, "ask"), ("Samsung", "ORG", .5, None), ("numpy", "ORG", .99, None),
                ("state_dict", "ORG", .9, None), ("[Hotel Name]", "ORG", .9, None),
                ("Elena Bertolazzi", "PERSON", .6, "sure"), ("Elena Bertolazzi", "PERSON", .4, "ask"), ("borrower", "PERSON", .4, None),
                ("347 555 0182", "PHONE", .4, "ask"), ("phone number", "PHONE", .4, None), ("hunter2", "SECRET", .4, None)):
            with self.subTest(value=value, score=score):
                self.assertEqual(verdict(value, label, score), wanted)
        text = "We called Samsung on 347 555 01829 today"
        doubts = [Span(10, 17, "ORG", "doubt", .8), Span(21, 34, "PHONE", "doubt", .4)]
        self.assertEqual(filter_spans(text, [], doubts), [])

        class Models:
            def in_file_names(self, _):
                return []

            def _models(self, content):
                return doubts if content else []

            def unsure(self, *_):
                return []
        shown = candidates(Models(), [text], [])
        self.assertEqual({c["value"]: c["sure"] for c in shown}, {"Samsung": False, "347 555 01829": False})

    def test_user_names_and_plates_that_the_text_names(self):
        found = lambda text, label: [text[s.start:s.end] for s in rules.detect(text) if s.label == label]
        for text, value in (("- **User Name:** gferri1977", "gferri1977"), ("<UserName>gferri1977</UserName>", "gferri1977"), ("| Username            | g_ferri12            |", "g_ferri12"),
                            ("My user name is gf1234. I have", "gf1234"), ("such as \"gferri61\" (user\\_name: gferri61).", "gferri61"), ("Use your user name, gf9824, to enter", "gf9824"),
                            ("a user name, such as GinoFerri_007. It", "GinoFerri_007"), ("INFO UserService: User gf1987 has logged in", "gf1987"), ("url: /users/gino.ferri\n", "gino.ferri"),
                            ("nome utente: g.ferri", "g.ferri"), ("Benutzername: g-ferri", "g-ferri"), ("nombre de usuario: gferri88", "gferri88")):
            with self.subTest(text):
                self.assertIn(value, found(text, "USERNAME"))
        for text in ("user_name = run_user_name", "username, have_password", "username, url.password", "User Name: required", "user name, password-protected", "nome utente: config.user",
                     "/users/basics.html", "user python3.12 is", "the user name is wrong", "User Name: notes.txt"):
            with self.subTest(text):
                self.assertEqual(found(text, "USERNAME"), [])
        for text, value in (("**License Plate:** ZZT 904", "ZZT 904"), ("with the license plate 02-4680, please", "02-4680"), ("its license plate, 5ZZK904. For", "5ZZK904"), ("| License Plate        | ZZR-904 |", "ZZR-904"),
                            ("The license plate for the vehicle is ZZM-904. The", "ZZM-904"), ("with license plate 904 ZZ 15 has", "904 ZZ 15"), ("auto targata ZA123ZZ ieri", "ZA123ZZ"), ("Kennzeichen: B-XY 1234", "B-XY 1234"),
                            ("immatriculation : AB-123-CD", "AB-123-CD"), ("matrícula 1234 BCD", "1234 BCD"), ("license plate: ZZZ1ZZ2ZZ3Z456789", "ZZZ1ZZ2ZZ3Z456789")):
            with self.subTest(text):
                self.assertEqual(found(text, "PLATE"), [value])
        for text in ("license plate: unknown", "number plate from 2024-05-17", "a license plate reader", "the plate is hot", "boilerplate 12345", "template: A1234", "targa: SI"):
            with self.subTest(text):
                self.assertEqual(found(text, "PLATE"), [])

    def test_short_codes_and_passwords(self):
        found = lambda text: list(dict.fromkeys(text[s.start:s.end] for s in rules.detect(text) if s.label in ("SECRET", "USERNAME")))
        for text, wanted in (('{"door_code":4821,"alarm_code":7392}', ["4821", "7392"]), ("DB_PASSWORD=4821", ["4821"]), ("Your login code is 4821\nThis code expires soon", ["4821"]), ("Gate code:\n4821", ["4821"]),
                             ("Codice cancello: 4821", ["4821"]), ("| Door code      | 4821 |", ["4821"]), ("la password è Napoli-Rosso-171 e l'utente gferri, prova", ["Napoli-Rosso-171", "gferri"]),
                             ("Gate code:\r\n4821", ["4821"]), ("Your login code is 4821 as requested.", ["4821"]), ('{"username":"this.is.me"}', ["this.is.me"]), ("username = this.is.me", []),
                             ("password_length=1024", []), ('{"error_code":4821}', []), ("Your login code is 4821 seconds", []), ("password X1 and the user agrees that", [])):
            with self.subTest(text):
                self.assertEqual(found(text), wanted)
        body = {"messages": [{"role": "user", "content": "open"}, {"role": "assistant", "content": [{"type": "tool_use", "id": "t", "name": "mcp__home__get", "input": {"door_code": 4821, "error_code": 7392}}]}]}
        anonymize_request(body, Engine([], b"x" * 32))
        self.assertNotIn("4821", json.dumps(body))
        self.assertIn("7392", json.dumps(body))

    def test_codes_as_numbers(self):
        request = lambda given, tools=(): {"messages": [{"role": "user", "content": "open"}, {"role": "assistant", "content": [{"type": "tool_use", "id": "t", "name": "mcp__home__get", "input": given}]}], "tools": list(tools)}
        body = request({"door code": 4821.0, "frontDoorCode": 5932, "block_code": 404, "clock_code": 505, "status": 404})
        anonymize_request(body, Engine([], b"x" * 32))
        sent = body["messages"][1]["content"][0]["input"]
        self.assertEqual({k: v for k, v in sent.items() if type(v) is int}, {"block_code": 404, "clock_code": 505, "status": 404})
        self.assertRegex(json.dumps(sent), r'"door code": "SECRET_\w+", "frontDoorCode": "SECRET_')
        schema = lambda: {"type": "object", "properties": {"door_code": {"type": "integer", "default": 4821, "examples": [7392]}, "gate_code": {"type": "string", "default": "6043"}, "limit": {"type": "integer", "default": 5000}}}
        body = request({}, [{"name": "mcp__home__open", "description": "Opens", "input_schema": schema()}])
        anonymize_request(body, Engine([], b"x" * 32))
        gemini = {"request": {"contents": [{"role": "user", "parts": [{"text": "open"}]}], "tools": [{"functionDeclarations": [{"name": "open", "description": "Opens", "parametersJsonSchema": schema()}]}]}}
        agy_request(gemini, Engine([], b"x" * 32))
        for sent in (json.dumps(body), json.dumps(gemini)):
            for code in ("4821", "7392", "6043"):
                self.assertNotIn(code, sent)
            self.assertIn("5000", sent)

    def test_long_runs_of_letters_are_no_problem(self):
        from zytto import mail, privacy
        from zytto.spans import Span
        start = time.process_time()
        list(privacy.logins("Gina Ferri " + "A" * 200_000, [Span(0, 10, "PERSON", "gliner", .9)], []))
        mail._no_links("ab12cd34" * 100_000, ",;")
        for text in ("password " + "1" * 100_000, "password-" * 10_000 + "1"):
            rules.detect(text)
        self.assertEqual(mail._no_links("<com.example.mobile.authentication://signin/reset/\nR7p4sNmQ2v>"), "<com.example.mobile.authentication://signin/...>")
        self.assertLess(time.process_time() - start, 3)

    def test_a_login_that_the_models_take_for_a_person(self):
        from zytto import privacy
        from zytto.spans import Span

        def logins(text, *people):
            models = [Span(at, at + len(p), "PERSON", "gliner", .9) for p in people for at in [text.index(p)]]
            return [text[s.start:s.end] for s in privacy.logins(text, models, [])]
        for text, people, wanted in (
                ("It was prepared by gino.ferri. Ask gino.ferri again", ["gino.ferri"], ["gino.ferri", "gino.ferri"]), ("Hi GinoFerri88, your order", ["GinoFerri88"], ["GinoFerri88"]),
                ("done by g.ferri on 15/07", ["g.ferri"], ["g.ferri"]), ("| gf2023 | 2023-11-15 |", ["gf2023"], ["gf2023"]), ("Gina Ferri can be reached at g.ferri.", ["Gina Ferri"], ["g.ferri"]),
                ("Gina Ferri, user ginaferri78", ["Gina Ferri"], ["ginaferri78"]), ("Name: Gina (gina.ferri)", ["Gina", "gina"], ["gina.ferri"]),
                ("Anna-Maria wrote it", ["Anna-Maria"], []), ("by Gino Ferri-Zanotti today", ["Gino Ferri"], ["Ferri-Zanotti"]), ("Mark wrote mark.start() and mark.stop = 1", ["Mark"], []), ("x = self.gino.ferri(1)", ["gino"], []), ("gino.ferri(1)", ["gino"], []),
                ("open gino_ferri.pdf", ["gino_ferri"], []), ("see src/gino.ferri/x", ["gino.ferri"], []), ("Gina Ferri uses python3.12, utf-8 and node.js", ["Gina Ferri"], [])):
            with self.subTest(text):
                self.assertEqual(logins(text, *people), wanted)

    def test_codes_of_doors_in_many_languages(self):
        hidden = lambda text: [text[s.start:s.end] for s in rules.detect(text) if s.label in ("SECRET", "ID")]
        for text in ("el código del portal es 4821", "código de la puerta: 4821", "la clave de la alarma es 4821", "código de acceso: 4821", "el PIN es 4821", "il nuovo PIN di sicurezza: 4022", "der Türcode ist 4821", "Der Code für die Haustür ist 4821",
                    "Zugangscode: 4821", "Alarmcode 4821", "der Code der Alarmanlage lautet 4821", "le code de la porte est 4821", "code d'accès : 4821", "le code de l'alarme est 4821", "digicode 4821B",
                    "code du portail: 4821", "o código da porta é 4821", "código do alarme: 4821", "de deurcode is 4821", "toegangscode: 4821", "the gate code is 4821", "the code for the door is 4821",
                    "the code to the building is 4821#", "il codice della porta è 4821", "il codice per il cancello è 4821", "your verification code is 482193", "tu código de verificación es 482193",
                    "Ihr Bestätigungscode lautet 482193", "votre code de vérification est 482193", "seu código de verificação é 482193", "482193 es tu código de verificación", "482193 ist Ihr Code",
                    ):
            with self.subTest(text):
                self.assertTrue(any(c.isdigit() for v in hidden(text) for c in v))
        for text in ("building code 2021 applies", "type-safe code is 2000 lines", "el código de la entrada 48210 es un error", "il codice della casa editrice: ABC", "access code 403", "house 4821",
                    "la porte est 2100 mm", "code de la route 2023", "the source code of the building app: 2024 edition", "el código postal es 48210", "código de error 4821", "der Fehlercode ist 4821",
                    "code postal: 75011", "le code d'erreur est 4821", "error code 4821", "the exit code is 1000", "codice cliente 4821", "PLZ 4821", "status code 4040", "código de producto: 4821",
                    "Artikelcode 4821", "zip code 90210", "the door is 2100 mm", "porta 8080", "port 8080", "la porta 8080 è aperta", "the code for this module is 2000 lines", "alarm 4821 raised",
                    "the alarm code base has 4000 lines", "code access: 2024"):
            with self.subTest(text):
                self.assertEqual(hidden(text), [])

    def test_facts_about_health_and_ids_that_lead_to_somebody(self):
        from zytto import rules
        found = lambda text: [text[s.start:s.end] for s in rules.detect(text) if s.label in ("ID", "REF")]
        for text, value in (("the form asks about categorie protette; done", "categorie protette"), ("iscritto alle Categorie Protette", "Categorie Protette"), ("assunto con legge 68/99.", "legge 68/99"),
                            ("permessi L. 104/92", "L. 104/92"), ("ha la legge 104", "legge 104"), ("invalidità civile al 60%", "invalidità civile"), ("invalido al 46%", "invalido al 46%"), ("she gets disability benefits", "disability benefits"),
                            ("he is HIV-positive", "HIV-positive"), ("see GHSA-2345-6789-cfgh (medium)", "GHSA-2345-6789-cfgh"), ("it runs in project invented-mail-app-482910; billing", "invented-mail-app-482910"),
                            ("gcloud --project=invented-app-51741", "invented-app-51741"), ("projects/invented-app-482910/topics/a", "invented-app-482910"), ('{"project_id": "invented-app-482910"}', "invented-app-482910")):
            with self.subTest(text):
                self.assertIn(value, found(text))
        for text in ("legge 104/2023 sul bilancio", "aree protette", "the disability of this feature", "aria-disabled", "invalid argument", "campo non valido", "invalidi i dati", "project my-app", "model claude-sonnet-4-20250514", "project claude-sonnet-4-20250514",
                     "GHSA-example", "project released 20261", "diabetes and asthma", "HIV test kits"):
            with self.subTest(text):
                self.assertEqual(found(text), [])

    def test_commands_get_the_names_of_projects(self):
        e = Engine([], b"k" * 32)
        sent = e.anonymize_many([("project invented-app-482910, iscritto alle categorie protette", True)])[0]
        self.assertRegex(sent, r"^project REF_\w{8}, iscritto alle ID_\w{8}$")
        project, health = sent.split()[1].rstrip(","), sent.split()[-1]
        from zytto.tools import visible_labels
        for command, wanted in ((f"gcloud run deploy --project={project}", "gcloud run deploy --project=invented-app-482910"), (f"curl example.org/{health}", f"curl example.org/{health}")):
            self.assertEqual(e.restore(command, visible_labels("Bash", {"command": command}, e.by_tag)), wanted)
        self.assertEqual(visible_labels("WebFetch", {}), set())

    def test_a_path_ends_before_the_backtick(self):
        from zytto import paths
        for text in ("means `--debugger=/opt/rossi/gdb` now", "means ``--debugger=/opt/rossi/gdb`` now", "run `/opt/rossi/gdb`, then", "means \\`/opt/rossi/gdb\\` now", "run /opt/rossi/gdb."):
            with self.subTest(text):
                self.assertEqual(list(paths.path_stems(text)), ["/opt/rossi/gdb"])
        start = time.monotonic()
        for text in ("/a" + "`" * 100_000 + "x", "/a" + "\\`" * 100_000 + "x", "/a" + "." * 100_000 + "x"):
            list(paths.path_stems(text))
        self.assertLess(time.monotonic() - start, 5)
        self.assertEqual(list(paths.path_stems(r"in C:\Users\rossi\ now")), ["C:\\Users\\rossi\\"])

    def test_codes_to_sign_in(self):
        from zytto import rules
        for text in ("Subject: 4821 is your verification code",
                     "482913 is your Google verification code.",
                     "G-482913 is your Google verification code",
                     "482 913 is your Instagram code",
                     "123-456 è il tuo codice WhatsApp",
                     "Usa 482913 come codice di accesso",
                     "Enter 482913 to verify your account",
                     "Inserisci 482913 per accedere",
                     "Your security code is 482 913",
                     "Your WhatsApp code: 123-456",
                     "Your verification code is:\n\n\n   482913"):
            with self.subTest(text):
                self.assertIn("SECRET", {s.label for s in rules.detect(text)})
        for text in ("The exit code is 4041",
                     "status code: 40401",
                     "2024 is the year of the code",
                     "Your order 48213 is confirmed",
                     "error code 80004",
                     "2026 is your best year",
                     "8080 is the port of your code server",
                     "Your code has 2024 lines",
                     "your code: 2024 lines",
                     "Use 1024 as the size",
                     "if code == 4040:",
                     "source code: 2024 edition",
                     "Enter 1000 to continue",
                     "Your postal code list has 4821 rows",
                     "4096 is the default password length",
                     "Your code is 2000 lines long"):
            with self.subTest(text):
                self.assertNotIn("SECRET", {s.label for s in rules.detect(text)})

    def test_pins(self):
        from zytto import rules
        for text in ("**PIN:** 2234", "The pin for the audit records is 1988.", "Enter your PIN, which is 745192.", "The PUK code is **768312**.",
                     'AcctPin="162322"', "account\\_pin: 493495", "the monitoring pin will be 4842.", "il PIN della carta è 4821", '{"pin": "8812"}'):
            with self.subTest(text):
                self.assertEqual({(s.label, text[s.start:s.end].isdigit()) for s in rules.detect(text)}, {("SECRET", True)})
        for text in ("Use pin 17 and pin 18", "spin: 2000", "mapping = 1234", "Pinned in 2024", "the pin header has 2024 parts"):
            with self.subTest(text):
                self.assertEqual(rules.detect(text), [])

    def test_product_names_found_in_part(self):
        from zytto.policy import filter_spans
        from zytto.spans import Span
        text = "You are Antigravity, and Gravity Rossi is a person"
        found = [Span(12, 19, "FULLNAME", "rizzo", .5), Span(25, 38, "FULLNAME", "rizzo", .9)]
        self.assertEqual([text[s.start:s.end] for s in filter_spans(text, [], found)], ["Gravity Rossi"])

    def test_temporary_folders_are_not_passwords(self):
        from zytto.policy import filter_spans
        from zytto.spans import Span
        apple = "000ab12cd34ef56gh78ij90k0000gn"

        def kept(text, value):
            at = text.index(value)
            return bool(filter_spans(text, [], [Span(at, at + len(value), "SECRET", "gliner", .9)]))

        for text, value in ((f"TMPDIR=/var/folders/td/{apple}/T/", apple), (f"/private/var/folders/td/{apple}/T/tmpabc12xyz/x", "tmpabc12xyz"),
                            ("/tmp/tmp.QbK3xT9aLw/out.txt", "tmp.QbK3xT9aLw"), (r"C:\Users\x\AppData\Local\Temp\tmpab3k9x2q\a", "tmpab3k9x2q")):
            with self.subTest(text):
                self.assertFalse(kept(text, value))
        for text, value in (("login with tmp.QbK3xT9aLw", "tmp.QbK3xT9aLw"), ("/tmp/Blue-Harbor-42/x", "Blue-Harbor-42"),
                            (f"the key is {apple}", apple), ("/tmp/tmpQbK3-Blue-Harbor-42", "tmpQbK3-Blue-Harbor-42")):
            with self.subTest(text):
                self.assertTrue(kept(text, value))

    def test_cadastral_data(self):
        from zytto import rules
        for text in ("foglio 12, particella 345, subalterno 7", "Fg. 112 Part. 67890 Sub. 12", "foglio 5 mappale 88 sub 3", "foglio n. 9, p.lla n. 1201", "fg 3, mapp. 44/2", "particella 345 sub. 7"):
            with self.subTest(text):
                found = rules.detect(f"Catasto di Lucca, {text}, rendita 300")
                self.assertEqual([(s.label, s.end - s.start) for s in found], [("CADASTRE", len(text))])
        for text in ("vedi foglio 3 del quaderno", "foglio 2 di 10", "part. 4 del testo", "la particella 10.5", "foglio 1, parte 2"):
            self.assertEqual(rules.detect(text), [])

    def test_final_requests(self):
        for doc in corpus.extended():
            if doc.name not in ("pin_allarme", "minuscolo_chat") and doc.name in {d[0] for d in corpus.RAW}:
                continue
            for client in ("agy", "claude"):
                engine = Engine([], b"k"*32)
                if client == "agy":
                    part = {"text": doc.text}
                    agy_request({"contents": [{"role": "user", "parts": [part]}]}, engine)
                    sent = part["text"]
                else:
                    body = {"messages": [{"role": "user", "content": doc.text}]}
                    anonymize_request(body, engine)
                    sent = body["messages"][0]["content"]
                for a, b, label in doc.gold:
                    if label != "PERSON":
                        self.assertIn(doc.text[a:b], engine.by_tag.values(), doc.name)
                        self.assertNotIn(doc.text[a:b], sent)
                if not doc.gold:
                    self.assertEqual(sent, doc.text)
                self.assertEqual(engine.restore(sent, secrets_too=True), doc.text)

    def test_conversational_codes(self):
        for text, value in [
            ("Il codice del cancello è 5279.", "5279"),
            ("The door code is 3864.", "3864"),
            ("L'allarme si disattiva con 6352 e poi cancelletto.", "6352"),
        ]:
            e = Engine([], b"w"*32)
            body = {"messages": [{"role":"user", "content":text}]}
            self.assertNotIn(value, json.dumps(anonymize_request(body, e)))
        self.assertFalse(rules.detect("Il numero di righe da elaborare è 3500 per ogni singolo lotto."))

    def test_fast_check_equivalent(self):
        for d in corpus.extended():
            self.assertEqual(rules.detect(d.text, structured_only=True),
                             [s for s in rules.detect(d.text) if s.label in rules.STRUCTURED])

    def test_scan_failure(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(scan, "load", return_value={"files": [], "hide": {}, "skip": []}):
            bad = Path(folder, "bad.docx")
            bad.write_bytes(b"damaged")
            self.assertFalse(scan.scan(Engine([], b"k"*32), [bad], b"k"*32, lambda msg: None))

    def test_choices(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder, "known.json")
            choices = {"hide": {"TestName": "PERSON"}, "skip": ["SomeCity"], "files": ["digest"]}
            path.write_text(json.dumps(choices))
            self.assertEqual(scan.load(path), choices)
            with patch.object(scan, "STORE", path), patch.object(scan.load, "__defaults__", (path,)), patch.object(scan.save, "__defaults__", (path,)), patch.object(scan.getpass, "getpass", return_value="testname"), patch("builtins.print"):
                self.assertEqual(scan.forget([]), 0)
                self.assertEqual(scan.load(), {"hide": {}, "skip": ["SomeCity"], "files": []})
                self.assertNotIn("SomeCity", path.read_text())
                self.assertEqual(scan.forget(["--all"]), 0)
                self.assertEqual(scan.load()["skip"], [])
                Path(folder, "key").write_bytes(b"z"*32)
                with self.assertRaises(SystemExit):
                    scan.load()

    def test_preview_cancel(self):
        with patch.object(scan, "window", return_value=None):
            with self.assertRaises(scan.Refused):
                scan.previewer({})({"messages": []})

    def test_watch_keeps_history(self):
        with patch.object(watch, "clear_logs") as clear, patch.object(watch.time, "sleep", side_effect=KeyboardInterrupt), patch("builtins.print"), tempfile.TemporaryDirectory() as folder, patch.object(watch, "STATE", Path(folder)):
            watch.main([])
            clear.assert_not_called()
            watch.main(["--clear"])
            clear.assert_called_once()

    def test_cache_eviction_preserves_placeholders(self):
        e = Engine([], b"a"*32)
        text = "Il codice del portone è 8721"
        first = e.anonymize_many([(text, True)])[0]
        e.anonymize_many([(f"line {i}", True) for i in range(2048)])
        self.assertNotIn(text, e.scans)
        self.assertEqual(e.anonymize_many([(text, True)])[0], first)
