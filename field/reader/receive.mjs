// Run with traffic.py on stdin. This harness never receives an action primitive.
import {ReportReader} from "../../journey/report_reader.mjs";
import {readFileSync} from "node:fs";
import assert from "node:assert/strict";
const {traces,invalid} = JSON.parse(readFileSync(0,"utf8"));
const job = traces.ordinary.initial.next_view.job;
const expected = {
  unselected:      "choose unattempted unattempted select",
  archive_pending: "ready unknown unattempted reconcile",
  archive_verified:"ready verified unattempted observe",
  note_only:       "ready verified unattempted observe",
  review:          "stopped verified unattempted review_note",
  note_pending:    "ready verified unknown reconcile",
  ordinary:        "done verified verified complete",
  expired:         "done verified verified complete",
  cancel_early:    "cancelled held unattempted cancelled",
  cancel_late:     "cancelled verified verified cancelled",
  lost_proof:      "unconfirmed unknown unknown reconcile"
};
function status(x) {
  return x ? [x.phase, x.archive, x.note, x.recommendation].join(" ") : null;
}
const current = new ReportReader();
const example = traces.ordinary.end;
let recovery = 0;
function noAnswer(wrong) {
  current.bind(job,3,0);
  const first = current.start();
  assert.equal(first.receive(wrong),null);
  assert.equal(first.receive(example),null);
  assert.equal(status(current.start().receive(example)),expected.ordinary);
  recovery++;
}
for (const x of Object.values(invalid)) noAnswer(x);
for (const replacement of [{job:"new-job"}, {stop_epoch:1}, {generation:2}, {generation:2**53},
                          {next:"confirm"}, {generation:true}]) {
  noAnswer({...example, next_view:{...example.next_view,...replacement}});
}
current.bind(job,1,0);
assert.equal(status(current.start().receive(example)),expected.ordinary);
assert.equal(current.start().receive(traces.ordinary.unselected),null);
const inflight = current.start();
assert.throws(()=>current.bind(job,0,0));
assert.equal(inflight.receive(example),null);
assert.throws(()=>current.start());

function collect(mode) {
  const table = {};
  const rows = [];
  const panel = new ReportReader();
  let scope;
  function bind(x) {
    if (!x) { panel.detach(); scope = null; return; }
    scope = x.next_view;
    panel.bind(scope.job,scope.generation,scope.stop_epoch);
  }
  function issue() {
    const {query,receive} = panel.start();
    assert.deepEqual(query,{call:"view", job:scope.job});
    return x=>{
      if (mode==="handle") return status(receive(x));
      const v=x.next_view, goal=x.goal.effects;
      if (mode!=="arrival" && (!scope || scope.job!==v.job || v.generation<scope.generation ||
                        scope.stop_epoch!==v.stop_epoch)) return null;
      if (mode==="read" && x.receipt!==null) return null;
      return [v.phase==="done" && v.next==="reconcile" ? "unconfirmed" : v.phase,
              goal.archive.outcome,goal.note.outcome,v.next].join(" ");
    };
  }
  function check(name,actual,want,caseID) {
    const r=table[name]??={total:0,displayed:0,wrong:0};
    r.total++;
    r.displayed+=Number(actual!==null);
    r.wrong+=Number(actual!==want);
    if (actual!==want) rows.push([name,caseID,actual,want]);
  }
  for (const [run,trace] of Object.entries(traces)) {
    const reads=[];
    for (const [stage,frame] of Object.entries(trace)) {
      const label=run+"."+stage;
      // Make the duplicate approval arrive after the client learned the terminal
      // generation. The historic answer still carries the original generation.
      bind(stage==="duplicate"?trace.end:frame);
      const deliver=issue();
      if (frame.receipt!==null) {
        check(stage==="duplicate"?"lateApproval":"otherReceipts",deliver(frame),null,label);
        continue;
      }
      const want=expected[stage==="end"?run:stage];
      assert.ok(want);
      reads.push({label,frame,want});
      check("read",deliver(frame),want,label);
      check("duplicate",deliver(frame),null,label);
      for (const kind of ["switch","stop","back","detach"]) {
        bind(frame);
        const send=issue();
        const other={...frame,next_view:{...frame.next_view,...(kind==="stop"?{stop_epoch:1}:{job:"different-job"})}};
        if (kind==="detach") bind(null);
        else if (kind==="back") { bind(other); bind(frame); }
        else bind(other);
        check(kind,send(frame),null,label);
        if (kind!=="detach") check("fresh",issue()(kind==="back"?frame:other),want,label+"."+kind);
      }
    }
    for (let j=1;j<reads.length;j++) for (let i=0;i<j;i++) for (const reverse of [false,true]) {
      const a=reads[i], b=reads[j];
      bind(b.frame);
      const old=issue(), latest=issue();
      const order=reverse?[[latest,b],[old,a]]:[[old,a],[latest,b]];
      const id=[a.label,b.label,reverse].join("/");
      let shown=null;
      for (const [cb,row] of order) {
        const value=cb(row.frame);
        if (value!==null) shown=value;
        check(row===a?(reverse?"lateOld":"earlyOld"):"latest",value,row===a?null:b.want,id);
      }
      check("finalState",shown,b.want,id);
    }
  }
  return {table,rows};
}
const result=Object.fromEntries(["arrival","floor","read","handle"].map(k=>[k,collect(k)]));
assert.deepEqual(result.handle.rows,[]);
for (const [label,n] of Object.entries({read:21,lateApproval:4,otherReceipts:22,duplicate:21,
                     stop:21,back:21,switch:21,detach:21,fresh:63,earlyOld:49,lateOld:49,latest:98,finalState:98})) {
  assert.equal(result.handle.table[label].total,n,label);
}
console.log(JSON.stringify({node:process.version,recovery,arms:Object.fromEntries(
  Object.entries(result).map(([k,r])=>[k,r.table])),examples:Object.fromEntries(Object.entries(result).map(
  ([k,r])=>[k,r.rows.filter(row=>row[0]==="finalState").slice(0,2)]))},null,2));
