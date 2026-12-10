# BRAD Mobile — Android alpha

Native Java Android app (Android 12+, API 31). No cloud AI API, no analytics SDK, no account. Android app includes offline rule-based commands (time, local notes, document picker, settings), optional device-native offline speech recognition, and offline TTS if a suitable installed voice is available. Local Android speech is not guaranteed to understand Roman Hinglish; the SARA/PC option uses BRAD's pinned SARA model on the paired PC. No independent mobile LLM, wake word, arbitrary app control, Accessibility Service, iOS build or Play Store publication yet.

## Build and install
Use JDK 17, Android SDK 35, Gradle 8.9 and Android Gradle Plugin 8.7.3. Open mobile/ in Android Studio or run from the root:

    gradle -p mobile assembleDebug

Debug APK: mobile/app/build/outputs/apk/debug/app-debug.apk. The Android workflow builds and uploads the debug APK on relevant pushes if Actions is enabled; see the Actions tab. Debug APK is for development, not a signed production distribution. Initial build requires dependency downloads.

## Pairing
Complete the desktop setup (including SARA and local-only Ollama). Keep Ollama running. On a private trusted network run:

    hostname -I
    bash start-mobile.sh --ip YOUR_PC_PRIVATE_IPV4

Use the correct Wi-Fi address (10.x.x.x, 172.16–31.x.x or 192.168.x.x), not a public IP. Allow TCP 8444 only from your trusted local network in your firewall. No internet port forwarding. The command creates an ephemeral self-signed certificate with IP SAN and high-entropy bearer token, then prints a pairing JSON code. Copy it privately to your own phone via trusted means and paste in Pair PC. The phone pins the exact certificate SHA-256 and checks certificate validity and hostname, with no redirects or cleartext fallback. Never accept codes from unknown people. Token is in memory only; new server run requires re-pairing, and certificates expire after a day. Do not paste the code into public chat or save in the repository. Stop the server to revoke all access.

The server is an explicitly launched Flask development LAN preview. It exposes read-only listings and bounded file downloads from BRAD Share, local read-only chat, and bounded PCM16 audio transcription. It never executes a desktop action. Files are saved through Android's document picker; choose on-device storage for offline access. Phone-only notes are stored privately on the device, can be cleared, and aren't synchronized. Phone document picker may offer cloud providers; choose local files for offline use. The phone's local speech recognizer and installed TTS engine are platform-provided; availability differs across devices. The app uses the on-device recognizer API and only selects a non-network TTS voice.

## Test matrix
- Build/install on API 31 and API 35+, test edge-to-edge and rotation (session is in-memory and may be lost on recreation).
- Airplane mode with Wi-Fi off: notes, time, local document picker and offline voice/tts where available. No standalone general AI.
- Private Wi-Fi with WAN disconnected: pair, chat, SARA audio, list nested files, save and reopen downloaded file. Check the router/client isolation settings if devices cannot connect.
- Wrong pin, token, IP, expired cert, unavailable Ollama, cancelled microphone, malformed audio, traversal, missing files, oversized download, service stop/restart. Verify no PC action execution.
- Test UI lifecycle and cancellation. Stopping SARA capture ends recording; already transmitted audio cannot be recalled. No background listening.
- Before a production release: real hardware and network testing, hardened server, lifecycle and accessibility polish, signed APK, native local LLM and improved phone automation, platform privacy review. Do not claim full offline phone AI yet.
