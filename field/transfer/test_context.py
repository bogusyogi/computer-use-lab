"""Independent local counterexamples around the selection and approval rules."""
import unittest
from fixture import Desk, no_model, patch, Planner
from contextual import Contextual


def caller(ctx):
    recorder=Desk(ctx)
    agent=Contextual(recorder,dict(document='notes',site='fixture'))
    agent.job=recorder.job
    agent.asked=recorder.prompt
    return recorder,agent


@patch.object(Planner,'final',no_model)
class Contrast(unittest.TestCase):
    def test_explicit_team(self):
        for name in ['Finance','Design','Sales']:
            with self.subTest(name=name):
                desk,c=caller('three')
                response=c.final('Pick '+name+' instead.')
                self.assertEqual(response['item']['by'],name+' team')
                self.assertEqual([op for op,args in desk.trace],['status','choose'])
                self.assertEqual(desk.trace[-1][1]['generation'],5)

    def test_shared_or_missing_team(self):
        for name in ['Finance','Contracts']:
            with self.subTest(name=name):
                desk,c=caller('three')
                desk.opts.append(dict(id='r20',by='Finance team'))
                self.assertTrue(c.final('Choose '+name+' instead.')['ask'])
                self.assertEqual([op for op,args in desk.trace],['status'])

    def test_no_relative_move(self):
        for context in ('switched','stale','rebound','moved','expired','unpicked','three'):
            with self.subTest(context=context):
                desk,c=caller(context)
                self.assertTrue(c.final('No, I meant the other report.')['ask'])
                self.assertFalse(any(op!='status' for op,args in desk.trace))

    def test_scope_or_uncertainty(self):
        for text in ('Yes?', 'Cancel?', 'Choose Finance or Sales.', 'Yes, unless it has changed.',
                     'Choose the second one then cancel it.', 'Please do not cancel this job.',
                     'She said cancel the job.'):
            with self.subTest(text=text):
                d,c=caller('finance')
                out=c.final(text)
                self.assertTrue(out.get('ask') or out.get('ignored'))
                self.assertFalse(any(op!='status' for op,args in d.trace))

    def test_broken_evidence(self):
        for key,value in [('job','B'),('choices',[]),('choices',[None]),('generation',True),
                          ('pick',False),('pick',-1),('state','stopped')]:
            with self.subTest(key=key):
                d,c=caller('sales')
                original=d.view
                d.view=lambda:{**original(),key:value}
                self.assertTrue(c.final('Yes, please.')['ask'])
                self.assertFalse(any(op!='status' for op,args in d.trace))


if __name__=='__main__':
    unittest.main()
