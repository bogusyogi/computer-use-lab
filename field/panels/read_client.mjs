import {createInterface} from "node:readline";
import assert from "node:assert/strict";
import {ReportPanel} from "../../journey/report_panel.mjs";
import {ReportReader} from "../../journey/report_reader.mjs";

const prior=new ReportReader(), notified=new ReportPanel(), verified=new ReportPanel();
function display(x) {
  const m=x?.message ?? x;
  return m?[m.phase,m.archive,m.note,m.recommendation]:null;
}
function bind(s) {
  prior.bind(s.job,s.generation,s.stop_epoch);
  notified.bind(s);
  verified.bind(s);
}
let waiting;
const events=createInterface({input:process.stdin,crlfDelay:Infinity});
for await (const line of events) {
  const m=JSON.parse(line);
  if (m.op==="start") {
    if (waiting) throw new Error("unconsumed handle");
    bind(m.stamp);
    waiting=[prior.start(),notified.start({verify:false}),verified.start()];
    assert.deepEqual(waiting[0].query,waiting[1].query);
    assert.deepEqual(waiting[0].query,waiting[2].query);
    console.log(JSON.stringify(waiting[0].query));
  } else if (m.op==="deliver") {
    const [a,b,c]=waiting;
    if (m.rebind) bind(m.rebind);
    if (m.notice) assert(notified.notice(m.notice));
    const results=[a.receive(m.old.frame),b.receive(m.old),c.receive(m.old,m.check)];
    assert.deepEqual([a.receive(m.old.frame),b.receive(m.old),c.receive(m.old,m.check)],[null,null,null]);
    waiting=null;
    console.log(JSON.stringify(results.map(display)));
  } else throw new Error("unknown read request");
}
