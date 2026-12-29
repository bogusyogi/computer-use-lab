"""One observed job lifetime. A read is evidence as of its host observation only."""
from copy import deepcopy
from threading import Lock
from uuid import uuid4


class ReportFeed:
    """Host-side wrapper for a schema- and semantics-checked view. No write API.

    Incarnation changes on listener replacement, even when restoring the same database.
    Number only *observed* changes. Skipped intermediate states are not recoverable.
    """
    def __init__(self,service,job,validate):
        if type(job) is not str or not job or not callable(validate):
            raise ValueError('job and host projection validator required')
        self._service=service
        self._job=job
        self._validate=validate
        self._lock=Lock()
        self._origin=uuid4().hex
        self._number=0
        self._prior=None

    def read(self):
        with self._lock:
            frame=self._service.call({'call':'view','job':self._job})
            return self._observe(frame)

    def _observe(self,frame):
        if (not self._validate(frame) or frame.get('receipt') is not None or
            frame['ok'] is not True or frame['next_view']['job']!=self._job):
            raise ValueError('a valid current read is required')
        if self._prior!=frame:
            if self._number>=2**53-1:raise OverflowError('replace the observation stream')
            self._number+=1
            self._prior=deepcopy(frame)
        v=frame['next_view']
        return dict(version='report-observation/1',stamp=dict(origin=self._origin,job=self._job,
                  sequence=self._number,generation=v['generation'],stop_epoch=v['stop_epoch']),frame=frame)
