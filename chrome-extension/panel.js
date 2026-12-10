"use strict";
const $=id=>document.getElementById(id);
let port=null, ready=false, pending=null, timer=null, seq=0, attaching=false;
const prompt=$("prompt");
function status(s){$("status").textContent=s;}
function add(who,text){const row=document.createElement("article");row.className="message";const name=document.createElement("div");name.className="who";name.textContent=who;const bubble=document.createElement("div");bubble.className="bubble";bubble.textContent=text;row.append(name,bubble);if(who==="BRAD"){const copy=document.createElement("button");copy.textContent="Copy";copy.addEventListener("click",async()=>{try{await navigator.clipboard.writeText(text);copy.textContent="Copied"}catch{status("Select and copy the reply manually.")}});row.append(copy)}$("chat").append(row);while($("chat").childElementCount>100)$("chat").firstElementChild.remove();$("chat").scrollTop=$("chat").scrollHeight}
function controls(){const busy=!!pending||attaching;$("connection").textContent=ready?"Local connected":"Disconnected";for(const id of ["send","voice","reset","attach","remove"])$(id).disabled=busy||!ready;$("connect").disabled=busy;prompt.readOnly=busy;$("selection").readOnly=busy}
function clearContext(){$("selection").value="";$("context").hidden=true}
function restore(p){if(p?.op==="chat"){prompt.value=p.prompt;if(p.selection){$("selection").value=p.selection;$("context").hidden=false}}}
function detach(){clearTimeout(timer);const old=port;port=null;ready=false;pending=null;if(old)try{old.disconnect()}catch{}controls()}
function fail(text){const p=pending;detach();restore(p);status(text);add("SYSTEM",text)}
function request(op,args={},timeout=240000){if(!port||pending)return;pending={id:++seq,op,...args};controls();status(op==="voice"?"Listening on your PC, then transcribing locally…":op==="chat"?"Thinking locally…":"Checking local host…");timer=setTimeout(()=>fail("Local operation timed out. Reconnect and retry."),timeout);try{port.postMessage(pending)}catch(e){fail(String(e))}}
function connect(){detach();try{const p=chrome.runtime.connectNative("com.brad.local");port=p;p.onMessage.addListener(data=>{if(port===p)receive(data)});p.onDisconnect.addListener(()=>{const error=chrome.runtime.lastError?.message;if(port===p)fail(error||"Local host disconnected.")});request("status",{},10000)}catch(e){fail(String(e))}}
function receive(data){if(!pending||data?.id!==pending.id)return;clearTimeout(timer);const p=pending;pending=null;if(!data.ok){restore(p);if(p.op==="status")ready=false;add("SYSTEM",String(data.error||"Local operation failed."));status("Operation failed");controls();return}if(p.op==="status"){ready=true;status("Ready · "+data.model)}else if(p.op==="chat"){add("BRAD",String(data.reply));status("Processed locally")}else if(p.op==="voice"){prompt.value=String(data.transcript).slice(0,4000);status("Review the transcript before sending")}else if(p.op==="reset"){$("chat").replaceChildren();prompt.value="";clearContext();welcome();status("New local session")}controls();prompt.focus()}
function welcome(){add("BRAD","Namaste! Ask me anything or attach selected text. I run locally on your PC and never read pages automatically.")}
$("form").addEventListener("submit",e=>{e.preventDefault();const text=prompt.value.trim(), selection=$("selection").value.trim();if(!ready||pending||attaching||!text)return;add("YOU",text+(selection?"\n[Selected text attached]":""));prompt.value="";clearContext();request("chat",{prompt:text,selection})});
prompt.addEventListener("keydown",e=>{if(e.key==="Enter"&&!e.shiftKey&&!e.isComposing){e.preventDefault();$("form").requestSubmit()}});
$("attach").addEventListener("click",async()=>{if(!ready||pending||attaching)return;attaching=true;controls();try{const [tab]=await chrome.tabs.query({active:true,currentWindow:true});if(!tab?.id)throw Error();const r=await chrome.scripting.executeScript({target:{tabId:tab.id},func:()=>String(window.getSelection()?.toString()||"").slice(0,8000)});if(!ready)return;const text=r[0]?.result;if(!text?.trim()){status("Select text on the page first.");return}$("selection").value=text;$("context").hidden=false;status("Review the excerpt before sending");if(!prompt.value.trim())prompt.value="Summarize this selected text."}catch{status("Click the BRAD toolbar icon on this tab first. Restricted pages are unsupported.")}finally{attaching=false;controls();prompt.focus()}});
$("remove").addEventListener("click",clearContext);
$("voice").addEventListener("click",()=>{if(ready&&!pending&&(!prompt.value.trim()||confirm("Replace your draft with a transcript?")))request("voice",{},340000)});
$("reset").addEventListener("click",()=>request("reset",{},10000));
$("connect").addEventListener("click",connect);
$("help").addEventListener("click",()=>{$("instructions").hidden=!$("instructions").hidden});
$("install").textContent="bash install-chrome.sh "+chrome.runtime.id;
welcome();controls();connect();
