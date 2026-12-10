from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from preview_support import custom_run, metrics, summary, verify_fixture

class PreviewTests(unittest.TestCase):
    def test_custom_index_and_isolation(self):
        with TemporaryDirectory() as folder:
            _, run = custom_run(Path(folder), "Juniper Gate", [(t,"person at gate","") for t in (0,3,6)])
            self.assertEqual(metrics(run["frames"],run["findings"],6),(3,1,1,2))
            _, other = custom_run(Path(folder), "Orchard Gate", [(0,"car and van at gate","simulated idle")])
            self.assertEqual(metrics(other["frames"],[],0),(1,1,0,0))
            with self.assertRaises(ValueError):
                custom_run(Path(folder), "Orchard Gate", [(0,"","")])
    def test_summary_privacy_and_error(self):
        with patch.dict("os.environ",OPENAI_API_KEY="test"), patch("preview_support.urlopen",side_effect=OSError) as call:
            self.assertEqual(summary((1,1,0,0),True,True)[0],"Deterministic summary")
            call.assert_not_called()
            self.assertIn("unavailable",summary((1,1,0,0),True)[0])
    def test_bundled(self):
        self.assertTrue(verify_fixture())
