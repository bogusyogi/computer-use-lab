// Installed before any script of the page, so its listeners run first. It does nothing until a press is armed.
(()=>{
const n=s=>(s||'').replace(/\s+/g,' ').trim(),K=['pointerdown','mousedown','pointerup','mouseup','click'],tell=window.__guardSaw;let armed=null,looks=new WeakMap();
try{delete window.__guardSaw}catch(_){} // the page itself must not be able to report
const row=e=>e.closest('tr,li,[role=row],[role=listitem],[role=dialog],dialog,article'),form=e=>e.form||e.closest('form'),attr=(e,...k)=>k.map(a=>e.getAttribute(a));
// The headings this control stands under, one for each level.
const heads=e=>{const h=[];for(const x of document.querySelectorAll('h1,h2,h3,h4,h5,h6,[role=heading]')){if(!(x.compareDocumentPosition(e)&4))break;const l=+(x.getAttribute('aria-level')||x.tagName[1])||2;h.length=Math.min(h.length,l);h[l]=n(x.innerText)}return h};
// What this control means, as far as the page shows it: what it is called, where it leads, what its form carries unseen, the whole row or dialog it stands in, and its headings.
const mean=e=>{const r=row(e),f=form(e);
 return JSON.stringify([e.tagName,n(e.innerText),e.type||'',!!e.disabled,attr(e,'aria-label','href','target','formaction','formmethod','formtarget'),/^(submit|button|reset|image)$/.test(e.type)?e.value:'',f?[...attr(f,'action','method','target'),[...f.elements].filter(x=>x.type==='hidden').map(x=>[x.name,x.value])]:'',Object.entries({...e.dataset}).sort(),r?n(r.innerText):'',heads(e),location.origin+location.pathname+location.search])};
// What a person or the agent may fill in. The agent does that itself between a look and a press, so it is compared only during the press.
const fields=e=>{const r=row(e),f=form(e);return JSON.stringify([...new Set([...(f?f.elements:[]),...(r?r.querySelectorAll('input,select,textarea'):[])])].filter(x=>x.type!=='hidden').map(x=>x.type==='password'?x.value.length:/^(checkbox|radio)$/.test(x.type)?x.checked:x.value))};
// delivered: the click went to the held button. partly: some of the press did, or the click did and more was stopped. unknown: nothing of the press was seen here at all.
const report=a=>({why:a.why,passed:a.passed,how:a.why?(a.passed.length?'partly delivered':'not delivered'):a.passed.includes('click')?'delivered':a.passed.length?'partly delivered':'unknown'});
const check=v=>{const a=armed;if(!a)return;let why='';
 if(!a.e.isConnected)why='it is gone';else if(!(v.target===a.e||a.e.contains(v.target)))why='something else is in its place';else if(mean(a.e)!==a.mean||fields(a.e)!==a.fields)why='it now means something else';
 if(why||a.why){a.why=a.why||why;v.preventDefault();v.stopImmediatePropagation()}else a.passed.push(v.type);
 // Told to the host with the click, because the page may be gone before anybody can ask. Not with each event: that held up the release by about 40 ms,
 // and in that time the page could change under a press that had begun. A message as the page leaves came too late.
 if(tell&&v.type==='click')tell(JSON.stringify(report(a)))};
K.forEach(k=>window.addEventListener(k,check,true));
const one=s=>document.querySelector(s);
Object.defineProperty(window,'__guard',{value:Object.freeze({mean:s=>{const e=one(s);return e?mean(e):null},
 // look: called just before the planner's look is read, so a change in between makes the press refuse and not pass.
 look:()=>{looks=new WeakMap();const l=[...document.querySelectorAll('a[href],button,input,select,textarea,[role],[tabindex],[contenteditable="true"],[onclick]')].slice(0,300);l.forEach(e=>looks.set(e,mean(e)));return l.length},
 seen:s=>{const e=one(s);return e&&looks.get(e)||null},
 arm:(s,m)=>{const e=one(s);if(!e)return 'gone';if(mean(e)!==m)return 'it changed since the look';const l=n(e.getAttribute('aria-label')).toLowerCase(),t=n(e.innerText).toLowerCase();if(l&&t&&l!==t)return 'its two names disagree';armed={e,mean:m,fields:fields(e),why:'',passed:[]};return 'armed'},
 free:()=>{const a=armed;armed=null;return a?report(a):null}})});
})()
