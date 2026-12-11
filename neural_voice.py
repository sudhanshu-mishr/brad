"""Optional local Piper ONNX output, with no system/online voice fallback."""
import importlib.util,os,threading,sys
from pathlib import Path
LOCK=threading.Lock()
VOICE=None
VOICE_PATH=None
def model_path():
    return Path(os.environ.get("BRAD_VOICE_MODEL",str(Path(__file__).parent/"models/voice/en_US-lessac-medium.onnx"))).expanduser()
def ready():
    p=model_path()
    return p.is_file() and Path(str(p)+".json").is_file() and importlib.util.find_spec("piper") is not None
def play(text,cancel):
    global VOICE,VOICE_PATH
    if not ready():raise RuntimeError("Install the optional neural voice; see VOICE.md.")
    import sounddevice as sd
    from piper import PiperVoice
    with LOCK:
        if cancel.is_set():return
        p=model_path().resolve()
        if VOICE is None or p!=VOICE_PATH:VOICE=PiperVoice.load(str(p));VOICE_PATH=p
        for chunk in VOICE.synthesize(text[:1500]):
            if cancel.is_set():return
            with sd.RawOutputStream(samplerate=chunk.sample_rate,channels=chunk.sample_channels,dtype="int16") as out:
                raw=chunk.audio_int16_bytes
                step=max(1,chunk.sample_rate//20)*chunk.sample_channels*2
                for at in range(0,len(raw),step):
                    if cancel.is_set():out.abort();return
                    out.write(raw[at:at+step])
if __name__=="__main__":play(sys.stdin.buffer.read(8000).decode("utf-8",errors="replace"),threading.Event())
