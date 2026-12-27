"""Non-actuating examples for speech and a normalized, pre-opened tool binding.

Use one serialized instance per authenticated stream or session. These examples
do not authenticate a peer, sandbox a process, grant authority or send input.
The caller supplies bounded records. Actual protocol validation, lineage, device
policy, cancellation and durable deduplication remain separate requirements.
"""
import json
import unicodedata


def preview_join(left, right, *, aligned=False):
    """Join only one unambiguous full-word overlap backed by audio alignment.

    Returning None means keep both windows separate for display. Never build a
    final instruction from this heuristic. Require a recognizer's aligned tokens
    for unsegmented scripts, repeated phrases and uncertain word boundaries.
    """
    if aligned is not True:
        return None
    a, b = left.split(), right.split()
    sizes = [k for k in range(1, min(len(a), len(b), 12) + 1) if a[-k:] == b[:k]]
    if len(sizes) != 1:
        return None
    k = sizes[0]
    if not all(word.isalpha() and all("LATIN" in unicodedata.name(ch, "")
                                      for ch in word) for word in b[:k]):
        return None
    return " ".join(a + b[k:])


class SpeechGuard:
    """Check active utterances using source sample offsets before concealment.

    Offsets start at zero in each epoch. The trusted audio source supplies the
    exclusive end offset separately from the transcript. A contiguous transcript
    cannot prove the underlying audio arrived. Any missing audio requires a new
    capture or independently verified repair in a fresh epoch.
    """

    def __init__(self):
        self.epoch = 0
        self.state = "held"
        self.preview = None

    def begin(self):
        self.epoch += 1
        self.offset = 0
        self.next_seq = 1
        self.preview = None
        self.state = "listening"
        return self.epoch

    def _current(self, epoch):
        return type(epoch) is int and epoch == self.epoch and self.state == "listening"

    def _retract(self):
        self.preview = None
        self.state = "held"
        # Invalidate every prefetch and provisional interpretation tagged with
        # this epoch. The consumer must also fence late asynchronous arrivals.
        return "retract"

    def packet(self, epoch, start, samples, *, loss=False):
        if not self._current(epoch):
            return "ignored"
        if (loss is not False or type(start) is not int or start != self.offset
                or type(samples) is not int or samples <= 0):
            return self._retract()
        self.offset += samples
        return "received"

    def partial(self, epoch, seq, text):
        if not self._current(epoch):
            return "ignored"
        if type(seq) is not int or seq != self.next_seq or type(text) is not str:
            return self._retract()
        self.next_seq += 1
        self.preview = text
        return "preview"

    def cancel(self, epoch):
        return self._retract() if self._current(epoch) else "ignored"

    def final(self, epoch, seq, end, transcript):
        """Return (event, candidate). Only a full transcript can be a candidate."""
        if not self._current(epoch):
            return "ignored", None
        if (type(seq) is not int or seq != self.next_seq or type(end) is not int
                or end != self.offset or end <= 0 or type(transcript) is not str
                or not transcript.strip()):
            return self._retract(), None
        self.preview = None
        self.state = "closed"
        return "candidate", transcript


def _require(ok):
    if not ok:
        raise ValueError("binding_mismatch")


def _unique(pairs):
    data = dict(pairs)
    _require(len(data) == len(pairs))
    return data


def _canonical(value):
    return json.dumps(value, sort_keys=True, allow_nan=False, separators=(",", ":"))


def _id(value):
    return type(value) is str and 0 < len(value) <= 512


class TurnGuard:
    """Check declarations and exact paired history in a short, serialized session.

    The adapter must normalize *all* declarations and echoes without dropping
    unknowns, and validate typed request and result bodies separately. This
    example retains a scoped transcript in memory only. A production binding
    needs retention policy, authenticated transport and restart reconciliation.
    """

    def __init__(self, session, task, declarations):
        _require(_id(session) and _id(task))
        _require(type(declarations) is list and declarations)
        allowed = {"observe", "act", "check", "status", "stop"}
        self.names = set()
        for d in declarations:
            _require(type(d) is dict and set(d) == {"name", "schema"})
            name = d["name"]
            _require(_id(name) and name in allowed and name not in self.names)
            _require(type(d["schema"]) is dict and d["schema"])
            self.names.add(name)
        self.session, self.task = session, task
        self._tools = _canonical(declarations)
        self._history = []
        self._calls, self._requests = set(), set()
        self._pending = None
        self.turn = 1

    def _context(self, message):
        _require(type(message) is dict and type(message.get("v")) is int and message["v"] == 3)
        _require(message.get("session") == self.session and message.get("task") == self.task)
        _require(_id(message.get("request_id")))

    def accept(self, frame, *, complete):
        """Return one proposal to the separate device validator, never an action."""
        _require(complete is True and self._pending is None and type(frame) is str)
        envelope = json.loads(frame, object_pairs_hook=_unique)
        _require(type(envelope) is dict and set(envelope) == {"turn", "tools", "history", "call"})
        _require(type(envelope["turn"]) is int and envelope["turn"] == self.turn)
        _require(_canonical(envelope["tools"]) == self._tools)
        _require(_canonical(envelope["history"]) == _canonical(self._history))
        call = envelope["call"]
        _require(type(call) is dict and set(call) == {"type", "call_id", "name", "arguments"})
        _require(call["type"] == "function_call" and _id(call["name"]) and call["name"] in self.names)
        cid, args = call["call_id"], call["arguments"]
        self._context(args)
        rid = args["request_id"]
        _require(args.get("method") == call["name"])
        _require(_id(cid) and cid not in self._calls and rid not in self._requests)
        self._pending = json.loads(_canonical(call))
        self._calls.add(cid)
        self._requests.add(rid)
        return args

    def record_result(self, call_id, output):
        """Append only the trusted adapter's validated device reply, once."""
        call = self._pending
        _require(call is not None and call_id == call["call_id"])
        self._context(output)
        _require(output["request_id"] == call["arguments"]["request_id"])
        result = {"type": "function_call_output", "call_id": call_id, "output": output}
        self._history.extend([call, json.loads(_canonical(result))])
        self._pending = None
        self.turn += 1
