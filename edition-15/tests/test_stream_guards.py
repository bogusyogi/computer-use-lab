"""Offline tests of utterance withdrawal and structural tool history."""
from copy import deepcopy
import json
from pathlib import Path
import unittest

from stream_guards import SpeechGuard, TurnGuard, preview_join


class SpeechTests(unittest.TestCase):
    def setUp(self):
        self.g = SpeechGuard()
        self.u = self.g.begin()

    def test_dropped_negation_retracts_even_without_text_sequence_gap(self):
        self.g.packet(self.u, 0, 320)
        self.assertEqual(self.g.partial(self.u, 1, "save and do"), "preview")
        # The missing interval may contain "not". Never promote the damaged final.
        self.assertEqual(self.g.packet(self.u, 640, 320), "retract")
        self.assertIsNone(self.g.preview)
        self.assertEqual(self.g.state, "held")
        self.assertEqual(self.g.final(self.u, 2, 960, "save and send"), ("ignored", None))
        self.assertEqual(self.g.packet(self.u, 320, 320), "ignored")

    def test_fresh_capture_after_loss_rejects_stale_events_and_duplicate_final(self):
        self.assertEqual(self.g.packet(self.u, 0, 320, loss=True), "retract")
        fresh = self.g.begin()
        self.g.packet(fresh, 0, 480)
        self.assertEqual(self.g.partial(self.u, 1, "send"), "ignored")
        self.assertEqual(self.g.final(self.u, 1, 480, "send"), ("ignored", None))
        self.g.partial(fresh, 1, "do")
        self.g.packet(fresh, 480, 480)
        self.assertEqual(self.g.final(fresh, 2, 960, "do not send"), ("candidate", "do not send"))
        self.assertEqual(self.g.final(fresh, 2, 960, "send"), ("ignored", None))
        self.assertIsNone(self.g.preview)

    def test_truncated_tail_or_missing_text_event(self):
        for seq, end in ((1, 640), (2, 320), (True, 320)):
            token = self.g.begin()
            self.g.packet(token, 0, 320)
            self.assertEqual(self.g.final(token, seq, end, "send"), ("retract", None))

    def test_cancel_and_duplicate_packet(self):
        self.g.packet(self.u, 0, 320)
        self.assertEqual(self.g.packet(self.u, 0, 320), "retract")
        token = self.g.begin()
        self.g.packet(token, 0, 320)
        self.assertEqual(self.g.cancel(token), "retract")
        self.assertEqual(self.g.final(token, 1, 320, "go"), ("ignored", None))

    def test_preview_overlap_requires_alignment_and_whole_words(self):
        self.assertEqual(preview_join("save and do", "and do not send", aligned=True),
                         "save and do not send")
        self.assertIsNone(preview_join("save and do", "do not send"))
        self.assertIsNone(preview_join("cannot", "not send", aligned=True))
        self.assertIsNone(preview_join("go go", "go go now", aligned=True))
        self.assertIsNone(preview_join("不要发送", "发送文件", aligned=True))
        self.assertIsNone(preview_join("不要 发送", "发送 文件", aligned=True))


class BindingTests(unittest.TestCase):
    def setUp(self):
        examples = Path(__file__).resolve().parents[1] / "examples"
        requests = json.loads((examples / "Requests.json").read_text(encoding="utf8"))
        replies = json.loads((examples / "Replies.json").read_text(encoding="utf8"))
        self.tools = [dict(name=k, schema={"method": {"const": k}}) for k in ("observe", "act")]
        self.guard = TurnGuard(requests[1]["session"], requests[1]["task"], self.tools)
        calls = [dict(type="function_call", call_id=f"c{i}", name=requests[i]["method"],
                      arguments=requests[i]) for i in (1, 2)]
        self.first = dict(turn=1, tools=self.tools, history=[], call=calls[0])
        self.result = dict(type="function_call_output", call_id="c1", output=replies[1])
        self.second = dict(turn=2, tools=self.tools, history=[calls[0], self.result], call=calls[1])

    def accept(self, turn):
        return self.guard.accept(json.dumps(turn), complete=True)

    def first_pair(self):
        self.accept(self.first)
        self.guard.record_result("c1", self.result["output"])

    def test_valid_order_and_replayed_turn(self):
        self.first_pair()
        self.assertEqual(self.accept(self.second), self.second["call"]["arguments"])
        with self.assertRaises(ValueError):
            self.accept(self.second)

    def test_no_fragment_or_duplicate_fields(self):
        raw = json.dumps(self.first)
        with self.assertRaises(ValueError):
            self.guard.accept(raw, complete=False)
        for body in (raw[:-1], raw + "{}", raw.replace('"turn": 1', '"turn": 1, "turn": 1')):
            with self.assertRaises(ValueError):
                self.guard.accept(body, complete=True)
        self.assertEqual(self.accept(self.first)["method"], "observe")

    def test_surface_checked_again_each_turn(self):
        self.first_pair()
        changed = deepcopy(self.tools)
        changed[1]["schema"]["method"]["const"] = "stop"
        for tools in (self.tools + [dict(name="exec_command", schema={"any": True})],
                      self.tools[:1], self.tools * 2, changed):
            with self.assertRaises(ValueError):
                self.accept(dict(self.second, tools=tools))
        with self.assertRaises(ValueError):
            self.accept(dict(self.second, call=dict(self.second["call"], name="undeclared")))

    def test_missing_reordered_extra_and_tampered_history(self):
        self.first_pair()
        trace = self.second["history"]
        damaged = deepcopy(trace)
        damaged[1]["output"]["policy_rev"] = "different"
        renamed = deepcopy(trace)
        renamed[0]["arguments"]["scope"] = "different"
        for bad in ([], trace[:1], trace[1:], trace[::-1], trace * 2, damaged, renamed):
            with self.assertRaises(ValueError):
                self.accept(dict(self.second, history=bad))

    def test_pending_or_mismatched_result(self):
        self.accept(self.first)
        out = self.result["output"]
        with self.assertRaises(ValueError):
            self.accept(self.second)
        for pair in (("wrong", out), ("c1", dict(out, request_id="wrong")), ("c1", dict(out, task="other"))):
            with self.assertRaises(ValueError):
                self.guard.record_result(*pair)
        self.guard.record_result("c1", out)
        with self.assertRaises(ValueError):
            self.guard.record_result("c1", out)

    def test_context_and_reused_identifiers(self):
        self.first_pair()
        call = self.second["call"]
        reused = self.first["call"]
        variants = [dict(call, call_id=reused["call_id"])]
        for change in (dict(session="other"), dict(task="other"), dict(method="status"),
                       dict(request_id=reused["arguments"]["request_id"])):
            variants.append(dict(call, arguments={**call["arguments"], **change}))
        for proposed in variants:
            with self.assertRaises(ValueError):
                self.accept(dict(self.second, call=proposed))
        with self.assertRaises(ValueError):
            self.accept(self.first)
