import threading,time,unittest
from types import SimpleNamespace
from nuxelamp.timing_cache import TimingCache
from nuxelamp.native_media import MacNativeMedia

def until(predicate,seconds=3):
    end=time.monotonic()+seconds
    while time.monotonic()<end:
        if predicate():return True
        time.sleep(.01)
    return bool(predicate())

class Fn:
    def __init__(self,fn):self.fn=fn
    def __call__(self,*args):return self.fn(*args)

class MacWorkerTests(unittest.TestCase):
    def test_slow_query_never_blocks_reader_and_old_generation_is_discarded(self):
        entered=threading.Event();release=threading.Event()
        def query():
            entered.set();release.wait(3)
            return 25.,60.
        cache=TimingCache(query)
        try:
            cache.reset(True)
            self.assertTrue(entered.wait(2))
            start=time.monotonic()
            self.assertEqual(cache.get(),(0.,0.))
            cache.reset(False,(0.,0.))
            self.assertLess(time.monotonic()-start,.5)
            release.set()
            time.sleep(.35)
            self.assertEqual(cache.get(),(0.,0.))
        finally:
            release.set();cache.close()
            cache.worker.join(2)
        self.assertFalse(cache.worker.is_alive())
    def test_native_ipc_worker_keeps_ui_responsive_and_publishes_actual_ack(self):
        entered=threading.Event();release=threading.Event();closed=threading.Event()
        main=threading.get_ident();threads=[]
        app=SimpleNamespace(q=SimpleNamespace(items=['a'],index=0,repeat='None',shuffle=False),
            duration=12.,engine=SimpleNamespace(timing=lambda:(4.,12.)),loaded=True,status='Playing',
            title='title',artist='',album='')
        def update(*args):
            threads.append(threading.get_ident())
            entered.set();release.wait(3)
            return 1
        lib=SimpleNamespace(**{n:Fn(f) for n,f in {
            'amp_init':lambda:1,'amp_update':update,'amp_poll':lambda _:0,
            'amp_inhibit':lambda _:1,'amp_close':closed.set}.items()})
        glib=SimpleNamespace(timeout_add=lambda *_:42,source_remove=lambda _:None)
        m=MacNativeMedia(app,lib,glib)
        try:
            self.assertTrue(entered.wait(2))
            self.assertIsNone(m.last) # no fabricated metadata acknowledgment
            start=time.monotonic()
            app.status='Paused';m.changed();m.inhibit(True);m.poll()
            self.assertLess(time.monotonic()-start,.5)
            release.set()
            self.assertTrue(until(lambda:m.last is not None and m.last[0]==2))
            self.assertTrue(all(t!=main for t in threads))
        finally:
            release.set();m.close();m.worker.join(2)
        self.assertTrue(closed.is_set())
