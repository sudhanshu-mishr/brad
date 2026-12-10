# Optional BRAD Chrome side panel (Linux)

Requires Chrome 116+, local Ollama configured with cloud features disabled, and installed BRAD dependencies and model weights. SARA needs the existing Node and local ONNX assets. No browser extension is installed automatically.

1. Complete SETUP.md and OFFLINE.md. Keep the local Ollama service running.
2. Open chrome://extensions. Enable Developer mode, choose Load unpacked, and select the chrome-extension directory in this repo.
3. Copy the extension ID shown by Chrome. From the repository directory run:

    bash install-chrome.sh YOUR_EXTENSION_ID

4. Pin the extension and click its toolbar icon. Use Reconnect if needed. The native host is restricted to that exact extension ID. There is no HTTP listener or cloud inference. Standard Chromium installations may use --chromium; Snap/Flatpak paths are untested. If you move the repository, register again.

## Use

Local chat, copy replies, reset chat and reconnect. Select visible text in a page, click the toolbar icon on that tab, and click Attach selection. Inspect or edit the excerpt before submitting. The extension requests temporary active-tab access and never captures pages automatically. Restricted pages and some frames are unsupported. Mic / SARA records from your PC when clicked; review the transcript before sending. The extension is read-only: it does not execute desktop commands, send messages or access arbitrary files. Its in-memory chat history is separate from the desktop chat.

After setup the panel works without internet when the local Ollama service is running. Already loaded page selections remain usable. External websites still need internet. Chrome itself may make unrelated requests.

To remove the integration, run bash install-chrome.sh --uninstall and remove the extension in Chrome. Add --chromium for Chromium.

## Release gate

Unpacked extension for testing, not published in the Chrome Web Store. Test on actual Chrome: side panel launch, selection permission, origin registration, reconnect after host failure, offline chat and SARA, microphone access and latency. Automated tests cover the native protocol, allowlist and shortcuts, not end-to-end browser behavior.
