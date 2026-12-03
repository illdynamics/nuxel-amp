"""Native CI: measure decoded PCM after the production DSP/master gain.

A clocked fakesink avoids dependence on physical sound hardware. The test
must see actual samples at the output, not merely a changed volume property.
"""
import struct,threading
from collections import deque

class OutputProbe:
    def __init__(self,Gst,engine):
        self.peaks=deque(maxlen=6);self.lock=threading.Lock()
        container=Gst.Bin.new('ci-audio-output')
        convert=Gst.ElementFactory.make('audioconvert')
        caps=Gst.ElementFactory.make('capsfilter')
        sink=Gst.ElementFactory.make('fakesink')
        assert convert and caps and sink
        caps.set_property('caps',Gst.Caps.from_string('audio/x-raw,format=F32LE,layout=interleaved'))
        sink.set_property('sync',True);sink.set_property('signal-handoffs',True)
        sink.connect('handoff',self.handoff)
        for e in (convert,caps,sink):container.add(e)
        assert convert.link(caps) and caps.link(sink)
        ghost=Gst.GhostPad.new('sink',convert.get_static_pad('sink'))
        ghost.set_active(True);assert container.add_pad(ghost)
        engine.player.set_property('audio-sink',container)
        self.container=container
    def handoff(self,sink,buffer,pad):
        n=min(buffer.get_size()//4,8192)
        if n:
            raw=buffer.extract_dup(0,n*4)
            peak=max(map(abs,struct.unpack('<%df'%n,raw)))
            with self.lock:self.peaks.append(peak)
    def clear(self):
        with self.lock:self.peaks.clear()
    def ready(self):
        with self.lock:return len(self.peaks)>=3 and min(list(self.peaks)[-3:])>.05
    def reference(self):
        with self.lock:return max(self.peaks)
    def matches(self,reference,gain):
        with self.lock:
            values=list(self.peaks)[-3:]
        if len(values)<3:return False
        if gain==0.:return all(v<1e-5 for v in values)
        return all(abs(v-reference*gain)<=max(.002,reference*.09) for v in values)
