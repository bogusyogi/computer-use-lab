// Read-only. The host checks schema and semantics before crossing the wire.
import {ReportReader} from "./report_reader.mjs";

const natural = x => Number.isSafeInteger(x) && x >= 0;
const valid = x => x && typeof x.job === "string" && x.job.length > 0 &&
  typeof x.origin === "string" && /^[0-9a-f]{32}$/.test(x.origin) &&
  natural(x.sequence) && x.sequence > 0 && natural(x.generation) && x.generation > 0 &&
  natural(x.stop_epoch);
const owns = (a,b) => valid(a) && valid(b) && a.origin === b.origin && a.job === b.job;
const same = (a,b) => owns(a,b) && a.sequence === b.sequence &&
  a.generation === b.generation && a.stop_epoch === b.stop_epoch;
const fits = (x, s) => x?.version === "report-observation/1" && same(x.stamp,s) &&
  x.frame?.next_view?.job === s.job && x.frame.next_view.generation === s.generation &&
  x.frame.next_view.stop_epoch === s.stop_epoch;

// The frames are finite JSON data. Key order cannot be a freshness signal.
function equal(x,y) {
  if (x===y) return true;
  if (x===null || y===null || typeof x!=="object" || typeof y!=="object" ||
      Array.isArray(x)!==Array.isArray(y)) return false;
  const keys=Object.keys(x);
  return keys.length===Object.keys(y).length && keys.every(k=>Object.hasOwn(y,k) && equal(x[k],y[k]));
}

export class ReportPanel {
  #reader = new ReportReader();
  #floor = null;
  #pending = null;
  #last = null;
  detach() {
    this.#reader.detach();
    this.#floor=null;
    this.#last=null;
    this.#pending=null;
  }
  bind(stamp) {
    this.detach();
    if (!valid(stamp)) throw new TypeError("report observation required");
    this.#floor=Object.freeze({...stamp});
    this.#reader.bind(stamp.job,stamp.generation,stamp.stop_epoch);
  }
  notice(stamp) {
    const prior=this.#floor;
    if (!owns(stamp,prior) || stamp.sequence<prior.sequence ||
        stamp.generation<prior.generation || stamp.stop_epoch<prior.stop_epoch) return false;
    if (stamp.sequence===prior.sequence) return same(stamp,prior);
    this.#floor=Object.freeze({...stamp});
    this.#last=null;
    return true;
  }
  start({verify=true}={}) {
    if (!this.#floor || typeof verify!=="boolean") throw new TypeError("bind first");
    const stamp=this.#floor;
    this.#reader.bind(stamp.job,stamp.generation,stamp.stop_epoch);
    const op=this.#reader.start(), token=this.#pending={};
    return Object.freeze({
      query:op.query,
      receive:(row,hostRead)=>{
        if (this.#pending!==token) return null;
        this.#pending=null;
        const r=row?.stamp;
        if (!owns(r,this.#floor) || !fits(row,r)) return null;
        if (verify) {
          if (!fits(hostRead,r) || !equal(row.frame,hostRead.frame)) return null;
        }
        if (same(r,this.#floor) && this.#last && !equal(row.frame,this.#last)) return null;
        if (!this.notice(r)) return null;
        const message=op.receive(row.frame);
        if (!message) return null;
        this.#last=structuredClone(row.frame);
        return Object.freeze({asOf:this.#floor, message});
      }
    });
  }
}
