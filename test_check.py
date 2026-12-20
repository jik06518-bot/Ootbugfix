"""The summary must not change suite selection, caching rules or exit status."""
from argparse import Namespace
import contextlib
import io
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from tools import check


class CheckTests(unittest.TestCase):
    def test_explicit_and_default(self):
        conf = dict(save='my save.sra', linker='m', rom='r', ref='src')
        args = Namespace(only=None, fresh=False, jobs=2)
        cmd = check.command(conf, args)
        self.assertIn('my save.sra',cmd)
        self.assertIn('--resume',cmd)
        self.assertNotIn('--only',cmd)
        args.only, args.fresh = ['west','east'], True
        cmd = check.command(conf, args)
        self.assertNotIn('--resume',cmd)
        self.assertEqual(cmd[-3:],['--only','west','east'])

    def test_classic_uses_matching_pair_without_editing_config(self):
        conf=dict(save='s', linker='before.map', rom='before.z64', ref='src')
        args=Namespace(only=['child','west'], fresh=True, jobs=2, classic=True)
        cmd=check.command(conf,args)
        self.assertIn('private/classic/game.map',cmd)
        self.assertIn('private/classic/ootfa-us12-classic.z64',cmd)
        self.assertIn('--classic',cmd)
        self.assertNotIn('--resume',cmd)
        self.assertEqual(cmd[-3:],['--only','child','west'])
        self.assertEqual(conf['linker'],'before.map')

    def test_short_output_retains_failure_and_full_log(self):
        text = 'west reused dir\neast passed dir\nsouth failed details\n'+'X'*1400
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            out = io.StringIO()
            result = subprocess.CompletedProcess(['test'],1,text)
            with patch.object(check,'ROOT',root), patch.object(check,'LOCAL',root/'local'), \
                    patch.object(subprocess,'run',return_value=result), \
                    contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
                self.assertEqual(check.run(['test'],'suite'),1)
            self.assertIn('passed=1 reused=1 failed=1',out.getvalue())
            self.assertLess(len(out.getvalue()),750)
            self.assertEqual(next(root.glob('*.log')).read_text(),text)
