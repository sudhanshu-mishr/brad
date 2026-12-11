# BRAD / Personal intelligence

A local-first Linux desktop assistant powered by SARA Hinglish recognition and Gemma through Ollama. Native GUI, private memory, conversational context and explicitly approved computer actions. No cloud AI account or inference API is required.

## Quick start (Ubuntu/Linux)

Install Python 3.10+, Node 22.12+, Ollama, and OS prerequisites:

    sudo apt install python3-venv python3-tk espeak-ng xclip libportaudio2

Configure Ollama local-only mode and download Gemma once as documented in [OFFLINE.md](OFFLINE.md). Then:

    bash setup-brad.sh
    bash start-brad.sh

The launcher does not install or download anything. The CLI remains available via python brad.py. The optional HTTPS mobile companion is a separate LAN-only preview.

## Verification

Run the setup tests, then follow [RELEASE_CHECKLIST.md](RELEASE_CHECKLIST.md) while disconnected. See [SETUP.md](SETUP.md), [SARA.md](SARA.md), [OFFLINE.md](OFFLINE.md).

This branch is a release candidate, not a fully validated production release. Native model inference, desktop behavior and network isolation require tests on the target device.

## Optional Chrome extension
Follow [CHROME.md](CHROME.md) or select Chrome setup in the desktop app. Local side panel chat, explicit text selection and SARA microphone. Simple exact desktop commands bypass model inference but still require action approval. Desktop shows busy progress and restores failed chat drafts.

## Agent modes
The browser extension now works independently for exact browser commands and bounded workflows, with optional local voice packs, page inspection and approved control interaction. Connect the native host for SARA and model-assisted page action proposals. The desktop adds opt-in routine command automation, reviewed batch actions, local system status, safe new notes and shared-file name search. No arbitrary shell or unrestricted OS control. See CHROME.md and AGENT.md.

## Native Android companion
See [MOBILE.md](MOBILE.md) for Android 12+ setup, debug APK build, pinned TLS LAN pairing, standalone commands, SARA phone microphone transcription through the PC, and read-only PC files. No native iOS or standalone mobile LLM yet.

## Local-first release 0.3
Native Android now has a separate network-permission-free Offline APK and optional LAN APK. Import compatible LiteRT-LM weights to run AI on the phone CPU without a PC. Chrome can use the installed on-device Prompt API model on supported browsers, after explicit setup. Core desktop operation stays local via SARA/Ollama. New shared dark interface details, activity states and faster input. See MOBILE.md, CHROME.md and LOCAL_FIRST.md for setup and honest offline boundaries.

## Unified BRAD release candidate 0.4.0
See [INSTALL.md](INSTALL.md) for the user-local Linux installer, Android setup and Chrome installation. Android targets API 36 and has a resumable model setup, compact monochrome chat, grouped tools and local flag/privacy controls. The Android workflow builds both debug APKs and an unsigned release AAB, checks 16 KiB alignment and creates a unified archive if gates pass. See [PLAY_RELEASE.md](PLAY_RELEASE.md) for signing, real-device validation and remaining Play policy requirements. No final Play Store readiness or production guarantee.

## 0.4.1 release reliability
Android CI retries transient repository failures only, retains dependency caches on branches, and checks the unified archive's manifest and checksums. Linux setup resumes interrupted installation and provisions a dedicated BRAD model cache shared across versions. Android first setup tests actual local generation before reporting success; Tools → Check local AI repeats the check. No hardware compatibility or production approval is implied by build success.

## BRAD 0.5 modular cross-platform preview
See [PLATFORMS.md](PLATFORMS.md) for lightweight Windows/macOS/Linux source bootstrap, RAM-based local model recommendations, optional vision, FFmpeg video trimming, local image generation adapter and reviewed WhatsApp drafts. Cross-platform checks and bootstrap archive workflow are configured. Actual OS installers, device tests, independent mobile SARA, iOS and universal agent capabilities remain pending. Android and Chrome remain available from the unified release workflow.

## Performance preview
See PERFORMANCE.md for local streaming chat and sentence-buffered TTS, automatic/explicit routing, optional quantized fast models, warm/unload controls, resident accelerator diagnostics, local benchmark runner and bounded parallel reviewed reads. Agent actions still require validation and approval. Real-device speed remains to be measured.

Android 0.6 also adds streaming chat, optional live sentence voice, GPU initialization with CPU fallback, local latency display, explicit release and background idle memory management. The original Chrome local streaming remains unchanged.

## 0.6.1 audit and regression gates
See QA.md for the verified baseline, Android compile fix, cancellation and routing changes, real loopback/temporary-file integration, UI smoke test, and required physical-device/agent comparisons. Passing fixture tests does not establish real-model quality or production readiness.

## 0.6.2 local file agent and responsiveness
Desktop File agent mode requests explicit permission for a bounded read-only investigation of BRAD Share, observes search/read results, can adapt to a failed read, and returns a receipt of files actually read. Maximum five tool calls and bounded excerpts; no network, writes or app launches. It is not a general visual agent. Windows/macOS path canonicalization is corrected and portable path validation strengthened. Desktop streaming coalesces token updates; Stop controls are clearer. See QA.md for verification scope.

### Desktop command hotfix
Explicit English/Hinglish app commands bypass LLM; named browser/site launches, Linux editor detection and fallback editor are supported. Simple commands run automatically; explicit web permission applies. Invalid plans fail atomically. SARA mic auto-submits after silence. Legacy speech is disabled; optional neural voice, see VOICE.md. Launcher acknowledgment is not window/page verification.

### Voice and foreground launch repair
Tools → Install / test neural voice provisions the optional local Piper runtime and verified voice model. See VOICE.md. Linux uses named browser new-window launches and optional wmctrl/xprop foreground verification. Install wmctrl and x11-utils on X11. Wayland compositor focus policy may prevent forced activation; unverified launches are labeled accordingly.
