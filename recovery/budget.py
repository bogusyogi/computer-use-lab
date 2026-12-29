"""Host-side request cap. A trusted controller creates and names the budget once."""
from contextlib import closing
import sqlite3


class RequestBudget:
    def __init__(self, path, task):
        self.path, self.task = path, task

    def create(self, limit):
        if type(limit) is not int or limit < 0:
            raise ValueError('expected a nonnegative request limit')
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute('''create table if not exists budgets(
                task text primary key, remaining integer not null check(remaining >= 0))''')
            db.execute('insert into budgets values(?,?) on conflict(task) do nothing',
                       (self.task,limit))

    def reserve(self):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute('begin immediate')
            if db.execute("select 1 from sqlite_master where type='table' and name='wake'").fetchone():
                if db.execute('select 1 from wake where id=?',(self.task,)).fetchone():
                    return False
            return self._reserve(db)

    def _reserve(self, db):
        if not db.in_transaction:
            raise RuntimeError('expected a host transaction')
        return db.execute('update budgets set remaining=remaining-1 where task=? and remaining>0',
                          (self.task,)).rowcount == 1
