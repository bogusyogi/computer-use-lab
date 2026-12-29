"""Pure in-memory callbacks for single final turns. No engine, worker, or model."""
from pathlib import Path
from unittest.mock import patch
import sys

BASE = Path(__file__).resolve().parent
ROOT = BASE.parents[1]
sys.path[:0] = [str(ROOT/'journey'), str(BASE.parent/'dialogue')]
from callers import Voice, GuardedPlanner, Planner
from router import Binding, route


class NeedsModel(Exception):
    pass


def no_model(*args, **kwargs):
    raise NeedsModel


class Desk:
    """A transcript recorder. Counterfactual response fields never leave memory."""
    def __init__(self, context):
        self.job = 'B' if context in ('switched', 'rebound', 'fresh') else 'A'
        if context == 'none':
            self.job = None
        self.opts = [dict(id='r17', by='Sales team'), dict(id='r18', by='Finance team')]
        if context == 'three':
            self.opts.append(dict(id='r19', by='Design team'))
        self.gen = 6 if context == 'stale' else 5
        self.state = dict(switched='choose', unpicked='choose', none='none',
                          ready='ready', done='done', cancelled='cancelled',
                          expired='stopped').get(context, 'confirm')
        self.pick = int(context in ('finance', 'fresh', 'moved', 'ready', 'done', 'cancelled'))
        if self.state in ('choose', 'none'):
            self.pick = None
        self.prompt = None
        if self.pick is not None:
            self.prompt = dict(job='A' if context=='rebound' else self.job, generation=5,
                               item=self.opts[0 if context=='moved' else self.pick].copy())
        self.trace = []
        self.new_question = None
        self.holds = []

    def view(self):
        return dict(ok=True, job=self.job, state=self.state, choices=[i.copy() for i in self.opts],
                    pick=self.pick, generation=self.gen)

    def __call__(self, op, **args):
        self.trace.append((op, args))
        def refuse(reason):
            self.holds.append(reason)
            return dict(ok=False, why=reason)
        if not self.job or args.get('job') != self.job:
            return refuse('job')
        if args.get('generation', self.gen) != self.gen:
            return refuse('generation')
        if op == 'status':
            return self.view()
        if op == 'choose':
            i = args['which']
            if i == 'other' and len(self.opts)==2 and self.pick is not None:
                i = 1-self.pick
            if type(i) is not int or not 0<=i<len(self.opts) or self.state not in ('confirm','choose','ready'):
                return refuse('choice')
            self.new_question = dict(generation=self.gen+1, item=self.opts[i].copy())
            return dict(ok=True, **self.new_question)
        if op == 'allow':
            if (self.state != 'confirm' or args.get('generation') != self.gen or
                    args.get('item') != self.opts[self.pick]['id']):
                return refuse('confirmation')
            return dict(ok=True)
        if op in ('hush','cancel','take_back'):
            return dict(ok=True)
        raise AssertionError(op)


def standalone(desk, text):
    """Translate only the previous router's public proposals to the common recorder."""
    prev = desk.prompt
    pin = Binding(prev['job'],prev['generation'],prev['item']['id'],'notes') if prev else None
    cur = Binding(desk.job,desk.gen,desk.opts[desk.pick]['id'] if desk.pick is not None else '', 'notes') if desk.job else None
    phase = dict(ready='accepted',done='accepted',cancelled='cancelled',confirm='pending').get(desk.state,'unknown')
    out = route(text, pin, cur, phase, desk.state!='stopped', tuple(x['id'] for x in desk.opts))
    if out.kind.startswith('ask_approval_'):
        index = next(i for i,x in enumerate(desk.opts) if x['id']==out.kind.removeprefix('ask_approval_'))
        return desk('choose',job=desk.job,which=index)
    if out.kind.startswith('ask_'):
        return dict(ok=False,ask=out.kind)
    if out.kind=='validate':
        return desk('allow',job=out.binding.job,generation=out.binding.generation,item=out.binding.item)
    return desk({'hush':'hush','read_status':'status','request_cancel':'cancel'}[out.kind],job=desk.job)


def run(cls, context, text):
    """No answer key is passed to callers or to the desk."""
    d = Desk(context)
    if cls is None:
        return d, standalone(d,text)
    client = cls(d,dict(document='notes',site='fixture'))
    client.job = d.job
    client.asked = d.prompt
    try:
        with patch.object(Planner, 'final', no_model):
            reply = client.final(text)
    except NeedsModel:
        assert not any(op!='status' for op,_ in d.trace)
        return d, {'fallback':True}
    return d, reply
