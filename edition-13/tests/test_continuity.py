import json
from dataclasses import replace
from pathlib import Path
import unittest
from jsonschema import Draft202012Validator
from continuity import Binding, Candidate, Checkpoint, continuation, projection
from driver_guards import Motion, MotionState, motion_report


def read(name):
    return json.loads((Path(__file__).resolve().parents[1] / 'examples' / (name+'.json')).read_text(encoding='utf8'))


class DetailTests(unittest.TestCase):
    def setUp(self):
        self.schema = Draft202012Validator(read('DriverDetail.schema'))
        self.d = read('DriverDetail')
        self.op = self.d['operation']

    def test_local_only(self):
        self.schema.validate(self.d)
        self.assertFalse(Draft202012Validator(read('Core.schema')).is_valid(self.d))
        self.assertEqual(projection(self.d, self.op, 4), ('unknown','unknown'))

    def test_nonprefix_round_trip(self):
        actual = [Motion(i, MotionState(self.d['members'][i]['state']), self.d['members'][i]['late_ns'])
                  for i in (2,0,3)]
        members, fault = motion_report(4, actual, fault_index=1)
        self.assertEqual([{'state': m.state.value, 'late_ns': m.late_ns} for m in members], self.d['members'])
        self.assertEqual(self.d['fault_index'],fault)

    def test_reject_payloads_and_inconsistent_records(self):
        for update in (dict(code='window caption'),dict(coordinates=[1,2]),dict(code='ok'),
                       dict(members=[]),dict(members=self.d['members']*17),dict(late_ns=-1),
                       dict(members=[dict(state='done', late_ns=0, text='private')])):
            self.assertFalse(self.schema.is_valid({**self.d, **update}))
        for d,op,n in [(self.d,'other',4),(self.d,self.op,3),
                       (dict(self.d,fault_index=4),self.op,4)]:
            with self.assertRaises(ValueError):
                projection(d,op,n)

    def test_no_prefix_or_implicit_success(self):
        for states, code, cleanup, expected in [
            (['not_sent']*2,'modifier_busy','released',('not_sent','released')),
            (['not_sent','done'],'cancelled','released',('sent','released')),
            (['done','not_sent'],'cleanup_failed','cleanup_failed',('sent','unknown')),
            (['done','uncertain'],'cancelled','released',('unknown','released')),
            (['done']*2,'ok','released',('sent','released'))]:
            sample=dict(self.d,code=code,cleanup=cleanup,fault_index=None,
                        members=[dict(state=x,late_ns=None) for x in states])
            self.schema.validate(sample)
            self.assertEqual(projection(sample,self.op,2),expected)


class ContextTests(unittest.TestCase):
    def setUp(self):
        self.at=Checkpoint(Binding('s','t',1,2,'p','q','a','r'),15)
        self.ok=dict(at_boundary=True,permitted=True,current=True,within_budget=True)

    def test_order_exactly_one_switch(self):
        c=Candidate(self.at)
        for i in (16,17):
            self.assertTrue(c.catch_up(replace(self.at,cursor=i)))
        latest=replace(self.at,cursor=17)
        self.assertTrue(c.promote(latest,**self.ok))
        self.assertFalse(c.promote(latest,**self.ok))

    def test_missing_duplicate_or_late_changes(self):
        for event in (replace(self.at,cursor=17),self.at,replace(self.at,cursor=16,pending=('op8',))):
            c=Candidate(self.at)
            self.assertFalse(c.catch_up(event))
            self.assertFalse(c.promote(self.at,**self.ok))
        for event in (replace(self.at,cursor=16),replace(self.at,pending=('op8',))):
            self.assertFalse(Candidate(self.at).promote(event,**self.ok))
        for k,v in vars(self.at.binding).items():
            binding=replace(self.at.binding,**{k:v+1 if isinstance(v,int) else v+'x'})
            self.assertFalse(Candidate(self.at).promote(replace(self.at,binding=binding),**self.ok))
        for k in self.ok:
            self.assertFalse(Candidate(self.at).promote(self.at,**{**self.ok,k:False}))

    def test_continuation_falls_back_without_input(self):
        args=dict(local=True,qualified=True,prefix_matches=True,parser_reset=True,boundary=True,authorized=True)
        self.assertEqual(continuation(**args),'recompute_suffix')
        for key in args:
            self.assertEqual(continuation(**{**args,key:False}), 'hold' if key=='authorized' else 'fresh_turn')



class FocusAndRefusalTests(unittest.TestCase):
    def test_same_process_is_insufficient(self):
        from driver_guards import FocusIdentity, focus_matches
        doc=FocusIdentity('process-9','document-window','deck','personal','title',4)
        checks=dict(frontmost=True,unique=True,timely=True,modal_clear=True)
        self.assertTrue(focus_matches(doc,doc,**checks))
        for actual in (None,replace(doc,window='sharing-indicator'),replace(doc,document='unrelated'),
                       replace(doc,account='work'),replace(doc,element=''),replace(doc,generation=5)):
            self.assertFalse(focus_matches(doc,actual,**checks))
        for key in checks:
            self.assertFalse(focus_matches(doc,doc,**{**checks,key:False}))

    def test_refusals_do_not_format_native_data(self):
        from driver_guards import refusal_code, _REFUSALS
        self.assertTrue(_REFUSALS.issubset(read('DriverDetail.schema')['properties']['code']['enum']))
        self.assertEqual(refusal_code("focus_scope",definitely_unsent=True),"focus_scope")
        for value in ("window:canary", None, ValueError("private"), {"name":"secret"}, "ok"):
            self.assertEqual(refusal_code(value,definitely_unsent=True),"device_refused")
            self.assertEqual(refusal_code(value,definitely_unsent=False),"delivery_uncertain")

