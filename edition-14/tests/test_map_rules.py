import unittest
from map_rules import Branch,locate,command_ok

class MapTests(unittest.TestCase):
    def test_lazy_or_failed_read_does_not_become_absent(self):
        root=('p','/')
        for gap in ['lazy','denied','timeout','unreadable']:
            records={root:Branch(*root,'File',(),gap)}
            self.assertEqual(locate(records,root,'Save',1),('unknown',[],{gap}))
        self.assertEqual(locate({root:Branch(*root,'File',())},root,'Save',1)[0],'absent')

    def test_same_path_different_owner_and_cycles(self):
        a=('p','/1')
        b=('q','/1')
        records={a:Branch(*a,'Save',(b,)),b:Branch(*b,'Save',(a,))}
        self.assertEqual(locate(records,a,'Save',1)[0],'unknown')
        self.assertEqual(locate(records,a,'Save',2)[0],'ambiguous')
        del records[b]
        self.assertEqual(locate(records,a,'Save',2)[0],'unknown')

    def test_overlay_and_sender_change(self):
        scope=dict(authority='local',owner='editor',birth=1,window='w',document='A',
                   revision=7,group='window',action='apply',parameter='string')
        def matches(s,kind='string',enabled=True,pending=False):
            return command_ok(scope,s,argument_type=kind,enabled=enabled,transition_pending=pending)
        self.assertTrue(matches(scope))
        for k in scope:
            self.assertFalse(matches({**scope,k:'changed'}))
            self.assertFalse(matches({x:v for x,v in scope.items() if x!=k}))
        self.assertFalse(matches(scope,None))
        self.assertFalse(matches(scope,enabled=False))
        self.assertFalse(matches(scope,pending=True))

