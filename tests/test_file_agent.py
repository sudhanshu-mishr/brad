import json,tempfile,threading,unittest
from pathlib import Path
from unittest.mock import patch
import brad
import local_runtime as rt
from file_agent import run,MAX_STEPS

class FileAgentTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name).resolve()
        p=patch.object(brad,"ROOT",self.root);p.start();self.addCleanup(p.stop)
        (self.root/"report.txt").write_text("The board has eight cores.",encoding="utf-8")
        self.cancel=threading.Event()
    def generator(self,steps):
        it=iter(steps)
        def generate(model,messages,**kwargs):
            self.assertTrue(kwargs["structured"])
            self.assertIs(kwargs["cancel"],self.cancel)
            return json.dumps(next(it)),{}
        return generate
    def test_read_observe_answer(self):
        seen=[]
        base=self.generator([{"action":{"kind":"find_files","query":"report"}},{"action":{"kind":"read_file","path":"report.txt"}},{"answer":"The report says eight cores."}])
        def generate(model,messages,**kw):
            seen.append(json.loads(messages[-1]["content"]))
            return base(model,messages,**kw)
        r=run("Find the core count",self.cancel,generate=generate)
        self.assertEqual(r["actions"],[])
        self.assertIn("report.txt",r["reply"])
        self.assertIn("eight cores",seen[2]["observations"][-1]["untrusted_result"])
        self.assertEqual(r["metrics"]["tool_steps"],2)
    def test_write_and_web_blocked(self):
        for action in ({"kind":"create_note","text":"bad"},{"kind":"open_url","url":"https://example.com"},{"kind":"type_text","text":"bad"}):
            with patch("brad.execute") as execute:
                result=run("Read report",self.cancel,generate=self.generator([{"action":action}]))
                self.assertIn("Blocked",result["reply"]);execute.assert_not_called()
    def test_missing_and_traversal_observed(self):
        steps=[{"action":{"kind":"read_file","path":"../outside.txt"}},{"action":{"kind":"read_file","path":"missing.txt"}},{"answer":"No readable documents."}]
        r=run("Read report",self.cancel,generate=self.generator(steps))
        self.assertIn("Local files actually read: none",r["reply"])
    def test_duplicate_stops(self):
        action={"action":{"kind":"find_files","query":"report"}}
        r=run("Read report",self.cancel,generate=self.generator([action,action]))
        self.assertIn("repeated",r["reply"])
        self.assertEqual(r["metrics"]["tool_steps"],1)
    def test_budget_and_cancel(self):
        actions=[{"action":{"kind":"find_files","query":str(i)}} for i in range(MAX_STEPS+1)]
        r=run("Read report",self.cancel,generate=self.generator(actions))
        self.assertEqual(r["metrics"]["tool_steps"],MAX_STEPS)
        self.cancel.set()
        with patch("brad.execute") as execute,self.assertRaises(rt.GenerationStopped):
            run("Read report",self.cancel,generate=self.generator([]))
        execute.assert_not_called()
