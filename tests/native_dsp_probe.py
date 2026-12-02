"""Optional native GStreamer ABI probe for environments without PyGObject.
Tests equivalent tee/queue/valve/PCM branch, not the Python GTK integration.
"""
import ctypes as C, ctypes.util, math, struct

def load(name):return C.CDLL(ctypes.util.find_library(name))
g=load('gstreamer-1.0');a=load('gstapp-1.0')
P=C.c_void_p; U=C.c_uint64; Z=C.c_size_t

def bind(lib,name,result,*args):
    f=getattr(lib,name);f.restype=result;f.argtypes=args;return f
init=bind(g,'gst_init',None,P,P);init(None,None)
parse=bind(g,'gst_parse_launch',P,C.c_char_p,P)
state=bind(g,'gst_element_set_state',C.c_int,P,C.c_int)
get=bind(g,'gst_bin_get_by_name',P,P,C.c_char_p)
pull=bind(a,'gst_app_sink_try_pull_sample',P,P,U)
getbuf=bind(g,'gst_sample_get_buffer',P,P)
size=bind(g,'gst_buffer_get_size',Z,P)
extract=bind(g,'gst_buffer_extract',Z,P,Z,P,Z)
mini_unref=bind(g,'gst_mini_object_unref',None,P)
unref=bind(g,'gst_object_unref',None,P)
busget=bind(g,'gst_element_get_bus',P,P)
pop=bind(g,'gst_bus_timed_pop_filtered',P,P,U,C.c_uint)
# Test EOS specifically; an ERROR alone won't satisfy it.
for drop in ('false','true'):
    pipeline=parse(('audiotestsrc num-buffers=60 samplesperbuffer=256 freq=440 ! audioconvert ! volume ! equalizer-nbands num-bands=10 ! audiopanorama ! spectrum bands=24 threshold=-60 interval=50000000 post-messages=true ! tee name=t t. ! queue ! fakesink sync=false t. ! queue leaky=downstream max-size-buffers=2 max-size-bytes=0 max-size-time=0 ! valve drop='+drop+' drop-mode=transform-to-gap ! audioconvert ! audioresample ! audio/x-raw,format=F32LE,channels=1,rate=8000,layout=interleaved ! appsink name=pcm max-buffers=1 drop=true sync=false async=false wait-on-eos=false').encode(),None)
    assert pipeline
    sink=get(pipeline,b'pcm');bus=busget(pipeline)
    try:
        assert state(pipeline,4)!=0
        if drop=='false':
            sample=pull(sink,3_000_000_000);assert sample,'no PCM sample'
            buf=getbuf(sample);n=size(buf);raw=C.create_string_buffer(n);assert extract(buf,0,raw,n)==n
            values=struct.unpack('<%df'%(n//4),raw.raw);assert any(abs(v)>.04 for v in values) and all(math.isfinite(v) for v in values)
            mini_unref(sample)
        msg=pop(bus,5_000_000_000,1);assert msg,'no EOS with valve '+drop;mini_unref(msg)
        print('PASS native GStreamer PCM branch valve drop='+drop)
    finally:state(pipeline,1);unref(bus);unref(sink);unref(pipeline)
