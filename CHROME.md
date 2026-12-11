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

## Browser agent 0.2
Standalone mode is now the default: no native host or LLM is required for exact navigation, tab switching, scrolling, page find, or Google searches. Try 'YouTube kholo', 'search for VLSI', 'new tab ; next tab', or 'scroll down'. Explicit workflows use semicolon surrounded by spaces or newlines, up to six recognized commands. External navigation and destructive tab actions require review. Stop prevents future steps, not completed actions. Chrome may require you to click the toolbar icon on the current tab to grant temporary page access. Inspect page lists visible labeled controls; each click/fill requires review and revalidation. Sensitive and submit controls are blocked where identifiable; arbitrary websites can have hidden side effects, so no blanket safety guarantee. Local voice uses Chrome's on-device SpeechRecognition only if supported and a language pack is installed explicitly; Hinglish accuracy is not guaranteed. SARA and free-form local AI planning require the separate native host registration above; click Reconnect to enable them. The planner proposes one reviewed action per inspection. Browser-only commands are not a general LLM. No Web Store publication yet.

## Local browser AI (0.3)
Click Local AI setup. Supported Chrome desktop builds expose LanguageModel (Prompt API) and can run the browser's local Gemini Nano model after its first download. A separate install action requests the download; normal chat only proceeds when availability is "available", and uses streamed local responses. Chrome support and hardware requirements vary; see https://developer.chrome.com/docs/ai/prompt-api. This is not a cloud API. BRAD does not silently switch to PC or cloud if inference fails. PC native host remains optional, manually connected, for SARA and reviewed page planning. In this build, Web actions defaults off; opt in for external navigation/reload/click/fill. Existing Chrome tabs, browser sync and other extensions can independently use the network. Test browser AI offline on a supported device; SARA standalone in browser is not implemented. Stop cancels local generation where the API supports cancellation. No model is downloaded by BRAD automatically.

## Easier Linux browser linking
Use Tools → Browser setup in desktop BRAD. Open extensions settings, load the unpacked chrome-extension directory, paste the displayed extension ID and connect. Alternatively run bash install-chrome.sh --all ID to register existing standard Chrome, Chromium, Brave, Edge, Vivaldi and Opera config directories. Each browser still needs explicit extension installation and may have a different ID; repeat registration for each browser as needed (a registration replaces that browser's previous ID). Side-panel availability depends on browser support. Firefox and Safari currently support desktop launching, not native companion extension integration. Snap/Flatpak and Windows/macOS host registration are not yet supported by this wizard. Browser and mobile microphone transcripts auto-submit to BRAD, but external actions retain permission checks.
