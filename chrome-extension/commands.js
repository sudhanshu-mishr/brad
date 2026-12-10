// Explicit user-authored commands only. No webpage or model output is routed here.
globalThis.BradCommands = (() => {
  const sites={google:"https://www.google.com/",youtube:"https://www.youtube.com/",gmail:"https://mail.google.com/",chatgpt:"https://chatgpt.com/",gemini:"https://gemini.google.com/",github:"https://github.com/"};
  function parse(input){
    const text=input.trim().replace(/^brad[, ]+ /i,"").trim();
    const p=text.toLowerCase().replace(/[.!?]$/,"").trim();
    const exact={"new tab":{kind:"new"},"naya tab":{kind:"new"},"next tab":{kind:"next"},"previous tab":{kind:"prev"},"pichla tab":{kind:"prev"},"go back":{kind:"back"},"back":{kind:"back"},"go forward":{kind:"forward"},"reload page":{kind:"reload"},"refresh":{kind:"reload"},"scroll down":{kind:"scroll",direction:1},"scroll up":{kind:"scroll",direction:-1},"niche scroll karo":{kind:"scroll",direction:1},"upar scroll karo":{kind:"scroll",direction:-1},"list tabs":{kind:"tabs"},"show tabs":{kind:"tabs"},"close tab":{kind:"close"}};
    if(Object.hasOwn(exact,p))return exact[p];
    let m=p.match(/^(?:open |kholo )([a-z]+)$/)||p.match(/^([a-z]+) (?:kholo|khol do|khol de)$/);
    if(m&&Object.hasOwn(sites,m[1]))return {kind:"open",url:sites[m[1]]};
    m=text.match(/^(?:search google for|google search|search for|search)\s+(.+)$/i)||text.match(/^google (?:pe|par) (.+?) search (?:karo|kar|kar do)$/i);
    if(m&&m[1].length<=1000)return {kind:"search",query:m[1]};
    m=text.match(/^open (https?:\/\/[^\s]+)$/i);
    if(m){try{const u=new URL(m[1]);if(["https:","http:"].includes(u.protocol)&&!u.username&&!u.password)return {kind:"open",url:u.href};}catch{}}
    m=text.match(/^(?:find on page|page par dhundo)\s+(.+)$/i);
    if(m&&m[1].length<=200)return {kind:"find",text:m[1]};
    return null;
  }
  function workflow(input){
    // Multi-step mode uses an explicit separator, never guesses steps from arbitrary text.
    const parts=input.split(/\s+;\s+|\s*\n\s*/).filter(Boolean);
    if(parts.length<1||parts.length>6)return null;
    const steps=parts.map(parse);
    return steps.every(Boolean)?steps:null;
  }
  return {parse,workflow};
})();
