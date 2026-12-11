"""Local sentence-buffered TTS, concurrent with generation."""
import queue,re,threading
from platform_runtime import start_speech

class VoiceStream:
    def __init__(self):
        self.buffer="";self.queue=queue.Queue();self.stopped=threading.Event()
        self.lock=threading.Lock();self.process=None
        self.worker=threading.Thread(target=self.play,daemon=True);self.worker.start()
    def feed(self,text):
        if self.stopped.is_set():return
        self.buffer+=text
        while self.buffer:
            match=re.search(r"[.!?।]\s+|\n",self.buffer)
            end=match.end() if match else 0
            if not end and len(self.buffer)>=180:
                end=self.buffer.rfind(" ",0,180)
                if end<40:end=180
            if not end:break
            part,self.buffer=self.buffer[:end],self.buffer[end:]
            if part.strip():self.queue.put(part.strip())
    def finish(self):
        if self.buffer.strip() and not self.stopped.is_set():self.queue.put(self.buffer.strip())
        self.buffer="";self.queue.put(None)
    def play(self):
        while not self.stopped.is_set():
            text=self.queue.get()
            if text is None or self.stopped.is_set():break
            try:
                with self.lock:
                    if self.stopped.is_set():break
                    self.process=start_speech(text);proc=self.process
                if proc is not None:proc.wait()
            except (OSError,RuntimeError):pass
            finally:
                with self.lock:self.process=None
    def stop(self):
        self.stopped.set();self.buffer=""
        with self.lock:
            if self.process is not None and self.process.poll() is None:
                try:self.process.terminate()
                except OSError:pass
        self.queue.put(None)
