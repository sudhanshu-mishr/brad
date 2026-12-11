async function setup(){if(chrome.sidePanel?.setPanelBehavior){try{await chrome.sidePanel.setPanelBehavior({openPanelOnActionClick:true});return;}catch{}}}
chrome.runtime.onInstalled.addListener(setup);
chrome.runtime.onStartup.addListener(setup);
chrome.action.onClicked.addListener(async tab=>{
 if(chrome.sidePanel?.open){try{await chrome.sidePanel.open({windowId:tab.windowId});return;}catch{}}
 await chrome.tabs.create({url:chrome.runtime.getURL("panel.html")});
});
setup();
