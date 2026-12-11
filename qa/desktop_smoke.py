"""Launch the actual Tk UI on a test display; the LLM is a controlled test fixture."""
import sys,time
from pathlib import Path
from unittest.mock import patch
import tkinter as tk
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import brad_desktop

def wait(root,predicate,seconds=8):
    until=time.monotonic()+seconds
    while time.monotonic()<until:
        root.update()
        if predicate():return
        time.sleep(.015)
    raise AssertionError("Desktop UI did not reach expected state")

def main():
    root=tk.Tk()
    try:
        with patch("brad_desktop.Desktop.diagnose"),patch("brad_desktop.brad.execute") as execute:
            ui=brad_desktop.Desktop(root);ui.voice.set(False);ui.auto_routine.set(False)
            ui.entry.insert("1.0","calculator kholo")
            ui.send();wait(root,lambda:not ui.busy)
            assert ui.session.next_action()=={"kind":"open_app","name":"calculator"}
            execute.assert_not_called()
            ui.reject();assert not ui.session.pending
            def stream(prompt,web,history,mode,delta,cancel,status):
                delta("Test ");delta("response.")
                return {"reply":"Test response.","actions":[]}
            with patch("brad_desktop.request",side_effect=stream):
                ui.entry.insert("1.0","What is a GPU?")
                ui.send();wait(root,lambda:not ui.busy)
                assert "Test response." in ui.chat.get("1.0","end")
                assert not ui.session.pending
            ui.route.set("File agent")
            with patch("brad_desktop.messagebox.askyesno",return_value=False),patch("brad_desktop.request") as request:
                ui.entry.insert("1.0","Read my report")
                ui.send()
                request.assert_not_called()
                assert ui.entry.get("1.0","end-1c")=="Read my report"
            ui.entry.delete("1.0","end")
            ui.clear()
            assert "New conversation" in ui.chat.get("1.0","end")
            execute.assert_not_called()
        print("PASS: actual desktop window, command review/discard, chat streaming and clear.")
    finally:
        try:root.destroy()
        except tk.TclError:pass

if __name__=="__main__":main()
