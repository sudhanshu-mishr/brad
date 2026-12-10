"""Check offline readiness without contacting any external host."""
import argparse
import shutil
import sys
from brad import MODEL, plan
from local_runtime import require_local_model
from sara_voice import require_setup

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--smoke", action="store_true", help="Run actual local LLM inference")
    parser.add_argument("--text-only", action="store_true", help="Skip voice dependencies")
    args = parser.parse_args()
    checks = [("Ollama local model", lambda: require_local_model(MODEL))]
    if not args.text_only:
        checks.append(("SARA local assets", require_setup))
        def voice_output():
            if not shutil.which("espeak-ng"):
                raise RuntimeError("Install espeak-ng during setup")
            import sounddevice
        checks.append(("Audio dependencies", voice_output))
    if args.smoke:
        def smoke():
            result = plan("Say hello in Roman Hinglish. Do not perform any action.")
            if not result["reply"].strip() or result["actions"]:
                raise RuntimeError("Unexpected model response")
            print("Local model replied:", result["reply"])
        checks.append(("Local inference smoke test", smoke))
    failed = False
    for name, check in checks:
        try:
            check()
            print("PASS:", name)
        except Exception as exc:
            failed = True
            print("FAIL:", name, "-", exc)
    print("No external connectivity probe or model download attempted.")
    print("Microphone/ONNX inference and actual network isolation require a disconnected test; see OFFLINE.md.")
    return int(failed)

if __name__ == "__main__":
    sys.exit(main())
