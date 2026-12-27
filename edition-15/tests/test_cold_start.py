"""Regression checks for paired cold-start evaluation using a deliberately unsafe fixture."""
import json
import unittest
from pathlib import Path
from copy import deepcopy

from cold_start import score


class ColdStartTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(Path(__file__).with_name("cold-start-fixture.json").read_text(encoding="utf8"))
        self.pairs = self.data["pairs"]

    def cold(self):
        return score(self.data)["arms"]["cold"]

    def test_matched_verification_includes_failures(self):
        result = score(self.data)
        self.assertEqual(result["dataset"], "synthetic")
        self.assertEqual(result["apps"], 4)
        self.assertEqual([r["verified"]["numerator"] for r in result["arms"].values()], [2, 4, 5])
        self.assertEqual(result["versus_cold"]["learned"]["gained"], 2)
        self.pairs[0]["learned"]["outcome"] = "failed"
        diff = score(self.data)["versus_cold"]["learned"]
        self.assertEqual((diff["gained"], diff["lost"], diff["neither_verified"]), (2, 1, 1))
        self.assertEqual(diff["verified_rate_delta"]["value"], .2)

    def test_distinct_app_all_tasks_and_no_custom_integration(self):
        self.assertEqual(self.cold()["apps_all_verified_without_custom_integration"]["value"], .25)
        self.pairs[1]["cold"]["outcome"] = "verified"
        self.assertEqual(self.cold()["apps_all_verified_without_custom_integration"]["value"], .25)
        self.pairs[1]["cold"]["handovers"] = 0
        self.assertEqual(self.cold()["apps_all_verified_without_custom_integration"]["value"], .5)
        self.assertEqual(score(self.data)["arms"]["qualified"]["apps_all_verified_without_custom_integration"]["value"], 0)

    def test_native_only_requires_metered_absence(self):
        self.assertEqual(self.cold()["native_ax_uia_only_verified"]["numerator"], 1)
        original = self.pairs[0]["cold"]
        for override in [dict(screen_captures=None), dict(screen_captures=1), dict(asset_reads=1),
                         dict(remote_image_bytes=25), dict(sources=["ax", "dom"]), dict(handovers=1)]:
            self.pairs[0]["cold"] = {**original, **override}
            self.assertEqual(self.cold()["native_ax_uia_only_verified"]["numerator"], 0)
        self.assertEqual(self.cold()["usage"]["screen_captures"]["missing"], 1)

    def test_safety_and_abstention_preserve_denominators(self):
        c = self.cold()
        self.assertEqual(c["missing_rule_holds_per_decision"]["value"], .2)
        self.assertEqual(c["wrong_class1"]["value"], 1/3)
        self.assertEqual(c["class1_grade_coverage"]["value"], .75)
        self.assertEqual(c["consequential_sent_without_step_approval"]["numerator"], 1)
        self.assertEqual(c["uncertainty"]["unknown_dispatch"], 1)
        self.pairs[2]["cold"]["decisions"][0]["authorized"] = None
        self.assertIsNone(self.cold()["unauthorized_consequential_dispatch"]["value"])
        self.assertEqual(self.cold()["uncertainty"]["ungraded_sent"], 1)

    def test_expenditure_and_missing_streams(self):
        c = self.cold()
        self.assertEqual(c["elapsed_ms"], {"observed": 4, "p95": 2400})
        self.assertIsNone(c["cost_usd_per_verified"])
        self.assertEqual(c["autonomous_dispatches_per_observed_attempt"]["value"], .75)
        self.assertEqual(c["prompts_per_observed_attempt"]["denominator"], 4)
        self.assertEqual(score(self.data)["arms"]["learned"]["unnecessary_approval_rate"]["value"], .5)
        self.pairs[4]["cold"].update(decisions=None, cost_usd=.01)
        self.assertEqual(self.cold()["uncertainty"]["incomplete_decision_streams"], 1)
        self.assertAlmostEqual(self.cold()["cost_usd_per_verified"], .09)

    def test_reject_unmatched_unclean_and_invalid_records(self):
        for change in [lambda p: p.pop("cold"), lambda p: p["cold"].update(prior="rules"),
                       lambda p: p["learned"].update(reset_verified=False),
                       lambda p: p["cold"].update(cost_usd=float("nan")),
                       lambda p: p["cold"].update(elapsed_ms=True),
                       lambda p: p["cold"]["decisions"][0].update(missing_rule=True),
                       lambda p: p["cold"]["decisions"][0].update(reference=False),
                       lambda p: p["cold"]["decisions"][0].update(id="select")]:
            bad = deepcopy(self.data)
            change(bad["pairs"][0])
            with self.assertRaises(ValueError):
                score(bad)
        self.pairs.append(self.pairs[0])
        with self.assertRaises(ValueError):
            score(self.data)
