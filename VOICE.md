# BRAD local neural voice
In desktop BRAD use Tools → Install / test neural voice, or from the repository:
    
    .venv/bin/python setup_voice.py --play

The installer creates .voice-venv, installs Piper 1.9.0 and audio dependencies, downloads the pinned 63.2 MB Lessac English model and config, verifies its published SHA-256, generates actual audio and optionally plays a sample. No repeated downloads during normal speech. Python 3.11–3.13 with venv and compatible binary wheels is recommended; the installer prefers an already installed supported interpreter. Linux needs libportaudio2. If a partial voice environment was made with an incompatible Python, move .voice-venv aside and rerun after installing a supported interpreter from your distro. The model weights remain in models/voice. The voice toggle enables speech; microphone auto-submit is independent. Lessac is English, not a native Hinglish voice. Piper runtime is GPL-3.0-or-later; review model and runtime licenses before redistribution. No cloud/legacy TTS fallback. The test validates synthesis, and playback can still fail due to device configuration.
