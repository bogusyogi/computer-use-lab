import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {ReportPanel} from "../../journey/report_panel.mjs";

const t=JSON.parse(readFileSync(0,"utf8")).ordinary;
function frame(x,i,origin="a".repeat(32)) {
  const {job,generation,stop_epoch}=x.next_view;
  return {version:"report-observation/1",stamp:{job,generation,stop_epoch,sequence:i,origin},frame:x};
}
const a=frame(t.archive_pending,1);
const b=frame(t.archive_verified,2);
const c=frame(t.end,3);
const root=new ReportPanel();
root.bind(a.stamp);
const first=root.start();
assert.equal(first.receive(a,a).message.recommendation,"reconcile");
assert.equal(first.receive(a,a),null);
let pair=root.start();
assert.equal(root.notice(b.stamp),true);
assert.equal(pair.receive(a,a),null);
assert.equal(root.notice(a.stamp),false);
assert.equal(root.start().receive(b,b).message.archive,"verified");
const wrong=frame(t.end,2);
assert.equal(root.start().receive(wrong,wrong),null);
assert.equal(root.start().receive(c,wrong),null);
assert.equal(root.start().receive(c),null);
assert.equal(root.start().receive(c,c).message.recommendation,"complete");
const stale=root.start();
const current=root.start();
assert.equal(stale.receive(c,c),null);
assert.equal(current.receive(c,c).message.recommendation,"complete");
const detached=root.start();
root.bind(c.stamp);
assert.equal(detached.receive(c,c),null);
const other=frame(t.end,3,"b".repeat(32));
assert.equal(root.start().receive(other,other),null);
const crossed={...c,stamp:{...c.stamp,job:"sibling"}};
assert.equal(root.start().receive(crossed,crossed),null);
assert.equal(root.start().receive(null,null),null);
assert.equal(root.start().receive(c,c).message.recommendation,"complete");
assert.throws(()=>root.bind({...c.stamp,sequence:0}));
assert.throws(()=>root.start());
for (const [key,value] of [["generation",true],["stop_epoch",-1],["sequence",2**53],["job",""],["origin",""]]){
  assert.throws(()=>root.bind({...c.stamp,[key]:value}));
}
console.log("PASS report panel lifecycle and observation identity");
