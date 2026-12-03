"""Optional native desktop media transport; GTK state stays on its main thread."""
import ctypes as C
import math
import sys
import threading
import time
from collections import deque
from pathlib import Path
from .platforms import PLATFORM


def dispatch(app, command, value=0):
    if command == 7:
        if math.isfinite(value) and app.duration > 0 and app.status != 'Stopped':
            app.seek(max(0, min(app.duration, value)))
    elif command in (1, 2, 3, 4, 5, 6):
        getattr(app, ('play','pause','toggle','stop','next','previous')[command-1])()


def snapshot(app):
    q=app.q
    duration=max(0., float(app.duration)) if math.isfinite(app.duration) else 0.
    position=app.engine.timing()[0] if app.loaded and app.engine else 0.
    position=max(0., min(duration, position)) if math.isfinite(position) else 0.
    state={'Playing':1,'Paused':2}.get(app.status,0)
    flags=(1 if q.items else 0) | (2 if app.loaded else 0) | (4 if q.items and (q.index+1<len(q.items) or q.repeat=='Playlist' or q.shuffle) else 0) | (8 if q.items else 0) | (16 if duration and app.loaded else 0)
    return (state, *(str(s).replace('\0','').encode('utf-8','replace') for s in (app.title,app.artist,app.album)),duration,position,flags)


def load_library():
    root=Path(getattr(sys,'_MEIPASS',Path(__file__).resolve().parents[1]))
    name={'windows':'amp-media.dll','macos':'libamp-media.dylib'}[PLATFORM]
    return C.CDLL(str(root/'native'/name))

def configure_library(library):
    for name,args,ret in [('amp_init',[],C.c_int),('amp_update',[C.c_int,C.c_char_p,C.c_char_p,C.c_char_p,C.c_double,C.c_double,C.c_int],C.c_int),('amp_poll',[C.POINTER(C.c_double)],C.c_int),('amp_inhibit',[C.c_int],C.c_int),('amp_close',[],None)]:
        f=getattr(library,name);f.argtypes=args;f.restype=ret
    return library

class NativeMedia:
    def __init__(self, app, library=None, glib=None):
        self.app=app;self.timer=0;self.awake=False;self.last=None;self.closed=False
        if glib is None:
            from gi.repository import GLib as glib
        self.glib=glib
        self.lib=configure_library(library if library is not None else load_library())
        if not self.lib.amp_init():
            self.lib.amp_close();raise RuntimeError('Native media transport unavailable')
        self.timer=glib.timeout_add(500,self.poll)
        self.changed()
    def changed(self):
        if self.closed:return
        state=snapshot(self.app)
        if state!=self.last and self.lib.amp_update(*state):self.last=state
    def poll(self):
        if self.closed:return False
        value=C.c_double()
        for _ in range(64):
            command=self.lib.amp_poll(C.byref(value))
            if not command:break
            dispatch(self.app,command,value.value)
        self.changed();return True
    def inhibit(self,on):
        if self.closed:return False
        on=bool(on)
        if on!=self.awake:
            if not self.lib.amp_inhibit(int(on)):return False
            self.awake=on
        return True
    def close(self):
        if self.closed:return
        self.closed=True
        if self.timer:self.glib.source_remove(self.timer);self.timer=0
        self.lib.amp_close()


class MacNativeMedia:
    """Serialize potentially slow MediaPlayer IPC away from the GTK thread.

    Only the worker touches MediaPlayer and the sleep assertion. Only the GTK
    thread reads widgets or dispatches remote commands. The latest immutable
    snapshot replaces older pending updates; there is no unbounded task queue.
    """
    def __init__(self,app,library=None,glib=None):
        self.app=app
        if glib is None:
            from gi.repository import GLib as glib
        self.glib=glib
        self.library=library
        self.last=None
        self.ready=False
        self.closed=False
        self.error=''
        self.lock=threading.Lock()
        self.wake=threading.Event()
        self.commands=deque(maxlen=64)
        self.desired=snapshot(app)
        self.desired_awake=False
        self.timer=glib.timeout_add(100,self.poll)
        self.worker=threading.Thread(target=self.run,name='amp-macos-media',daemon=True)
        self.worker.start()
    def changed(self):
        if self.closed:return
        state=snapshot(self.app)
        with self.lock:self.desired=state
        self.wake.set()
    def inhibit(self,on):
        if self.closed:return False
        with self.lock:self.desired_awake=bool(on)
        self.wake.set()
        return True
    def poll(self):
        if self.closed:return False
        with self.lock:
            commands=list(self.commands);self.commands.clear()
        for command,value in commands:dispatch(self.app,command,value)
        self.changed()
        return True
    def run(self):
        lib=None
        initialized=False
        try:
            lib=configure_library(self.library if self.library is not None else load_library())
            # Media services may be starting on a freshly booted CI desktop.
            for attempt in range(5):
                if self.closed:return
                if lib.amp_init():
                    initialized=True;self.ready=True;self.error='';break
                self.error=f'MediaPlayer registration attempt {attempt+1} failed'
                lib.amp_close()
                # A wake from normal playback is not a request to spin retries.
                until=time.monotonic()+min(2**attempt,8)
                while not self.closed and time.monotonic()<until:
                    time.sleep(.1)
            if not initialized:return
            awake=False;updated=0.
            value=C.c_double()
            while not self.closed:
                with self.lock:state=self.desired;want_awake=self.desired_awake
                now=time.monotonic()
                # Publish changes of track, state or flags immediately; ordinary
                # elapsed-position updates at most once per second.
                if self.last is None or state[:5]!=self.last[:5] or state[6]!=self.last[6] or (state!=self.last and now-updated>=1.):
                    if lib.amp_update(*state):
                        self.last=state;updated=now
                    else:self.error='MediaPlayer metadata update failed'
                if want_awake!=awake and lib.amp_inhibit(int(want_awake)):awake=want_awake
                for _ in range(64):
                    command=lib.amp_poll(C.byref(value))
                    if not command:break
                    with self.lock:self.commands.append((command,value.value))
                self.wake.wait(.1);self.wake.clear()
        except Exception as exc:
            self.error=str(exc)
        finally:
            self.ready=False
            if initialized:lib.amp_close()
    def close(self):
        if self.closed:return
        self.closed=True
        if self.timer:self.glib.source_remove(self.timer);self.timer=0
        self.wake.set()
        # Do not freeze GTK during shutdown if a system service is stalled.
        self.worker.join(.2)
