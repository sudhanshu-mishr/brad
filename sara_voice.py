"""Microphone/file adapter for BRAD's local SARA Hinglish recognizer."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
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
    with tempfile.TemporaryDirectory(prefix="brad-sara-") as tmp:
        audio = Path(tmp) / "audio.pcm"
        output = Path(tmp) / "transcript.json"
        audio.write_bytes(pcm)
        try:
            result = subprocess.run(
                ["node", str(ROOT / "sara/transcribe.mjs"), str(audio), str(output)],
                cwd=ROOT, capture_output=True, text=True, timeout=300,
            )
        except subprocess.TimeoutExpired as exc:
            raise RuntimeError("SARA inference timed out. Try a shorter recording.") from exc
        if result.returncode != 0:
            raise RuntimeError("SARA inference failed: " + result.stderr.strip()[-1200:])
        data = json.loads(output.read_text(encoding="utf-8"))
        text = data.get("text")
        if not isinstance(text, str) or not text.strip():
            raise RuntimeError("No speech recognized")
        return text.strip()

def listen():
    require_setup()
    import sounddevice as sd
    seconds = int(os.environ.get("BRAD_VOICE_SECONDS", "10"))
    if not 1 <= seconds <= 30:
        raise ValueError("BRAD_VOICE_SECONDS must be between 1 and 30")
    print(f"SARA listening for {seconds} seconds. Speak in Hinglish...", flush=True)
    chunks = []
    with sd.RawInputStream(samplerate=RATE, channels=1, dtype="int16", blocksize=1600) as stream:
        for _ in range(seconds * 10):
            data, overflow = stream.read(1600)
            if overflow:
                raise RuntimeError("Microphone overflow; please record again")
            chunks.append(bytes(data))
    print("SARA is transcribing on your CPU...", flush=True)
    return transcribe_pcm(b"".join(chunks))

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
