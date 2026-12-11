/* Browser actions run only in the extension, never in the local inference host. */
globalThis.BradBrowser = (() => {
  async function active(){
    const [tab]=await chrome.tabs.query({active:true,currentWindow:true});
    if(!tab?.id)throw Error("No active tab.");
    return tab;
  }
  async function execute(a){
    if(a.kind==="new"){await chrome.tabs.create({});return "New tab opened.";}
    if(a.kind==="open"||a.kind==="search"){
      if(!document.getElementById("web-enabled")?.checked)throw Error("Web actions are off. Enable them explicitly to open an external site.");
      const url=a.kind==="search"?"https://www.google.com/search?q="+encodeURIComponent(a.query):a.url;
      if(!confirm("Open external website?\n"+url))throw Error("Navigation cancelled.");
      await chrome.tabs.create({url});return "Opened "+url+" (page load not verified).";
    }
    const tab=await active();
    if(a.kind==="tabs"){
      const tabs=await chrome.tabs.query({windowId:tab.windowId});
      return tabs.map((t,i)=>(t.active?"● ":"")+String(i+1)+". "+(t.title||"Tab")).join("\n");
    }
    if(a.kind==="next"||a.kind==="prev"){
      const tabs=(await chrome.tabs.query({windowId:tab.windowId})).sort((x,y)=>x.index-y.index);
      const i=tabs.findIndex(t=>t.id===tab.id);
      if(i<0)throw Error("Tab changed.");
      await chrome.tabs.update(tabs[(i+(a.kind==="next"?1:tabs.length-1))%tabs.length].id,{active:true});
      return "Switched tabs.";
    }
    if(["close","back","forward","reload"].includes(a.kind)){
      if(a.kind!=="close"&&!document.getElementById("web-enabled")?.checked)throw Error("Navigation and reload require web opt-in.");
      if(!confirm(a.kind+" the current tab? Unsaved page data may be lost."))throw Error("Cancelled.");
      if(a.kind==="close")await chrome.tabs.remove(tab.id);
      else if(a.kind==="back")await chrome.tabs.goBack(tab.id);
      else if(a.kind==="forward")await chrome.tabs.goForward(tab.id);
      else await chrome.tabs.reload(tab.id);
      return "Browser command completed.";
    }
    if(a.kind==="scroll"||a.kind==="find"){
      const [r]=await chrome.scripting.executeScript({target:{tabId:tab.id},func:(action)=>{
        if(action.kind==="scroll"){window.scrollBy({top:action.direction*Math.max(200,innerHeight*.8),behavior:matchMedia("(prefers-reduced-motion: reduce)").matches?"instant":"smooth"});return "Scrolled page.";}
        return window.find(action.text,false,false,true)?"Matching text selected.":"No match found.";
      },args:[a]});
      return r?.result||"No page result.";
    }
    throw Error("Unsupported browser action.");
  }
  async function inspect(){
    const tab=await active();
    const [r]=await chrome.scripting.executeScript({target:{tabId:tab.id},func:()=>{
      const visible=e=>e.getClientRects().length>0 && getComputedStyle(e).visibility==="visible";
      const all=[...document.querySelectorAll("a[href],button,input,textarea,select,[contenteditable=true],[role=button]")].filter(visible).slice(0,70);
      const items=all.map((e,i)=>{
        const tag=e.tagName.toLowerCase(), type=(e.getAttribute("type")||"").toLowerCase();
        // Never read input values, passwords, hidden fields, account tokens or form data.
        const label=(e.getAttribute("aria-label")||e.getAttribute("placeholder")||e.innerText||e.getAttribute("title")||"").trim().slice(0,180);
        return {id:i,tag,type,label};
      });
      return {title:document.title.slice(0,200),origin:location.origin,items};
    }});
    return {tabId:tab.id,documentId:r.documentId,snapshot:r.result};
  }
  async function apply(target,action){
    if(!document.getElementById("web-enabled")?.checked)throw Error("Page writes and clicks may communicate with a website. Enable web actions first.");
    const item=target.snapshot.items.find(x=>x.id===action.id);
    if(!item)throw Error("Target not in reviewed snapshot.");
    // All clicks and writes are explicitly reviewed; page labels are untrusted.
    const detail=action.kind==="fill"?("Fill "+item.label+" with:\n"+action.text):("Click "+item.label);
    if(!confirm(target.snapshot.origin+"\n"+detail+"\nThis may change website state or trigger autosave. Continue?"))throw Error("Action cancelled.");
    const tab=await active();
    if(tab.id!==target.tabId)throw Error("Active tab changed. Inspect again.");
    const [r]=await chrome.scripting.executeScript({target:{tabId:tab.id,documentIds:[target.documentId]},func:(expected,a,origin)=>{
      if(location.origin!==origin)throw Error("Page changed.");
      const visible=e=>e.getClientRects().length>0 && getComputedStyle(e).visibility==="visible";
      const all=[...document.querySelectorAll("a[href],button,input,textarea,select,[contenteditable=true],[role=button]")].filter(visible).slice(0,70);
      const e=all[expected.id];if(!e)throw Error("Target vanished.");
      const tag=e.tagName.toLowerCase(),type=(e.getAttribute("type")||"").toLowerCase();
      const label=(e.getAttribute("aria-label")||e.getAttribute("placeholder")||e.innerText||e.getAttribute("title")||"").trim().slice(0,180);
      if(tag!==expected.tag||type!==expected.type||label!==expected.label||!label)throw Error("Target changed. Inspect again.");
      const sensitive=/password|passcode|otp|one.time|secret|credit.card|cvv|security.code|bank.account|api.key|token|payment|pay now|purchase|buy now|delete|remove account|transfer|send|submit|confirm|publish|post|place order/i;
      if(sensitive.test(label+" "+(e.name||"")+" "+(e.autocomplete||""))||["password","hidden","file","submit","reset"].includes(type))throw Error("Sensitive or final-submit control: operate manually.");
      if(a.kind==="click"){
        // Restrict to links and non-submit buttons. Other controls are manual.
        if(tag!=="a"&&!(tag==="button"&&type==="button"))throw Error("Unsupported click target.");
        if(tag==="a"){const u=new URL(e.href);if(!["http:","https:"].includes(u.protocol)||u.username||u.password||e.hasAttribute("download"))throw Error("Unsupported link.");}
        e.click();return "Click issued; outcome not verified.";
      }
      if(a.kind==="fill"){
        if(!["input","textarea"].includes(tag)||e.disabled||e.readOnly||!["","text","search","email","url","tel"].includes(type))throw Error("Unsupported text field.");
        const proto=tag==="input"?HTMLInputElement.prototype:HTMLTextAreaElement.prototype;
        Object.getOwnPropertyDescriptor(proto,"value").set.call(e,a.text);
        e.dispatchEvent(new Event("input",{bubbles:true}));e.dispatchEvent(new Event("change",{bubbles:true}));
        return "Text filled. Nothing was intentionally submitted; sites may autosave.";
      }
      throw Error("Unknown action.");
    },args:[item,action,target.snapshot.origin]});
    return r?.result||"Action outcome unknown.";
  }
  return {execute,inspect,apply};
})();
