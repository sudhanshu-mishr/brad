"""Local-only inference transport and explicit web-action policy."""
import requests
import os, json, time
from urllib.parse import urlparse

from pathlib import Path

# Installed BRAD uses its own loopback port; source checkout retains the legacy default.
_port_file = Path(__file__).with_name("local-port.txt")
_port = _port_file.read_text().strip() if _port_file.is_file() else "11434"
if not _port.isascii() or not _port.isdecimal() or not 1024 <= int(_port) <= 65535:
    raise ValueError("Invalid local BRAD port")
BASE = "http://127.0.0.1:" + str(int(_port))
WEB_ACTIONS = frozenset({"open_url", "search", "ai_prompt", "open_browser_url"})
LOCAL_ACTIONS = frozenset({"open_app", "type_text", "remember", "list_files", "read_file", "open_file","system_status","create_note","find_files","editor_text"})

FIELDS = {
    "editor_text": ("text", 4000), "open_url": ("url", 2048), "search": ("query", 1000),
    "ai_prompt": ("text", 4000), "open_app": ("name", 64),
    "type_text": ("text", 4000), "remember": ("text", 4000),
    "list_files": ("path", 1024), "read_file": ("path", 1024),
    "open_file": ("path", 1024), "system_status": ("detail", 64), "create_note": ("text", 4000), "find_files": ("query", 200),
}
APP_NAMES = {"calculator", "terminal", "files", "editor", "browser", "brave", "chrome", "firefox", "edge", "vivaldi", "opera"}
BROWSER_NAMES = APP_NAMES - {"calculator", "terminal", "files", "editor"}

def check_action(action, allow_web=False):
    if not isinstance(action, dict) or not isinstance(action.get("kind"), str):
        raise ValueError("Invalid action")
    kind = action["kind"]
    if kind in WEB_ACTIONS and not allow_web:
        raise PermissionError("External sites require explicit /web-on permission.")
    if kind not in LOCAL_ACTIONS and kind not in WEB_ACTIONS:
        raise ValueError("Unknown action")
    if kind=="open_browser_url":
        if set(action)!={"kind","browser","url"} or not isinstance(action["browser"],str) or action["browser"] not in BROWSER_NAMES:
            raise ValueError("Invalid browser target")
        return {"kind":kind,"browser":action["browser"],"url":check_action({"kind":"open_url","url":action["url"]},True)["url"]}
    key, limit = FIELDS[kind]
    if set(action) - {"kind", key}:
        raise ValueError("Unexpected action fields")
    value = action.get(key, "." if kind=="list_files" else "basic" if kind=="system_status" else None)
    if not isinstance(value,str) or not value.strip() or len(value)>limit or "\0" in value:
        raise ValueError("Invalid action argument: " + key)
    if kind=="open_app" and value.lower() not in APP_NAMES:
        raise ValueError("Application is not in the supported allowlist")
    if kind=="open_url":
        parsed=urlparse(value)
        if parsed.scheme not in {"https","http"} or not parsed.hostname or parsed.username or parsed.password or any(ord(c)<33 for c in value):
            raise ValueError("Only ordinary HTTP(S) URLs without credentials are allowed")
    return {"kind":kind,key:value.lower() if kind=="open_app" else value}

def local_request(method, path, payload=None, timeout=5):
    if path not in ("/api/tags", "/api/chat", "/api/ps", "/api/generate"):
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
    require_local_model(model)
    return local_request("POST", "/api/chat", {
        "model": model, "stream": False, "format": "json", "keep_alive": keep_alive(), "options": generation_options(1200), "messages": messages,
    }, timeout=180)

def keep_alive():
    return {"0":0,"2m":"2m","5m":"5m","10m":"10m","30m":"30m"}.get(os.environ.get("BRAD_KEEP_ALIVE","10m"),"10m")

def generation_options(limit=512):
    options={"num_ctx":4096,"num_predict":max(1,min(1200,int(limit)))}
    if os.environ.get("BRAD_CPU_ONLY")=="1":options["num_gpu"]=0
    return options

class GenerationStopped(RuntimeError):
    pass

def local_stream(model,messages,*,structured=False,cancel=None,limit=512):
    if cancel is not None and cancel.is_set():raise GenerationStopped("Stopped")
    require_local_model(model)
    body={"model":model,"messages":messages,"stream":True,"keep_alive":keep_alive(),"options":generation_options(limit)}
    if structured:body["format"]="json"
    done=False
    start=time.monotonic();count=0
    try:
        with requests.Session() as session:
            session.trust_env=False
            with session.post(BASE+"/api/chat",json=body,stream=True,timeout=(3,180),allow_redirects=False) as response:
                if response.status_code!=200:raise RuntimeError("Local generation HTTP "+str(response.status_code))
                for line in response.iter_lines(chunk_size=128):
                    if cancel is not None and cancel.is_set():raise GenerationStopped("Stopped")
                    if time.monotonic()-start>300:raise RuntimeError("Local generation exceeded time limit")
                    if not line:continue
                    count+=len(line)
                    if count>512*1024:raise RuntimeError("Local response exceeded size limit")
                    item=json.loads(line)
                    if not isinstance(item,dict) or item.get("error"):raise RuntimeError("Invalid local stream")
                    yield item
                    if item.get("done") is True:
                        done=True;break
    except requests.RequestException as exc:
        if cancel is not None and cancel.is_set():raise GenerationStopped("Stopped") from exc
        raise RuntimeError("Local stream unavailable; no cloud fallback") from exc
    if cancel is not None and cancel.is_set():raise GenerationStopped("Stopped")
    if not done:raise RuntimeError("Incomplete local response")

def resident_models():
    return [m for m in local_request("GET","/api/ps").get("models",[]) if isinstance(m,dict)]

def unload_model(model):
    require_local_model(model)
    result=local_request("POST","/api/generate",{"model":model,"prompt":"","stream":False,"keep_alive":0},timeout=30)
    if result.get("done") is not True:raise RuntimeError("Unload not acknowledged")
    return result

def warm_model(model):
    require_local_model(model)
    result=local_request("POST","/api/generate",{"model":model,"prompt":"","stream":False,"keep_alive":keep_alive(),"options":generation_options(1)},timeout=180)
    if result.get("done") is not True:raise RuntimeError("Warmup not acknowledged")
    return result
