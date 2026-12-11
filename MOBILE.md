# BRAD Mobile 0.2 — independent local inference

Two Android 12+ variants: BRAD Offline (application ID ai.brad.mobile.offline) has no INTERNET permission, and BRAD LAN (ai.brad.mobile) supports optional private PC pairing. Both default to phone-only operation, with an imported local language model. The LAN edition never falls back to the PC automatically. Android's system document providers, keyboard, recognizer, TTS, or other apps may have their own network permissions.

## Build
Use JDK 17, Android SDK 35, Gradle 8.13, AGP 8.13.2 and Kotlin 2.3.21. From repository root:

    gradle -p mobile assembleOfflineDebug assembleLanDebug

The Android Actions workflow builds both APKs and checks that the offline APK declares no INTERNET permission. Download only after the workflow succeeds. Output: mobile/app/build/outputs/apk/offline/debug/ and mobile/app/build/outputs/apk/lan/debug/. Debug builds, not signed production releases.

## Import the phone model
LiteRT-LM 0.16.1 is pinned; CPU backend. Obtain a compatible trusted .litertlm file separately, e.g. Gemma3-1B-IT_multi-prefill-seq_q4_ekv4096.litertlm from https://huggingface.co/litert-community/Gemma3-1B-IT/tree/main (~584 MB; review model terms). Transfer by USB or local storage if the phone is offline. The model weights are not embedded in the APK and are not downloaded by BRAD. In Local model, optionally paste the trusted SHA-256, select Import model, and choose the file in local storage. BRAD copies it atomically into private storage (10 MiB–3 GiB limit) and displays its hash. The file is validated by the inference runtime on first generation; a size/hash alone does not establish model compatibility. Leave adequate storage for the import, cache and previous model. Low-RAM phones or unsupported processors may fail; no cloud fallback.

Ask a question after import. Phone-local model initialization and inference run on a worker, with bounded recent context, and engine reuse across turns. No PC needed. Model runs on the phone CPU. No benchmark or hardware compatibility guarantee. The model generates text only; rule-based commands remain separately handled and sensitive actions require approval. New chat clears recent context. Notes remain local.

## Voice
Use Local mic (Android on-device recognition) and Speak reply (installed non-network TTS). Availability/accuracy depend on OS/language packs; install them first when needed. The standalone SARA ONNX runtime is not yet ported to Android. SARA/PC in the LAN flavor is optional and transfers explicitly recorded audio to a paired PC. No background listening. No mandatory account, telemetry or paid AI API.

## Optional LAN pairing
Only LAN edition: configure local-only Ollama/SARA on the PC, keep Ollama running, and run:

    hostname -I
    bash start-mobile.sh --ip YOUR_PC_PRIVATE_IPV4

Paste the private code into Devices. Pinning verifies certificate SHA-256, validity and hostname, and bearer token authenticates requests. No redirects, cleartext or public hosts. Permit port 8444 only on trusted LAN; do not port forward. Pairing is in memory and expires at restart or certificate expiry. Use Devices to explicitly choose PC AI, or retain phone AI and browse PC files. Server remains read-only development preview. See previous pairing protocol in mobile_server.py. Downloads up to 25 MiB, scoped to BRAD Share.

## Acceptance
Test APK build on CI; verify offline APK manifest lacks INTERNET; then install on Android hardware. Import trusted compatible weights, disable mobile data and Wi-Fi, ask follow-up questions and test notes, files, offline speech and voice. Test bad/oversized model, checksum mismatch, insufficient disk, initialization failure, rotation, low RAM and app close. Test LAN edition with WAN disconnected and explicit mode switching. No silent fallback. Standalone SARA, broader phone control, iOS, verified production signing and real performance testing remain open.

## One-time model setup (0.3)
The LAN APK opens a setup dialog on first launch. Install model downloads the public Apache-2.0 Qwen2.5-1.5B-Instruct INT8 model (~1.6 GB) from the pinned LiteRT community revision 19edb84c69a0212f29a6ef17ba0d6f278b6a1614; source https://huggingface.co/litert-community/Qwen2.5-1.5B-Instruct . SHA-256 is verified before atomic replacement. Download requires explicit consent and network once. Progress is shown, Stop cancels at the next read boundary, retry restarts the download; no background auto-download or cloud inference. Offline APK still has no INTERNET permission; import the same .litertlm file via USB. The CPU model stays private, engine is reused; each answer uses bounded context. The model is not guaranteed to fit every phone. Model inference must be tested on actual Android hardware. Agent button prefixes agent: and proposes one validated Android intent from an explicit request; user reviews before launching. Timer and alarm also accept deterministic exact commands (timer 5 minutes, alarm 07:30). Dialer, SMS draft, calendar draft and settings intents require a compatible installed app; no automatic call or send. No Accessibility Service or arbitrary cross-app control. SARA remains optional via PC, phone-native recognition is device-dependent.

## Release candidate 0.4.0
Use SDK 36 (target API 36); previous API 35 instructions are superseded. Use the LAN edition for guided, explicit model setup; interrupted setup retains the partial download and retries with HTTP Range where supported, always verifies the full pinned hash before replacing the previous model. The offline edition still imports files. The UI now groups optional actions under Tools, includes local privacy and flag controls, compact chat bubbles, and small animations honoring system animator settings. A flag is local only, not developer report delivery. See INSTALL.md and PLAY_RELEASE.md for release and signing steps. The installer does not guarantee model execution or device compatibility until tested.

## 0.4.1 readiness
After download or import, the app attempts actual local CPU generation before declaring setup complete. A model can exist on disk even if the runtime check fails; the badge distinguishes installed from a successful generation in the current process. Tools → Check local AI repeats the check. This does not measure response quality, memory stability, voice accuracy or network isolation. Stop can pause download; native inference is not yet interruptible. Imported or verified downloaded weights replace the previous model before this test; keep a copy if switching models.

## Performance update
See PERFORMANCE.md. Local chat streams with the pinned LiteRT-LM callback; CPU is default, experimental GPU opt-in falls back on initialization failure. Optional live voice queues sentences using installed offline TTS. Tools can measure local latency and release the loaded engine without deleting weights. Background idle releases occur after 90 seconds when safe. Stop discards output but does not instantly cancel the native decode. Device testing required.

## Desktop pairing wizard
Open desktop Tools → Mobile pairing, choose the private IP, click Start secure pairing, then copy the code into Android LAN edition Tools → Devices. No terminal command needed. Keep the pairing window open; Stop revokes the session. Same trusted Wi-Fi, OpenSSL and installed local runtime required. Microphone transcripts automatically submit to BRAD when recognized; phone action review remains in place. QR scanning not included yet.
