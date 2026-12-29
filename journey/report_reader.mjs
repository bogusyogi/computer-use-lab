/**
 * Read-only status consumer for report-view/1. Trusted host validates the full
 * schema AND field/allowance/validate_views.py semantics before serialization.
 * Receipt displays have a different lifetime and do not feed this reader.
 * No timers, action API or ambient service handle.
 */
const count = n => Number.isSafeInteger(n) && n >= 0;
const outcomes = new Set(["unattempted", "held", "verified", "unknown", "partial", "prompt"]);
const uncertain = new Set(["unknown", "prompt", "partial"]);
const phases = new Map([
  ["working", "observe"], ["choose", "select"], ["confirm", "confirm"],
  ["ready", "observe"], ["stopped", "held"], ["done", "reconcile"], ["cancelled", "cancelled"]
]);

// Independently check what determines the displayed message. Never present labels,
// the request payload, or an unrecognized phase supplied by a different service.
function display(frame) {
  const v = frame?.next_view;
  const a = frame?.goal?.effects?.archive, n = frame?.goal?.effects?.note;
  if (frame?.version !== "report-view/1" || frame.ok !== true || frame.receipt !== null ||
      !phases.has(v?.phase) || !outcomes.has(a?.outcome) || !outcomes.has(n?.outcome)) return null;
  const proved = a.outcome === "verified";
  if (n.outcome === "verified" && !proved) return null;
  const pending = uncertain.has(a.outcome) || uncertain.has(n.outcome);
  const review = n.permission === "review";
  if (review && (v.phase !== "stopped" || !proved || n.outcome !== "unattempted")) return null;
  const recommendation = v.phase === "cancelled" ? "cancelled"
    : pending ? "reconcile"
    : proved && n.outcome === "verified" ? "complete"
    : review ? "review_note" : phases.get(v.phase);
  if (recommendation !== v.next) return null;
  // A raw phase of 'done' can outlive the provider proof. Suppress that word.
  const phase = v.phase === "done" && pending ? "unconfirmed" : v.phase;
  return Object.freeze({phase, archive: a.outcome, note: n.outcome, recommendation});
}

export class ReportReader {
  #bound = null;
  #pending = null;
  detach() {
    this.#pending = null;
    this.#bound = null;
  }
  bind(job, generation, stopEpoch) {
    this.detach(); // also invalidate same-job reconnects and invalid rebindings
    if (typeof job !== "string" || !job || !count(generation) || !generation || !count(stopEpoch)) {
      throw new TypeError("invalid status binding");
    }
    this.#bound = {job, generation, stopEpoch};
  }
  // The host retains this callback in the lexical scope of the corresponding
  // transport call. Never let an arriving response select its own callback.
  start() {
    if (!this.#bound) throw new Error("bind a report first");
    const token = this.#pending = {};
    const job = this.#bound.job;
    return Object.freeze({
      query: Object.freeze({call: "view", job}),
      receive: frame => {
        if (token !== this.#pending) return null;
        this.#pending = null;
        const v = frame?.next_view;
        const scope = this.#bound;
        if (v?.job !== job || v.stop_epoch !== scope.stopEpoch ||
            !count(v.generation) || v.generation < scope.generation) return null;
        const message = display(frame);
        if (message) scope.generation = v.generation;
        return message;
      }
    });
  }
}
