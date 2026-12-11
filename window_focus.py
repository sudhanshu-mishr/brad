"""Best-effort window activation via the desktop's normal X11 window manager API."""
import os,shutil,subprocess,time
CLASSES={"brave":("brave-browser","brave"),"chrome":("google-chrome","chromium","chrome"),
 "firefox":("firefox",),"edge":("microsoft-edge","msedge"),"vivaldi":("vivaldi",),"opera":("opera",),
 "editor":("gnome-text-editor","gedit","kate","mousepad","xed","pluma","kwrite","leafpad","geany","code","simple_editor.py"),
 "calculator":("gnome-calculator","kcalc","xcalc","galculator","mate-calc"),
 "terminal":("gnome-terminal","konsole","xfce4-terminal","kgx","mate-terminal"),
 "files":("nautilus","thunar","dolphin","nemo","pcmanfm","caja")}
CLASSES["browser"]=tuple(x for n in ("brave","chrome","firefox","edge","vivaldi","opera") for x in CLASSES[n])
def capture(cmd):
    return subprocess.run(cmd,capture_output=True,text=True,timeout=2,check=True).stdout
def matching(name):
    tool=shutil.which("wmctrl")
    if not tool or not os.environ.get("DISPLAY"):return []
    result=[]
    try:
        for line in capture([tool,"-lx"]).splitlines():
            fields=line.split(maxsplit=4)
            if len(fields)<4:continue
            window,desktop,wmclass=fields[:3]
            if any(part.lower() in CLASSES.get(name,()) for part in wmclass.split(".")):
                result.append(window)
    except (OSError,subprocess.SubprocessError):pass
    return result
def active_id():
    tool=shutil.which("xprop")
    if not tool:return None
    try:return int(capture([tool,"-root","_NET_ACTIVE_WINDOW"]).split()[-1],16)
    except (OSError,ValueError,IndexError,subprocess.SubprocessError):return None
def focus(name,wait=0):
    """True only if active window ID can be confirmed; None on unknown/Wayland."""
    tool=shutil.which("wmctrl")
    if not tool or not os.environ.get("DISPLAY"):return False
    until=time.monotonic()+wait
    while True:
        for wid in reversed(matching(name)):
            try:
                if active_id()==int(wid,16):return True
                subprocess.run([tool,"-ia",wid],check=True,capture_output=True,timeout=2)
                time.sleep(.12)
                if active_id()==int(wid,16):return True
            except (OSError,ValueError,subprocess.SubprocessError):continue
        if time.monotonic()>=until:return False
        time.sleep(.15)
