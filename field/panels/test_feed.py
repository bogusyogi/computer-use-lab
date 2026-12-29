"""Exercise the real service read and SQLite isolation. No application activation."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import sys
import tempfile
import unittest

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parents[1]/'journey'),str(HERE.parent/'allowance')]
from validate_views import valid,frames
from report_feed import ReportFeed
from service import record,Service


class Observations(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory(dir=HERE)
        self.addCleanup(t.cleanup)
        self.service=Service(str(Path(t.name)/'host'))
        self.c=record(self.service.db)
        self.addCleanup(self.c.close)
        for name in ('A','B'):
            self.c.execute('insert into jobs(id,goal,state,choices) values(?,?,?,?)',
               (name,json.dumps(dict(document='document',site='catalogue',report='read')),
                'choose',json.dumps([dict(id='x',name='a',ref='one'),dict(id='y',name='b',ref='two')])))
        self.f=ReportFeed(self.service,'A',valid)

    def test_concurrent(self):
        with ThreadPoolExecutor(max_workers=4) as pool:
            views=list(pool.map(lambda _:self.f.read(),range(12)))
        self.assertEqual(len(set(v['stamp']['sequence'] for v in views)),1)
        self.assertEqual(self.c.execute('select count(*) from calls').fetchone()[0],0)

    def test_other_task(self):
        first=self.f.read()
        self.assertTrue(self.service.call(dict(call='cancel',request='cancel',job='B'))['ok'])
        self.assertEqual(self.f.read(),first)

    def test_missing(self):
        with self.assertRaises(ValueError):ReportFeed(self.service,'missing',valid).read()

    def test_bad_record(self):
        self.c.execute("update jobs set choices='[]' where id='A'")
        with self.assertRaises(ValueError):self.f.read()

    def test_reconnect(self):
        a=self.f.read()
        b=ReportFeed(self.service,'A',valid).read()
        self.assertNotEqual(a['stamp']['origin'],b['stamp']['origin'])
        self.assertEqual(a['frame'],b['frame'])

    def test_connected_changes(self):
        a=self.f.read()
        self.c.execute("update jobs set state='confirm',pick=1 where id='A'")
        b=self.f.read()
        self.c.execute("update jobs set state='choose',pick=null where id='A'")
        c=self.f.read()
        self.assertEqual(a['frame'],c['frame'])
        self.assertEqual([a['stamp']['sequence'],b['stamp']['sequence'],c['stamp']['sequence']],[1,2,3])
        a['frame']['next_view']['phase']='invalid'
        self.assertEqual(c,self.f.read())


if __name__=='__main__':unittest.main()
