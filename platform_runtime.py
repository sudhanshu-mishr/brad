"""Fixed native application adapters; never execute model-generated command lines."""
import os,platform,shutil,subprocess,sys,webbrowser
from pathlib import Path
from window_focus import focus
BROWSERS={"brave","chrome","firefox","edge","vivaldi","opera"}
LINUX={"brave":("brave-browser","brave-browser-stable","brave"),"chrome":("google-chrome","google-chrome-stable","chromium","chromium-browser"),
 "firefox":("firefox",),"edge":("microsoft-edge","microsoft-edge-stable"),"vivaldi":("vivaldi","vivaldi-stable"),"opera":("opera",),
 "calculator":("gnome-calculator","kcalc","xcalc","galculator","mate-calc"),
 "editor":("gnome-text-editor","gedit","kate","mousepad","xed","pluma","kwrite","leafpad","geany","code"),
 "terminal":("x-terminal-emulator","gnome-terminal","konsole","xfce4-terminal","kgx","mate-terminal")}
FLATPAK={"brave":("com.brave.Browser",),"chrome":("com.google.Chrome","org.chromium.Chromium"),"firefox":("org.mozilla.firefox",),"edge":("com.microsoft.Edge",),"vivaldi":("com.vivaldi.Vivaldi",),"opera":("com.opera.Opera",),"editor":("org.gnome.TextEditor","org.kde.kate","org.gnome.gedit"),"calculator":("org.gnome.Calculator","org.kde.kcalc")}
MAC={"brave":"Brave Browser","chrome":"Google Chrome","firefox":"Firefox","edge":"Microsoft Edge","vivaldi":"Vivaldi","opera":"Opera","calculator":"Calculator","editor":"TextEdit","terminal":"Terminal"}
def spawn(args,text=None):
    options={"stdout":subprocess.DEVNULL,"stderr":subprocess.DEVNULL,"stdin":subprocess.PIPE if text is not None else subprocess.DEVNULL}
    proc=subprocess.Popen([str(x) for x in args],**options)
    if text is not None:
        try:proc.stdin.write(text.encode("utf-8"));proc.stdin.close()
        except OSError as exc:raise RuntimeError("Editor could not accept text") from exc
    try:rc=proc.wait(timeout=.4)
    except subprocess.TimeoutExpired:return
    if rc!=0:raise RuntimeError("Application launcher exited with code "+str(rc))
def open_path(path):
    path=Path(path).resolve()
    if platform.system()=="Windows":os.startfile(str(path))
    elif platform.system()=="Darwin":spawn(["/usr/bin/open",str(path)])
    else:spawn(["xdg-open",str(path)])
def linux_commands(name):
    for binary in LINUX.get(name,()):
        p=shutil.which(binary)
        if p:yield [p]
    flatpak=shutil.which("flatpak")
    if flatpak:
        for app in FLATPAK.get(name,()):
            try:
                if subprocess.run([flatpak,"info",app],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=2).returncode==0:yield [flatpak,"run",app]
            except (OSError,subprocess.TimeoutExpired):continue
def windows_browser(name):
    rel={"brave":r"BraveSoftware\Brave-Browser\Application\brave.exe","chrome":r"Google\Chrome\Application\chrome.exe","firefox":r"Mozilla Firefox\firefox.exe","edge":r"Microsoft\Edge\Application\msedge.exe","vivaldi":r"Vivaldi\Application\vivaldi.exe","opera":r"Programs\Opera\launcher.exe"}[name]
    for key in ("LOCALAPPDATA","PROGRAMFILES","PROGRAMFILES(X86)"):
        if os.environ.get(key):
            p=Path(os.environ[key])/rel
            if p.is_file():yield [str(p)]
def editor_text(text=""):
    spawn([sys.executable,str(Path(__file__).with_name("simple_editor.py"))],text)
    return "Text editor launch accepted; draft is unsaved."
def launch_app(name,root,url=None):
    if url is not None and name not in BROWSERS|{"browser"}:raise ValueError("Not a browser")
    if name=="files":
        open_path(root)
        return "File manager launch accepted"+(" · foreground confirmed" if platform.system()=="Linux" and focus("files",2) else " · foreground not verified")
    system=platform.system()
    if name=="browser":
        if webbrowser.open(url or "about:blank",new=1,autoraise=True):
            return "Default browser accepted launch request"+(" · foreground confirmed" if system=="Linux" and focus("browser",2) else " · foreground not verified")
        for candidate in ("brave","chrome","firefox","edge","vivaldi","opera"):
            try:return launch_app(candidate,root,url)
            except (RuntimeError,OSError):continue
        raise RuntimeError("No installed browser accepted the launch request.")
    if system=="Windows":
        if name in BROWSERS:commands=windows_browser(name)
        else:commands=[[str(Path(os.environ.get("SystemRoot",r"C:\Windows"))/"System32"/{"calculator":"calc.exe","editor":"notepad.exe","terminal":"cmd.exe"}[name])]]
    elif system=="Darwin":commands=[["/usr/bin/open","-a",MAC[name]]]
    else:commands=linux_commands(name)
    if system=="Linux" and url is None and name in BROWSERS|{"editor","calculator"} and focus(name):
        return name.title()+" brought to foreground (verified)"
    errors=[]
    for cmd in commands:
        try:
            args=[url or "about:blank"] if name in BROWSERS else []
            if system=="Linux" and name in BROWSERS:args=["--new-window",*args]
            spawn(cmd+args)
            foreground=system=="Linux" and focus(name,2.5)
            return name.title()+" launch accepted"+(" · foreground confirmed" if foreground else " · foreground not verified")+(" · page load not verified" if url else "")
        except (OSError,RuntimeError) as exc:errors.append(str(exc))
    if name=="editor":return editor_text()
    raise RuntimeError("Could not launch "+name+". "+(errors[-1] if errors else "No supported installation found."))
def start_speech(text):
    # Legacy callers remain compatible, but only the explicit local neural model may speak.
    from neural_voice import ready,voice_python
    if not ready():return None
    p=subprocess.Popen([str(voice_python()),str(Path(__file__).with_name("neural_voice.py"))],stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    try:p.stdin.write(text[:1500].encode("utf-8"));p.stdin.close()
    except OSError:pass
    return p
