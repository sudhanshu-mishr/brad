# BRAD 0.4.0 — install once, run locally

This is a release candidate, not a verified production release. One distribution archive contains native Android debug builds, an unsigned Android release bundle, a Linux installer/source package, and the Chrome extension. Each platform needs its native package. No Windows/macOS or iOS binaries are included.

## Linux (Ubuntu/Debian)
Install Python 3.10+, Node 22.12+, a recent local-only-capable Ollama, and system libraries from trusted sources. See https://ollama.com/download/linux and https://nodejs.org/ for official installers. On Ubuntu:
    
    sudo apt install python3-venv python3-tk espeak-ng xclip libportaudio2 openssl util-linux

Extract desktop/ from the unified release and run:
    
    bash install-brad.sh

The installer asks once before downloading the dependencies, pinned SARA assets and Gemma model. It stages a versioned install at ~/.local/share/brad-app/versions (or XDG_DATA_HOME), runs the existing setup checks and local LLM smoke test, then creates a per-user BRAD application launcher. It does not require sudo or modify an existing Ollama service. It uses a dedicated loopback port 11435 and OLLAMA_NO_CLOUD=1 for its own Ollama process. If the port is occupied, investigate instead of reusing an unknown service. A failed install preserves the previous launcher's version; move the incomplete version directory aside before retrying. Actual disk/RAM needs depend on installed models and dependencies. Launch from the app menu after setup, with internet disconnected. Keep BRAD open for optional Chrome native host and mobile PC service. Previous installed versions and model downloads are not automatically deleted.

## Android
Install the APK intended for your device. LAN edition is the main distribution candidate: it supports explicit one-time model setup and optional private PC pairing. Offline edition has no INTERNET permission; import a compatible model by USB or local storage instead. Model setup resumes interrupted downloads where the server supports ranges; all bytes must pass the pinned checksum. The native model is not bundled in the APK. Inference stays local after setup, but voice support depends on Android's installed on-device recognition/TTS. See MOBILE.md. Debug APKs are only for testing, not Play Store submission.

## Chrome
Extract chrome-extension.zip, open chrome://extensions, and Load unpacked. For compatible Chrome versions use local AI setup; PC/SARA integration is optional. Native host installation uses install-chrome.sh from the installed desktop version. Re-register after updating the desktop path. See CHROME.md. Public Chrome Web Store publishing requires a separate developer submission.

## Play Console
Use a signed AAB, not a debug APK. See PLAY_RELEASE.md. The CI-produced unsigned AAB is not upload-ready. No publisher keys, account credentials or final Play Console declarations are included.

## 0.4.1 installer update
Run install-brad.sh again to resume the same version/source after a failed setup. The installer copies only desktop-files.txt entries and keeps the previous active version until checks succeed. Installed BRAD versions share a dedicated Ollama model directory at $XDG_DATA_HOME/brad-app/models (default ~/.local/share/brad-app/models); a first install may download Gemma even if a different Ollama service already has it. Close the running BRAD application before updating. BRAD's own engine is protected by a per-user lock and will not reuse an unknown listener on port 11435. The optional mobile server and Chrome native host use the installed version's local-port.txt; keep the desktop running. Android setup now runs a local generation check, but a failed runtime check can occur after a checksum-valid model has already been installed. Use a smaller compatible model if needed. Real hardware and disconnected operation still require tests.

## 0.5 portable desktop preview
See PLATFORMS.md. Extract the optional desktop bootstrap ZIP and run the matching platform launcher. Python/Tk and Ollama are prerequisites, not bundled. Optional SARA needs Node. Linux installation remains supported. Initial setup can download gigabytes depending on the chosen profile.
