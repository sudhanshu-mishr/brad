import unittest
from unittest.mock import patch
import brad
import local_runtime as runtime

class OfflineTests(unittest.TestCase):
    def test_web_actions_blocked_by_default(self):
        with patch("brad.webbrowser.open") as browser:
            for kind in ("open_url", "search", "ai_prompt"):
                with self.assertRaises(PermissionError):
                    brad.execute({"kind": kind})
            browser.assert_not_called()

    def test_explicit_web_opt_in(self):
        with patch("brad.webbrowser.open") as browser:
            brad.execute({"kind": "search", "query": "AI chips"}, allow_web=True)
            browser.assert_called_once_with("https://www.google.com/search?q=AI+chips")

    def test_open_browser_without_external_url(self):
        with patch("brad.webbrowser.open") as browser:
            brad.execute({"kind": "open_app", "name": "browser"})
            browser.assert_called_once_with("about:blank")

    def test_proxy_disabled_and_redirects_rejected(self):
        with patch("local_runtime.requests.Session") as factory:
            session = factory.return_value.__enter__.return_value
            session.request.return_value.status_code = 302
            with self.assertRaises(RuntimeError):
                runtime.local_request("GET", "/api/tags")
            self.assertFalse(session.trust_env)
            self.assertFalse(session.request.call_args.kwargs["allow_redirects"])
            self.assertEqual(session.request.call_args.args[1], "http://127.0.0.1:11434/api/tags")

    @patch("local_runtime.local_request")
    def test_cloud_missing_and_remote_model_rejected(self, request):
        with self.assertRaises(ValueError):
            runtime.require_local_model("example:cloud")
        request.assert_not_called()
        request.return_value = {"models": []}
        with self.assertRaises(RuntimeError):
            runtime.require_local_model("gemma3:4b")
        request.return_value = {"models": [{"name": "gemma3:4b", "digest": "test", "size": 123, "remote_host": "https://example.com"}]}
        with self.assertRaises(RuntimeError):
            runtime.require_local_model("gemma3:4b")
        request.return_value = {"models": [{"name": "gemma3:4b", "digest": "test", "size": 123}]}
        self.assertEqual(runtime.require_local_model("gemma3:4b")["name"], "gemma3:4b")

    @patch("brad.require_local_model")
    @patch("brad.notes", return_value=[])
    @patch("brad.local_chat")
    def test_default_plan_is_offline(self, chat, notes, model):
        chat.return_value = {"message": {"content": '{"reply":"Namaste","actions":[]}' }}
        self.assertEqual(brad.plan("hello")["reply"], "Namaste")
        self.assertIn("Local-only mode", chat.call_args.args[1][0]["content"])
