"""Single bounded worker for slow native pipeline queries.

Never hold the cache lock while calling GStreamer. The generation prevents
a query started before load, seek or stop from overwriting the new track.
"""
import threading

class TimingCache:
    def __init__(self, query):
        self.query=query
        self.lock=threading.Lock()
        self.wake=threading.Event()
        self.closed=False
        self.active=False
        self.generation=0
        self.value=(0.,0.)
        self.worker=threading.Thread(target=self.run,name='amp-position',daemon=True)
        self.worker.start()
    def reset(self,active=False,value=(0.,0.)):
        with self.lock:
            self.generation+=1
            self.active=active
            self.value=value
        self.wake.set()
    def get(self):
        with self.lock:return self.value
    def run(self):
        while True:
            self.wake.wait(.25)
            self.wake.clear()
            with self.lock:
                if self.closed:return
                if not self.active:continue
                generation=self.generation
            try:p,d=self.query()
            except Exception:continue
            with self.lock:
                if not self.closed and self.active and generation==self.generation:
                    self.value=(p,d or self.value[1])
    def close(self):
        with self.lock:
            self.closed=True
            self.active=False
            self.generation+=1
        self.wake.set()
