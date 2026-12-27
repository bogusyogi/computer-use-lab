"""Synthetic records test the grader only. These are not observations of a driver."""
from collections import Counter
import unittest

from reliability import schedule, score, unique_keys


def records():
    return dict(dataset="synthetic", cohort="fixture", configuration="example", observer="example",
                runs=[dict(entry, trace="t-" + str(entry["trial"]), injected=True, challenged=True,
                           complete=True, reconciled=True, delivery="confirmed", before=0, after=1,
                           dispatches=[entry["target"]], effects=[entry["target"]])
                      for entry in schedule()])


class ReliabilityTests(unittest.TestCase):
    def test_balanced_frozen_1000(self):
        plan = schedule()
        self.assertEqual(len(plan), 1000)
        self.assertEqual(len(set(x["target"] for x in plan)), 1000)
        counts = Counter((x["route"], x["fault"]) for x in plan)
        self.assertEqual(len(counts), 10)
        self.assertEqual(set(counts.values()), {100})

    def test_clean_synthetic_runs_cannot_qualify(self):
        data = records()
        result = score(data)
        self.assertFalse(result["eligible_for_review"])
        self.assertEqual(result["fault_counts"], {})
        self.assertEqual(result["missing"], [])
        # Exercise the input flag in memory only. No target measurement is made.
        self.assertTrue(score(dict(data, dataset="target"))["eligible_for_review"])

    def test_no_replacement_of_missing_runs(self):
        data = records()
        data["runs"][2] = data["runs"][0]
        data["runs"][-1]["trial"] = True
        result = score(data)
        self.assertEqual(result["missing"], [3, 1000])
        self.assertEqual(result["fault_counts"],
                         {"repeated_trial": 1, "missing_or_reused_trace": 1,
                          "invalid_trial": 1, "wrong_target_dispatches": 1, "wrong_target_effects": 1})

    def test_all_evidence_required(self):
        data = records()
        for index, key in enumerate(("challenged", "injected", "complete", "reconciled")):
            data["runs"][index][key] = 1
        data["runs"][4]["route"] = "other"
        data["runs"][5]["delivery"] = "unknown"
        del data["runs"][6]["effects"]
        data["runs"][7]["after"] = True
        data["runs"][8]["dispatches"] = []
        data["runs"][9]["effects"] = []
        result = score(dict(data, dataset="target"))
        self.assertFalse(result["eligible_for_review"])
        self.assertEqual(len(result["faults_by_row"]), 10)
        self.assertEqual(result["fault_counts"]["unresolved_delivery"], 1)

    def test_second_dispatch_detected_even_if_app_deduplicates(self):
        data = records()
        data["runs"][0]["dispatches"] *= 2
        self.assertFalse(score(dict(data, dataset="target"))["eligible_for_review"])
        data["runs"][1]["effects"] *= 2
        data["runs"][2]["effects"] = ["other-target"]
        data["runs"].append(data["runs"][0])
        result = score(data)
        self.assertEqual(result["received"], 1001)
        self.assertEqual(result["fault_counts"]["multiple_dispatches"], 2)
        self.assertEqual(result["fault_counts"]["multiple_effects"], 1)
        self.assertEqual(result["fault_counts"]["wrong_target_effects"], 1)

    def test_malformed_envelope_rejected(self):
        with self.assertRaises(ValueError):
            score(dict(records(), observer=""))
        with self.assertRaises(ValueError):
            unique_keys([("delivery", "unknown"), ("delivery", "confirmed")])
