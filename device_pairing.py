"""Explicit desktop-managed private LAN pairing, no public listeners."""
import sys,subprocess,threading,queue,ipaddress,socket,json,tkinter as tk
from tkinter import ttk,messagebox
from pathlib import Path

def addresses():
    found=set()
    try:
        for row in socket.getaddrinfo(socket.gethostname(),None,socket.AF_INET):
            found.add(row[4][0])
    except OSError:pass
    try:
        with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as s:
            # Route lookup only; UDP connect does not transmit data.
            s.connect(("192.0.2.1",9));found.add(s.getsockname()[0])
    except OSError:pass
    nets=[ipaddress.ip_network(n) for n in ("10.0.0.0/8","172.16.0.0/12","192.168.0.0/16")]
    return sorted(a for a in found if any(ipaddress.ip_address(a) in n for n in nets))

class PairingWindow:
    def __init__(self,root):
        self.root=root;self.window=tk.Toplevel(root);self.window.title("Connect mobile");self.window.geometry("560x400")
        self.proc=None;self.events=queue.Queue();self.closed=False
        ttk.Label(self.window,text="Connect your phone",font=("TkDefaultFont",17)).pack(pady=12)
        ttk.Label(self.window,text="Use the same trusted Wi-Fi on both devices. Select your PC address.",wraplength=490).pack()
        ips=addresses();self.ip=tk.StringVar(value=ips[0] if ips else "")
        ttk.Combobox(self.window,textvariable=self.ip,values=ips).pack(pady=8)
        self.button=ttk.Button(self.window,text="Start secure pairing",command=self.start);self.button.pack()
        self.status=tk.StringVar(value="Not connected")
        ttk.Label(self.window,textvariable=self.status,wraplength=500).pack(pady=10)
        self.code=tk.Text(self.window,height=5,wrap="char");self.code.pack(fill="x",padx=16)
        self.code.configure(state="disabled")
        ttk.Button(self.window,text="Copy pairing code",command=self.copy).pack(pady=6)
        ttk.Button(self.window,text="Stop / revoke pairing",command=self.close).pack()
        self.window.protocol("WM_DELETE_WINDOW",self.close);self.window.after(100,self.poll)
    def start(self):
        if self.proc:return
        try:
            from mobile_server import private_ip
            ip=private_ip(self.ip.get().strip())
            self.proc=subprocess.Popen([sys.executable,str(Path(__file__).with_name("mobile_server.py")),"--ip",ip],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
            self.button.configure(state="disabled");self.status.set("Starting encrypted local service…")
            def read():
                for line in self.proc.stdout:self.events.put(line.strip())
                self.events.put(None)
            threading.Thread(target=read,daemon=True).start()
        except Exception as e:self.status.set(str(e))
    def poll(self):
        if self.closed:return
        try:
            while True:
                line=self.events.get_nowait()
                if line is None:self.status.set("Pairing service stopped");self.proc=None;self.button.configure(state="normal");continue
                try:
                    data=json.loads(line)
                    if set(data)=={"v","ip","pin","token"}:
                        self.code.configure(state="normal");self.code.delete("1.0","end");self.code.insert("1.0",line);self.code.configure(state="disabled")
                        self.status.set("Paste this private code in Mobile → Tools → Devices. Keep this window open.")
                except (ValueError,TypeError):pass
        except queue.Empty:pass
        self.window.after(100,self.poll)
    def copy(self):
        value=self.code.get("1.0","end-1c").strip()
        if value:self.root.clipboard_clear();self.root.clipboard_append(value)
    def close(self):
        self.closed=True
        if self.proc and self.proc.poll() is None:self.proc.terminate()
        self.window.destroy()
