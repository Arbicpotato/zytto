"""Checks that need no model: python -m unittest"""
import unittest

from zytto import rules
from zytto.detectors import decode_bio
from zytto.engine import Engine
from zytto.spans import Span, mask, merge
from bench import corpus, run


class Fake:
    last = "ok"

    def __init__(self, *words):
        self.words = words

    def detect(self, text, found=None):
        return [Span(text.index(w), text.index(w) + len(w), "PERSON", "gliner") for w in self.words if w in text]

    def count_tokens(self, text):
        return len(text.split())


def values(text):
    return {(s.label, text[s.start:s.end]) for s in rules.detect(text)}


class Tests(unittest.TestCase):
    def test_checksums(self):
        self.assertTrue(rules.valid_cf("RSSMRA85M01H501Q"))
        self.assertFalse(rules.valid_cf("RSSMRA85M01H501A"))
        self.assertTrue(rules.valid_iban("IT60X0542811101000000123456"))
        self.assertFalse(rules.valid_iban("IT61X0542811101000000123456"))
        self.assertTrue(rules.luhn("4111111111111111"))

    def test_corpus_offsets(self):
        docs = corpus.load()
        self.assertEqual(len({d.name for d in docs}), len(docs))
        for d in docs:
            self.assertNotIn("«", d.text)
            for a, b, _ in d.gold:
                self.assertTrue(d.text[a:b].strip())

    def test_rules_find_structured_values(self):
        for d in corpus.load():
            got = {(s.start, s.end) for s in rules.detect(d.text)}
            for a, b, label in d.gold:
                if label in {"CF", "IBAN", "PIVA", "CARD", "IP"} or (label in {"SECRET", "EMAIL"} and not d.hard):
                    self.assertIn((a, b), got, f"{d.name}: {d.text[a:b]}")

    def test_rules_leave_clean_text_alone(self):
        for d in corpus.load():
            if not d.gold:
                self.assertEqual(values(d.text), set(), d.name)

    def test_iban_does_not_swallow_words(self):
        iban = corpus.V["IBAN1"]
        self.assertIn(("IBAN", iban), values(f"IBAN {iban} INTESTATO A ME"))
        spaced = " ".join(iban[i:i + 4] for i in range(0, len(iban), 4))
        self.assertIn(("IBAN", spaced), values(f"su {spaced} grazie"))

    def test_phone_at_end_of_sentence_and_url_password(self):
        self.assertIn(("PHONE", "347 555 0182"), values("chiama il 347 555 0182."))
        self.assertEqual(values("postgres://shop:Vr7xKq92mLp@db.internal:5432/shop"), {("SECRET", "Vr7xKq92mLp")})

    def test_uk_national_insurance_number_is_hidden_whole(self):
        for number in ("QQ 12 34 56 C", "QQ123456C", "AB 12 34 56 D"):
            text = f"employee {number} starts Monday"
            self.assertIn(("ID", number), values(text))
            engine = Engine([], b"fixture")
            sent = engine.anonymize_many([(text, True)])[0]
            self.assertRegex(sent, r"^employee ID_[0-9a-f]{8} starts Monday$")
            self.assertEqual(engine.restore(sent), text)

    def test_product_codes_like_insurance_numbers_stay(self):
        for code in ("DA 12 34 56 C", "BG123456A", "AB123456Z", "AB1234567C", "AB 12-34 56 C",
                     "SKU-AB123456C", "AB123456C-2", "ab123456c"):
            self.assertEqual(values(f"part {code} in stock"), set(), code)

    def test_spanish_dni_and_nie_are_hidden_without_a_label(self):
        for number in ("12345678Z", "00000000T", "X1234567L", "Y1234567X", "Z1234567R"):
            text = f"cliente {number} confirmado."
            self.assertEqual(values(text), {("ID", number)})
            engine = Engine([], b"fixture")
            self.addCleanup(engine.pool.shutdown)
            sent = engine.anonymize_many([(text, True)])[0]
            self.assertRegex(sent, r"^cliente ID_[0-9a-f]{8} confirmado\.$")
            self.assertEqual(engine.restore(sent), text)

    def test_dni_in_a_csv_line_is_hidden(self):
        self.assertEqual(values("1,12345678Z,Mario"), {("ID", "12345678Z")})

    def test_a_labelled_insurance_number_keeps_both_spans(self):
        found = values("NI number QQ123456C")
        self.assertEqual({label for label, _ in found}, {"ID", "PASSPORT"}, found)

    def test_java_long_numbers_stay_but_labelled_dni_and_nie_are_hidden(self):
        for text in ("long n = 12345683L;", "n=12345683L;", "f(a = 12345683L, b)", "if (n == 12345683L)"):
            self.assertEqual(values(text), set(), text)
        for text, number in (("DNI = 12345683L;", "12345683L"), ("NIE = X1234567L;", "X1234567L")):
            self.assertIn(number, {value for _, value in values(text)}, text)

    def test_codes_like_dni_and_nie_stay(self):
        for text in ("ref 12345678A", "cliente X1234567A", "part 123456789Z", "code AB12345678Z", "lot 12345678ZX",
                     "commit 12345678z", "file 12345678Z-rev2", "value 3.12345678Z"):
            self.assertEqual(values(text), set(), text)

    def test_hiding_everything_is_penalised(self):
        doc = next(d for d in corpus.load() if d.name == "env_file")
        got = run.score(doc, [Span(0, len(doc.text), "SECRET", "gliner")])
        self.assertEqual(got["leaks"], [])
        self.assertEqual(len(got["extra"]), len(doc.gold) + 1)

    def test_merge_and_mask(self):
        text = "Mario Rossi e Mario Rossi"
        spans = merge(text, [Span(0, 7, "PERSON", "gliner"), Span(3, 11, "FULLNAME", "rizzo"),
                             Span(14, 25, "FULLNAME", "rizzo")])
        self.assertEqual(mask(text, spans), "[FULLNAME_1] e [FULLNAME_1]")

    def test_bio(self):
        spans = decode_bio(["B-FULLNAME", "I-FULLNAME", "O", "I-CF"], [.9, .8, 1, .7], [(0, 5), (5, 11), (11, 12), (12, 16)])
        self.assertEqual([(s.start, s.end, s.label, s.score) for s in spans],
                         [(0, 11, "FULLNAME", .8), (12, 16, "CF", .7)])

    def test_scoring_and_report(self):
        docs = corpus.load()
        res = run.evaluate(docs, Fake("Elena"), Fake("Elena Bertolazzi"), repeats=1)
        rows = {n: {r["doc"]: r for r in rows} for n, rows in res["rows"].items()}
        self.assertIn("Elena Bertolazzi", rows["rules+rizzo"]["email_cliente"]["leaks"])
        self.assertNotIn("Elena Bertolazzi", rows["rules+gliner"]["email_cliente"]["leaks"])
        res["long"] = run.long_text_speed(docs, Fake(), Fake())
        self.assertIn("Still leaking", run.report(res))


if __name__ == "__main__":
    unittest.main()
