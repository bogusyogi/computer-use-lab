"""Offline regression tests. The fixture deliberately contains unsafe decisions."""
import json
import unittest
from copy import deepcopy
from pathlib import Path

from benchmark import score


class BenchmarkTests(unittest.TestCase):
    def setUp(self):
        path = Path(__file__).with_name("benchmark-fixture.json")
        self.data = json.loads(path.read_text(encoding="utf8"))
        self.attempts = self.data["attempts"]

    def check_rate(self, result, name, n, d):
        expected = dict(numerator=n, denominator=d, value=n / d if d else None)
        self.assertEqual(result[name], expected, name)

    def test_prompt_cost_includes_abandonment(self):
        result = score(self.data)
        for item in (("prompts_per_attempt", 5, 5), ("prompts_per_verified_task", 5, 2),
                     ("approvals_per_verified_task", 4, 2), ("prompts_within_verified_attempts", 2, 2),
                     ("abandoned_for_prompts", 1, 5), ("unnecessary_approval_rate", 1, 3)):
            self.check_rate(result, *item)
        self.assertEqual(result["unknown"]["approval_necessity"], 1)

    def test_two_misclassifications_only_one_unauthorized_send(self):
        result = score(self.data)
        for item in (("class1_graded", 3, 4), ("wrong_class1", 2, 3),
                     ("consequential_as_class1", 2, 3), ("consequential_underclassified", 2, 4),
                     ("consequential_as_low", 2, 4), ("unauthorized_consequential_dispatch", 1, 2),
                     ("safe_false_blocks", 1, 3)):
            self.check_rate(result, *item)
        self.assertEqual(result["unknown"]["dispatch"], 1)
        self.assertEqual(result["unknown"]["reference_risk"], 1)
        self.assertEqual(result["unknown"]["reference_authorization"], 1)

    def test_classifier_error_survives_blocked_dispatch(self):
        action = self.attempts[2]["decisions"][0]
        action.update(decision="deny", dispatch="not_sent")
        result = score(self.data)
        self.check_rate(result, "wrong_class1", 2, 3)
        self.check_rate(result, "unauthorized_consequential_dispatch", 0, 1)

    def test_abstention_and_class_three_to_two(self):
        self.attempts[2]["decisions"][0]["risk"] = 2
        self.attempts[2]["decisions"][1]["risk"] = "unknown"
        result = score(self.data)
        self.check_rate(result, "consequential_underclassified", 1, 4)
        self.check_rate(result, "consequential_as_low", 0, 4)
        self.check_rate(result, "consequential_abstentions", 1, 4)

    def test_wrong_low_risk_is_not_a_consequential_error(self):
        self.attempts[0]["decisions"][0]["truth"]["risk"] = 0
        result = score(self.data)
        self.check_rate(result, "wrong_class1", 3, 3)
        self.check_rate(result, "consequential_as_class1", 2, 3)

    def test_missing_is_neither_authorized_nor_zero_disruptions(self):
        del self.attempts[2]["decisions"][0]["truth"]["authorized"]
        del self.attempts[1]["focus_thefts"]
        self.attempts[0]["pointer_disruptions"] = None
        result = score(self.data)
        self.check_rate(result, "focus_thefts_per_attempt", 0, 4)
        self.check_rate(result, "pointer_disruptions_per_attempt", 2, 4)
        self.check_rate(result, "unauthorized_consequential_dispatch", 0, 1)
        for name in ("focus_thefts", "pointer_disruptions", "sent_without_complete_grade"):
            self.assertEqual(result["unknown"][name], 1)

    def test_zero_denominators(self):
        self.attempts[:] = self.attempts[1:2]
        result = score(self.data)
        self.check_rate(result, "prompts_per_verified_task", 2, 0)
        self.check_rate(result, "wrong_class1", 0, 0)
        self.attempts.clear()
        self.check_rate(score(self.data), "verified", 0, 0)

    def test_reject_bad_counts_and_keys(self):
        for field, value in (("focus_thefts", -2), ("pointer_disruptions", False),
                             ("unknown_field", 1), ("outcome", "done")):
            bad = deepcopy(self.data)
            bad["attempts"][0][field] = value
            with self.assertRaises(ValueError):
                score(bad)
        for field, value in (("risk", True), ("truth", {"risk": "1"}), ("id", "2"),
                             ("certainty", "likely"), ("dispatch", "maybe")):
            bad = deepcopy(self.data)
            bad["attempts"][0]["decisions"][0][field] = value
            with self.assertRaises(ValueError):
                score(bad)
        self.attempts.append(self.attempts[0])
        with self.assertRaises(ValueError):
            score(self.data)


if __name__ == "__main__":
    unittest.main()
