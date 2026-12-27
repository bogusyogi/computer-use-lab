"""Validate each named wire direction and local record against the delivered schema."""
from copy import deepcopy
import json
from pathlib import Path
import unittest

from jsonschema import Draft202012Validator


def read(name):
    return json.loads((Path(__file__).resolve().parents[1]/"examples"/(name+".json")).read_text(encoding="utf8"))


class ProtocolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.schema = read("Core.schema")
        cls.root = Draft202012Validator(cls.schema)
        cls.calls = read("Requests")
        cls.replies = read("Replies")
        cls.local = read("DeviceRecords")
        cls.bundle = cls.replies[2]
        cls.receipt = cls.bundle["receipt"]

    def named(self, name):
        return Draft202012Validator({"$defs": self.schema["$defs"], "$ref": "#/$defs/"+name})

    def test_envelope_direction_and_pairs(self):
        answers = ["Opened", "View", "ActResult", "Checked", "Status", "Stopped"]
        self.assertEqual([c["method"] for c in self.calls], ["open", "observe", "act", "check", "status", "stop"])
        self.assertEqual(len(self.replies), 6)
        for c, r, name in zip(self.calls, self.replies, answers):
            self.named("Request").validate(c)
            self.named(name).validate(r)
            self.assertFalse(self.named("Request").is_valid(r))
            self.assertEqual(c["request_id"], r["request_id"])
            self.assertEqual((c["v"], r["v"]), (3, 3))

    def test_policy_fields_mandatory(self):
        for obj, keys in [(self.calls[0], ["planner", "perception", "placement", "budget"]),
                          (self.replies[0], ["planner", "policy_rev", "limits"]),
                          (self.replies[1], ["policy_rev"]), (self.calls[2], ["policy_rev"]),
                          (self.bundle, ["receipt","next_view"]), (self.replies[4],["allowances"])]:
            for missing in keys:
                bad = deepcopy(obj)
                del bad[missing]
                self.assertFalse(self.root.is_valid(bad), missing)

    def test_non_wire_policy_records(self):
        for name, record in self.local.items():
            self.named(name).validate(record)
            self.assertFalse(self.root.is_valid(record))
            self.assertFalse(self.root.is_valid(dict(self.calls[0], **{name: record})))
            req = dict(self.calls[0]["requirements"][0], **{name: record})
            self.assertFalse(self.root.is_valid(dict(self.calls[0], requirements=[req])))

    def test_qualified_class1_requires_rule_proof_and_recovery(self):
        reg = self.local["RegistryEntry"]
        for change in [dict(recovery="irreversible"), dict(external_effects="present"),
                       dict(evidence=[]), dict(preconditions=[])]:
            self.assertFalse(self.named("RegistryEntry").is_valid({**reg, **change}))
        self.assertFalse(self.named("RegistryEntry").is_valid({k:v for k,v in reg.items() if k!="inverse"}))
        for field in ("rule", "rule_rev", "proof", "certainty", "authority", "policy_rev", "prompt_kind", "operating_profile", "evidence_basis"):
            r = deepcopy(self.receipt)
            del r["gate"][field]
            self.assertFalse(self.named("Receipt").is_valid(r), field)

    def test_unconfirmed_and_denied_cannot_dispatch(self):
        for result in read("Decisions"):
            r = result["receipt"]
            self.named("Receipt").validate(r)
            self.assertEqual(r["dispatch"], "not_sent")
            self.assertFalse(self.named("Receipt").is_valid(dict(r, dispatch="sent")))
        r = read("Uncertain")["receipt"]
        self.named("Receipt").validate(r)
        self.assertFalse(self.named("Receipt").is_valid(dict(r, gate=read("Decisions")[0]["receipt"]["gate"])))

    def test_class2_and_typed_class3(self):
        r = deepcopy(self.receipt)
        r["gate"] = dict(r["gate"], risk=2, grant="step", evidence_basis="constrained")
        for k in ("rule", "rule_rev"):
            del r["gate"][k]
        self.named("Receipt").validate(r)
        r["gate"]["risk"] = 3
        self.assertFalse(self.named("Receipt").is_valid(r))
        r["route"]["deliver"] = "typed"
        self.named("Receipt").validate(r)
        r["gate"]["grant"] = "plan"
        self.assertFalse(self.named("Receipt").is_valid(r))

    def test_profile_cannot_persist_image_export(self):
        b = self.local["ProfileBinding"]
        p = dict(b["perception"], remote_images=True)
        self.named("Perception").validate(p)
        self.assertFalse(self.named("ProfileBinding").is_valid(dict(b, perception=p)))
        for profile in ("strict", "adaptive", "visual", "temporal"):
            for ceiling in ("off", "region", "surface"):
                self.assertEqual(self.named("Perception").is_valid(dict(p, profile=profile, ceiling=ceiling)),
                                 (profile=="strict") == (ceiling=="off"))

    def test_sampling_grant_requires_scope_and_positive_bounds(self):
        g = self.local["SamplingGrant"]
        for key in g:
            self.assertFalse(self.named("SamplingGrant").is_valid({k:v for k,v in g.items() if k!=key}))
        for field in ("max_fps", "max_frames", "expires_at"):
            self.assertFalse(self.named("SamplingGrant").is_valid({**g, field:0}))

    def test_runner_qualification(self):
        for kind in ("api", "local"):
            planner = dict(kind=kind, reason="selected")
            self.assertFalse(self.named("PlannerResult").is_valid(planner))
            self.named("PlannerResult").validate(dict(planner, qualification="Q4"))

    def test_background_and_lease(self):
        for r in [self.receipt, read("Uncertain")["receipt"]]:
            route = dict(r["route"], interaction="background_only", impacts=[])
            self.named("Receipt").validate(dict(r, route=route))
            for change in [dict(impacts=["dialog"]), dict(impact_known=False),
                           dict(deliver="foreground", lease="L1")]:
                self.assertFalse(self.named("Receipt").is_valid(dict(r, route={**route, **change})))
            route = dict(r["route"], impacts=["keyboard"])
            self.assertFalse(self.named("Receipt").is_valid(dict(r, route=route)))
            self.named("Receipt").validate(dict(r, route=dict(route, lease="L1")))

    def test_hints_cannot_hold_authority(self):
        h = self.local["LearningHint"]
        for change in (dict(grant="plan"), dict(risk=1), dict(topic="approve"), dict(verified=-1)):
            self.assertFalse(self.named("LearningHint").is_valid({**h, **change}))

    def test_budget_requires_nonnegative_count_and_consistent_hold(self):
        b = self.calls[0]["budget"]
        self.named("Budget").validate(dict(b, max_prompts=0))
        for value in (-1, True, None):
            self.assertFalse(self.named("Budget").is_valid(dict(b, max_prompts=value)))
        r = read("Decisions")[-1]["receipt"]
        for change in [dict(next="ask"), dict(goal=dict(r["goal"], state="running")),
                       dict(interruption=dict(r["interruption"], remaining=1))]:
            self.assertFalse(self.named("Receipt").is_valid({**r, **change}))

    def test_new_profiles_with_no_registry(self):
        cold=read("ColdAction")
        self.named("ActResult").validate(cold)
        for change in [dict(operating_profile="strict"),dict(operating_profile="isolated"),
                       dict(risk=2),dict(certainty="established"),dict(evidence_basis="unresolved")]:
            bad=deepcopy(cold)
            bad["receipt"]["gate"].update(change)
            self.assertFalse(self.root.is_valid(bad), change)

    def test_simulator_gates_match_wire(self):
        from policy import demo_decision
        for case in ("private","scroll","qualified","share","unbound","expired","unknown","ambiguous","protected","sandbox"):
            for mode in ("standard","strict","isolated"):
                for consent in ("denied","plan","step"):
                    for n in (0,1):
                        g=demo_decision(case,mode,consent,n,self.local["RegistryEntry"])
                        del g["reason"]
                        if g["evidence_basis"]=="qualified":
                            g.update(rule="chart.legend.position",rule_rev="7")
                        if g["evidence_basis"]!="unresolved":
                            g.update(proof=["live"])
                        self.named("Gate").validate(dict(g,policy_rev="current",operating_profile=mode))

    def test_unknown_effect_never_asks_for_permission(self):
        r=read("Decisions")[3]["receipt"]
        self.assertEqual(r["gate"]["prompt_kind"], "clarification")
        r["gate"].update(authority="approval_required", prompt_kind="approval")
        self.assertFalse(self.named("Receipt").is_valid(r))

    def test_binding_and_limit(self):
        send=read("Send")
        self.named("Requirement").validate(send)
        for field in send["binding"]:
            bad=deepcopy(send)
            del bad["binding"][field]
            self.assertFalse(self.named("Requirement").is_valid(bad))
        for field in ("payload","destination"):
            bad=deepcopy(send)
            bad["binding"][field]={"kind":"none"}
            self.assertFalse(self.named("Requirement").is_valid(bad))
        self.assertFalse(self.named("Requirement").is_valid(dict(send,limit=0)))
        self.assertFalse(self.named("Requirement").is_valid(dict(self.calls[0]["requirements"][1],limit=1)))

    def test_stateful_send_authorization(self):
        from invariants import authorize
        s=read("Send")
        binding=s["binding"]
        row=dict(self.receipt["allowance"], requirement=s["key"], binding=binding, consumed=0)
        authorize(row,"R7","a42",binding)
        for field in ("account","object","revision","verb","destination","payload"):
            other=deepcopy(binding)
            if field=="destination":
                other[field]["id"]="recipient-2"
            elif field=="payload":
                other[field]["revision"]="v2"
            else:
                other[field]="changed"
            with self.assertRaises(ValueError):
                authorize(row,"R7","a42",other)
        for delta in (dict(consumed=1),dict(reserved=1,pending=["op317"]),dict(id="b42"),dict(requirement="R8")):
            with self.assertRaises(ValueError):
                authorize({**row,**delta},"R7","a42",binding)

    def test_status_balances_and_uncertain_delivery(self):
        from invariants import status_ok, balances
        rec=read("Recovery")
        for name in ("pending_status","settled_status"):
            status_ok(self.replies[0],rec[name])
        status_ok(self.replies[0],self.replies[4])
        settled=rec["settled_status"]
        self.assertEqual(settled["receipt"], rec["pending"]["receipt"])
        self.assertEqual(settled["allowances"][0]["consumed"],1)
        x=rec["pending_status"]["allowances"][0]
        for field in ("reserved","authorized","consumed","binding","pending"):
            self.assertFalse(self.named("Allowance").is_valid({k:v for k,v in x.items() if k!=field}))
        for bad in (dict(x, consumed=1),dict(x,pending=[]),dict(x,pending=["op318"]),
                    dict(x,binding=dict(x["binding"],revision="other"))):
            with self.assertRaises(ValueError):
                status_ok(self.replies[0], dict(rec["pending_status"], allowances=[bad]))
        with self.assertRaises(ValueError):
            balances([x,dict(x,id="second",requirement="R9")])

    def test_one_result_preserves_receipt(self):
        from invariants import check_result
        args=(self.replies[0], self.replies[1], self.calls[2])
        check_result(*args,self.bundle)
        check_result(*args,read("ColdAction"))
        self.assertFalse(self.root.is_valid(self.receipt))
        for key in ("replay","deadline","pending"):
            alternative=read("Recovery")[key]
            self.named("ActResult").validate(alternative)
            check_result(*args,alternative)
            if key!="pending":
                self.assertEqual(alternative["receipt"],self.receipt)
            self.assertEqual(alternative["next_view"]["state"],"unavailable")
        for name in ("gate","route","interruption","allowance"):
            bad=deepcopy(self.bundle)
            del bad["receipt"][name]
            self.assertFalse(self.named("ActResult").is_valid(bad))

    def test_reject_stale_or_unrelated_next_view(self):
        from invariants import check_result
        for change in (dict(request_id="old"),dict(task="other"),dict(surface="new"),dict(snapshot="s92"),
                       dict(view_epoch=31),dict(policy_rev="p16"),dict(intent_rev=4),dict(lease_epoch=9),
                       dict(nodes=self.replies[1]["nodes"]),dict(scope="other")):
            bad=deepcopy(self.bundle)
            bad["next_view"].update(change)
            self.named("ActResult").validate(bad)
            with self.assertRaises(ValueError):
                check_result(self.replies[0],self.replies[1],self.calls[2],bad)
        self.assertFalse(self.root.is_valid(dict(read("Uncertain"),next_view=self.bundle["next_view"])))

