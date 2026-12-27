import json,sys,unittest
from pathlib import Path
from collections import Counter
import jsonschema
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'lab/tools10'))
from compiler10 import generate,allowed
from drift import load,run

class Tools10(unittest.TestCase):
    def test_generation(self):
        source=load('../map/actions.json')['snapshot']
        tools=generate(source)
        self.assertEqual(len(tools),7)
        self.assertEqual(tools,load('session.json')['contracts'])
        self.assertEqual(generate(load('transfer.json')['snapshot']),{})
        for k,r in tools.items():
            jsonschema.Draft202012Validator.check_schema(r['tool']['inputSchema'])
            for args in [{},{'target':'scratch'},{'target':'scratch','value':True},
                         {'target':'scratch','value':1},{'target':'scratch','extra':0},{'target':'other'}]:
                self.assertEqual(allowed(r,args),jsonschema.Draft202012Validator(r['tool']['inputSchema']).is_valid(args))
    def test_invocation(self):
        log=load('session.json')['trace']
        self.assertEqual(len(log),24)
        self.assertEqual(len(log[1]['result']['tools']),7)
        self.assertEqual(sum(r['result'].get('code')==-32602 for r in log),5)
        self.assertEqual(sum(r['result'].get('input_count',0) for r in log),7)
        self.assertTrue(log[-2]['result']['disk_matches'])
        self.assertEqual(log[-1]['result']['reason'],'spent')
        for i in range(2,20,6):
            before,changed,repeat,reset,end,bad=[x['result'] for x in log[i:i+6]]
            self.assertNotEqual(before['value'],changed['value'])
            self.assertEqual(repeat['input_count'],0)
            self.assertEqual(before['value'],reset['value'])
            self.assertEqual(before['value'],end['value'])
    def test_observe(self):
        o=load('observe.json')
        self.assertEqual((len(o['summary']),len(o['rows'])),(3,12))
        for r in o['rows']:
            key=o['summary'][r['label']]
            self.assertTrue(r['accepted'])
            self.assertIn(key,r['events'])
            self.assertEqual(set(r['changes']),{key})
    def test_transfer(self):
        t=load('transfer.json')
        self.assertEqual(sum(map(len,t['snapshot'].values())),1163)
        self.assertEqual(t['summary']['candidates'],['document-save'])
        self.assertEqual([(r['before'],r['pending'],r['after']) for r in t['summary']['trials']],
                         [(1,1,2),(2,2,4),(4,4,8)])
    def test_changes(self):
        d=run()
        self.assertEqual(load('drift.json'),d)
        self.assertEqual([r['retained'] for r in d['versions']],[7,7,6,6,6,6,6,7])
        self.assertFalse(any(v['grant'] for r in d['versions'] for v in r['decisions'].values()))
        self.assertEqual(Counter(r['verdict'] for r in d['correlation']),dict(candidate=6,wrong=3,ambiguous=3))

