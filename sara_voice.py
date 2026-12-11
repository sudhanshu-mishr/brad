"""Microphone/file adapter for BRAD's local SARA Hinglish recognizer."""
import argparse
import math
from array import array
import json
import os
from pathlib import Path
import shutil
import wave

ROOT = Path(__file__).resolve().parent
MODEL_DIR = ROOT / "models" / "sara-hinglish-swift-6118804"
RATE = 16000

def require_setup():
    if not shutil.which("node") or not (ROOT / "sara/node_modules/@huggingface/transformers").is_dir():
        raise RuntimeError("Install Node 22.12+ and run: npm install --prefix sara")
    manifest = json.loads((ROOT / "sara/swift-pinned.json").read_text())
    for item in manifest["files"]:
        path = MODEL_DIR / item["path"]
        if not path.is_file() or path.stat().st_size != item["bytes"]:
            raise RuntimeError("Missing SARA asset. Run: python sara/install_model.py")

def transcribe_pcm(pcm):
    if len(pcm) % 2 or not int(RATE * 0.35) * 2 <= len(pcm) <= RATE * 60 * 2:
        raise ValueError("Expected 0.35–60 seconds of 16 kHz mono PCM16 audio")
    require_setup()
    from sara_worker import WORKER
    return WORKER.transcribe(pcm)

def signal_rms(pcm):
    samples=array("h",pcm)
    if not samples: return 0.0
    mean=sum(samples)/len(samples)
    return math.sqrt(sum((value-mean)**2 for value in samples)/len(samples))

def listen(status=print,cancel=None):
    require_setup()
    import sounddevice as sd
    seconds=int(os.environ.get("BRAD_VOICE_SECONDS","15"))
    threshold=float(os.environ.get("BRAD_VAD_RMS","300"))
    if not 1<=seconds<=30 or not 30<=threshold<=5000:
        raise ValueError("Invalid voice duration or BRAD_VAD_RMS")
    status("Listening… speak in Hinglish (stops after a short silence)")
    chunks=[]
    voiced=0
    silence=0
    with sd.RawInputStream(samplerate=RATE,channels=1,dtype="int16",blocksize=1600) as stream:
        for i in range(seconds*10):
            if cancel is not None and cancel.is_set():raise RuntimeError('Recording cancelled')
            data,overflow=stream.read(1600)
            if overflow: raise RuntimeError("Microphone overflow; please record again")
            pcm=bytes(data)
            chunks.append(pcm)
            if signal_rms(pcm)>=threshold:
                voiced+=1
                silence=0
            else:
                silence+=1
            if voiced>=3 and silence>=10:
                break
            if voiced==0 and i>=39:
                break
    if voiced<3:
        raise RuntimeError("No clear speech detected. Check the microphone or adjust BRAD_VAD_RMS.")
    status("Transcribing locally with SARA…")
    if cancel is not None and cancel.is_set():raise RuntimeError("Recording cancelled")
    result=transcribe_pcm(b"".join(chunks))
    if cancel is not None and cancel.is_set():raise RuntimeError("Recording cancelled")
    return result

def transcribe_wav(path):
    with wave.open(str(path), "rb") as audio:
        if (audio.getframerate(), audio.getnchannels(), audio.getsampwidth(), audio.getcomptype()) != (RATE, 1, 2, "NONE"):
            raise ValueError("WAV must be uncompressed 16 kHz mono PCM16")
        if audio.getnframes() > RATE * 60:
            raise ValueError("WAV exceeds 60 seconds")
        return transcribe_pcm(audio.readframes(audio.getnframes()))

def review_transcript(text):
    print("SARA heard:", text)
    choice = input("Use transcript? [y]es / [e]dit / [N] cancel: ").strip().lower()
    if choice == "y":
        return text
    if choice == "e":
        return input("Corrected command > ").strip()
    return ""

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Test SARA without executing any BRAD actions")
    parser.add_argument("--wav", type=Path, help="16 kHz mono PCM16 WAV, or omit for microphone")
    args = parser.parse_args()
    print("SARA heard:", transcribe_wav(args.wav) if args.wav else listen())
