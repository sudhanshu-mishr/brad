"""Local-only inference transport and explicit web-action policy."""
import requests

BASE = "http://127.0.0.1:11434"
WEB_ACTIONS = frozenset({"open_url", "search", "ai_prompt"})
LOCAL_ACTIONS = frozenset({"open_app", "type_text", "remember", "list_files", "read_file", "open_file"})

def check_action(action, allow_web=False):
    if not isinstance(action, dict) or not isinstance(action.get("kind"), str):
        raise ValueError("Invalid action")
    kind = action["kind"]
    if kind in WEB_ACTIONS and not allow_web:
        raise PermissionError("External sites require explicit /web-on permission.")
    if kind not in LOCAL_ACTIONS and kind not in WEB_ACTIONS:
        raise ValueError("Unknown action")

def local_request(method, path, payload=None, timeout=5):
    if path not in ("/api/tags", "/api/chat"):
        raise ValueError("Unsupported local endpoint")
    try:
        with requests.Session() as session:
            session.trust_env = False
            response = session.request(method, BASE + path, json=payload,
                                       timeout=(3, timeout), allow_redirects=False)
            if response.status_code != 200:
                raise RuntimeError("Local Ollama returned HTTP " + str(response.status_code))
            return response.json()
    except requests.RequestException as exc:
        raise RuntimeError("Local Ollama unavailable or timed out. Check the local service; no cloud fallback.") from exc

def require_local_model(model):
    if not isinstance(model, str) or not model or "cloud" in model.lower():
        raise ValueError("Cloud models are not allowed; select a locally installed model.")
    name = model if ":" in model.rsplit("/", 1)[-1] else model + ":latest"
    data = local_request("GET", "/api/tags")
    for item in data.get("models", []):
        if name in (item.get("name"), item.get("model")):
            if (item.get("remote_host") or item.get("remote_model") or
                    item.get("remoteHost") or item.get("remoteModel") or
                    not item.get("digest") or not isinstance(item.get("size"), int) or item["size"] <= 0):
                raise RuntimeError("Selected model is not a verified installed model.")
            return item
    raise RuntimeError("Model " + name + " is not installed. Download explicitly during setup, never during runtime.")

def local_chat(model, messages):
    return local_request("POST", "/api/chat", {
        "model": model, "stream": False, "format": "json", "messages": messages,
    }, timeout=180)
