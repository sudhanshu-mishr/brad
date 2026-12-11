import base64
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import brad, companion

class CompanionTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name).resolve()
        self.patches=[patch.object(brad,"ROOT",self.root),patch.object(companion,"ROOT",self.root)]
        for p in self.patches:
            p.start()
            self.addCleanup(p.stop)
        self.client=companion.app.test_client()
        self.auth={"Authorization":"Basic "+base64.b64encode(("brad:"+companion.TOKEN).encode()).decode()}
    def test_auth_required(self):
        self.assertEqual(self.client.get("/").status_code,401)
    def test_hidden_and_outside_files_blocked(self):
        (self.root/".private").write_text("private")
        (self.root/"public.txt").write_text("public")
        self.assertEqual(self.client.get("/download?p=.private",headers=self.auth).status_code,404)
        self.assertEqual(self.client.get("/download?p=../outside",headers=self.auth).status_code,404)
        response=self.client.get("/download?p=public.txt",headers=self.auth)
        self.assertEqual(response.status_code,200)
        response.close()
    def test_chat_rejects_cross_origin(self):
        self.assertEqual(self.client.post("/chat",data={"q":"hello"},headers={**self.auth,"Origin":"https://example.com"}).status_code,403)
    @patch("companion.plan",return_value={"reply":"hello","actions":[{"kind":"open_app","name":"calculator"}]})
    @patch("brad.execute")
    def test_chat_never_executes(self,execute,plan):
        response=self.client.post("/chat",data={"q":"hello"},headers={**self.auth,"Origin":"http://localhost"})
        self.assertEqual(response.status_code,200)
        execute.assert_not_called()
