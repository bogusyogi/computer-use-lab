"""A second caller changes the selected item before the first worker claims it."""
import json
import sys
from cancel import run, Scenario, offline


class Rechoose(Scenario):
    def hook(self,stage):
        if stage!='before_archive':
            return
        self.ack=self.call('choose',job=self.caller.job,which='other',generation=3)
        assert self.ack['ok'] and self.ack['generation']==4
        if self.when=='new_yes':
            assert self.call('allow',job=self.caller.job,item='r17',generation=4)['ok']


if __name__=='__main__':
    sys.addaudithook(offline)
    print(json.dumps({s:run(Rechoose,s) for s in ['ask_again','new_yes']},indent=2))
