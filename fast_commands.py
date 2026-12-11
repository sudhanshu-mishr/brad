"""Explicit deterministic bilingual commands; no inferred message recipients."""
import re
ALIASES={"calculator":("calculator","calc"),"terminal":("terminal",),
 "files":("files","file manager","file explorer"),"editor":("text editor","editor","notepad","texteditor"),
 "browser":("browser","web browser"),"brave":("brave","brave browser"),
 "chrome":("chrome","chrome browser","google chrome","kram","krom"),
 "firefox":("firefox","firefox browser"),"edge":("edge","microsoft edge"),
 "vivaldi":("vivaldi","vivaldi browser"),"opera":("opera","opera browser")}
SITES={"whatsapp":"https://web.whatsapp.com/","whatsapp web":"https://web.whatsapp.com/",
 "youtube":"https://www.youtube.com/","google":"https://www.google.com/",
 "gmail":"https://mail.google.com/","instagram":"https://www.instagram.com/","chatgpt":"https://chatgpt.com/"}
BROWSERS=set(ALIASES)-{"calculator","terminal","files","editor"}
H=r"(?:khol|kholo|kholna|khol do|khol de)"
def pattern(values):
    return "(?:"+"|".join(re.escape(x) for x in sorted(values,key=len,reverse=True))+")"
def normalize(prompt):
    p=" ".join(prompt.strip().lower().rstrip(".!?").split())
    while True:
        n=re.sub(r"^(?:hey brad[, ]*|brad[, ]+|please |ek kaam kar(?:o)?(?: ja)?[, ]+|bhai[, ]+|mera |meri )","",p)
        if n==p:break
        p=n
    return re.sub(r" please$","",p)
def result(action):
    return {"reply":"Command recognized. Not executed yet.","actions":[action]}
def quick_plan(prompt):
    if not isinstance(prompt,str) or len(prompt)>4000:return None
    p=normalize(prompt)
    if re.search(r"\b(?:do not|don't|never|mat|nahi|nahin|not)\b",p):return None
    for name,aliases in ALIASES.items():
        a=pattern(aliases)
        if re.fullmatch(r"(?:open|launch|start) (?:the |my |a )?"+a,p) or re.fullmatch(a+r" "+H,p):
            return result({"kind":"open_app","name":name})
        if name in BROWSERS:
            site=pattern(SITES)
            m=re.fullmatch(a+r" "+H+r" (?:aur |and )?(?:usme[n]? |us par |isme[n]? |"+a+r" par (?:na )?)?("+site+r")(?: par (?:ja|jao)| "+H+r")",p)
            if not m:m=re.fullmatch(r"(?:open|launch) (?:the )?"+a+r" (?:and (?:open|go to)|with) ("+site+r")",p)
            if not m:m=re.fullmatch(r"(?:open|go to) ("+site+r") (?:in|on) (?:the )?"+a,p)
            if not m:m=re.fullmatch(a+r" (?:me[n]?|par) ("+site+r") "+H,p)
            if m:return result({"kind":"open_browser_url","browser":name,"url":SITES[m.group(1)]})
    for site,url in SITES.items():
        if p in {"open "+site,"go to "+site,site+" kholo",site+" khol",site+" khol do",site+" par ja",site+" par jao"}:
            return result({"kind":"open_url","url":url})
    m=re.fullmatch(r"(?:open (?:the |a )?(?:text editor|editor|notepad) and (?:type|write)|(?:text editor|editor|notepad) khol(?:o| do)? aur (?:likh|type kar))\s+(.+)",prompt.strip(),re.I|re.S)
    if m:return result({"kind":"editor_text","text":m.group(1)})
    if p in {"list files","show my files","files dikhao","mere files dikhao"}:return result({"kind":"list_files","path":"."})
    if p in {"system status","pc status","system info","pc ki info"}:return result({"kind":"system_status","detail":"basic"})
    return None
def looks_like_task(prompt):
    p=normalize(prompt)
    return bool(re.match(r"^(?:open|launch|start|go to|click|send|type|write|create|find|read|search|delete|move|copy|download|upload)\b",p) or re.search(r"\b(?:khol|kholo|kholna|dikhao|bhej|bhejo|likh|likho|par ja|par jao|type kar)\b",p))
def auto_actions(prompt,actions):
    exact=quick_plan(prompt)
    return bool(exact and exact["actions"]==actions and all(a["kind"] in {"open_app","open_url","open_browser_url","editor_text","list_files","system_status"} and a.get("name")!="terminal" for a in actions))
