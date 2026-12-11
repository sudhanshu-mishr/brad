import unittest
from unittest.mock import patch
from window_focus import matching,focus
class FocusTests(unittest.TestCase):
    @patch.dict("os.environ",{"DISPLAY":":99"})
    @patch("window_focus.shutil.which",side_effect=lambda name:"/usr/bin/"+name)
    @patch("window_focus.capture",return_value="0x012  0 brave-browser.Brave-browser host Browser\n0x013  0 other.Other host Brave title")
    def test_match_by_window_class(self,capture,which):
        self.assertEqual(matching("brave"),["0x012"])
    @patch.dict("os.environ",{"DISPLAY":":99"})
    @patch("window_focus.shutil.which",return_value="/usr/bin/wmctrl")
    @patch("window_focus.matching",return_value=["0x12"])
    @patch("window_focus.active_id",side_effect=[0x13,0x12])
    @patch("window_focus.subprocess.run")
    def test_verified_activation(self,run,active,matching,which):
        self.assertTrue(focus("brave"));self.assertEqual(run.call_args.args[0],["/usr/bin/wmctrl","-ia","0x12"])
