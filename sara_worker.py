"""Reusable local ONNX worker. Temporary audio is deleted after every request."""
import atexit
import json
from pathlib import Path
import queue
import subprocess
import tempfile
import threading

ROOT=Path(__file__).resolve().parent
PREFIX="BRAD_JSON "

class SaraWorker:
    def __init__(self):
        self.lock=threading.Lock()
        self.proc=None
        self.events=None
        self.counter=0

    def start(self):
        if self.proc is not None and self.proc.poll() is None:
            return
        self.close()
        events=queue.Queue()
        proc=subprocess.Popen(["node",str(ROOT/"sara/transcribe.mjs"),"--worker"],
                              cwd=ROOT,stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL,text=True,encoding="utf-8",errors="replace",bufsize=1)
        self.proc,self.events=proc,events
        def read():
            try:
                for line in proc.stdout:
                    if line.startswith(PREFIX): events.put(json.loads(line[len(PREFIX):]))
            except (ValueError,OSError): pass
            finally:
                proc.stdout.close()
                events.put(None)
        threading.Thread(target=read,daemon=True).start()

    def close(self):
        proc=self.proc
        self.proc=None
        if proc is not None:
            if proc.poll() is None:
                proc.kill()
            try: proc.wait(timeout=2)
            except subprocess.TimeoutExpired: pass
            try: proc.stdin.close()
            except (OSError,ValueError): pass

    def transcribe(self,pcm):
        with self.lock:
            self.start()
            self.counter+=1
            id=self.counter
            try:
                with tempfile.TemporaryDirectory(prefix="brad-sara-") as tmp:
                    path=Path(tmp)/"audio.pcm"
                    path.write_bytes(pcm)
                    self.proc.stdin.write(json.dumps({"id":id,"input":str(path)})+"\n")
                    self.proc.stdin.flush()
                    result=self.events.get(timeout=300)
            except (OSError,ValueError,queue.Empty,AttributeError) as exc:
                self.close()
                raise RuntimeError("SARA local worker failed or timed out. Try again.") from exc
            if not isinstance(result,dict) or result.get("id")!=id:
                self.close()
                raise RuntimeError("SARA worker stopped or returned an invalid response")
            if result.get("ok") is not True:
                raise RuntimeError(str(result.get("error","SARA inference failed")))
            text=result.get("text")
            if not isinstance(text,str) or not text.strip():
                raise RuntimeError("No speech recognized")
            return text.strip()

WORKER=SaraWorker()

def close_worker():
    WORKER.close()

atexit.register(close_worker)
