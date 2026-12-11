# BRAD offline-first

BRAD starts in local-only mode. SARA uses local ONNX weights, Ollama uses the installed local LLM, SQLite stores notes on disk, and eSpeak NG speaks locally. No cloud AI API, automatic model download, external connectivity check or cloud fallback. Ollama's HTTP interface is loopback IPC, not a remote AI API.

## One-time online setup

Follow [SETUP.md](SETUP.md) and [SARA.md](SARA.md). Install OS packages, Python and Node dependencies and model weights before disconnecting. Use a recent Ollama release supporting local-only mode. Disable cloud features on the actual server, not only the client. For a manually launched server:

    OLLAMA_HOST=127.0.0.1:11434 OLLAMA_NO_CLOUD=1 ollama serve

If the systemd Ollama service is already running, do not start a second server. Use sudo systemctl edit ollama and add:

    [Service]
    Environment="OLLAMA_NO_CLOUD=1"
    Environment="OLLAMA_HOST=127.0.0.1:11434"

Then run sudo systemctl daemon-reload and sudo systemctl restart ollama. Verify the server logs show cloud disabled. Alternatively use Ollama's documented disable_ollama_cloud setting for the actual server user. See https://github.com/ollama/ollama/blob/main/docs/faq.mdx. These settings affect that Ollama service; BRAD never rewrites the service or OS settings itself. Pull gemma3:4b during online setup if absent. Do not select cloud models.

    source .venv/bin/activate
    python offline_doctor.py
    python -m unittest discover -s tests

## Disconnected acceptance test

1. Turn off Wi-Fi and unplug Ethernet, or disconnect the router uplink for LAN tests. Keep Ollama running.
2. Run python offline_doctor.py --smoke. It checks installed assets and performs an actual local model response.
3. Run python sara_voice.py and speak a natural Hinglish phrase. Check transcription; asset presence alone does not prove native inference.
4. Run python brad.py. Try "Explain matrix multiplication", /voice, "Calculator kholo", "Yaad rakhna mera exam kal hai", and local file listing. Review proposed actions. Restart BRAD to test memory.
5. Ask it to search Google: BRAD should explain the limitation. Even if the model proposes a web action, the policy blocks it before opening a site.
6. For mobile, keep the PC and phone on a private Wi-Fi/hotspot without internet and follow HTTPS companion setup.

## Mode controls

- /status: show policy and local model availability.
- /web-on: explicit per-session opt-in for website actions, which still require approval. It does not enable cloud inference.
- /web-off: restore local-only mode. Each restart defaults to local-only.

No external connectivity probe or automatic internet detection. Browser launch in local-only mode requests about:blank. BRAD cannot fetch live information, use external AI websites or deliver online messages when disconnected. Enabled website actions may fail if internet disappears, but inference stays local. Mobile companion requires a private LAN and awake PC; no standalone mobile model.

## Security boundary

Local-only blocks built-in web actions, disables Requests proxy inheritance and redirects, rejects known cloud or missing model descriptors, and requires the operator to configure Ollama's server-side cloud disable option. It is not an OS-level network sandbox: browsers, launched apps, desktop typing and local services may communicate independently when connectivity is available. Use actual network disconnection or OS firewall controls if hard network isolation is needed. A successful doctor check does not verify all network traffic. BRAD does not initiate automatic updates, remote inference or model fetching.

## Native desktop
After setup, `bash start-brad.sh` starts the local GUI and attempts to start a local-only Ollama process if no existing service responds. No automatic installs. Existing service cloud settings remain the operator's responsibility. The GUI website switch is equivalent to CLI web opt-in and resets at restart. Test actual disconnected operation using [RELEASE_CHECKLIST.md](RELEASE_CHECKLIST.md).

## Independent Android and Chrome AI
The Android offline build now imports a .litertlm model and has no INTERNET permission. The optional LAN build uses explicit compute selection. Chrome has an optional built-in local model; hardware support and a first download are required, not a PC host. See LOCAL_FIRST.md for the current guarantees and tests.
