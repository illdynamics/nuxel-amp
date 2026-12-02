"""Real GTK/GStreamer/session D-Bus smoke test; run under Xvfb + dbus-run-session."""
import math, os, struct, sys, tempfile, time, traceback, wave
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
with tempfile.TemporaryDirectory() as temp:
    os.environ['XDG_DATA_HOME']=temp
    os.environ['GSETTINGS_BACKEND']='memory'
    from nuxelamp.app import Amp, Gio, GLib, Gst
    from nuxelamp.mpris import ROOT, PLAYER, PATH, VISUAL
    file=Path(temp)/'tone.wav'
    with wave.open(str(file),'wb') as f:
        f.setnchannels(1);f.setsampwidth(2);f.setframerate(16000)
        f.writeframes(b''.join(struct.pack('<h',int(12000*math.sin(2*math.pi*440*i/16000))) for i in range(16000*18)))
    app=Amp(); errors=[]; ctx=GLib.MainContext.default()
    def until(pred,description,seconds=8):
        deadline=time.monotonic()+seconds
        while time.monotonic()<deadline:
            while ctx.pending():ctx.iteration(False)
            if pred():return
            time.sleep(.01)
        raise AssertionError('Timeout: '+description)
    def run():
        try:
            assert app.engine and app.mpris, 'GTK or audio initialization failed'
            assert not app.win.get_decorated()
            app.keep_awake=False
            sink=Gst.ElementFactory.make('fakesink');assert sink
            sink.set_property('sync',True);app.engine.player.set_property('audio-sink',sink)
            until(lambda:app.mpris.owned,'MPRIS name')
            bus=Gio.bus_get_sync(Gio.BusType.SESSION,None)
            def call(iface,method,args=None):
                result=[]
                def done(source,res,*unused):
                    try:result.append(source.call_finish(res).unpack())
                    except Exception as e:result.append(e)
                bus.call(ROOT+'.NuxelAmp',PATH,iface,method,args,None,Gio.DBusCallFlags.NO_AUTO_START,3000,None,done)
                until(lambda:bool(result),method)
                if isinstance(result[0],Exception):raise result[0]
                return result[0]
            def status():return call('org.freedesktop.DBus.Properties','Get',GLib.Variant('(ss)',(PLAYER,'PlaybackStatus')))[0]
            frames=[]; original=app.engine.callback
            def event(kind,value):
                if kind=='spectrum':frames.append(value)
                original(kind,value)
            app.engine.callback=event
            app.add_paths([str(file)],True)
            until(lambda:app.status=='Playing','actual WAV decode')
            app.engine.visual(True);app.visual_active=True
            until(lambda:any(len(v)==24 and max(v)>-60 for v in frames),'actual GStreamer spectrum messages')
            app.set_visual('Waterfall');app.toggle_visual();assert app.vis_expanded
            app.toggle_studio();assert app.studio.opened
            app.studio.hide();assert not app.studio.bottom.get_visible()
            app.studio.reveal();assert app.studio.bottom.get_visible()
            app.exit_studio();assert not app.studio.opened
            app.win.hide();app.visibility();assert app.playback_hold and not app.visual_active
            assert not call(VISUAL,'GetFrame')[0]
            app.lock_visual_enabled=True
            frame=call(VISUAL,'GetFrame');assert frame[0] and len(frame[2])==24 and len(frame[3])==128
            # Headless Xvfb has no focused window, so visibility() may keep the
            # PCM tap closed; turn it on directly (same as desktop_probe) and
            # confirm the decoded audio yields a non-silent PCM waveform.
            app.engine.visual(True,True); app.visual_active=True; app.pcm_active=True
            def real_pcm():
                w=app.engine.waveform()
                return bool(w) and any(abs(v)>.04 for v in w)
            until(real_pcm,'real PCM samples',8)
            until(lambda:not app.pcm_active,'lock frame lease expiry',5)
            assert not app.visual_active
            assert status()=='Playing'
            call(PLAYER,'Pause');until(lambda:app.status=='Paused','MPRIS pause while hidden');assert status()=='Paused'
            assert app.playback_hold
            call(PLAYER,'Play');until(lambda:app.status=='Playing','MPRIS resume while hidden');assert status()=='Playing'
            call(PLAYER,'Stop');until(lambda:app.status=='Stopped','MPRIS stop');assert not app.playback_hold
            print('PASS: GTK UI, real WAV decoding/spectrum, hidden playback, MPRIS pause/play/stop')
        except Exception as e:
            traceback.print_exc();errors.append(e)
        finally:app.quit()
        return False
    app.connect('activate',lambda *_:GLib.idle_add(run))
    app.run(['nuxel-amp-runtime-smoke'])
    sys.exit(1 if errors else 0)
