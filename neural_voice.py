"""Optional local Piper ONNX output. No system/cloud speech fallback."""
import importlib.metadata,os,threading,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
LOCK=threading.Lock()
VOICE=None
VOICE_PATH=None
def model_path():
    return Path(os.environ.get("BRAD_VOICE_MODEL",str(ROOT/"models/voice/en_US-lessac-medium.onnx"))).expanduser()
def voice_python():
    p=ROOT/".voice-venv"/("Scripts/python.exe" if os.name=="nt" else "bin/python")
    if p.is_file() and (ROOT/".voice-venv/.brad-voice-ready").is_file():return p
    return Path(sys.executable)
def ready():
    p=model_path()
    if not p.is_file() or not Path(str(p)+".json").is_file():return False
    if voice_python()!=Path(sys.executable):return True
    try:importlib.metadata.version("piper-tts");return True
    except importlib.metadata.PackageNotFoundError:return False
def voice():
    global VOICE,VOICE_PATH
    try:from piper_tts import PiperVoice
    except ImportError:from piper import PiperVoice
    p=model_path().resolve()
    if VOICE is None or p!=VOICE_PATH:VOICE=PiperVoice.load(str(p));VOICE_PATH=p
    return VOICE
def check():
    with LOCK:
        count=sum(len(c.audio_int16_bytes) for c in voice().synthesize("Hello. BRAD is ready."))
    if count<1000:raise RuntimeError("Voice returned no usable audio")
    print(f"Local synthesis passed: {count} PCM bytes")
def play(text,cancel):
    import sounddevice as sd
    with LOCK:
        for chunk in voice().synthesize(text[:1500]):
            if cancel.is_set():return
            with sd.RawOutputStream(samplerate=chunk.sample_rate,channels=chunk.sample_channels,dtype="int16") as out:
                raw=chunk.audio_int16_bytes
                step=max(1,chunk.sample_rate//20)*chunk.sample_channels*2
                for at in range(0,len(raw),step):
                    if cancel.is_set():out.abort();return
                    out.write(raw[at:at+step])
if __name__=="__main__":
    if "--check" in sys.argv:check()
    else:play(sys.stdin.buffer.read(8000).decode("utf-8",errors="replace"),threading.Event())
