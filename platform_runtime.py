"""Desktop OS adapters, limited to known applications and local documents."""
import os,platform,shutil,subprocess,webbrowser
from pathlib import Path

def open_path(path):
    path=Path(path).resolve()
    system=platform.system()
    if system=="Windows":
        os.startfile(str(path))
    elif system=="Darwin":
        subprocess.Popen(["/usr/bin/open",str(path)])
    else:
        subprocess.Popen(["xdg-open",str(path)])

def launch_app(name,root):
    if name=="browser":
        webbrowser.open("about:blank");return
    if name=="files":
        open_path(root);return
    system=platform.system()
    if system=="Windows":
        base=Path(os.environ.get("SystemRoot",r"C:\Windows"))/"System32"
        exe={"calculator":"calc.exe","editor":"notepad.exe","terminal":"cmd.exe"}[name]
        subprocess.Popen([str(base/exe)])
    elif system=="Darwin":
        app={"calculator":"Calculator","editor":"TextEdit","terminal":"Terminal"}[name]
        subprocess.Popen(["/usr/bin/open","-a",app])
    else:
        choices={"calculator":("gnome-calculator","kcalc","xcalc"),"editor":("gedit","kate","mousepad","xed"),"terminal":("x-terminal-emulator","gnome-terminal","konsole")}[name]
        cmd=next((p for c in choices if (p:=shutil.which(c))),None)
        if not cmd:raise RuntimeError("No supported application is installed")
        subprocess.Popen([cmd])

def speech_command(text):
    text=text[:1500]
    if platform.system()=="Darwin" and Path("/usr/bin/say").is_file():
        return ["/usr/bin/say","--",text]
    if platform.system()=="Windows":
        # Static PowerShell script: user text travels through a UTF-8 file-free stdin pipe,
        # not as executable PowerShell source.
        exe=shutil.which("powershell.exe")
        if exe:
            return [exe,"-NoProfile","-NonInteractive","-Command","[Console]::InputEncoding=[System.Text.Encoding]::UTF8; Add-Type -AssemblyName System.Speech; $s=New-Object System.Speech.Synthesis.SpeechSynthesizer; $s.Speak([Console]::In.ReadToEnd())"]
    exe=shutil.which("espeak-ng")
    return [exe,"-s","165","--",text] if exe else None

def start_speech(text):
    command=speech_command(text)
    if command is None:return None
    win=platform.system()=="Windows" and "powershell" in Path(command[0]).name.lower()
    p=subprocess.Popen(command,stdin=subprocess.PIPE if win else subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    if win:
        try:p.stdin.write(text[:1500].encode("utf-8"));p.stdin.close()
        except OSError:pass
    return p
