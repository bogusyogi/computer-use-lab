// A deliberately tiny controller. It can select a scripted first choice only.
import assert from "node:assert/strict";
import {createInterface} from "node:readline";
const input=createInterface({input:process.stdin,crlfDelay:Infinity});
let active;
for await (const line of input) {
  const {op,view}=JSON.parse(line);
  assert.equal(typeof view.job,"string");
  assert.equal(view.choices,2);
  if (op==="select") {
    assert.equal(view.phase,"choose");
    assert.equal(view.selection,null);
    active=[view.job,view.generation];
    console.log(JSON.stringify({call:"choose",which:0,job:view.job,generation:view.generation}));
  } else if (op==="carry") {
    assert.deepEqual(active,[view.job,view.generation-1]);
    assert.equal(view.phase,"confirm");
    assert.equal(view.selection,0);
    active=null;
    console.log(JSON.stringify({job:view.job,generation:view.generation,selection:0}));
  } else throw new Error("not a declared starter operation");
}
