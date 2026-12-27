"""A host-issued authorization is spent once. A new one for the identical binding is a new permission."""
import unittest
from test_durable import Case,Fake,grant

def task(name,authorization,**change):
    g=grant('item','fake',task=name)
    g['open']['requirements'][0]['binding'].update(change)
    g['authorizations']=dict(W1=authorization)
    return g
class AuthorizationTests(Case):
    def run_task(self,b,i,prefix):
        s=b.script(prefix=prefix,task=i)
        self.assertNotIn('error',s.open())
        return s.attempt().get('error','sent')
    def two(self,first,second,variant='guarded',driver=None,reboot=True):
        b=self.bed(driver or Fake(),[first,second],variant=variant)
        one=self.run_task(b,0,'a')
        if reboot:b.reboot()
        return b,one,self.run_task(b,1,'b')
    def test_same_authorization_is_one_effect_across_tasks_and_restarts(self):
        b,one,two=self.two(task('one','A'),task('two','A'))
        self.assertEqual((one,two,len(b.driver.log)),('sent','occupied',1))
    def test_new_authorization_with_identical_binding_is_accepted(self):
        b,one,two=self.two(task('one','A'),task('two','B'))
        self.assertEqual((one,two,len(b.driver.log)),('sent','sent',2))
        b.reboot()
        self.assertEqual([self.run_task(b,i,f'c{i}') for i in (0,1)],['occupied','occupied'])
    def test_same_authorization_cannot_be_moved_to_another_binding(self):
        # Named together they do not load (test_review14). Changed between two boots, the store still refuses.
        b=self.bed(Fake(),[task('one','A')])
        self.assertEqual(self.run_task(b,0,'a'),'sent')
        b.tasks[:]=[task('two','A',revision='doc20')]
        b.reboot()
        self.assertEqual((self.run_task(b,0,'b'),len(b.driver.log)),('occupied',1))
    def test_new_authorization_waits_for_a_held_write(self):
        b,one,two=self.two(task('one','A'),task('two','B'),driver=Fake('unknown'))
        self.assertEqual((one,two,len(b.driver.log)),('uncertain_check_status','occupied',1))
        b.driver.done[b.driver.log[0]]=True
        self.until(lambda:b.rows()[0][0]=='consumed')
        b.driver.mode='applied'
        self.assertEqual(self.run_task(b,1,'c'),'sent')
        self.assertEqual(len(b.driver.log),2)
    def test_grant_without_authorization_does_not_load(self):
        g=task('one','A')
        del g['authorizations']
        for bad in (g,task('one',''),dict(task('one','A'),authorizations=dict(W1='A',W9='B'))):
            with self.assertRaises(ValueError):self.bed(tasks=[bad])
    def test_control_binding_identity_refuses_the_new_authorization(self):
        b,one,two=self.two(task('one','A'),task('two','B'),variant='binding_identity')
        self.assertEqual((two,len(b.driver.log)),('occupied',1))
    def test_control_per_binding_lets_one_authorization_write_twice(self):
        b,one,two=self.two(task('one','A'),task('two','A',revision='doc20'),variant='per_binding')
        self.assertEqual((two,len(b.driver.log)),('sent',2))
if __name__=='__main__':unittest.main()
