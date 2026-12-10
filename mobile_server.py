"""Explicit LAN pairing for BRAD Mobile. Read-only desktop access; no remote PC actions."""
import argparse
import hashlib
import hmac
import ipaddress
import json
import os
from pathlib import Path
import secrets
import ssl
import subprocess
import threading
import tempfile
from flask import Flask, request, jsonify, send_file
import brad

MAX_FILE=25*1024*1024
MAX_PCM=320000
NETWORKS=[ipaddress.ip_network(n) for n in ("10.0.0.0/8","172.16.0.0/12","192.168.0.0/16")]

def private_ip(value):
    addr=ipaddress.IPv4Address(value)
    if not any(addr in n for n in NETWORKS):
        raise ValueError("Use the PC's private IPv4 Wi-Fi address")
    return str(addr)

def create_app(token):
    app=Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"]=MAX_PCM
    lock=threading.BoundedSemaphore(1)

    @app.before_request
    def authorize():
        # No browser-origin access, CORS or unauthenticated endpoints.
        if request.headers.get("Origin"):
            return jsonify(error="Browser access not supported"),403
        provided=request.headers.get("Authorization","")
        if not hmac.compare_digest(provided,"Bearer "+token):
            return jsonify(error="Pair again on your PC"),401

    @app.after_request
    def secure(response):
        response.headers["Cache-Control"]="no-store"
        response.headers["X-Content-Type-Options"]="nosniff"
        return response

    @app.get("/v1/status")
    def status():
        return jsonify(version=1,model=brad.MODEL,scope="read-only")

    @app.post("/v1/chat")
    def chat():
        data=request.get_json(silent=True)
        if not isinstance(data,dict) or set(data)!={"prompt"}:
            return jsonify(error="Expected prompt"),400
        prompt=data["prompt"]
        if not isinstance(prompt,str) or not prompt.strip() or len(prompt)>4000:
            return jsonify(error="Invalid prompt"),400
        if not lock.acquire(False): return jsonify(error="Local AI busy"),429
        try:
            brad.require_local_model(brad.MODEL)
            system="You are BRAD Mobile, a read-only local AI. Reply in natural English or Roman Hinglish. You cannot operate the PC, browse, access private notes or send messages. Do not claim that you executed actions. Return JSON with a reply string."
            raw=brad.local_chat(brad.MODEL,[{"role":"system","content":system},{"role":"user","content":prompt}])
            reply=json.loads(raw["message"]["content"]).get("reply")
            if not isinstance(reply,str) or not reply.strip() or len(reply)>12000: raise ValueError("Invalid response")
            return jsonify(reply=reply)
        except Exception:
            return jsonify(error="Local AI unavailable. Check Ollama on the PC."),503
        finally: lock.release()

    @app.post("/v1/voice")
    def voice():
        if request.mimetype!="application/octet-stream":
            return jsonify(error="Expected raw mono PCM16, 16 kHz"),415
        pcm=request.get_data()
        if len(pcm)%2 or not 11200<=len(pcm)<=MAX_PCM:
            return jsonify(error="Invalid audio length"),400
        if not lock.acquire(False): return jsonify(error="Local AI busy"),429
        try:
            from sara_voice import transcribe_pcm
            return jsonify(transcript=transcribe_pcm(pcm)[:4000])
        except Exception:
            return jsonify(error="SARA transcription failed. Check PC setup."),503
        finally: lock.release()

    @app.get("/v1/files")
    def files():
        rel=request.args.get("p",".")
        try:
            root=brad.scoped(rel)
            entries=[]
            for item in root.iterdir():
                if len(entries)>=200: break
                try:
                    path=brad.scoped(str(item.relative_to(brad.ROOT)))
                    if item.is_symlink(): continue
                    directory=path.is_dir()
                    if not directory and not path.is_file(): continue
                    size=0 if directory else path.stat().st_size
                    entries.append({"name":item.name,"path":str(item.relative_to(brad.ROOT)),"directory":directory,"size":size,"downloadable":not directory and size<=MAX_FILE})
                except (ValueError,OSError): continue
            return jsonify(path=rel,entries=sorted(entries,key=lambda x:(not x["directory"],x["name"].casefold())))
        except (ValueError,OSError): return jsonify(error="Folder unavailable"),404

    @app.get("/v1/file")
    def download():
        try:
            p=brad.scoped(request.args.get("p",""))
            if not p.is_file(): return jsonify(error="File unavailable"),404
            if p.stat().st_size>MAX_FILE: return jsonify(error="25 MiB limit"),413
            return send_file(p,as_attachment=True,download_name=p.name)
        except (OSError,ValueError): return jsonify(error="File unavailable"),404
    return app

def main():
    parser=argparse.ArgumentParser(description="Start a temporary, paired LAN session")
    parser.add_argument("--ip",required=True,help="PC's private Wi-Fi IPv4 address")
    args=parser.parse_args()
    ip=private_ip(args.ip)
    token=secrets.token_urlsafe(32)
    # Ephemeral TLS identity and session token; new pairing after every restart.
    with tempfile.TemporaryDirectory(prefix="brad-mobile-") as directory:
        cert=Path(directory)/"cert.pem"
        key=Path(directory)/"key.pem"
        subprocess.run(["openssl","req","-x509","-newkey","rsa:2048","-nodes","-sha256","-days","1","-subj","/CN=BRAD Mobile","-addext","subjectAltName=IP:"+ip,"-keyout",str(key),"-out",str(cert)],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        der=ssl.PEM_cert_to_DER_cert(cert.read_text())
        fingerprint=hashlib.sha256(der).hexdigest()
        context=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.minimum_version=ssl.TLSVersion.TLSv1_2
        context.load_cert_chain(cert,key)
        print("\nBRAD Mobile pairing. Share this code only with your own phone on a trusted network.",flush=True)
        print(json.dumps({"v":1,"ip":ip,"pin":fingerprint,"token":token},separators=(",",":")),flush=True)
        print("Read-only shared folder:",brad.ROOT,flush=True)
        print("Session expires on exit or certificate expiry. Ctrl+C to stop.",flush=True)
        create_app(token).run(host=ip,port=8444,ssl_context=context,debug=False,use_reloader=False,threaded=True)

if __name__=="__main__": main()
