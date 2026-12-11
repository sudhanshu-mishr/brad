"""Small fallback editor, with explicit Save As and unsaved-change protection."""
import sys,tkinter as tk
from tkinter import filedialog,messagebox
from pathlib import Path
def main():
    initial=sys.stdin.buffer.read(16001).decode("utf-8",errors="replace")[:4000]
    root=tk.Tk();root.title("BRAD · Text editor");root.geometry("780x540");root.configure(bg="#101010")
    text=tk.Text(root,wrap="word",bg="#171717",fg="#eeeeee",insertbackground="white",font=("TkDefaultFont",12),undo=True,padx=14,pady=14)
    def save():
        name=filedialog.asksaveasfilename(defaultextension=".txt",filetypes=[("Text","*.txt"),("All files","*")])
        if name:
            try:Path(name).write_text(text.get("1.0","end-1c"),encoding="utf-8");text.edit_modified(False);root.title("BRAD · "+Path(name).name)
            except OSError as e:messagebox.showerror("Save failed",str(e))
    def close():
        if not text.edit_modified() or messagebox.askyesno("Close editor?","Discard unsaved changes?"):root.destroy()
    tk.Button(root,text="Save as…",command=save).pack(anchor="e",padx=12,pady=8)
    text.pack(fill="both",expand=True,padx=12,pady=(0,12));text.insert("1.0",initial);text.edit_modified(bool(initial));text.focus_set()
    root.protocol("WM_DELETE_WINDOW",close)
    def present():
        root.deiconify();root.lift()
        try:
            root.attributes("-topmost",True);text.focus_force()
            root.after(400,lambda:root.attributes("-topmost",False))
        except tk.TclError:pass
    root.after_idle(present);root.mainloop()
if __name__=="__main__":main()
