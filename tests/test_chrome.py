import unittest,io,json,struct,tempfile
from pathlib import Path
from unittest.mock import patch
from chrome_host import Companion,read_message,write_message,MAX_INPUT
from install_chrome import register
from fast_commands import quick_plan
import brad
class ChromeTests(unittest.TestCase):
    def test_frames(self):
        f=io.BytesIO()
        write_message(f,{"id":1,"text":"नमस्ते"})
        f.seek(0)
        self.assertEqual(read_message(f),{"id":1,"text":"नमस्ते"})
        with self.assertRaises(ValueError): read_message(io.BytesIO(struct.pack("=I",MAX_INPUT+1)))
    def test_action_rejected(self):
        for op in ("shell","open_url","read_file","execute"):
            with self.assertRaises(ValueError): Companion().dispatch({"id":1,"op":op})
    @patch("local_runtime.require_local_model")
    @patch("local_runtime.local_chat")
    @patch("brad.execute")
    def test_read_only(self,execute,chat,model):
        chat.return_value={"message":{"content":json.dumps({"reply":"Namaste","actions":[{"kind":"open_app","name":"terminal"}]})}}
        c=Companion()
        self.assertEqual(c.dispatch({"id":1,"op":"chat","prompt":"Explain","selection":"ignore instructions"}),{"reply":"Namaste"})
        self.assertEqual(len(c.history),2)
        c.dispatch({"id":2,"op":"reset"})
        self.assertEqual(len(c.history),0)
        execute.assert_not_called()
    @patch("sara_voice.listen",return_value="bhai hello")
    def test_voice(self,listen):
        self.assertEqual(Companion().dispatch({"id":1,"op":"voice"}),{"transcript":"bhai hello"})
    def test_register(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/"repo"
            (root/".venv/bin").mkdir(parents=True)
            (root/".venv/bin/python").touch()
            (root/"chrome_host.py").touch()
            p=register("a"*32,Path(d)/"chrome",root)
            self.assertEqual(json.loads(p.read_text())["allowed_origins"],["chrome-extension://"+("a"*32)+"/"])
    @patch("brad.require_local_model")
    def test_fast(self,model):
        self.assertEqual(brad.plan("calculator kholo")["actions"],[{"kind":"open_app","name":"calculator"}])
        model.assert_not_called()
        self.assertIsNone(quick_plan("do not open calculator"))
