import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {ReportPanel} from '../../journey/report_panel.mjs';
import {ScopedPanel} from './scope.mjs';
const data=JSON.parse(readFileSync(new URL('../allowance/views.json',import.meta.url))).ordinary;
for(const key of ['archive_pending','archive_verified','end']){
 const frame=data[key],{job,generation,stop_epoch}=frame.next_view;
 const stamp={job,generation,stop_epoch,sequence:1,origin:'a'.repeat(32)};
 const value={version:'report-observation/1',stamp,frame};
 for(const [scenario,delay] of Object.entries({prompt:0,near:99,deadline:100,late:101,back:-1,account:1,verify:1,return:1,notice:1})){
  let now=1000;
  const a=new ReportPanel(),b=new ScopedPanel(()=>now,100);
  a.bind(stamp); b.bind('A',stamp);
  const x=a.start(),y=b.start();
  now+=delay;
  if(scenario==='return'){b.bind('B',stamp);b.bind('A',stamp)}
  if(scenario==='notice'){for(const p of [a,b])p.notice({...stamp,sequence:2})}
  const original=x.receive(value,value);
  const checked=y.receive({account:scenario==='account'?'B':'A',value},{account:scenario==='verify'?'B':'A',value});
  const want=['prompt','near'].includes(scenario);
  assert.equal(Boolean(original),scenario!=='notice');
  assert.equal(Boolean(checked),want);
  if(want)assert.deepEqual(checked.message,original.message);
  assert.equal(y.receive({account:'A',value},{account:'A',value}),null);
  console.log(JSON.stringify({key,scenario,delay,want,original:!!original,checked:!!checked}));
 }
}
