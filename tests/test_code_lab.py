"""Offline regression checks for the Claude code lab. Never start the CLI here."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

from bench.code_lab import logs, symbols
from bench.code_lab.cases import PROMPTS, additions
from bench.code_lab.live import MODEL, PROJECT, audit, files
from bench.code_lab.ports import GROUPS, PORTS, expected
from bench.code_lab.stress import CONTACTS, SOURCE, TARGET
from bench.code_lab.verify import exact, verify
from bench.through import anonymize_request
from tests.test_code import engine, sent


class CodeLab(unittest.TestCase):
    def test_programming_lists_and_edit_targets(self):
        lists = (PROJECT.parents[2] / 'zytto/code/programming').glob('*.txt')
        languages = {p.stem for p in lists} - {'common', 'others'}
        self.assertEqual(languages | {'cpp', 'typescript'}, {name for name, _, _ in PORTS})
        e = engine()
        for group, files_ in GROUPS.items():
            for path, text in files_.items():
                with self.subTest(path=path):
                    changed = expected(group)[path]
                    self.assertEqual(changed.count('1500'), 1)
                    self.assertEqual(changed.count('2400'), 1)
                    self.assertNotRegex(sent(text, e).lower(), 'vellorix|merluzzetti')

    def test_customer_records(self):
        masked = sent(CONTACTS)
        self.assertNotRegex(masked.lower(), 'merluzzetti|vellorix|quenzavo|zilvorni|@|81462937|555')
        self.assertEqual(masked.count('EMAIL'), 6)

    def test_logs(self):
        for name in logs.TASKS:
            for path, text in logs.build(name)[0].items():
                with self.subTest(path=path):
                    masked = sent(text).lower()
                    self.assertEqual([x for x in logs.PRIVATE if x.lower() in masked], [])

    def test_identifier_groups(self):
        e = engine()
        message = {'role': 'user', 'content': symbols.SOURCE}
        masked = anonymize_request({'messages': [message]}, e)['messages'][0]['content']
        self.assertEqual(e.restore(masked), symbols.SOURCE)
        readings = symbols.score(masked)
        for group in ('company', 'person_company'):
            self.assertEqual(set(readings[group].values()), {'hidden'})
        self.assertEqual(set(readings['code'].values()), {'readable'})
        self.assertFalse(symbols.score(masked[:100]))

    def test_repeated_history_counts_each_tool_once(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for i in range(2):
                path = root / f'{i}.json'
                messages = [
                    {'role': 'assistant', 'content': [{'type': 'tool_use', 'id': 'a', 'name': 'Edit'}]},
                    {'role': 'user', 'content': [{'type': 'tool_result', 'tool_use_id': 'a',
                                                  'content': 'VELLORIX_LIMIT', 'is_error': True}]},
                ]
                path.write_text(json.dumps(dict(model=MODEL, output_config={'effort': 'medium'}, messages=messages)))
                path.with_suffix('.meta').write_text('{"route":"POST /v1/messages"}')
                path.with_suffix('.status').write_text('POST /v1/messages  HTTP 200')
            report = audit(root)
            self.assertEqual(report['models'], {MODEL + '/medium': 2})
            self.assertEqual(report['tools'], {'Edit': 1})
            self.assertEqual(report['failed_tools'], {'Edit': 1})
            self.assertEqual(report['visible'], ['Vellorix'])

    @unittest.skipUnless(sys.platform == "linux", "the lab uses distinct NFC/NFD paths on Linux")
    def test_bytes_and_wrong_tenant(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / 'paths'
            root = base / 'gateway'
            before = {k: v.decode() for k, v in files(PROJECT).items() if '__pycache__' not in k} | additions('paths')
            for path, value in (before | exact('paths', before)).items():
                (root / path).parent.mkdir(parents=True, exist_ok=True)
                (root / path).write_bytes(value.encode())
            meta = dict(case='paths', ok=True, tools={'Edit': 1, 'Write': 1}, residue=[], answer=SOURCE + ' ' + TARGET)
            (base / 'session.json').write_text(json.dumps(meta))
            verify(base)
            archive = root / SOURCE.replace('[active]', '[archive]')
            archive.write_bytes((root / SOURCE).read_bytes())
            with self.assertRaisesRegex(AssertionError, 'unexpected'):
                verify(base)
            archive.write_bytes(before[str(archive.relative_to(root))].encode())
            (root / TARGET).write_bytes((root / TARGET).read_bytes().rstrip())
            with self.assertRaisesRegex(AssertionError, 'byte mismatch'):
                verify(base)

    def test_original_project_and_prompts_round_trip(self):
        e = engine()
        for path, raw in files(PROJECT).items():
            if '__pycache__' not in path:
                with self.subTest(file=path):
                    sent(raw.decode(), e)
        for name, prompt in PROMPTS.items():
            with self.subTest(case=name):
                sent(prompt, e)
