"""Real loopback transport and temporary-file integration; simulated model responses.
No external endpoints, installed weights, desktop apps or credentials required.
"""
import json,threading,tempfile,unittest
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from unittest.mock import patch
import brad
import local_runtime as rt
from performance import request,reviewed_batch,collect
from desktop_session import DesktopSession

class FixtureHandler(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def do_GET(self):
        if self.path!="/api/tags":self.send_error(404);return
        self.send_json({"models":[{"name":"gemma3:4b","digest":"fixture","size":100}]})
    def send_json(self,body):
        raw=json.dumps(body).encode()
        self.send_response(200);self.send_header("Content-Type","application/json");self.send_header("Content-Length",str(len(raw)));self.end_headers();self.wfile.write(raw)
    def do_POST(self):
        if self.path!="/api/chat":self.send_error(404);return
        data=json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        prompt=data["messages"][-1]["content"]
        if data.get("format")=="json":
            result=json.dumps({"reply":"Review the note.","actions":[{"kind":"create_note","text":"fixture note"}]})
        else:result="Hello from the local test fixture."
        if "broken-stream" in prompt:events=[{"message":{"content":"partial"}}]
        else:events=[{"message":{"content":result[:8]}},{"message":{"content":result[8:]}},{"done":True,"eval_count":5,"eval_duration":1000000000}]
        raw=b"".join(json.dumps(e).encode()+b"\n" for e in events)
        self.send_response(200);self.send_header("Content-Type","application/x-ndjson");self.send_header("Content-Length",str(len(raw)));self.end_headers();self.wfile.write(raw)

class IntegrationTests(unittest.TestCase):
    def setUp(self):
        self.server=ThreadingHTTPServer(("127.0.0.1",0),FixtureHandler)
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True);self.thread.start()
        self.addCleanup(self.server.server_close);self.addCleanup(self.thread.join,3);self.addCleanup(self.server.shutdown)
        p=patch.object(rt,"BASE",f"http://127.0.0.1:{self.server.server_port}");p.start();self.addCleanup(p.stop)
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name).resolve();p=patch.object(brad,"ROOT",self.root);p.start();self.addCleanup(p.stop)
        p=patch.object(brad,"MODEL","gemma3:4b");p.start();self.addCleanup(p.stop)
        p=patch.object(brad,"notes",return_value=[]);p.start();self.addCleanup(p.stop)

    def test_real_http_stream_and_conversation(self):
        chunks=[]
        plan=request("What is a GPU?",False,[],"Fast chat",chunks.append,threading.Event())
        self.assertEqual("".join(chunks),plan["reply"])
        self.assertGreaterEqual(len(chunks),2)
        self.assertEqual(plan["actions"],[])
        self.assertEqual(plan["metrics"]["tokens_per_second"],5)

    def test_agent_never_executes_until_review(self):
        chunks=[]
        p=request("Create a note",False,[],"Agent",chunks.append,threading.Event())
        self.assertEqual(chunks,[]) # Structured action JSON must not stream to voice or UI.
        self.assertEqual(list(self.root.iterdir()),[])
        s=DesktopSession();self.assertEqual(s.accept("Create a note",p),[])
        action=s.next_action();self.assertEqual(action["kind"],"create_note")
        brad.execute(s.approve(action))
        self.assertEqual(len(list(self.root.iterdir())),1)
        self.assertEqual(next(self.root.iterdir()).read_text(),"fixture note")
        with self.assertRaises(ValueError):s.approve(action)

    def test_incomplete_stream_fails_and_cancel_discards(self):
        with self.assertRaises(RuntimeError):
            collect("gemma3:4b",[{"role":"user","content":"broken-stream"}])
        cancel=threading.Event()
        with self.assertRaises(rt.GenerationStopped):
            collect("gemma3:4b",[{"role":"user","content":"hello"}],on_delta=lambda _:cancel.set(),cancel=cancel)
        self.assertEqual(list(self.root.iterdir()),[])

    def test_actual_parallel_file_operations(self):
        (self.root/"one.txt").write_text("one");(self.root/"two.txt").write_text("two")
        result=reviewed_batch([{"kind":"read_file","path":"one.txt"},{"kind":"read_file","path":"two.txt"}],brad.execute)
        self.assertEqual(result,"one\ntwo")
        result=reviewed_batch([{"kind":"read_file","path":"../outside.txt"},{"kind":"create_note","text":"must not run"}],brad.execute)
        self.assertIn("Read failed",result)
        self.assertEqual(len(list(self.root.iterdir())),2)
