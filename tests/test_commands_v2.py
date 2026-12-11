import unittest,threading,subprocess
from pathlib import Path
from unittest.mock import patch
from fast_commands import quick_plan,auto_actions
from local_runtime import check_action
from desktop_session import DesktopSession
from platform_runtime import launch_app
class CommandsTests(unittest.TestCase):
    def test_exact(self):
        for phrase in ("open brave browser","Ek kaam kar ja, brave browser khol"):
            self.assertEqual(quick_plan(phrase)["actions"],[{"kind":"open_app","name":"brave"}])
        for phrase in ("Ek kaam kar ja, brave browser khol aur usmen WhatsApp khol","open WhatsApp in Brave","open brave browser and open WhatsApp"):
            a=quick_plan(phrase)["actions"][0]
            self.assertEqual(a,{"kind":"open_browser_url","browser":"brave","url":"https://web.whatsapp.com/"})
            with self.assertRaises(PermissionError):check_action(a)
            self.assertEqual(check_action(a,True),a)
        self.assertEqual(quick_plan("open text editor")["actions"][0]["name"],"editor")
        self.assertEqual(quick_plan("open text editor and write Hello World!")["actions"][0]["text"],"Hello World!")
        self.assertIsNone(quick_plan("do not open brave"))
        self.assertIsNone(quick_plan("open brave and send a message"))
        self.assertFalse(auto_actions("open terminal",quick_plan("open terminal")["actions"]))
    def test_atomic(self):
        s=DesktopSession()
        self.assertTrue(s.accept("test",{"reply":"Opened","actions":[{"kind":"open_app","name":"brave"},{"kind":"shell"}]}))
        self.assertFalse(s.pending)
        self.assertIn("Nothing ran",s.context()[-1]["text"])
    @patch("platform_runtime.focus",return_value=False)
    @patch("platform_runtime.platform.system",return_value="Linux")
    @patch("platform_runtime.shutil.which",side_effect=lambda x:"/usr/bin/"+x if x=="brave-browser" else None)
    @patch("platform_runtime.subprocess.Popen")
    def test_launch(self,popen,which,system,focus):
        popen.return_value.wait.side_effect=subprocess.TimeoutExpired("brave",.4)
        self.assertIn("accepted",launch_app("brave",Path.home(),"https://web.whatsapp.com/"))
        self.assertEqual(popen.call_args.args[0],["/usr/bin/brave-browser","--new-window","https://web.whatsapp.com/"])
        popen.return_value.wait.side_effect=None;popen.return_value.wait.return_value=1
        with self.assertRaises(RuntimeError):launch_app("brave",Path.home())
