import tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import brad,mobile_server

class MobileServerTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name).resolve()
        p=patch.object(brad,"ROOT",self.root)
        p.start(); self.addCleanup(p.stop)
        self.client=mobile_server.create_app("test-secret").test_client()
        self.auth={"Authorization":"Bearer test-secret"}
    def test_auth_and_origin(self):
        self.assertEqual(self.client.get("/v1/status").status_code,401)
        self.assertEqual(self.client.get("/v1/status",headers={**self.auth,"Origin":"https://example.com"}).status_code,403)
        self.assertEqual(self.client.get("/v1/status",headers=self.auth).status_code,200)
    def test_private_ip(self):
        self.assertEqual(mobile_server.private_ip("192.168.0.3"),"192.168.0.3")
        for value in ("8.8.8.8","127.0.0.1","example.com"):
            with self.assertRaises(ValueError): mobile_server.private_ip(value)
    def test_files(self):
        (self.root/"visible.txt").write_text("hello")
        (self.root/".hidden").write_text("secret")
        result=self.client.get("/v1/files",headers=self.auth).get_json()
        self.assertEqual([x["name"] for x in result["entries"]],["visible.txt"])
        self.assertEqual(self.client.get("/v1/file?p=../outside",headers=self.auth).status_code,404)
        self.assertEqual(self.client.get("/v1/file?p=.hidden",headers=self.auth).status_code,404)
        with self.client.get("/v1/file?p=visible.txt",headers=self.auth) as response:
            self.assertEqual(response.data,b"hello")
    @patch("brad.require_local_model")
    @patch("brad.local_chat",return_value={"message":{"content":'{"reply":"hello","actions":[{"kind":"shell"}]}'}})
    @patch("brad.execute")
    def test_chat_read_only(self,execute,chat,model):
        r=self.client.post("/v1/chat",headers=self.auth,json={"prompt":"hello"})
        self.assertEqual(r.get_json(),{"reply":"hello"})
        execute.assert_not_called()
    @patch("sara_voice.transcribe_pcm",return_value="bhai hello")
    def test_voice(self,transcribe):
        r=self.client.post("/v1/voice",headers=self.auth,data=b"\0"*32000,content_type="application/octet-stream")
        self.assertEqual(r.get_json(),{"transcript":"bhai hello"})
        self.assertEqual(self.client.post("/v1/voice",headers=self.auth,data=b"x",content_type="application/octet-stream").status_code,400)
