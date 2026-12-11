import unittest,tempfile,math
from unittest.mock import patch
from pathlib import Path
from hardware import recommend,GIB
from local_studio import whatsapp_url,local_video_trim,image_generate
from platform_runtime import launch_app
from urllib.parse import urlparse,parse_qs

class PlatformTests(unittest.TestCase):
    def test_profiles(self):
        for ram,profile in [(0,"light"),(4,"light"),(8,"fast"),(16,"balanced"),(32,"advanced")]:
            self.assertEqual(recommend(ram*GIB),profile)
    def test_whatsapp_draft(self):
        u=urlparse(whatsapp_url("+919876543210","hello & goodbye"))
        self.assertEqual(u.netloc,"wa.me")
        self.assertEqual(u.path,"/919876543210")
        self.assertEqual(parse_qs(u.query)["text"],["hello & goodbye"])
        for n in ("https://example.com","+00","123;456"):
            with self.assertRaises(ValueError):whatsapp_url(n,"hi")
    @patch("platform_runtime.subprocess.Popen")
    @patch("platform_runtime.platform.system",return_value="Darwin")
    def test_mac_app(self,os_name,popen):
        popen.return_value.wait.return_value=0
        launch_app("calculator",Path.home());self.assertEqual(popen.call_args.args[0],["/usr/bin/open","-a","Calculator"])
    @patch("platform_runtime.subprocess.Popen")
    @patch("platform_runtime.platform.system",return_value="Windows")
    def test_windows_app(self,os_name,popen):
        popen.return_value.wait.return_value=0
        launch_app("calculator",Path.home());self.assertTrue(popen.call_args.args[0][0].endswith("calc.exe"))
    @patch("local_studio.subprocess.run")
    def test_media_input_validation(self,run):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"video.mp4";p.touch()
            for start,duration in ((-1,1),(0,math.inf),(0,601)):
                with self.assertRaises(ValueError):local_video_trim(p,start,duration,d)
            with self.assertRaises(ValueError):image_generate(Path(d)/"unknown.exe","test",d)
        run.assert_not_called()
