import gi
import struct
import sys
import threading
from collections import deque
from .analysis_pcm import PCMAnalyzer, RATE
from .timing_cache import TimingCache
gi.require_version("Gst","1.0")
from gi.repository import Gst
Gst.init(None)
FREQS=(60,170,310,600,1000,3000,6000,12000,14000,16000)
class Engine:
    def __init__(self, callback):
        self.callback=callback
        self.player=Gst.ElementFactory.make("playbin3")
        if not self.player: raise RuntimeError("Missing GStreamer playbin3")
        # AUDIO | SOFT_VOLUME | FORCE_FILTERS. Without FORCE_FILTERS, playsink can omit
        # our DSP chain with native audio sinks. Master gain is explicitly
        # applied in that chain, independent of the sink's hardware volume.
        self.player.set_property("flags", 0x002 | 0x010 | 0x800)
        self.player.set_property("volume",1.0) # Unity; master element is the sole app gain.
        self.filter=Gst.Bin.new("amp-dsp")
        self.convert=self.make("audioconvert")
        self.pre=self.make("volume")
        self.eq=self.make("equalizer-nbands"); self.eq.set_property("num-bands",10)
        for i,f in enumerate(FREQS):
            band=Gst.ChildProxy.get_child_by_index(self.eq,i); band.set_property("freq",float(f))
            band.set_property("bandwidth",float(max(60,f*.7)))
        self.pan=self.make("audiopanorama")
        self.spec=self.make("spectrum")
        self.spec.set_property("bands",24); self.spec.set_property("threshold",-60)
        self.spec.set_property("interval",50*Gst.MSECOND); self.spec.set_property("post-messages",False)
        self.tee=self.make("tee")
        self.mainq=self.make("queue"); self.master=self.make("volume")
        if sys.platform=="darwin":
            self.mainq.set_property("max-size-time",80*Gst.MSECOND)
            self.mainq.set_property("max-size-buffers",0);self.mainq.set_property("max-size-bytes",0)
        self.tapq=self.make("queue"); self.tapq.set_property("leaky",2); self.tapq.set_property("max-size-buffers",0 if sys.platform=="darwin" else 2); self.tapq.set_property("max-size-bytes",0); self.tapq.set_property("max-size-time",250*Gst.MSECOND if sys.platform=="darwin" else 0)
        self.valve=self.make("valve"); self.valve.set_property("drop",True); self.valve.set_property("drop-mode",2)
        tapconvert=self.make("audioconvert"); tapresample=self.make("audioresample"); caps=self.make("capsfilter")
        caps.set_property("caps",Gst.Caps.from_string(f"audio/x-raw,format=F32LE,channels=1,rate={RATE},layout=interleaved"))
        self.pcm=self.make("appsink"); self.pcm.set_property("max-buffers",1); self.pcm.set_property("drop",True); self.pcm.set_property("sync",False); self.pcm.set_property("async",False); self.pcm.set_property("wait-on-eos",False)
        self.pcm_enabled=False; self.analyzer=PCMAnalyzer()
        self.pcm_lock=threading.Lock(); self.pcm_samples=deque(maxlen=8192); self.pcm_packets=0
        self.pcm.set_property("emit-signals",True); self.pcm.connect("new-sample",self.capture_pcm)
        elements=[self.convert,self.pre,self.eq,self.pan,self.spec]
        if sys.platform=="darwin":
            # Split BEFORE the tee and its leaky queue. Otherwise a single large
            # decoder buffer can fill the main queue while the tap discards the
            # following buffers; splitting on the tap cannot recover that PCM.
            # The primary clocked audio sink paces the shared short buffers.
            split=self.make("audiobuffersplit")
            Gst.util_set_object_arg(split,"output-buffer-duration","1/50")
            elements.append(split)
        elements.extend([self.tee,self.mainq,self.master])
        branch=[self.tapq,self.valve,tapconvert,tapresample,caps,self.pcm]
        for x in elements+branch: self.filter.add(x)
        for a,b in list(zip(elements,elements[1:]))+list(zip(branch,branch[1:]))+[(self.tee,self.tapq)]:
            if not a.link(b): raise RuntimeError("Could not link DSP")
        for name,e,pad in [("sink",elements[0],"sink"),("src",elements[-1],"src")]:
            ghost=Gst.GhostPad.new(name,e.get_static_pad(pad)); ghost.set_active(True); self.filter.add_pad(ghost)
        self.player.set_property("audio-filter",self.filter)
        self.bus=self.player.get_bus(); self.bus.add_signal_watch(); self.bus.connect("message",self.message)
        self.timing_cache=TimingCache(self.query_timing) if sys.platform=="darwin" else None
    def make(self,name):
        e=Gst.ElementFactory.make(name)
        if not e: raise RuntimeError("Missing GStreamer plugin: "+name)
        return e
    def load(self,uri):
        if self.timing_cache:self.timing_cache.reset()
        self.player.set_state(Gst.State.NULL)
        self.reset_pcm()
        self.bus.set_flushing(True); self.bus.set_flushing(False)
        self.player.set_property("uri",uri)
        self.play()
    def play(self):
        self.player.set_state(Gst.State.PLAYING)
        if self.timing_cache:self.timing_cache.reset(True,self.timing_cache.get())
    def pause(self): self.player.set_state(Gst.State.PAUSED)
    def stop(self):
        if self.timing_cache:self.timing_cache.reset()
        self.player.set_state(Gst.State.NULL)
        self.bus.set_flushing(True); self.bus.set_flushing(False)
    def close(self):
        self.stop();self.bus.remove_signal_watch()
        if self.timing_cache:self.timing_cache.close()
    def seek(self,seconds):
        result=self.player.seek_simple(Gst.Format.TIME,Gst.SeekFlags.FLUSH|Gst.SeekFlags.KEY_UNIT,int(max(0,seconds)*Gst.SECOND))
        if result and self.timing_cache:self.timing_cache.reset(True,(max(0,seconds),self.timing_cache.get()[1]))
        return result
    def timing(self):
        return self.timing_cache.get() if self.timing_cache else self.query_timing()
    def query_timing(self):
        a,p=self.player.query_position(Gst.Format.TIME); b,d=self.player.query_duration(Gst.Format.TIME)
        return (max(0,p)/Gst.SECOND if a else 0,max(0,d)/Gst.SECOND if b else 0)
    def volume(self,value): self.master.set_property("volume",max(0.,min(1.,float(value))))
    def balance(self,value): self.pan.set_property("panorama",float(value))
    def eq_update(self, enabled, gains, preamp):
        self.pre.set_property("volume",10**(preamp/20) if enabled else 1.0)
        for i,g in enumerate(gains): Gst.ChildProxy.get_child_by_index(self.eq,i).set_property("gain",float(g if enabled else 0))
    def reset_pcm(self):
        with self.pcm_lock:self.pcm_samples.clear()
        self.analyzer.reset()
    def visual(self,on,pcm=False):
        self.spec.set_property("post-messages",False)
        enabled=bool(on and pcm)
        if enabled!=self.pcm_enabled:
            with self.pcm_lock:
                self.pcm_enabled=enabled
                self.pcm_samples.clear()
            self.analyzer.reset()
            self.valve.set_property("drop",not enabled)
    def capture_pcm(self,sink):
        # Streaming thread: never touch GTK or perform FFT here. Consume
        # every delivered sample, retaining a bounded recent PCM window.
        sample=sink.emit("pull-sample")
        if sample is None:return Gst.FlowReturn.OK
        buf=sample.get_buffer(); size=buf.get_size()//4
        if size:
            n=min(size,8192)
            raw=buf.extract_dup((size-n)*4,n*4)
            values=struct.unpack("<%df"%n,raw)
            with self.pcm_lock:
                if self.pcm_enabled:
                    self.pcm_samples.extend(values);self.pcm_packets+=1
        return Gst.FlowReturn.OK
    def analysis_frame(self):
        with self.pcm_lock:
            if not self.pcm_enabled or not self.pcm_samples:return None
            samples=list(self.pcm_samples);self.pcm_samples.clear()
        return self.analyzer.feed(samples)
    def waveform(self):
        frame=self.analysis_frame()
        return frame[1] if frame else None
    def message(self,bus,msg):
        t=msg.type
        if t==Gst.MessageType.ERROR:
            err,debug=msg.parse_error(); self.callback("error",err.message)
        elif t==Gst.MessageType.EOS: self.callback("eos",None)
        elif t==Gst.MessageType.TAG:
            tags=msg.parse_tag(); data={}
            for key in ("title","artist","album","bitrate","audio-codec"):
                if tags.get_tag_size(key): data[key]=tags.get_value_index(key,0)
            self.callback("tags",data)
        elif t==Gst.MessageType.STATE_CHANGED and msg.src==self.player:
            old,new,pending=msg.parse_state_changed(); self.callback("state",new)
        elif t==Gst.MessageType.ELEMENT:
            s=msg.get_structure()
            if s and s.get_name()=="spectrum":
                try:
                    v=s.get_value("magnitude"); self.callback("spectrum",[float(x) for x in v])
                except (TypeError,ValueError,AttributeError):
                    try:
                        v=s.get_value("magnitude"); self.callback("spectrum",[float(Gst.ValueList.get_value(v,i)) for i in range(Gst.ValueList.get_size(v))])
                    except (TypeError,ValueError,AttributeError): pass
