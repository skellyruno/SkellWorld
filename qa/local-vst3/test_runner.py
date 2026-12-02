import sys
import tempfile
import unittest
from pathlib import Path
from local_vst3_qa import run_logged

class RunnerTests(unittest.TestCase):
    def test_success_and_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            log=Path(tmp)/'run.log'
            r=run_logged([sys.executable,'-c','print("evidence")'],log,5)
            self.assertEqual(r['status'],'passed');self.assertIn('evidence',log.read_text())
            r=run_logged([sys.executable,'-c','raise SystemExit(3)'],log,5)
            self.assertEqual((r['status'],r['exit_code']),('failed',3))
    def test_timeout(self):
        with tempfile.TemporaryDirectory() as tmp:
            r=run_logged([sys.executable,'-c','import time; time.sleep(30)'],Path(tmp)/'run.log',1)
            self.assertEqual(r['status'],'timeout');self.assertLess(r['wall_seconds'],4)

if __name__=='__main__': unittest.main()
