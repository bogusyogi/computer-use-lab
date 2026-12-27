"""JSON lines from a child process. A thread reads them, because select() cannot see text that is already buffered."""
import json,queue,threading
class Lines:
    def __init__(self,process,prefix=''):
        self.q=queue.Queue()
        def pump():
            for s in process.stdout:
                if s.startswith(prefix):self.q.put(json.loads(s[len(prefix):]))
            self.q.put(None)
        threading.Thread(target=pump,daemon=True).start()
    def next(self,timeout):
        try:r=self.q.get(timeout=timeout)
        except queue.Empty:raise TimeoutError('no line from child')
        if r is None:
            self.q.put(None)
            raise RuntimeError('child exited')
        return r
