"""Exact local shortcuts, with the usual approval policy."""
from local_runtime import APP_NAMES

def quick_plan(prompt):
    p=" ".join(prompt.strip().lower().rstrip(".!?").split())
    if p.startswith("brad, "): p=p[6:]
    for name in sorted(APP_NAMES):
        aliases={f"open {name}", f"open the {name}", f"{name} kholo", f"{name} khol do", f"{name} khol de"}
        if name=="browser": aliases.update({"chrome kholo","open chrome","chrome khol do"})
        if p in aliases:
            return {"reply":f"Ready to open {name}. Approve the action to proceed.", "actions":[{"kind":"open_app","name":name}]}
    if p in {"list files","show my files","files dikhao"}:
        return {"reply":"Ready to list your shared folder.","actions":[{"kind":"list_files","path":"."}]}
    if p in {"system status","pc status","system info","pc ki info"}:
        return {"reply":"Checking local system.","actions":[{"kind":"system_status","detail":"basic"}]}
    return None
