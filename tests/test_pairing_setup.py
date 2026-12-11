import tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from install_chrome import browser_configs,register_all
class PairingSetupTests(unittest.TestCase):
    @patch("install_chrome.platform.system",return_value="Linux")
    def test_browser_profiles(self,system):
        with tempfile.TemporaryDirectory() as d,patch.dict("os.environ",{"XDG_CONFIG_HOME":d}):
            configs=browser_configs()
            self.assertEqual(configs["brave"],Path(d)/"BraveSoftware/Brave-Browser")
            configs["brave"].mkdir(parents=True)
            with patch("install_chrome.register",return_value="ok") as register:
                self.assertEqual(register_all("a"*32),["ok"])
                register.assert_called_once_with("a"*32,configs["brave"])
