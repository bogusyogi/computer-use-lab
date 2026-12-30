// Host supplies trusted account context and a single monotonic clock.
// Rebind on every account transition, including a return to the prior account.
import {ReportPanel} from "../../journey/report_panel.mjs";
export class ScopedPanel {
  #panel=new ReportPanel();
  #session;
  #clock;
  #limit;
  constructor(clock,limit){
    if(typeof clock!=="function"||!Number.isSafeInteger(limit)||limit<=0)throw new TypeError();
    this.#clock=clock;
    this.#limit=limit;
  }
  bind(account,stamp){
    this.#session=null;
    this.#panel.detach();
    if(typeof account!=="string"||!account.length)throw new TypeError();
    this.#panel.bind(stamp);
    this.#session={account};
  }
  notice(stamp){return this.#panel.notice(stamp)}
  start(){
    const session=this.#session,op=this.#panel.start(),begin=this.#clock();
    let used=false;
    return {query:op.query,receive:(row,read)=>{
      if(used)return null;
      used=true;
      const now=this.#clock();
      if(!session||session!==this.#session||session.account!==row?.account||session.account!==read?.account||
         !Number.isSafeInteger(begin)||!Number.isSafeInteger(now)||begin<0||now<begin||now-begin>=this.#limit)return null;
      const result=op.receive(row.value,read.value);
      return result&&{...result,elapsedMs:now-begin};
    }};
  }
}
