"""BRAD native Linux desktop. No web server or remote frontend."""
import json
import queue
import shutil
import subprocess
import threading
import tkinter as tk
from pathlib import Path
from tkinter import ttk, messagebox, filedialog, simpledialog
from platform_runtime import start_speech
from neural_voice import ready as neural_ready
from fast_commands import quick_plan,auto_actions
from local_runtime import WEB_ACTIONS
from local_studio import inspect_image,local_video_trim,image_generate,whatsapp_url,available_modules
import webbrowser
import brad
from desktop_session import DesktopSession
from sara_voice import listen, require_setup
from sara_worker import close_worker
from performance import request, reviewed_batch, model_status, release_owned, benchmark
from local_runtime import warm_model
from voice_stream import VoiceStream

BG="#080808"
PANEL="#171717"
TEXT="#eeeeee"
MUTED="#a0a0a0"
ACCENT="#f5f5f5"

class Desktop:
    def __init__(self,root):
        self.root=root
        self.session=DesktopSession()
        self.events=queue.Queue()
        self.busy=False
        self.closing=False
        self.displayed=None
        self.last_prompt=None
        self.speech=None
        self.voice_stream=None
        self.cancel_event=None
        self.live=False
        self.route=tk.StringVar(value="Auto")
        self.web=tk.BooleanVar(value=False)
        self.voice=tk.BooleanVar(value=False)
        self.auto_routine=tk.BooleanVar(value=True)
        self.state=tk.StringVar(value="Starting local checks…")
        self.mode=tk.StringVar(value="LOCAL ONLY")
        root.title("BRAD — Personal intelligence")
        root.geometry("1000x720")
        root.minsize(760,540)
        root.configure(bg=BG)
        root.protocol("WM_DELETE_WINDOW",self.close)
        style=ttk.Style(root)
        style.theme_use("clam")
        style.configure("TButton",background=PANEL,foreground=TEXT,padding=(11,9),font=("DejaVu Sans",10))
        style.map("TButton",background=[("active","#303030")],foreground=[("disabled","#777777")])
        style.configure("TCheckbutton",background=BG,foreground=TEXT,padding=6)
        style.map("TCheckbutton",background=[("active",BG)])
        header=tk.Frame(root,bg=BG)
        header.pack(fill="x",padx=24,pady=(20,12))
        self.signal=tk.Canvas(header,width=42,height=42,bg=BG,highlightthickness=0)
        self.signal.pack(side="left",padx=(0,10))
        self.signal.create_oval(3,3,39,39,outline="#444444",width=1)
        self.signal.create_oval(9,9,33,33,fill="#202020",outline=ACCENT,width=1)
        self.signal.create_line(12,21,17,21,19,15,23,28,26,18,30,21,fill=ACCENT,width=2)
        tk.Label(header,text="BRAD",font=("DejaVu Sans",25,"bold"),fg=ACCENT,bg=BG).pack(side="left")
        tk.Label(header,textvariable=self.mode,font=("DejaVu Sans",10,"bold"),fg=ACCENT,bg=BG).pack(side="right")
        tk.Label(root,text="PERSONAL INTELLIGENCE   /   SARA HINGLISH   /   ON-DEVICE",fg=MUTED,bg=BG,font=("DejaVu Sans",10)).pack(anchor="w",padx=26)
        bar=tk.Frame(root,bg=BG)
        bar.pack(fill="x",padx=20,pady=8)
        self.check=ttk.Button(bar,text="Check system",command=self.diagnose)
        self.check.pack(side="left",padx=3)
        self.clear_button=ttk.Button(bar,text="New chat",command=self.clear)
        self.clear_button.pack(side="left",padx=3)
        self.tools_button=ttk.Button(bar,text="Tools",command=self.tools)
        self.tools_button.pack(side="left",padx=3)
        self.web_button=ttk.Checkbutton(bar,text="Allow websites",variable=self.web,command=self.toggle_web)
        self.web_button.pack(side="left",padx=8)
        ttk.Checkbutton(bar,text="Neural voice",variable=self.voice,command=self.toggle_speech).pack(side="right")
        ttk.Checkbutton(bar,text="Auto simple commands",variable=self.auto_routine).pack(side="right")
        chat_frame=tk.Frame(root,bg=PANEL)
        chat_frame.pack(fill="both",expand=True,padx=24,pady=(0,12))
        scroll=ttk.Scrollbar(chat_frame)
        scroll.pack(side="right",fill="y")
        self.chat=tk.Text(chat_frame,wrap="word",bg=PANEL,fg=TEXT,insertbackground=TEXT,relief="flat",padx=16,pady=14,font=("DejaVu Sans",11),yscrollcommand=scroll.set,state="disabled")
        self.chat.pack(fill="both",expand=True)
        scroll.configure(command=self.chat.yview)
        for tag,color in [("BRAD",ACCENT),("YOU","#b9d1ff"),("SYSTEM",MUTED),("ACTION","#ffd89c")]:
            self.chat.tag_configure(tag,foreground=color,font=("DejaVu Sans",10,"bold"))
        action=tk.Frame(root,bg=BG)
        action.pack(fill="x",padx=24,pady=(0,8))
        self.action_label=tk.Label(action,text="No pending actions",bg=BG,fg=MUTED,anchor="w")
        self.action_label.pack(fill="x",anchor="w")
        approval_bar=tk.Frame(action,bg=BG);approval_bar.pack(fill="x")
        self.approve_button=ttk.Button(approval_bar,text="Approve action",command=self.approve)
        self.approve_button.pack(side="right",padx=3)
        self.batch_button=ttk.Button(approval_bar,text="Run reviewed routine",command=self.batch)
        self.batch_button.pack(side="right",padx=3)
        self.reject_button=ttk.Button(approval_bar,text="Discard actions",command=self.reject)
        self.reject_button.pack(side="right",padx=3)
        entry_frame=tk.Frame(root,bg=BG)
        entry_frame.pack(fill="x",padx=24,pady=(0,8))
        self.entry=tk.Text(entry_frame,height=3,wrap="word",font=("DejaVu Sans",11),bg=PANEL,fg=TEXT,insertbackground=TEXT,padx=10,pady=8,relief="flat")
        self.entry.pack(fill="x",expand=True)
        composer=tk.Frame(entry_frame,bg=BG);composer.pack(fill="x",pady=(6,0))
        self.entry.bind("<Control-Return>",self.send_key)
        self.entry.bind("<Return>",self.enter_key)
        self.mic_button=ttk.Button(composer,text="Mic · auto send",command=self.record)
        self.mic_button.pack(side="left",padx=(8,4))
        style.configure("Primary.TButton",background=ACCENT,foreground=BG,padding=(14,9))
        style.map("Primary.TButton",background=[("active","#dddddd"),("disabled","#444444")],foreground=[("disabled","#aaaaaa")])
        self.send_button=ttk.Button(composer,text="Send",style="Primary.TButton",command=self.send)
        self.send_button.pack(side="left",padx=4)
        self.stop_button=ttk.Button(composer,text="Stop",command=self.stop_generation)
        self.stop_button.pack(side="left",padx=4)
        self.route_box=ttk.Combobox(composer,textvariable=self.route,values=("Auto","Fast chat","Deep chat","Agent","File agent"),state="readonly",width=11)
        self.route_box.pack(side="left",padx=4)
        self.progress=ttk.Progressbar(root,mode="indeterminate")
        self.progress.pack(fill="x",padx=24,pady=(0,6))
        tk.Label(root,textvariable=self.state,bg=BG,fg=MUTED,anchor="w",wraplength=860,justify="left").pack(fill="x",padx=24,pady=(0,16))
        root.bind("<Control-m>",lambda event:self.record())
        self.entry.focus_set()
        self.append("BRAD","Namaste! Speak in Hinglish or type your request. I run locally. Mic submits automatically after silence. Simple commands run directly; other actions require review. Neural voice is optional and off.")
        self.root.after(70,self.poll)
        self.diagnose()

    def append(self,who,text):
        self.chat.configure(state="normal")
        self.chat.insert("end",who+"\n",who)
        self.chat.insert("end",str(text)+"\n\n")
        self.chat.see("end")
        self.chat.configure(state="disabled")

    def buttons(self):
        waiting=bool(self.session.pending)
        for button in (self.send_button,self.mic_button,self.clear_button,self.check,self.web_button,self.tools_button):
            button.configure(state="disabled" if self.busy or waiting else "normal")
        self.route_box.configure(state="disabled" if self.busy or waiting else "readonly")
        self.batch_button.configure(state="normal" if waiting and not self.busy and self.routine_only() else "disabled")
        self.stop_button.configure(state="normal" if self.cancel_event is not None or self.speech is not None or self.voice_stream is not None else "disabled")
        for button in (self.approve_button,self.reject_button):
            button.configure(state="normal" if waiting and not self.busy else "disabled")

    def run(self,kind,fn,status):
        if self.busy or self.closing: return
        self.busy=True
        self.progress.start(18)
        self.state.set(status)
        self.buttons()
        def work():
            try: self.events.put((kind,True,fn()))
            except Exception as exc: self.events.put((kind,False,str(exc)[:1600]))
        threading.Thread(target=work,daemon=True).start()

    def poll(self):
        if self.closing: return
        try:
            while True:
                kind,ok,value=self.events.get_nowait()
                if kind=="progress":
                    if self.cancel_event is None or not self.cancel_event.is_set():self.state.set(value)
                    continue
                if kind=="delta":
                    # Coalesce queued token chunks in one UI update without reordering events.
                    chunks=[value]
                    following=None
                    for _ in range(63):
                        try: event=self.events.get_nowait()
                        except queue.Empty: break
                        if event[0]=="delta":chunks.append(event[2])
                        else:following=event;break
                    if self.cancel_event is not None and not self.cancel_event.is_set():
                        self.delta("".join(chunks))
                    if following is None:continue
                    kind,ok,value=following
                    if kind=="progress":
                        if self.cancel_event is None or not self.cancel_event.is_set():self.state.set(value)
                        continue
                cancelled=kind in {"plan","record"} and self.cancel_event is not None and self.cancel_event.is_set()
                if kind in {"plan","record"}:self.cancel_event=None
                if cancelled:ok=False;value="Generation stopped. No actions executed."
                if kind=="plan" and not ok:
                    if self.live:
                        self.chat.configure(state="normal");self.chat.insert("end","\n[Stopped]" if cancelled else "\n[Incomplete response]");self.chat.configure(state="disabled")
                    self.end_live()
                    self.stop_speech()
                self.busy=False
                self.progress.stop()
                self.progress.configure(value=0)
                self.state.set("Ready • All inference is local")
                if not ok:
                    self.append("SYSTEM",value)
                    self.state.set("Operation failed — see details above")
                    if kind=="action": self.session.discard()
                    if kind=="plan" and self.last_prompt and not self.entry.get("1.0","end-1c").strip():
                        self.entry.insert("1.0",self.last_prompt)
                        self.entry.focus_set()
                    self.last_prompt=None
                elif kind=="health":
                    self.append("SYSTEM",value)
                    self.state.set("System check complete")
                elif kind=="record":
                    self.state.set("Speech recognized · auto submitting")
                    if isinstance(value,str) and value.strip():
                        self.entry.delete("1.0","end")
                        self.entry.insert("1.0",value.strip())
                        self.send()
                    else:self.append("SYSTEM","No speech recognized. Nothing submitted.")
                    self.buttons()
                    continue
                elif kind=="plan":
                    prompt,plan=value
                    self.last_prompt=None
                    streamed=self.live
                    rejected=self.session.accept(prompt,plan)
                    if streamed:
                        self.end_live()
                        if self.voice_stream is not None:self.voice_stream.finish()
                    elif rejected:self.append("SYSTEM","Action plan rejected. Nothing ran.")
                    elif plan["actions"]:self.append("BRAD","Command recognized. Running…" if self.auto_routine.get() and auto_actions(prompt,list(self.session.pending)) else "Action ready for review.")
                    else:self.append("BRAD",plan["reply"] or "(No text reply)")
                    self.entry.focus_set()
                    for reason in rejected:self.append("SYSTEM","Blocked action: "+reason)
                    if self.voice.get() and not streamed and not plan["actions"] and not rejected:self.say(plan["reply"])
                    stats=plan.get("metrics",{})
                    if stats:
                        self.state.set(f'{stats.get("model")} · {stats.get("wall_ms",0):.1f} ms total · {stats.get("tokens_per_second","—")} tok/s')
                elif kind=="action":
                    self.append("ACTION",value);self.session.receipt(value)
                    self.state.set("Action result received")
                elif kind=="studio":
                    self.append("BRAD",value)
                elif kind=="voice_setup":
                    self.voice.set(True);self.append("SYSTEM",value);self.state.set("Local neural voice ready")
                self.show_action()
                self.buttons()
                if ok and kind=="plan" and self.auto_routine.get(): self.batch(auto=True)
        except queue.Empty: pass
        self.root.after(70,self.poll)

    def show_action(self):
        action=self.session.next_action()
        if action and action!=self.displayed:
            self.append("ACTION",json.dumps(action,ensure_ascii=False,indent=2))
        self.displayed=action
        self.action_label.configure(text=(str(len(self.session.pending))+" awaiting approval · "+action["kind"]) if action else "No pending actions")

    def enter_key(self,event):
        # Shift+Enter remains a newline.
        if event.state & 1: return None
        self.send()
        return "break"

    def send_key(self,event):
        self.send()
        return "break"

    def send(self):
        if self.busy or self.session.pending: return
        prompt=self.entry.get("1.0","end-1c").strip()
        if not prompt: return
        if len(prompt)>4000:
            self.state.set("Request exceeds 4000 characters")
            return
        route=self.route.get()
        if route=="File agent" and not messagebox.askyesno("Local file agent","Allow BRAD to search and read visible files within your shared folder for this request?\n\n"+str(brad.ROOT)+"\n\nNo file writes, app launches or network actions."):return
        exact=quick_plan(prompt) if route in {"Auto","Agent"} else None
        if exact and any(a["kind"] in WEB_ACTIONS for a in exact["actions"]) and not self.session.allow_web:
            if not messagebox.askyesno("Open website?","This command opens an external website. Allow website actions for this session?"):
                self.state.set("Website request cancelled");return
            self.web.set(True);self.session.set_web(True);self.mode.set("WEB OPT-IN")
        self.stop_speech()
        self.last_prompt=prompt
        self.entry.delete("1.0","end")
        self.append("YOU",prompt)
        context=self.session.context()
        web=self.session.allow_web
        self.cancel_event=threading.Event()
        cancel=self.cancel_event
        self.run("plan",lambda:(prompt,request(prompt,web,context,route,lambda chunk:self.events.put(("delta",True,chunk)),cancel,lambda msg:self.events.put(("progress",True,msg)))),"Thinking locally…")

    def delta(self,text):
        self.chat.configure(state="normal")
        if not self.live:
            self.chat.insert("end","BRAD\n","BRAD")
            self.live=True
            if self.voice.get():self.voice_stream=VoiceStream()
        self.chat.insert("end",text)
        self.chat.see("end");self.chat.configure(state="disabled")
        if self.voice.get() and self.voice_stream is not None:self.voice_stream.feed(text)

    def end_live(self):
        if self.live:
            self.chat.configure(state="normal");self.chat.insert("end","\n\n");self.chat.configure(state="disabled")
        self.live=False

    def stop_generation(self):
        if self.cancel_event is not None:
            self.cancel_event.set();self.state.set("Stopping local generation…")
        self.stop_speech();self.buttons()

    def record(self):
        if self.busy or self.session.pending: return
        if self.entry.get("1.0","end-1c").strip() and not messagebox.askyesno("Replace draft?","Replace the current draft with a new voice recording?"): return
        self.stop_speech()
        def status(message): self.events.put(("progress",True,message))
        self.cancel_event=threading.Event();cancel=self.cancel_event
        self.run("record",lambda:listen(status=status,cancel=cancel),"Preparing microphone…")

    def tools(self):
        if self.busy or self.session.pending:return
        menu=tk.Menu(self.root,tearoff=False)
        for label,fn in [("Model and device status",lambda:self.run("studio",available_modules,"Checking local modules…")),
                         ("Resident models / accelerator memory",lambda:self.run("studio",model_status,"Checking resident models…")),
                         ("Warm local model",lambda:self.run("studio",lambda:(warm_model(brad.MODEL),"Model warmup acknowledged")[1],"Loading local model…")),
                         ("Release AI memory",self.release_memory),
                         ("Benchmark local inference",lambda:self.run("studio",lambda:json.dumps(benchmark(brad.MODEL),indent=2),"Measuring two local responses…")),
                         ("Analyze an image",self.vision),("Trim a video",self.trim),("Generate image (optional)",self.generate_image),
                         ("Install / test neural voice",self.voice_setup),("WhatsApp draft",self.whatsapp),("Browser setup",self.chrome_setup),("Mobile pairing",self.mobile_setup)]:
            menu.add_command(label=label,command=fn)
        menu.tk_popup(self.tools_button.winfo_rootx(),self.tools_button.winfo_rooty()+self.tools_button.winfo_height())

    def release_memory(self):
        if self.busy or not messagebox.askyesno("Release local AI memory","Unload BRAD models from the local engine and stop the idle SARA worker? Model files stay installed."):return
        self.stop_speech()
        self.run("studio",lambda:(close_worker(),release_owned(brad.MODEL))[1],"Releasing model memory…")

    def vision(self):
        if self.busy:return
        path=filedialog.askopenfilename(filetypes=[("Images","*.png *.jpg *.jpeg *.webp")])
        if not path:return
        q=simpledialog.askstring("Local vision","What should BRAD explain about this image?",initialvalue="Describe this image")
        if q:self.run("studio",lambda:inspect_image(path,q),"Analyzing selected image on this device…")

    def trim(self):
        if self.busy:return
        path=filedialog.askopenfilename(filetypes=[("Videos","*.mp4 *.mov *.mkv *.webm")])
        if not path:return
        start=simpledialog.askfloat("Trim video","Start in seconds",minvalue=0)
        if start is None:return
        duration=simpledialog.askfloat("Trim video","Duration in seconds (max 600)",minvalue=0.1,maxvalue=600)
        if duration is not None:self.run("studio",lambda:local_video_trim(path,start,duration,brad.ROOT),"Editing video locally…")

    def generate_image(self):
        if self.busy:return
        if not messagebox.askyesno("Optional local image generation","Requires a compatible sd-cli and trusted SD 1.5 model file, installed separately. CPU generation can be slow. Continue?"):return
        path=filedialog.askopenfilename(filetypes=[("Model weights","*.safetensors *.gguf")])
        if not path:return
        prompt=simpledialog.askstring("Image generation","Describe the image")
        if prompt:self.run("studio",lambda:image_generate(path,prompt,brad.ROOT),"Generating locally; large models may take time…")

    def whatsapp(self):
        if self.busy or not self.session.allow_web:
            messagebox.showinfo("WhatsApp","Enable web actions first. Delivery requires internet.");return
        number=simpledialog.askstring("Recipient","International phone number, with country code")
        if not number:return
        text=simpledialog.askstring("Message","Draft text")
        if not text:return
        try:url=whatsapp_url(number,text)
        except ValueError as exc:messagebox.showerror("Invalid draft",str(exc));return
        if messagebox.askyesno("Review WhatsApp draft",number+"\n\n"+text+"\n\nOpen this chat? You still press Send."):
            self.run("studio",lambda:brad.execute({"kind":"open_url","url":url},True),"Opening WhatsApp draft…")

    def mobile_setup(self):
        from device_pairing import PairingWindow
        PairingWindow(self.root)

    def chrome_setup(self):
        from install_chrome import register_all,browser_configs
        from platform_runtime import launch_app
        folder=Path(__file__).resolve().parent/"chrome-extension"
        dialog=tk.Toplevel(self.root);dialog.title("Connect browser");dialog.geometry("600x380")
        ttk.Label(dialog,text="Connect your browser",font=("TkDefaultFont",17)).pack(pady=12)
        ttk.Label(dialog,text="1. Open extensions, enable Developer mode, choose Load unpacked.\n2. Select the folder below.\n3. Copy its extension ID here and click Connect.",justify="left").pack(padx=12)
        path=ttk.Entry(dialog);path.insert(0,str(folder));path.pack(fill="x",padx=16,pady=8)
        path.configure(state="readonly")
        browser=tk.StringVar(value="brave")
        ttk.Combobox(dialog,textvariable=browser,values=tuple(browser_configs()),state="readonly").pack(pady=5)
        def open_settings():
            try:launch_app(browser.get(),brad.ROOT,browser.get()+"://extensions")
            except Exception as exc:messagebox.showerror("Browser unavailable",str(exc),parent=dialog)
        ttk.Button(dialog,text="Open browser extensions",command=open_settings).pack(pady=5)
        entry=ttk.Entry(dialog);entry.pack(fill="x",padx=16,pady=8)
        def connect():
            try:
                paths=register_all(entry.get().strip())
                if not paths:raise RuntimeError("No supported browser profiles found. Open your browser first.")
                messagebox.showinfo("Connected","Registered "+str(len(paths))+" browser profiles. Open BRAD extension and click Connect PC.",parent=dialog)
                dialog.destroy()
            except Exception as exc:messagebox.showerror("Connection failed",str(exc),parent=dialog)
        ttk.Button(dialog,text="Connect installed browsers",command=connect).pack(pady=8)
        ttk.Label(dialog,text="Firefox and Safari extensions require separate adapters.").pack(pady=5)

    def diagnose(self):
        if self.busy or self.session.pending: return
        def checks():
            output=[]
            for name,fn in [("Local LLM",lambda:brad.require_local_model(brad.MODEL)),("SARA assets",require_setup)]:
                try: fn(); output.append(name+": ready")
                except Exception as exc: output.append(name+": "+str(exc))
            output.append("Neural speech: "+("installed" if neural_ready() else "Tools → Install / test neural voice"))
            output.append("Selected model: "+brad.MODEL)
            output.append("Shared folder: "+str(brad.ROOT))
            return "\n".join(output)
        self.run("health",checks,"Checking local dependencies…")

    def toggle_web(self):
        requested=self.web.get()
        if requested and not messagebox.askyesno("Enable websites?","External websites may receive your queries. AI inference remains local. Allow website actions for this session?"):
            requested=False
        self.web.set(requested)
        self.session.set_web(requested)
        self.mode.set("WEB OPT-IN" if requested else "LOCAL ONLY")
        self.show_action()
        self.buttons()

    def routine_only(self):
        # Auto mode is limited to exact user-authored shortcut requests, not arbitrary model plans.
        from fast_commands import quick_plan
        pending=list(self.session.pending)
        return bool(pending) and all(a["kind"] in {"list_files","find_files","system_status","read_file","open_app"} and a.get("name")!="terminal" for a in pending)

    def batch(self,auto=False):
        if self.busy:return
        actions=list(self.session.pending)
        from fast_commands import quick_plan
        if auto:
            history=self.session.context()
            user=next((x["text"] for x in reversed(history) if x["role"]=="user"),"")
            if not auto_actions(user,actions):return
        elif not self.routine_only() or not messagebox.askyesno("Run routine tasks",json.dumps(actions,ensure_ascii=False,indent=2)):
            return
        approved=[self.session.approve(a) for a in actions]
        self.displayed=None
        web=self.session.allow_web
        if auto:self.run("action",lambda:"\n".join(brad.execute(a,web) for a in approved),"Running requested command…")
        else:self.run("action",lambda:reviewed_batch(approved,brad.execute,False),"Running reviewed routine…")

    def approve(self):
        if self.busy or not self.displayed: return
        try: action=self.session.approve(self.displayed)
        except (ValueError,PermissionError) as exc:
            self.append("SYSTEM",str(exc)); self.reject(); return
        self.displayed=None
        if action["kind"] in {"type_text","ai_prompt"}:
            self.root.clipboard_clear()
            self.root.clipboard_append(action["text"])
            self.append("SYSTEM","Draft copied to clipboard. Paste it yourself into the intended field; nothing is sent automatically.")
            if action["kind"]=="ai_prompt":
                self.run("action",lambda:brad.execute({"kind":"open_url","url":"https://chatgpt.com/"},self.session.allow_web),"Opening external AI website…")
            else:
                self.show_action(); self.buttons()
            return
        web=self.session.allow_web
        self.run("action",lambda:brad.execute(action,web),"Executing approved action…")

    def reject(self):
        self.session.discard()
        self.append("SYSTEM","Remaining proposed actions discarded.")
        self.show_action()
        self.buttons()

    def say(self,text):
        self.stop_speech()
        if text.strip():
            try: self.speech=start_speech(text)
            except OSError: self.append("SYSTEM","Speech output unavailable.")

    def stop_speech(self):
        if self.voice_stream is not None:
            self.voice_stream.stop();self.voice_stream=None
        if self.speech is not None:
            if self.speech.poll() is None: self.speech.terminate()
            self.speech=None

    def voice_setup(self):
        if self.busy or self.session.pending:return
        if not messagebox.askyesno("Install offline neural voice?","Download Piper and a 63 MB English voice once. Dependencies add more storage. No prompts leave this device. Install and play a test sample?"):return
        from setup_voice import install
        self.run("voice_setup",lambda:install(status=lambda msg:self.events.put(("progress",True,msg)),play=True),"Setting up neural voice…")

    def toggle_speech(self):
        if self.voice.get() and not neural_ready():
            self.voice.set(False);self.voice_setup()
        if not self.voice.get(): self.stop_speech()

    def clear(self):
        if self.busy or self.session.pending: return
        self.stop_speech()
        self.session.clear()
        self.chat.configure(state="normal")
        self.chat.delete("1.0","end")
        self.chat.configure(state="disabled")
        self.append("BRAD","New conversation. Explicitly saved memory remains on this device.")

    def close(self):
        if self.busy and not messagebox.askyesno("Quit BRAD?","A local task is in progress. Close anyway?"): return
        self.closing=True
        if self.cancel_event is not None:self.cancel_event.set()
        self.stop_speech()
        close_worker()
        self.root.destroy()

def main():
    root=tk.Tk()
    Desktop(root)
    root.mainloop()

if __name__=="__main__":
    main()
