"""Code mode operations on the Claude wire format. No provider or executable required."""
import json
import unittest

from bench.through import anonymize_request
from tests.test_code import engine, sent
from zytto.adapters.claude import ADAPTER
from zytto.engine import Engine
from zytto.code import rules
from zytto.restore import restore_input


class Spelling(unittest.TestCase):
    def test_derived_identifiers_and_replay(self):
        e = engine()
        sent('{"company": "Blue River"}', e)
        tag = e.by_value["Blue River"]
        for style, name in {"upper": "BLUE RIVER", "lower": "blue river", "snake": "blue_river",
                            "camel": "blueRiver", "pascal": "BlueRiver", "kebab": "blue-river"}.items():
            with self.subTest(style):
                original = {"file_path": "src/{{" + style + ":" + tag + "}}_app.py", "content": "name = '" + tag + "'"}
                shown = restore_input(e, "Write", original)
                self.assertEqual(shown, {"file_path": f"src/{name}_app.py", "content": "name = 'Blue River'"})
                msg = {"type": "tool_use", "name": "Write", "id": "a", "input": shown}
                body = anonymize_request({"messages": [{"role": "assistant", "content": [msg]}]}, e)
                self.assertEqual(body["messages"][0]["content"][0]["input"], original)

    def test_no_new_permissions(self):
        e = engine()
        tag = e._tag("NAME", "Dürnfeld")
        expr = "{{lower:" + tag + "}}"
        self.assertEqual(restore_input(e, "Edit", {"new_string": expr})["new_string"], "dürnfeld")
        self.assertEqual(restore_input(e, "WebFetch", {"path": expr})["path"], expr)
        self.assertEqual(restore_input(e, "mcp__test__Write", {"content": expr})["content"], expr)
        self.assertNotIn("dürnfeld", restore_input(e, "Bash", {"command": "echo " + expr})["command"])
        self.assertNotIn("dürnfeld", e.restore(expr))
        for label, value in (("SECRET", "Pz3Rvt"), ("NAME", "src/File"), ("ID", "Title")):
            arg = "{{lower:" + e._tag(label, value) + "}}"
            self.assertEqual(restore_input(e, "Write", {"content": arg})["content"], "{{lower:" + value + "}}")

    def test_streamed_write_split_inside_expression(self):
        e = engine()
        tag = e._tag("NAME", "Vollzanni")
        raw = json.dumps({"file_path": "client/{{lower:" + tag + "}}.py", "content": tag})
        stream = ADAPTER.format.stream(e)
        stream.feed({"type": "content_block_start", "index": 0, "content_block": {"type": "tool_use", "name": "Write"}})
        for c in raw:
            self.assertEqual(stream.feed({"type": "content_block_delta", "index": 0,
                                          "delta": {"type": "input_json_delta", "partial_json": c}}), [])
        delta = stream.feed({"type": "content_block_stop", "index": 0})[0]["delta"]
        self.assertEqual(json.loads(delta["partial_json"]), {"file_path": "client/vollzanni.py", "content": "Vollzanni"})

    def test_user_dictionary_words_in_more_than_one_style(self):
        pattern = rules._rule({"words": ["Green River"], "name": "CLIENT"}).regex
        for source in ("Green River", "class GreenRiverInvoice", "green_river_id", "green-river.ts", "GREEN_RIVER_URL"):
            self.assertRegex(source, pattern)
        for source in ("Green Rivers", "green_limit", "evergreenriver"):
            self.assertNotRegex(source, pattern)

    def test_normal_mode(self):
        e = Engine([], b"j"*32)
        tag = e._tag("PERSON", "Dürnfeld")
        self.assertEqual(restore_input(e, "Write", {"content": "{{lower:" + tag + "}}"})["content"], "{{lower:Dürnfeld}}")

    def test_declared_companies_in_compound_identifiers_and_cached_files(self):
        e = engine()
        text = "const north_star_limit = 300, NorthStarDelay = 4, NorthLimit = 9"
        self.assertIn("NorthStar", sent(text, e))
        sent('[{"companyName":"North Star"}]', e)
        self.assertEqual(sent(text, e), "const ORG_limit = 300, ORGDelay = 4, NorthLimit = 9")

    def test_a_type_a_state_or_a_caption_is_no_company(self):
        code = "const s: string = String(x); class CompanyService { active = true; default: Default; companyName }"
        for text in ('{ company: "String", age: "Number" }', '{"company": "Active"}', 'company: "Default"', '{"company": "Company", "companyName": "Company Name"}'):
            with self.subTest(text):
                e = engine()
                sent(text, e)
                self.assertEqual(sent(code, e), code)
