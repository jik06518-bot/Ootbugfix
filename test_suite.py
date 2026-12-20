"""Small cache checks that run without N64 data."""
import json
from pathlib import Path
import tempfile
import unittest

from qa import suite


class ResumeTests(unittest.TestCase):
    def test_scripts_exist(self):
        for case in suite.CASES:
            self.assertTrue((suite.QA / (suite.script_for(case) + '.txt')).is_file())
        self.assertTrue(suite.SMALL < set(suite.CASES))

    def test_classic_scripts_and_flags(self):
        for case in suite.CLASSIC:
            name,script,flags=suite.invocation(case,True)
            self.assertTrue(script.is_file())
            self.assertIn('--small',flags)
            if case=='gate':
                self.assertEqual((name, script.name, flags), ('gate', 'gate_run.py', ['--small']))
            if case=='child':
                self.assertEqual((name, script.name),('polish','polish_run.py'))
                self.assertEqual(flags[1:],['--model','3','--child'])
        self.assertNotIn('--small',suite.invocation('east',False)[2])
        with self.assertRaises(ValueError):
            suite.invocation('journey',False)

    def test_result_must_match_inputs_and_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            trace = root/'trace.jsonl'
            save_dir = root/'data/mupen64plus/save'
            save_dir.mkdir(parents=True)
            data = save_dir/'empty.sra'
            trace.write_bytes(b'{}')
            data.write_bytes(b'empty')
            key = ['version-a', 'save', False]
            record = root/'check.json'
            self.assertIsNone(suite.reusable(record, key))
            record.write_text(json.dumps(dict(folder=tmp, key=key, evidence=suite.evidence(root))))
            self.assertEqual(root, suite.reusable(record, key))
            self.assertIsNone(suite.reusable(record, ['version-b', 'save', False]))
            self.assertIsNone(suite.reusable(record, ['version-a', 'save', True]))
            data.write_bytes(b'changed')
            self.assertIsNone(suite.reusable(record, key))
            data.write_bytes(b'empty')
            trace.unlink()
            self.assertIsNone(suite.reusable(record, key))
            record.write_text('{')
            self.assertIsNone(suite.reusable(record, key))
