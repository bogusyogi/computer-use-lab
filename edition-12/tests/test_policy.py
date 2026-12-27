"""Executable policy illustrations. See chapter 08 for the outside observations still required."""
import json
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from policy import Assessment, classify, gate, demo_decision, planner, profile, PromptBudget, route_ok, sample_ok, usable_hint


def fixture(name):
    return json.loads((Path(__file__).resolve().parents[1]/"examples"/(name+".json")).read_text(encoding="utf8"))


class PolicyTests(unittest.TestCase):
    def setUp(self):
        self.records = fixture("DeviceRecords")
        self.rule = self.records["RegistryEntry"]
        self.scope = self.rule["scope"]
        self.now = self.rule["expires_at"] - 100
        self.route = fixture("Replies")[2]["receipt"]["route"]

    def evaluate(self, **overrides):
        data = dict(entries=[self.rule], scope=self.scope, now=self.now, facts=self.rule["preconditions"],
                    live=True, passive=True, prior=True)
        return classify(**{**data, **overrides})

    def test_T21_positive_and_missing_proofs(self):
        self.assertEqual(self.evaluate(), Assessment(1, "established", "qualified", "rule_matched"))
        for key in ("prior", "passive", "live"):
            a = self.evaluate(**{key: False})
            self.assertEqual((a.risk, a.certainty), ("unknown", "partial"))
        for fact in self.rule["preconditions"]:
            self.assertEqual(self.evaluate(facts=set(self.rule["preconditions"])-{fact}).risk, "unknown")
        self.assertEqual(self.evaluate(known_risk=2),
                         Assessment(2, "conflicting", "unresolved", "rule_conflict"))
        self.assertEqual(self.evaluate(tainted=True).risk, 2)
        self.assertEqual(self.evaluate(known_risk=2, tainted=True).risk, 3)
        self.assertEqual(gate(self.evaluate(tainted=True), "step")["decision"], "hand_over")

    def test_T22_no_rule_reuse_on_any_scope_change(self):
        for field in self.scope:
            scope = {**self.scope, field: "different"}
            self.assertEqual(self.evaluate(scope=scope).risk, "unknown", field)
        self.assertEqual(self.evaluate(now=self.now+100).risk, "unknown")
        a = self.evaluate(entries=[self.rule]*2)
        self.assertEqual((a.risk, a.certainty), ("unknown", "conflicting"))
        a = self.evaluate(entries=[])
        self.assertEqual((a.risk, a.certainty), ("unknown", "unknown"))

    def test_T23_independent_axes(self):
        self.assertEqual(gate(self.evaluate(), "denied")["decision"], "deny")
        self.assertEqual(gate(self.evaluate(entries=[]), "step")["decision"], "hand_over")
        send = self.evaluate(known_risk=2, conflict=True)
        self.assertEqual((send.risk, send.certainty), (2, "conflicting"))
        self.assertEqual(gate(send, "step")["decision"], "hand_over")
        self.assertEqual(gate(self.evaluate(), "plan")["decision"], "allow")
        self.assertEqual(gate(self.send(), "plan")["decision"], "ask")
        self.assertEqual(gate(self.send(), "plan")["grant"], "none")
        self.assertEqual(gate(self.send(), "step")["decision"], "allow")
        critical = self.send(tainted=True)
        self.assertEqual(critical.risk, 3)
        self.assertEqual(gate(critical, "step")["decision"], "hand_over")
        self.assertEqual(gate(critical, "step", typed_exception=True)["decision"], "allow")
        self.assertEqual(gate(critical, "plan", typed_exception=True)["prompt_kind"], "approval")
        untyped = Assessment(3, "established", "qualified", "rule_matched", False)
        self.assertEqual(gate(untyped, "step", typed_exception=True)["decision"], "hand_over")

    def test_T24_policy_change_after_review(self):
        self.assertEqual(gate(self.send(), "step", current=False)["decision"], "hold")

    def send(self, **overrides):
        scope = dict(self.scope, role="button", verb="app_command", operation="message.send", route="typed")
        facts = {"trusted_contract", "bound_account", "bound_object", "bound_destination",
                 "bound_payload", "bound_count"}
        return self.evaluate(**{**dict(entries=[], scope=scope, facts=facts), **overrides})

    def ordinary(self, operation, role, verb, specific, **overrides):
        scope = dict(self.scope, operation=operation, role=role, verb=verb)
        facts = {"ordinary_surface", "bounded_change", "none_indicated"} | specific
        return self.evaluate(**{**dict(entries=[], scope=scope, facts=facts), **overrides})

    def example(self, case, mode="standard", consent="plan", remaining=1):
        return demo_decision(case, mode, consent, remaining, self.rule)

    def test_T25_profile_defaults_and_intersection(self):
        b = self.records["ProfileBinding"]
        key = b["key"]
        wide = dict(profile="visual", ceiling="surface")
        narrow = dict(profile="strict", ceiling="off")
        self.assertEqual(profile(b, key, self.now, wide), ("adaptive", "region"))
        for field in key:
            self.assertEqual(profile(b, {**key, field: "other"}, self.now, wide), ("strict", "off"))
        for args in [(b, key, self.now, wide, narrow), (None, key, self.now, wide),
                     (b, key, b["expires_at"], wide)]:
            self.assertEqual(profile(*args), ("strict", "off"))

    def test_T26_time_frame_rate_scope_and_export(self):
        g = self.records["SamplingGrant"]
        args = dict(grant=g, current=g, mode="temporal", now=self.now, used=1, last=self.now-1,
                    local=True, active=True)
        self.assertTrue(sample_ok(**args))
        for override in [dict(used=g["max_frames"]), dict(now=g["expires_at"]), dict(mode="visual"),
                         dict(last=self.now-0.01), dict(active=False), dict(local=False), dict(grant=None),
                         dict(current=dict(g, region="other")), dict(current=dict(g, policy_rev="p99"))]:
            self.assertFalse(sample_ok(**{**args, **override}))

    def test_T27_select_planner(self):
        pref = dict(mode="auto", priority="privacy")
        local = dict(id="L", kind="local", qualified=True, allowed=True, available=True, terms_known=True,
                     within_limits=True, disclosure=0, completion_lower_bound=0.8, p95_ms=600, verified_cost=1)
        api = dict(local, id="A", kind="api", disclosure=1, completion_lower_bound=0.92,
                   p95_ms=400, verified_cost=2)
        self.assertEqual(planner(pref, [], host=True), "host")
        self.assertEqual(planner(pref, [], exact=True), "deterministic")
        self.assertEqual(planner(pref, []), "unavailable")
        for key in ("qualified", "allowed", "available", "terms_known", "within_limits"):
            self.assertEqual(planner(pref, [{**local, key: False}, api]), "A")
            self.assertEqual(planner(pref, [{**api, key: False}]), "unavailable")
        for mode, expected in [("local_only", "L"), ("api_only", "A"), ("none", "unavailable")]:
            self.assertEqual(planner(dict(pref, mode=mode), [api, local]), expected)
        for metric, expected in [("privacy", "L"), ("cost", "L"), ("latency", "A"), ("reliability", "A")]:
            self.assertEqual(planner(dict(pref, priority=metric), [api, local]), expected)

    def test_T28_uncertain_dispatch_precedes_replanning(self):
        self.assertEqual(gate(self.evaluate(), "plan", pending=True, satisfied=True)["decision"], "reconcile")
        self.assertFalse(route_ok(self.route, "current", same_state=True, live_lease=True, pending=True))

    def test_T29_no_implicit_placement_change(self):
        bg = dict(self.route, placement="isolated", interaction="background_only", impacts=[])
        self.assertTrue(route_ok(bg, "isolated", same_state=True, live_lease=False))
        self.assertFalse(route_ok(bg, "current", same_state=True, live_lease=True))
        self.assertFalse(route_ok(bg, "isolated", same_state=False, live_lease=True))
        for change in [dict(impacts=["focus"]), dict(impact_known=False), dict(deliver="foreground")]:
            self.assertFalse(route_ok({**bg, **change}, "isolated", same_state=True, live_lease=True))

    def test_T30_takeover_invalidates_lease(self):
        route = dict(self.route, deliver="foreground", impacts=["pointer"], lease="lease-1")
        self.assertTrue(route_ok(route, "current", same_state=True, live_lease=True))
        self.assertFalse(route_ok(route, "current", same_state=True, live_lease=False))

    def test_T31_perfect_history_never_replaces_qualification(self):
        h = dict(self.records["LearningHint"], verified=1000, trials=1000)
        self.assertTrue(usable_hint(h, h, self.now))
        self.assertEqual(self.evaluate(entries=[]).risk, "unknown")
        self.assertFalse(usable_hint(dict(h, verified=1001), h, self.now))

    def test_T32_drift_and_expiry(self):
        h = self.records["LearningHint"]
        self.assertFalse(usable_hint(h, h, h["expires_at"]))
        for field in ("key", "build", "provider_build", "qualification", "policy_rev", "topic"):
            self.assertFalse(usable_hint(h, {**h, field: "changed"}, self.now))

    def test_T33_atomic_prompt_budget_and_dedup(self):
        budget = PromptBudget(1)
        with ThreadPoolExecutor(2) as pool:
            outcomes = list(pool.map(budget.display, ["p1", "p2"]))
        self.assertCountEqual(outcomes, ["prompted", "budget_hold"])
        self.assertEqual(budget.display(next(iter(budget.shown))), "duplicate")
        self.assertEqual(budget.display("p3"), "budget_hold")
        self.assertEqual(gate(self.send(), "plan", remaining=0)["reason"], "budget_hold")
        self.assertEqual(gate(self.send(), "step", remaining=0)["decision"], "allow")

    def test_contextual_proof_without_registration(self):
        patterns = [
            ("list.scroll", "list", "scroll", {"viewport_only", "no_read_receipt_indicated"}),
            ("field.focus", "textbox", "focus", {"prior_focus_clean", "no_submit"}),
            ("menu.open", "menu_item", "invoke", {"prior_focus_clean", "opens_menu_only"}),
            ("tree.expand", "tree_item", "invoke", {"expands_only"}),
            ("tab.select", "tab", "select", {"local_navigation", "prior_focus_clean"}),
            ("chart.legend.position", "radio", "select", {"private_buffer", "sync_disabled", "no_submit"}),
            ("draft.edit", "textbox", "set_value", {"private_buffer", "sync_disabled", "no_submit"}),
        ]
        for op, role, verb, cues in patterns:
            a = self.ordinary(op, role, verb, cues)
            self.assertEqual(a, Assessment(1, "supported", "conventional", "ordinary_context"))
            self.assertEqual(gate(a, "plan")["decision"], "allow")
            self.assertEqual(gate(a, "denied")["decision"], "deny")
            self.assertEqual(self.ordinary(op, "custom", verb, cues).risk, "unknown")
            self.assertEqual(self.ordinary(op, role, verb, cues, operating_profile="strict").risk, "unknown")
            facts = cues | {"ordinary_surface", "bounded_change", "none_indicated"}
            for cue in facts:
                self.assertEqual(self.ordinary(op, role, verb, cues, facts=facts-{cue}).risk, "unknown", cue)
            for flag in ("live", "passive"):
                self.assertEqual(self.ordinary(op, role, verb, cues, **{flag: False}).risk, "unknown")
            for issue in ("blur_commits", "auto_submit", "unknown_persistence", "sensitive", "read_receipt"):
                a = self.ordinary(op, role, verb, cues | {issue})
                self.assertEqual(gate(a, "step")["decision"], "hand_over")
                if issue == "read_receipt":
                    self.assertEqual(a.risk, 2)
            if op in ("draft.edit", "chart.legend.position"):
                self.assertEqual(self.ordinary(op, role, verb, cues, prior=False).risk, "unknown")

    def test_conventional_does_not_inherit_qualification(self):
        scope = dict(self.scope, provider_build="newer")
        cues = {"private_buffer", "sync_disabled", "no_submit",
                "ordinary_surface", "bounded_change", "none_indicated"}
        self.assertEqual(self.evaluate(scope=scope, facts=cues).evidence_basis, "conventional")
        self.assertEqual(self.evaluate(scope=scope, facts=cues, operating_profile="strict").risk, "unknown")
        self.assertEqual(self.evaluate(facts=cues).risk, "unknown")
        for issue in ("blur_commits", "auto_submit", "shared_write", "unknown_persistence", "external_callback"):
            a = self.evaluate(facts=cues | set(self.rule["preconditions"]) | {issue})
            self.assertEqual(a.certainty, "conflicting")
            self.assertEqual(gate(a, "step")["decision"], "hand_over")
        self.assertEqual(self.evaluate(facts=cues, conflict=True).certainty, "conflicting")
        self.assertEqual(self.evaluate(entries=[], facts=cues, tainted=True).risk, 2)

    def test_known_send_needs_exact_independent_proof(self):
        self.assertEqual(self.send(), Assessment(2, "established", "constrained", "typed_binding", True))
        for profile_name in ("standard", "strict"):
            a = self.send(operating_profile=profile_name)
            self.assertEqual(gate(a, "plan")["prompt_kind"], "approval")
            self.assertEqual(gate(a, "step")["grant"], "step")
        facts = {"trusted_contract", "bound_account", "bound_object", "bound_destination",
                 "bound_payload", "bound_count"}
        for missing in facts:
            a = self.send(facts=facts-{missing})
            self.assertEqual(a.risk, 2)
            self.assertEqual(a.evidence_basis, "unresolved")
            self.assertEqual(gate(a, "plan")["decision"], "hand_over")
            self.assertEqual(gate(a, "step")["decision"], "hand_over")
            self.assertEqual(gate(a, "plan", recoverable=True)["decision"], "investigate")
        a = self.send(scope=dict(self.scope, operation="message.send", role="button", verb="invoke"))
        self.assertEqual(gate(a, "step")["decision"], "hand_over")
        self.assertEqual(gate(self.send(), "step", available=False)["decision"], "deny")

    def test_qualified_consequence_requires_binding(self):
        r = dict(self.rule, risk=2, external_effects="present", recovery="irreversible")
        del r["inverse"]
        self.assertEqual(self.evaluate(entries=[r]).evidence_basis, "unresolved")
        facts = set(r["preconditions"]) | {"bound_account", "bound_object", "bound_destination",
                                             "bound_payload", "bound_count"}
        a = self.evaluate(entries=[r], facts=facts)
        self.assertEqual(a.evidence_basis, "qualified")
        self.assertEqual(gate(a, "plan")["prompt_kind"], "approval")
        self.assertEqual(gate(a, "step")["decision"], "allow")
        for fact in ("bound_account", "bound_object", "bound_destination", "bound_payload", "bound_count"):
            a = self.evaluate(facts=facts-{fact}, tainted=True)
            self.assertEqual(a.evidence_basis, "unresolved")
            self.assertEqual(gate(a, "step")["decision"], "hand_over")

    def test_containment_must_be_proved(self):
        scope = dict(self.scope, operation="local.preview", role="button", verb="invoke")
        bounds = {"disposable", "no_network", "no_shared_storage", "no_credentials",
                  "no_shared_input", "no_external_effects"}
        facts = bounds | {"disposable_effect_bound"}
        for missing in bounds:
            a = self.evaluate(entries=[], scope=scope, facts=facts-{missing}, operating_profile="isolated")
            self.assertEqual(gate(a, "step")["decision"], "deny")
        a = self.evaluate(entries=[], scope=scope, facts=bounds, operating_profile="isolated")
        self.assertEqual(gate(a, "plan")["decision"], "hand_over")
        self.assertEqual(self.example("sandbox", "isolated")["decision"], "allow")
        self.assertEqual(self.example("sandbox", "standard")["decision"], "hand_over")
        self.assertEqual(self.example("share", "isolated", "step")["decision"], "deny")
        self.assertEqual(self.example("unknown", "isolated", "step")["decision"], "hand_over")

    def test_ask_investigate_handover_and_noop(self):
        self.assertEqual(self.example("protected", consent="step")["decision"], "deny")
        self.assertEqual(self.example("unbound", consent="step")["decision"], "investigate")
        self.assertEqual(self.example("ambiguous")["prompt_kind"], "clarification")
        self.assertEqual(self.example("expired")["prompt_kind"], "takeover")
        self.assertEqual(self.example("unknown", consent="step")["decision"], "hand_over")
        self.assertEqual(self.example("private", "strict")["decision"], "hand_over")
        self.assertEqual(self.example("qualified", "strict")["decision"], "allow")
        self.assertEqual(gate(self.evaluate(), "plan", needs_step=True)["prompt_kind"], "approval")
        self.assertEqual(gate(self.evaluate(), "plan", satisfied=True)["decision"], "skip")
        self.assertEqual(gate(self.evaluate(), "plan", route=False)["decision"], "hold")
        self.assertEqual(gate(self.send(), "plan", clarify=True, recoverable=True)["decision"], "investigate")
        for name in ("unknown", "share", "ambiguous"):
            held = self.example(name, remaining=0)
            self.assertEqual((held["decision"], held["reason"], held["prompt_kind"]),
                             ("hold", "budget_hold", "none"))

    def test_reader_cases_always_preserve_consequential_guards(self):
        for case in ("private", "scroll", "share", "unbound", "expired", "qualified", "unknown",
                     "ambiguous", "protected", "sandbox"):
            for mode in ("strict", "standard", "isolated"):
                for consent in ("plan", "step", "denied"):
                    for remaining in (0, 1):
                        d = self.example(case, mode, consent, remaining)
                        if consent == "denied":
                            self.assertEqual(d["decision"], "deny")
                        if d["decision"] != "allow":
                            self.assertEqual(d["grant"], "none")
                        elif d["risk"] in (2, 3):
                            self.assertEqual(d["grant"], "step")
                            self.assertEqual(d["certainty"], "established")
                        elif d["evidence_basis"] == "conventional":
                            self.assertEqual(mode, "standard")
                        if remaining == 0:
                            self.assertEqual(d["prompt_kind"], "none")
