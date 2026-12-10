const test=require("node:test");
const assert=require("node:assert/strict");
require("./commands.js");
test("standalone commands and bounded workflow",()=>{
 assert.equal(BradCommands.parse("YouTube kholo").url,"https://www.youtube.com/");
 assert.deepEqual(BradCommands.parse("search for VLSI"),{kind:"search",query:"VLSI"});
 assert.equal(BradCommands.workflow("new tab ; next tab").length,2);
 assert.equal(BradCommands.workflow("new tab ; send email"),null);
 assert.equal(BradCommands.parse("do not open gmail"),null);
 assert.equal(BradCommands.parse("open javascript:alert(1)"),null);
 assert.equal(BradCommands.parse("open https://user:pass@example.com/"),null);
});
