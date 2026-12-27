// An independent JS controller. It constructs wire calls from the live opening and observation.
import net from 'node:net';
import { readFileSync } from 'node:fs';
const path=process.argv[2];
const start=JSON.parse(readFileSync(0,'utf8'));
const log=[];
async function call(q) {
 const client=net.createConnection({path});
 client.setTimeout(8000,()=>client.destroy(new Error("timeout")));
 client.write(JSON.stringify(q)+'\n');
 let s='';
 for await(const part of client)s+=part.toString('utf8');
 const reply=JSON.parse(s);
 if(reply.error || reply.request_id!==q.request_id)throw Error(reply.error||'reply mismatch');
 log.push([q,reply]);
 return reply;
}
const open=await call(start);
const {session,task}=open;
const base={v:3,session,task};
const view=await call({...base,method:'observe',request_id:'r80',scope:'chart42',surface:'work:tab4:frame0'});
const {intent_rev,lease_epoch,policy_rev,surface,view_epoch,snapshot}=view;
const matches=view.nodes.filter(n=>n.role==='radio'&&n.name.value==='Right'&&n.selected.value===false);
if(matches.length!==1)throw Error('not unique');
const unit=open.allowances[0];
const x=await call({...base,method:'act',request_id:'r81',intent_rev,lease_epoch,policy_rev,surface,view_epoch,snapshot,
 requirement:unit.requirement,allowance_id:unit.id,op:{kind:'select',ref:matches[0].ref},deadline_ms:2500,
 expect:{kind:'selected',object:'chart42',group:'Legend position',value:'Right'}});
if(!x.next_view.nodes[0].selected.value||x.receipt.allowance.consumed!==1)throw Error('unconfirmed');
await call({...base,method:'check',request_id:'r83',scope:'chart42',predicates:[{kind:'visible_without_clipping',object:'chart42.legend'}]});
await call({...base,method:'status',request_id:'r84',original_request_id:'r81'});
await call({...base,method:'stop',request_id:'r85'});
process.stdout.write(JSON.stringify(log));
