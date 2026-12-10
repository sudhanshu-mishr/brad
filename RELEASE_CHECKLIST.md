# BRAD release candidate — acceptance checklist

## Desktop experience
- Launch with bash start-brad.sh. No terminal prompts are required in the desktop GUI. First setup is online.
- Run Check system; verify Ollama model, SARA assets and speech dependencies.
- Converse in English and Roman Hinglish, ask a follow-up, and clear the session with New chat. Explicitly saved notes are preserved; ordinary chat context is not written to disk.
- Record a phrase, wait for the pause-based endpoint, edit the transcript, send. Repeat and compare warm vs cold latency. SARA's native ONNX engine stays in a child process until exit; first load is still expensive. The heuristic is not a robust noise-trained VAD.
- Ask to open the calculator, read a shared text file and remember a note. Review exact action arguments. Approve once or discard the remaining queue. Verify actual outcomes. Unknown actions and unsupported arguments must be blocked.
- Ask to draft a message: GUI copies the draft to clipboard, and you paste/send manually. CLI has the legacy focus-and-paste tool; use X11 only.
- Attempt Google search in local mode, then explicitly enable website actions and repeat online. Restart; website opt-in must reset.
- Disconnect Wi-Fi and Ethernet and repeat chat, voice, file, memory, launch and error recovery. Use an OS firewall or network tracing for a hard no-egress claim.
- Close while a task is active and verify the SARA worker exits. Kill the worker during inference, then retry. Test Ollama absent and missing model weights.
- Measure CPU/RAM use, voice accuracy, cold/warm latency, and long sessions on target hardware. Adjust BRAD_VOICE_SECONDS (1–30) and BRAD_VAD_RMS (30–5000) for noisy microphones.

## Security and shipping gates
- Verify the user-configured Ollama server is loopback-only and cloud disabled; the launcher only configures a server it starts itself.
- Shared root now defaults to ~/BRAD Share; move only intended files into it or explicitly set BRAD_FILES. Do not share the entire home folder. Hidden files and out-of-scope paths are rejected; concurrent filesystem changes are not sandboxed.
- Test HTTPS companion with a trusted certificate on a private LAN. Confirm authentication, hidden-file rejection, read-only behavior, and CSRF rejection. Flask's development server is still a LAN preview; do not expose it publicly.
- Run all Python and Node tests and inspect CI logs. Full hardware tests are separate from CI. Audit and lock all transitive dependencies before distributing a signed release.
- Remaining gates: native Android APK and independent mobile inference, robust wake word/streaming voice, Wayland desktop automation, screen perception, hardened mobile server, OS-level network sandbox, signed packages, update/rollback mechanism, and measured end-to-end reliability. No claim of production readiness until these gates relevant to the intended deployment are validated.
