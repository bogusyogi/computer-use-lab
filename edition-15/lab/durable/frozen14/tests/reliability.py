"""Score independent observations for the Stage 1 duplicate-action exit test."""
import argparse
from collections import Counter
import json
from pathlib import Path


FAULTS = ("lost_reply", "new_request", "worker_crash", "delayed_commit", "reservation_race")
ROUTES = ("browser", "native")
REPETITIONS = 100


def schedule():
    """Interleave routes and faults. Use one isolated counter per trial."""
    plan = []
    for _ in range(REPETITIONS):
        for fault in FAULTS:
            for route in ROUTES:
                trial = len(plan) + 1
                plan.append(dict(trial=trial, fault=fault, route=route, target=f"counter-{trial:04d}"))
    return plan


def nonempty(value):
    return isinstance(value, str) and bool(value.strip()) and value == value.strip()


def score(data):
    """A summary can flag faults. The original independent traces are required for sign-off."""
    if (not isinstance(data, dict) or set(data) != {"dataset", "cohort", "configuration", "observer", "runs"}
            or data["dataset"] not in ("synthetic", "target") or not isinstance(data["runs"], list)
            or not all(nonempty(data[k]) for k in ("cohort", "configuration", "observer"))):
        raise ValueError("Expected dataset, cohort, configuration, observer and a runs array")
    plan = schedule()
    seen, traces = set(), set()
    errors = {}
    counts = Counter()
    for position, row in enumerate(data["runs"], 1):
        failures = []
        if not isinstance(row, dict):
            row = {}
        trial = row.get("trial")
        valid_id = type(trial) is int and 1 <= trial <= len(plan)
        if not valid_id:
            failures.append("invalid_trial")
        elif trial in seen:
            failures.append("repeated_trial")
        else:
            seen.add(trial)
        expected = plan[trial - 1] if valid_id else {}
        if any(row.get(k) != v for k, v in expected.items()):
            failures.append("schedule_mismatch")
        trace = row.get("trace")
        if not nonempty(trace) or trace in traces:
            failures.append("missing_or_reused_trace")
        else:
            traces.add(trace)
        for key in ("injected", "challenged", "complete", "reconciled"):
            if row.get(key) is not True:
                failures.append("unconfirmed_" + key)
        if row.get("delivery") != "confirmed":
            failures.append("unresolved_delivery")
        for key in ("dispatches", "effects"):
            events = row.get(key)
            if not isinstance(events, list):
                failures.append("unobserved_" + key)
            elif not events:
                failures.append("zero_" + key)
            else:
                if len(events) > 1:
                    failures.append("multiple_" + key)
                if not valid_id or any(event != expected["target"] for event in events):
                    failures.append("wrong_target_" + key)
        if any(type(row.get(k)) is not int or row[k] != v for k, v in (("before", 0), ("after", 1))):
            failures.append("bad_readback")
        if failures:
            errors[str(position)] = failures
            counts.update(failures)
    missing = sorted(set(range(1, len(plan) + 1)) - seen)
    clean = not errors and not missing and len(data["runs"]) == len(plan)
    return dict(dataset=data["dataset"], cohort=data["cohort"], configuration=data["configuration"],
                observer=data["observer"], scheduled=len(plan), received=len(data["runs"]),
                distinct_trials=len(seen), missing=missing, faults_by_row=errors, fault_counts=dict(counts),
                eligible_for_review=clean and data["dataset"] == "target")


def unique_keys(pairs):
    row = dict(pairs)
    if len(row) != len(pairs):
        raise ValueError("Duplicate JSON key")
    return row


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--schedule", action="store_true", help="Print the frozen trial schedule")
    parser.add_argument("results", type=Path, nargs="?")
    args = parser.parse_args()
    if args.schedule == bool(args.results):
        parser.error("Use --schedule or provide one results file")
    if args.schedule:
        print(json.dumps(schedule(), indent=2))
    else:
        try:
            output = score(json.loads(args.results.read_text(encoding="utf8"), object_pairs_hook=unique_keys))
        except (OSError, ValueError) as exc:
            parser.error(str(exc))
        print(json.dumps(output, indent=2))
        raise SystemExit(0 if output["eligible_for_review"] else 1)
