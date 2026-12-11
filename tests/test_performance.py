import json,threading,unittest
from unittest.mock import patch
from performance import collect,mode_for,chat_model,reviewed_batch,request,FAST_Q4
import local_runtime as rt

class PerformanceTests(unittest.TestCase):
    def test_route(self):
        self.assertEqual(mode_for("What is a GPU?","Auto"),"Fast chat")
        self.assertEqual(mode_for("Open a website and type","Auto"),"Agent")
        self.assertEqual(mode_for("hello","Deep chat"),"Deep chat")
        self.assertEqual(mode_for("Summarize my files","Auto"),"Agent")
        self.assertEqual(mode_for("Explain GPU architecture in detail","Auto"),"Deep chat")
    @patch("performance.rt.require_local_model")
    def test_installed_fast_only(self,require):
        with patch.dict("os.environ",{"BRAD_FAST_MODEL":FAST_Q4}):
            self.assertEqual(chat_model("gemma3:4b","Fast chat"),FAST_Q4)
            require.side_effect=RuntimeError("missing")
            self.assertEqual(chat_model("gemma3:4b","Fast chat"),"gemma3:4b")
    @patch("performance.rt.local_stream")
    def test_stream_metrics(self,stream):
        stream.return_value=iter([{"message":{"content":"Hello "}},{"message":{"content":"world"}},{"done":True,"eval_count":8,"eval_duration":1000000000,"load_duration":2000000}])
        chunks=[];text,stats=collect("local",[],on_delta=chunks.append)
        self.assertEqual(text,"Hello world");self.assertEqual(chunks,["Hello ","world"])
        self.assertEqual(stats["tokens_per_second"],8);self.assertEqual(stats["load_ms"],2)
    @patch("local_runtime.require_local_model")
    @patch("local_runtime.requests.Session")
    def test_stream_transport(self,factory,model):
        session=factory.return_value.__enter__.return_value
        response=session.post.return_value.__enter__.return_value;response.status_code=200
        response.iter_lines.return_value=iter([b'{"message":{"content":"hi"}}',b'{"done":true}'])
        self.assertEqual(len(list(rt.local_stream("local",[]))),2)
        self.assertFalse(session.trust_env);self.assertFalse(session.post.call_args.kwargs["allow_redirects"])
        response.iter_lines.return_value=iter([b'{"message":{"content":"hi"}}'])
        with self.assertRaises(RuntimeError):list(rt.local_stream("local",[]))
    def test_cancel_before_request(self):
        cancel=threading.Event();cancel.set()
        with self.assertRaises(rt.GenerationStopped):list(rt.local_stream("local",[],cancel=cancel))
    def test_direct(self):
        with patch("performance.rt.local_stream") as model:
            p=request("calculator kholo",False,[],"Auto",lambda x:None,threading.Event())
            self.assertEqual(p["actions"],[{"kind":"open_app","name":"calculator"}]);model.assert_not_called()
    def test_parallel_reads_and_order(self):
        barrier=threading.Barrier(2);completed=[]
        def execute(a,web):
            if a["kind"]=="list_files":barrier.wait(timeout=2);return a["path"]
            completed.append(a["name"]);return a["name"]
        actions=[{"kind":"list_files","path":"a"},{"kind":"list_files","path":"b"},{"kind":"open_app","name":"calculator"}]
        self.assertEqual(reviewed_batch(actions,execute),"a\nb\ncalculator");self.assertEqual(completed,["calculator"])
