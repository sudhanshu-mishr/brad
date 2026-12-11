import unittest,tempfile
from pathlib import Path
from unittest.mock import patch
import brad
from local_runtime import check_action
from chrome_host import Companion
class AgentTests(unittest.TestCase):
    def test_scoped_note_and_find(self):
        with tempfile.TemporaryDirectory() as d,patch.object(brad,"ROOT",Path(d).resolve()):
            result=brad.execute({"kind":"create_note","text":"hello"})
            name=result.removeprefix("Created ")
            self.assertEqual((Path(d).resolve()/name).read_text(),"hello")
            self.assertIn(name,brad.execute({"kind":"find_files","query":"note-"}))
    def test_unknown_still_blocked(self):
        with self.assertRaises(ValueError): check_action({"kind":"shell","command":"whoami"})
    @patch("local_runtime.require_local_model")
    @patch("local_runtime.local_chat")
    def test_browser_plan_is_data_only(self,chat,model):
        chat.return_value={"message":{"content":'{"reply":"review","action":{"kind":"click","id":0}}'}}
        result=Companion().dispatch({"id":1,"op":"agent","prompt":"click a link","selection":"page data"})
        self.assertEqual(result["action"],{"kind":"click","id":0})
        chat.return_value={"message":{"content":'{"reply":"bad","action":{"kind":"shell","id":0}}'}}
        with self.assertRaises(ValueError): Companion().dispatch({"id":2,"op":"agent","prompt":"test","selection":""})
