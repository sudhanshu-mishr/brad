"""Read-only mobile companion. HTTPS required; no remote desktop actions."""
import os, secrets, hmac
import threading
from flask import Flask, request, abort, render_template_string, send_file
from brad import scoped, ROOT, plan
app=Flask(__name__)
app.config['MAX_CONTENT_LENGTH']=16384
CHAT_LOCK=threading.BoundedSemaphore(1)
TOKEN=os.environ.get('BRAD_TOKEN') or secrets.token_urlsafe(32)
PAGE="""<!doctype html><meta name=viewport content="width=device-width,initial-scale=1"><title>BRAD Companion</title><style>body{background:#10151e;color:#e4f5ff;font:17px system-ui;padding:24px;max-width:640px;margin:auto}a{color:#80dfff}input,button{padding:12px;margin:6px 0;max-width:95%}li{padding:9px;overflow-wrap:anywhere}</style><h1>BRAD / COMPANION</h1><p>Private local network · read-only</p><form method=post action="/chat"><input name=q placeholder="Ask BRAD"><button>Ask</button></form><pre style="white-space:pre-wrap">{{reply}}</pre><h2>Files</h2><ul>{% for name,path,isdir in items %}<li><a href="{{url_for('index' if isdir else 'download',p=path)}}">{{name}}{{' /' if isdir else ''}}</a></li>{% endfor %}</ul>"""
@app.before_request
def auth():
    a=request.authorization
    if not a or a.username!='brad' or not hmac.compare_digest(a.password or '',TOKEN):
        return ('Authentication required',401,{'WWW-Authenticate':'Basic realm="BRAD"'})
    if request.method=='POST' and request.headers.get('Origin') != request.host_url.rstrip('/'):
        abort(403)
@app.after_request
def headers(r):
    r.headers['Cache-Control']='no-store'
    r.headers['X-Content-Type-Options']='nosniff'
    r.headers['Content-Security-Policy']="default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; frame-ancestors 'none'"
    return r
@app.get('/')
def index():
    try:
        p=scoped(request.args.get('p','.'))
        items=[(x.name,str(x.relative_to(ROOT)),x.is_dir()) for x in sorted(p.iterdir()) if not x.name.startswith('.') and x.resolve().is_relative_to(ROOT)][:200]
        return render_template_string(PAGE,items=items,reply='')
    except (ValueError,OSError): abort(404)
@app.get('/download')
def download():
    try:
        p=scoped(request.args.get('p',''))
        if not p.is_file(): abort(404)
        return send_file(p,as_attachment=True)
    except (ValueError,OSError): abort(404)
@app.post('/chat')
def chat():
    q=request.form.get('q','').strip()
    if not q or len(q)>4000: abort(400)
    if not CHAT_LOCK.acquire(blocking=False): return ('Local assistant is busy. Try again.',429)
    try:
        reply=plan(q)['reply']
    except Exception:
        reply='Local AI unavailable.'
    finally:
        CHAT_LOCK.release()
    return render_template_string(PAGE,items=[],reply=reply)
if __name__=='__main__':
    cert=os.environ.get('BRAD_CERT')
    key=os.environ.get('BRAD_KEY')
    if not cert or not key: raise SystemExit('Set BRAD_CERT and BRAD_KEY for HTTPS.')
    print('Username: brad | Password:',TOKEN,flush=True)
    app.run(host=os.environ.get('BRAD_BIND','127.0.0.1'),port=8443,ssl_context=(cert,key),debug=False)
