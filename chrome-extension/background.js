function setup(){chrome.sidePanel.setPanelBehavior({openPanelOnActionClick:true}).catch(console.error)}
chrome.runtime.onInstalled.addListener(setup);
chrome.runtime.onStartup.addListener(setup);
setup();
