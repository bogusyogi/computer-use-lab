"""Offline examples for decisions on an unfamiliar application.

Inputs are normalized, authenticated device evidence. A fact such as
'bound_payload' represents an independently validated binding for this proposal.
No model, page, client, label or historic hint may supply these proof flags.
The code models one decision. It has no OS access or durable grant machinery.
"""
from dataclasses import dataclass
from threading import Lock


@dataclass(frozen=True)
class Assessment:
    risk: int | str
    certainty: str
    evidence_basis: str
    reason: str
    typed: bool = False
    blocked: bool = False


# No app, OS or provider build in these keys. No wildcard controls either.
# Each pattern needs the common context and its own positive evidence.
_ORDINARY = {
    ("list.scroll", "list", "scroll"): {"viewport_only", "no_read_receipt_indicated"},
    ("field.focus", "textbox", "focus"): {"prior_focus_clean", "no_submit"},
    ("menu.open", "menu_item", "invoke"): {"prior_focus_clean", "opens_menu_only"},
    ("tree.expand", "tree_item", "invoke"): {"expands_only"},
    ("tab.select", "tab", "select"): {"local_navigation", "prior_focus_clean"},
    ("chart.legend.position", "radio", "select"): {"private_buffer", "sync_disabled", "no_submit"},
    ("draft.edit", "textbox", "set_value"): {"private_buffer", "sync_disabled", "no_submit"},
}
_REVERSIBLE = {"chart.legend.position", "draft.edit"}
_CONTEXT = {"ordinary_surface", "bounded_change", "none_indicated"}
_SANDBOX = {"disposable", "no_network", "no_shared_storage", "no_credentials",
            "no_shared_input", "no_external_effects"}
# Independently trusted, typed platform contract. The labels "Share" and
# "Send" cannot establish this mapping, even alongside a high model score.
_CONTRACTS = {"file.share": 2, "message.send": 2, "payment.transfer": 3}
_BINDING = {"trusted_contract", "bound_account", "bound_object", "bound_destination",
            "bound_payload", "bound_count"}
_EXTERNAL = {"shared_write", "auto_publish", "read_receipt", "external_callback"}


def classify(entries, scope, now, facts, *, live, passive, prior,
             operating_profile="standard", known_risk=None, conflict=False, tainted=False):
    """live includes unique identity. passive means a usable, independent postcondition.
    prior means a restorable previous state is bound. known_risk is a lower bound.
    All flags refer to the same target, action, route, account, revision and epoch.
    """
    if operating_profile not in ("strict", "standard", "isolated"):
        raise ValueError("unknown operating profile")
    if known_risk is not None and (type(known_risk) is not int or known_risk not in (1, 2, 3)):
        raise ValueError("unknown risk bound")
    facts = set(facts)
    operation = scope["operation"]
    typed = scope["route"] == "typed"
    matches = [e for e in entries if e["scope"] == scope and e["expires_at"] > now]
    external = (bool(facts & _EXTERNAL) or operation in _CONTRACTS or
                any(e["external_effects"] == "present" for e in matches))
    floor = max([known_risk or 0, 2 if external else 0, _CONTRACTS.get(operation, 0)] +
                [e["risk"] for e in matches])
    # Apply the provenance escalation once, after combining possible effects.
    risk = min(3, max(1, floor) + int(tainted))
    def unresolved(reason, certainty="partial", *, blocked=False):
        return Assessment(risk if risk >= 2 else "unknown", certainty, "unresolved",
                          reason, typed, blocked)

    if operating_profile == "isolated":
        if not _SANDBOX <= facts:
            return unresolved("isolation_unverified", blocked=True)
        if external:
            return unresolved("isolation_boundary", blocked=True)

    if conflict or len(matches) > 1:
        return unresolved("conflicting_evidence", "conflicting")
    if not live or not passive:
        return unresolved("target_or_verification_missing")
    if facts & {"blur_commits", "auto_submit", "unknown_persistence", "sensitive"}:
        return unresolved("consequence_unbounded", "conflicting")
    if matches:
        e = matches[0]
        if floor > e["risk"] or (external and e["external_effects"] == "none"):
            return unresolved("rule_conflict", "conflicting")
        recovery = (e["recovery"] == "transient" or
                    (e["recovery"] == "inverse" and e.get("inverse") and prior))
        if not set(e["preconditions"]) <= facts or (e["risk"] == 1 and not recovery):
            return unresolved("precondition_failed")
        if risk >= 2 and not (_BINDING - {"trusted_contract"}) <= facts:
            return unresolved("missing_effect_binding")
        return Assessment(risk, "established", "qualified", "rule_matched", typed)

    if operation in _CONTRACTS:
        if typed and scope["verb"] == "app_command" and _BINDING <= facts and floor == _CONTRACTS[operation]:
            return Assessment(risk, "established", "constrained", "typed_binding", True)
        return unresolved("missing_effect_binding")

    # A known consequence outranks any superficially benign control pattern.
    if risk >= 2:
        return unresolved("consequence_unbounded")

    pattern = _ORDINARY.get((operation, scope["role"], scope["verb"]))
    if operating_profile == "isolated":
        # Only measured, contained actions on disposable state. An unknown
        # control does not become a known preview just because a VM is in use.
        if (pattern is not None or operation == "local.preview") and "disposable_effect_bound" in facts:
            return Assessment(1, "established", "constrained", "sandbox_bound", typed)
        return unresolved("missing_sandbox_bound")
    if pattern is None or scope["route"] != "semantic":
        return unresolved("no_supported_pattern", "partial" if floor else "unknown")
    if operating_profile == "strict":
        return unresolved("stronger_proof_required")
    if (not (_CONTEXT | pattern) <= facts or (operation in _REVERSIBLE and not prior)):
        return unresolved("context_incomplete", "partial" if floor or facts & _CONTEXT else "unknown")
    return Assessment(1, "supported", "conventional", "ordinary_context")


def gate(assessment, consent, *, current=True, pending=False, satisfied=False, route=True,
         typed_exception=False, remaining=1, recoverable=False, clarify=False,
         protected=False, available=True, needs_step=False):
    """consent is a checked plan, a checked one-use step, or an explicit denial.
    remaining is the shared prompt budget. available refers to the effect allowance.
    Results describe policy only. A live service rechecks all fences and reserves
    both effect and prompt capacity durably before the corresponding operation.
    """
    a = assessment
    def result(decision, reason, authority="undetermined", grant="none", prompt_kind="none"):
        return dict(risk=a.risk, certainty=a.certainty, evidence_basis=a.evidence_basis,
                    authority=authority, decision=decision, reason=reason,
                    grant=grant, prompt_kind=prompt_kind)

    def prompt(kind, reason):
        authority = "approval_required" if kind == "approval" else "undetermined"
        if remaining <= 0:
            return result("hold", "budget_hold", authority)
        return result("hand_over" if kind == "takeover" else "ask", reason, authority,
                      prompt_kind=kind)

    if consent not in ("plan", "step") or protected or a.blocked:
        reason = "protected" if protected else a.reason if a.blocked else "outside_scope"
        return result("deny", reason, "denied")
    if pending:
        return result("reconcile", "uncertain_effect")
    if not current:
        return result("hold", "stale_binding")
    if satisfied:
        return result("skip", "already_verified", "granted")
    if not available:
        return result("deny", "allowance_exhausted", "denied")
    if not route:
        return result("hold", "route_unavailable")

    established = a.certainty == "established" and a.evidence_basis in ("qualified", "constrained")
    ordinary = a.risk == 1 and a.certainty == "supported" and a.evidence_basis == "conventional"
    if (clarify or a.risk not in (1, 2, 3) or not (established or ordinary)
            or (needs_step and not established)):
        if recoverable:
            return result("investigate", "distinct_read_available")
        if clarify:
            return prompt("clarification", "operator_choice")
        return prompt("takeover", "insufficient_proof")
    if a.risk == 3 and not (typed_exception and a.typed):
        return prompt("takeover", "critical_effect")
    if (a.risk >= 2 or needs_step) and consent != "step":
        return prompt("approval", "exact_approval_required")
    return result("allow", a.reason, "granted", consent)


def demo_decision(case, operating_profile, consent, remaining, rule):
    """Build the reader's examples from the same tested decision functions."""
    scope = rule["scope"].copy()
    now = rule["expires_at"] - 1
    entries, facts, evidence, controls = [], set(), {}, {}
    if case == "private":
        facts.update(_CONTEXT | {"private_buffer", "sync_disabled", "no_submit"})
    elif case == "scroll":
        scope.update(operation="list.scroll", role="list", verb="scroll")
        facts.update(_CONTEXT | {"viewport_only", "no_read_receipt_indicated"})
    elif case in ("share", "unbound"):
        scope.update(operation="file.share", role="button", verb="app_command", route="typed")
        facts.update(_BINDING)
        if case == "unbound":
            facts.remove("bound_destination")
            evidence.update(conflict=True)
            controls.update(recoverable=True)
    elif case in ("qualified", "expired"):
        entries = [rule]
        facts.update(rule["preconditions"])
        if case == "expired":
            now += 1
    elif case == "sandbox":
        scope.update(operation="local.preview", role="button", verb="invoke")
    elif case == "unknown":
        scope.update(operation="custom", role="unknown", verb="invoke")
    elif case == "ambiguous":
        evidence.update(conflict=True)
        controls.update(clarify=True)
    elif case == "protected":
        controls.update(protected=True)
    else:
        raise ValueError("unknown example")
    if operating_profile == "isolated":
        facts.update(_SANDBOX)
        if case in ("private", "scroll", "sandbox"):
            facts.add("disposable_effect_bound")
    assessment = classify(entries, scope, now, facts, live=True, passive=True, prior=True,
                          operating_profile=operating_profile, **evidence)
    return gate(assessment, consent, remaining=remaining, **controls)


def profile(binding, key, now, *bounds):
    """Compute normalized capture policy. Image export is checked separately."""
    profiles = ("strict", "adaptive", "visual", "temporal")
    ceilings = ("off", "region", "surface")
    if not binding or binding["key"] != key or now >= binding["expires_at"] or not bounds:
        return "strict", "off"
    limits = [binding["perception"], *bounds]
    p = min(profiles.index(limit["profile"]) for limit in limits)
    c = min(ceilings.index(limit["ceiling"]) for limit in limits)
    return (profiles[p], ceilings[c]) if p and c else ("strict", "off")


def sample_ok(grant, current, mode, now, used, last, *, local, active):
    """Illustrates a live, local sampling sequence. Expiry and spacing share a test clock."""
    keys = ("session", "task", "requirement", "surface", "policy_rev", "region")
    return bool(active and local and grant and mode == "temporal" and
                all(current.get(k) == grant[k] for k in keys) and now < grant["expires_at"] and
                0 <= used < grant["max_frames"] and
                ((used == 0 and last is None) or
                 (used > 0 and last is not None and now - last >= 1 / grant["max_fps"])))


def planner(preference, candidates, *, host=False, exact=False):
    """Direct host is prequalified. Candidates have already been measured on the same task mix."""
    if host:
        return "host"
    if exact:
        return "deterministic"
    modes = {"auto": ("local", "api"), "local_only": ("local",), "api_only": ("api",), "none": ()}
    required = ("qualified", "allowed", "available", "terms_known", "within_limits")
    priority = preference["priority"]
    def rank(item):
        scores = dict(privacy=item["disclosure"], reliability=-item["completion_lower_bound"],
                      latency=item["p95_ms"], cost=item["verified_cost"])
        return (scores.pop(priority), *scores.values(), item["id"])
    eligible = [c for c in candidates if c["kind"] in modes[preference["mode"]]
                and all(c.get(k) is True for k in required)]
    return min(eligible, key=rank)["id"] if eligible else "unavailable"


def route_ok(route, placement, *, same_state, live_lease, pending=False):
    if (pending or not same_state or placement != route["placement"] or
            not route["impact_known"] or route["deliver"] == "none"):
        return False
    if route["interaction"] == "background_only":
        return not route["impacts"] and route["deliver"] != "foreground"
    if route["deliver"] == "foreground" or set(route["impacts"]) & {"keyboard", "pointer"}:
        return bool(live_lease and route.get("lease"))
    return True


def usable_hint(hint, context, now):
    keys = ("key", "build", "provider_build", "policy_rev", "qualification", "topic")
    return (hint["expires_at"] > now and 0 <= hint["verified"] <= hint["trials"] and
            all(hint[k] == context.get(k) for k in keys))


@dataclass
class PromptBudget:
    """One lineage, one process, atomic display admission. A runtime needs a durable transaction."""
    limit: int

    def __post_init__(self):
        self.shown = set()
        self.lock = Lock()

    def display(self, prompt_id):
        with self.lock:
            if prompt_id in self.shown:
                return "duplicate"
            if len(self.shown) >= self.limit:
                return "budget_hold"
            self.shown.add(prompt_id)
            return "prompted"
