import tempfile,unittest,sys
from types import SimpleNamespace
from nuxelamp.native_media import dispatch,snapshot,NativeMedia
from nuxelamp.instance import DesktopLock

class NativeTests(unittest.TestCase):
    def app(self):
        called=[]
        a=SimpleNamespace(q=SimpleNamespace(items=['a','b'],index=0,repeat='None',shuffle=False),duration=12.,engine=SimpleNamespace(timing=lambda:(4.,12.)),loaded=True,status='Playing',title='é\0',artist='artist',album='album')
        for name in ('play','pause','toggle','stop','next','previous','seek'):
            setattr(a,name,lambda *args,n=name:called.append((n,args)))
        return a,called
    def test_commands(self):
        a,called=self.app()
        for i in range(1,7):dispatch(a,i)
        dispatch(a,7,100);dispatch(a,7,float('nan'));dispatch(a,99)
        self.assertEqual(called,[(x,()) for x in ('play','pause','toggle','stop','next','previous')]+[('seek',(12.,))])
    def test_snapshot(self):
        a,_=self.app();s=snapshot(a)
        self.assertEqual(s,(1,'é'.encode(),b'artist',b'album',12.,4.,31))
        a.status='Paused';self.assertEqual(snapshot(a)[0],2)
        a.loaded=False;a.status='Stopped';self.assertEqual(snapshot(a)[5],0.)
    def test_bridge_lifecycle(self):
        class Fn:
            def __init__(self,fn):self.fn=fn
            def __call__(self,*args):return self.fn(*args)
        calls=[];a,_=self.app()
        lib=SimpleNamespace(**{n:Fn(f) for n,f in {'amp_init':lambda:1,'amp_update':lambda *x:calls.append(('update',x)) or 1,'amp_poll':lambda _:0,'amp_inhibit':lambda x:calls.append(('inhibit',x)) or 1,'amp_close':lambda:calls.append(('close',))}.items()})
        g=SimpleNamespace(timeout_add=lambda *_:42,source_remove=lambda x:calls.append(('remove',x)))
        m=NativeMedia(a,lib,g);m.changed();m.inhibit(True);m.inhibit(True);m.inhibit(False);m.close();m.close()
        self.assertEqual([x[0] for x in calls],['update','inhibit','inhibit','remove','close'])
    def test_instance_lock(self):
        with tempfile.TemporaryDirectory() as tmp:
            first=DesktopLock(tmp)
            try:
                with self.assertRaises(OSError):DesktopLock(tmp)
            finally:first.close()
            second=DesktopLock(tmp);second.close()
