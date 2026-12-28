// Installed before any script of the page, so its listeners run first. It does nothing until a press is armed.
(()=>{
const n=s=>(s||'').replace(/\s+/g,' ').trim(),K=['pointerdown','mousedown','pointerup','mouseup','click'];let armed=null;
// What this control means, as far as the page shows it: what it is called, where it leads, and the row or dialog it stands in.
const mean=e=>{const r=e.closest('tr,li,[role=row],[role=listitem],[role=dialog],dialog,article'),f=e.form;
 return JSON.stringify([e.tagName,n(e.getAttribute('aria-label')),n(e.innerText),e.getAttribute('href'),e.type||'',e.value||'',!!e.disabled,f?f.action+'|'+f.method:'',Object.entries({...e.dataset}).sort(),r?n(r.innerText).slice(0,400):''])};
const check=v=>{const a=armed;if(!a)return;let why='';
 if(!a.e.isConnected)why='it is gone';else if(!(v.target===a.e||a.e.contains(v.target)))why='something else is in its place';else if(mean(a.e)!==a.mean)why='it now means something else';
 if(why||a.why){a.why=a.why||why;v.preventDefault();v.stopImmediatePropagation()}else a.passed.push(v.type)};
K.forEach(k=>window.addEventListener(k,check,true));
Object.defineProperty(window,'__guard',{value:Object.freeze({mean:s=>{const e=document.querySelector(s);return e?mean(e):null},
 arm:(s,m)=>{const e=document.querySelector(s);if(!e)return 'gone';if(mean(e)!==m)return 'it changed since the look';const l=n(e.getAttribute('aria-label')).toLowerCase(),t=n(e.innerText).toLowerCase();if(l&&t&&l!==t)return 'its two names disagree';armed={e,mean:m,why:'',passed:[]};return 'armed'},
 free:()=>{const a=armed;armed=null;return a?{why:a.why,passed:a.passed}:null}})});
})()
