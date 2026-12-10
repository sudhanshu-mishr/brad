# Setup (Ubuntu/Linux, Python 3.10+)
Install Ollama from https://ollama.com/download/linux if not installed. Start it with ollama serve if necessary, then ollama pull gemma3:4b.
```sh
sudo apt install python3-venv espeak-ng xclip libportaudio2
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m unittest discover -s tests
python brad.py
```
Set BRAD_MODEL to another installed Ollama model if desired. For SARA Hinglish voice input, install Node.js 22.12+ and run `npm install --prefix sara` followed by `python sara/install_model.py` once. See [SARA.md](SARA.md) for the test and offline setup. Speech output uses eSpeak NG. X11 is required for the current keyboard paste tool; Wayland support is not implemented. Browser opening works without keyboard control. Always focus the intended input field yourself, and manually send messages.

For the companion, create a dedicated share folder (do not share your entire home), set BRAD_FILES to it, and generate a TLS certificate with a subject alternative name for your PC's LAN address using a trusted local CA. Install/trust that CA on your phone. Set BRAD_CERT and BRAD_KEY to the certificate and private key paths; use a strong BRAD_TOKEN or the generated password. Set BRAD_BIND=0.0.0.0 only on a private network, restrict port 8443 to your LAN with the firewall, and run python companion.py. Open https://YOUR-PC-IP:8443 on your phone and authenticate as brad. Use the browser's Add to Home Screen option if available. Never bypass certificate warnings. Do not expose the service to the internet. Stop with Ctrl+C. The PC must be awake; LAN works without internet, but the phone cannot run this model independently. Downloaded files can be viewed offline.

Current limitations: no native APK, screen perception, unattended multi-step browsing, automatic send, mobile device control, wake word or independent mobile inference. No arbitrary shell execution. Local model quality depends on the hardware and chosen model. External AI sites still require internet and manual submission. The Flask server is for local development only.

## Offline-first operation
See [OFFLINE.md](OFFLINE.md) for local-only Ollama configuration, readiness checks and disconnected acceptance tests. Website actions are disabled by default; use /web-on to opt in and /web-off to disable again.

## Desktop release candidate
Use `bash setup-brad.sh` (once online) and `bash start-brad.sh` for the native GUI after installing python3-tk and configuring Ollama. Default shared root is now ~/BRAD Share. Website access starts disabled. GUI draft actions copy text for manual paste instead of blindly typing into the active window. See [RELEASE_CHECKLIST.md](RELEASE_CHECKLIST.md).
