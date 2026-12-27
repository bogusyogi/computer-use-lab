// A second controller, written separately from harness.py. It shares only the public protocol.
// node controller.mjs SOCKET MODE   stdin: {token, open, surface}. Prints one JSON line at the end.
// MODE full: finish the task. observe: look, then exit. blind: send the action and exit without reading the reply. stop: revoke.
import net from 'node:net';
import {randomUUID} from 'node:crypto';
let input='';for await(const c of process.stdin)input+=c;
const {token,open,surface}=JSON.parse(input),[,,path,mode]=process.argv;
const s=net.createConnection(path);let buffer='';const waiting=[];
s.on('data',d=>{buffer+=d;let i;while((i=buffer.indexOf('\n'))>=0){waiting.shift()?.(JSON.parse(buffer.slice(0,i)));buffer=buffer.slice(i+1)}});
const write=q=>s.write(JSON.stringify(q)+'\n');
const ask=q=>new Promise(r=>{waiting.push(r);write(q)});
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
write({token});
const log=[],id=()=>'node-'+randomUUID();
const done=x=>{console.log(JSON.stringify({...x,log}));s.end();process.exit(0)};
const o=await ask({...open,request_id:id()});log.push(['open',o.error??'ok']);
if(o.error)done({end:o.error});
const base=method=>({v:3,method,request_id:id(),session:o.session,task:open.scope});
if(mode==='stop'){const r=await ask(base('stop'));done({end:r.error??'stopped',handed:r.handed,in_flight:r.in_flight})}
const need=open.requirements[0];
let lost=0;
for(let n=0;n<40;n++){
  // What happened before this controller arrived is the device's knowledge, never this controller's guess.
  const st=await ask(base('status'));log.push(['status',st.error??st.goal.state]);
  if(st.error)done({end:st.error});
  if(['verified','stopped','unverified'].includes(st.goal.state))done({end:st.goal.state});
  if(st.reservations.length){await sleep(50);continue}
  if(st.goal.satisfied.includes(need.key))done({end:'write_done'});
  const v=await ask({...base('observe'),surface,scope:open.scope});log.push(['observe',v.error??'ok']);
  if(mode==='observe')done({end:'left'});
  if(v.error)done({end:v.error});
  const expect=Object.fromEntries(['kind','object','group','value'].filter(k=>k in need).map(k=>[k,need[k]]));
  const act={...base('act'),intent_rev:v.intent_rev,policy_rev:v.policy_rev,view_epoch:v.view_epoch,lease_epoch:v.lease_epoch,snapshot:v.snapshot,surface:v.surface,
    requirement:need.key,allowance_id:'allow-'+need.key,op:{kind:o.capabilities.at(-1),ref:v.nodes[0].ref},expect,deadline_ms:2500};
  if(mode==='blind'){write(act);await sleep(5);console.log(JSON.stringify({end:'left_blind',log}));s.destroy();process.exit(0)}
  const r=await ask(act);log.push(['act',r.error??'receipt']);
  // Another controller looked in between, which voids this view. Two that retry at once can do that to each other for ever.
  if(r.error==='observe_first'&&!process.env.CU_NO_WAIT)await sleep(Math.random()*20*2**Math.min(++lost,5));
}
done({end:'gave_up'});
