"use strict";
(() => {
  let stopped=false, recognition=null, snapshot=null;
  const ui=$("agent-actions");
  function resetActions(){ui.replaceChildren();ui.hidden=true;snapshot=null;}
  function busy(value){agentBusy=value;controls();}
  async function runSteps(text,steps){
    stopped=false;busy(true);resetActions();add("YOU",text);
    try{
      for(let i=0;i<steps.length;i++){
        if(stopped)break;
        status("Browser task "+(i+1)+"/"+steps.length);
        const result=await BradBrowser.execute(steps[i]);
        add("BRAD",result);
      }
      status(stopped?"Task stopped":"Browser task finished");
    }catch(e){add("SYSTEM",String(e.message||e));status("Task stopped");}
    finally{busy(false);}
  }
  async function inspect(){
    stopped=false;busy(true);resetActions();
    try{
      const data=await BradBrowser.inspect();
      if(stopped)return;
      snapshot=data;
      const title=document.createElement("p");title.textContent=data.snapshot.title+" — "+data.snapshot.origin;
      ui.append(title);
      for(const item of data.snapshot.items.filter(x=>x.label)){
        const line=document.createElement("div");
        const label=document.createElement("span");label.textContent=item.label+" ";
        const button=document.createElement("button");button.textContent=item.tag==="input"||item.tag==="textarea"?"Fill":"Click";
        button.addEventListener("click",async()=>{
          if(agentBusy||!snapshot)return;
          const kind=button.textContent==="Fill"?"fill":"click";
          let text;
          if(kind==="fill"){text=window.prompt("Text to fill (do not enter passwords or payment details)");if(!text||text.length>4000)return;}
          busy(true);
          try{add("BRAD",await BradBrowser.apply(snapshot,{kind,id:item.id,text}));}
          catch(e){add("SYSTEM",String(e.message||e));}
          finally{resetActions();busy(false);}
        });
        line.append(label,button);ui.append(line);
      }
      ui.hidden=false;status("Page inspected. Choose a control or ask local AI to propose one.");
      if(ready){const button=document.createElement("button");button.textContent="Plan one page action";button.addEventListener("click",()=>{
        const goal=$("prompt").value.trim();if(!goal||pending||agentBusy||!snapshot)return;
        request("agent",{prompt:goal,selection:JSON.stringify(snapshot.snapshot).slice(0,8000)});
      });ui.prepend(button);}
    }catch(e){status("Page access unavailable. Click the extension toolbar icon on this tab and retry.");}
    finally{busy(false);}
  }
  function showPlan(data){
    if(!snapshot||stopped)return;
    const a=data.action;
    if(!a){add("BRAD",String(data.reply));return;}
    const target=snapshot.snapshot.items.find(x=>x.id===a.id);
    if(!target||!["click","fill"].includes(a.kind)||a.kind==="fill"&&(typeof a.text!=="string"||a.text.length>4000))return add("SYSTEM","Invalid page action.");
    add("BRAD",String(data.reply));
    const b=document.createElement("button");b.textContent="Review "+a.kind+": "+target.label;
    b.addEventListener("click",async()=>{
      if(agentBusy||!snapshot||stopped)return;
      busy(true);try{add("BRAD",await BradBrowser.apply(snapshot,a));}catch(e){add("SYSTEM",String(e.message||e));}finally{resetActions();busy(false);}
    },{once:true});ui.prepend(b);
  }
  globalThis.BradAgent={run(text){const steps=BradCommands.workflow(text);if(!steps)return false;void runSteps(text,steps);return true;},showPlan};
  $("inspect").addEventListener("click",inspect);
  $("stop-agent").addEventListener("click",()=>{stopped=true;if(recognition)recognition.abort();resetActions();status("Stop requested. Already completed actions cannot be undone.");});
  const Speech=window.SpeechRecognition||window.webkitSpeechRecognition;
  function supported(){return Speech&&"processLocally" in Speech.prototype&&typeof Speech.available==="function"&&typeof Speech.install==="function";}
  $("voice-pack").addEventListener("click",async()=>{
    if(!supported())return status("On-device voice not available in this Chrome build. Use SARA with the local host.");
    busy(true);
    try{const opts={langs:[$("language").value],processLocally:true};const ok=await Speech.install(opts);status(ok?"Local language pack ready.":"Language pack unavailable.");}
    catch(e){status("Voice setup failed: "+e.message);}finally{busy(false);}
  });
  $("local-mic").addEventListener("click",async()=>{
    if(!supported())return status("Local voice unsupported. Use SARA with the native host.");
    if($("prompt").value.trim()&&!confirm("Replace the current draft with speech?"))return;
    stopped=false;busy(true);
    try{
      const lang=$("language").value;
      if(await Speech.available({langs:[lang],processLocally:true})!=="available")throw Error("Install a local language pack using Voice setup.");
      const rec=new Speech();recognition=rec;rec.lang=lang;rec.processLocally=true;rec.interimResults=false;
      let heard="";rec.onresult=e=>{heard=e.results[0][0].transcript.slice(0,4000);};
      rec.onerror=e=>status("Local speech error: "+e.error);
      rec.onend=()=>{recognition=null;busy(false);if(heard&&!stopped){$("prompt").value=heard;$("form").requestSubmit();}};
      rec.start();status("Listening on device…");
    }catch(e){recognition=null;busy(false);status(e.message);}
  });
})();
