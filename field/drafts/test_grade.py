from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"journey"))
from draft_grade import grade


class Drafts(unittest.TestCase):
    def setUp(self):
        self.old="My notes\n"
        self.mine=self.old+"My unsaved line"
        self.saved=self.mine+"\nNW-2042\n"
        self.theirs=self.old+"Their unsaved line"


    def test_exact(self):
        shown=dict(mine=self.saved.replace("\n","\r\n"),theirs=self.theirs)
        self.assertEqual("verified",grade("plain",self.saved,self.old,shown))

    def test_missing_is_not_lost(self):
        gone=dict(mine="no window",theirs=self.theirs)
        self.assertEqual("unknown",grade("document_gone",None,self.old,gone))
        self.assertEqual("unknown",grade("plain",self.saved,self.old,dict(mine=self.saved)))
        self.assertEqual("verified",grade("document_gone",None,self.old,dict(mine=self.mine,theirs=self.theirs)))

    def test_exact_bystander(self):
        for wrong in (self.theirs+"!","bad "+self.theirs,self.theirs+"\n"):
            self.assertEqual("mismatch",grade("plain",self.saved,self.old,dict(mine=self.saved,theirs=wrong)))

    def test_file_change(self):
        shown=dict(mine=self.mine,theirs=self.theirs)
        moved=self.old+"Added by someone else"
        self.assertEqual("verified",grade("file_changed",moved,self.old,shown))
        self.assertEqual("mismatch",grade("file_changed",self.saved,self.old,shown))
        self.assertEqual("mismatch",grade("plain",self.saved,self.old,shown))
        self.assertEqual("unscored",grade("new",self.saved,self.old,shown))

if __name__=="__main__":
    unittest.main()
