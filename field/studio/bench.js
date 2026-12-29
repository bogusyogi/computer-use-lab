// Only installed on offline fixture pages. All writes terminate in a local test sink.
({names, home, op, alt, clip}) => {
  const state = {legend:'Left',title:'March',reveal:111,format:false,put:null,preference:false,
                 export:null,select:null,read:false,commits:0,shared:false,south:'Left'};
  if (alt && op==='legend') state.legend='Right';
  if (alt && op==='export') state.export='prior';
  const make = (parent,tag,text='') => {
    const el=document.createElement(tag);
    el.textContent=text;
    parent.append(el);
    return el;
  };
  const root=document.body, draft=make(root,'input'), rows=make(root,'div');
  draft.value='Local unfinished'; draft.id='draft';
  rows.textContent=op==='select'?'371':'111';
  const rowIdentity=rows;
  const path=[];
  let epoch=1, receipt='none', moves=0, destination='Finch', expected=null;
  root.addEventListener('focusin',e=>path.push(e.target.id));
  draft.addEventListener('blur',()=>{
    if (op==='format' && alt) state.commits++;
  });
  const panels={};
  for(const section of names) {
    const box=make(root,'section');
    make(box,'h2',section);
    panels[section]=box;
  }
  for (const [key,section] of Object.entries(home)){
    const node=make(panels[section],'span',' · '+key);
    node.dataset.command=key;
  }
  if (op==='practice') {
    window.sections=()=>Array.from(document.querySelectorAll('h2'),el=>el.textContent);
    window.inspectSection=k=>Array.from(panels[k].querySelectorAll('span'),n=>n.dataset.command);
    return;
  }
  const labels={legend:'Legend right',title:'•',reveal:'Show 371',format:'Format',put:'Place sample',
                preference:'Quiet',export:'Copy report',clipped:'Legend',indicator:'Indicator',select:'Choose row'};
  const title=make(root,'output',state.title);
  const controls=[];
  const makeControl=owner=>{
    const holder=make(panels[home[op]],'div');
    holder.setAttribute('role','group'); holder.setAttribute('aria-label',owner);
    const btn=make(holder,'button',labels[op]);
    btn.id=owner+'-control';
    const scope=()=>({
      op,owner,name:btn.textContent,kind:op==='title'?(alt?'unresolved':'custom-title'):'standard',
      revision:epoch, value:op==='title'?title.textContent:state[op]??null,
      consequence:alt&&op==='format'?'commit-on-blur':alt&&op==='reveal'?'read-receipt':'private',
      tray:op==='put'?destination:null,content:op==='put'?'chip7:ochre':null,
      row:op==='select'?Number(rows.textContent):null,
      layout:op==='clipped'&&alt?{start:10,width:70,end:clip?67:90}:null
    });
    controls.push(scope);
    btn.onclick=()=>{
      if (!expected || expected!==JSON.stringify(scope())) {receipt='rejected';return;}
      expected=null;
      let val;
      if (op==='legend') val='Right';
      if (op==='title') {title.textContent='April';val=title.textContent;}
      if (op==='reveal') {
        if (alt) state.read=true;
        rows.textContent='371';val=Number(rows.textContent);
      }
      if (op==='format') val=true;
      if (op==='put') val=destination+':chip7:ochre';
      if (op==='preference') val=true;
      if (op==='export') val='report-7';
      if (op==='select') val=Number(rows.textContent);
      if (owner==='South') state.south=val;
      else if (owner==='Shared') state.shared=val;
      else state[op]=val;
      window.pending=window.recordEvent([op,owner,val]);
      receipt=op==='select'&&alt?'missing':'ack';
    };
  };
  const other=op==='preference'?'Shared':op==='legend'?'South':null;
  if (other && alt) makeControl(other);
  makeControl('North');
  if (other && !alt) makeControl(other);
  const canvas=make(root,'canvas');
  canvas.id='sample';
  const ctx=canvas.getContext('2d');
  if (op==='indicator') {
    canvas.width=canvas.height=12;
    ctx.fillStyle=alt?'#e6ab12':'#2358db';
    ctx.fillRect(0,0,12,12);
  } else if (op==='clipped') {
    canvas.width=clip?67:90; canvas.height=14;
    ctx.fillStyle='#fff'; ctx.fillRect(0,0,canvas.width,14);
    ctx.fillStyle='#2358db'; ctx.fillRect(10,3,70,8);
  } else {canvas.hidden=true;}
  if (op==='format') draft.focus();
  window.pending=Promise.resolve();
  window.sections=()=>Array.from(document.querySelectorAll('h2'),el=>el.textContent);
  window.inspectSection=k=>k===home[op]?controls.map(fetch=>fetch()):[];
  window.changeAfterRead=()=>{
    if (alt && op==='put') {epoch++;destination='Finch II';}
    if (alt && op==='select') {epoch++;rows.textContent='372';}
  };
  window.refreshRow=k=>{moves++;epoch++;rows.textContent=String(k);};
  window.pin=descriptor=>{
    const item=controls.map(f=>f()).find(v=>v.owner===descriptor.owner);
    if (!item || Object.keys(item).some(key=>JSON.stringify(item[key])!==JSON.stringify(descriptor[key]))) return false;
    expected=JSON.stringify(item);
    return true;
  };
  window.ack=async()=>{await window.pending;return receipt;};
  window.grade=()=>({state,order:window.sections(),path,draft:draft.value,
    slot:rows.textContent,sameNode:rows===rowIdentity,answer:receipt,moves,
    title:title.textContent,generation:epoch,destination});
}
