"""Real GTK/GStreamer/session D-Bus smoke test; run under Xvfb + dbus-run-session."""
import math, os, struct, sys, tempfile, time, traceback, wave
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
with tempfile.TemporaryDirectory() as temp:
    os.environ['XDG_DATA_HOME']=temp
    os.environ['GSETTINGS_BACKEND']='memory'
    from nuxelamp.app import Amp, Gio, GLib, Gst, Gdk
    from nuxelamp.mpris import ROOT, PLAYER, PATH, VISUAL
    from nuxelamp.probe_audio import OutputProbe
    file=Path(temp)/'tone.wav'
    with wave.open(str(file),'wb') as f:
        f.setnchannels(1);f.setsampwidth(2);f.setframerate(16000)
        f.writeframes(b''.join(struct.pack('<h',int(12000*math.sin(2*math.pi*440*i/16000))) for i in range(16000*60)))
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
            output=OutputProbe(Gst,app.engine);app.vol.set_value(1.)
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
            files=Gdk.FileList.new_from_array([Gio.File.new_for_path(str(file))])
            assert app.file_drop.emit('drop',files,0.,0.)
            until(lambda:not app.drop_busy and len(app.q.items)==1,'dropped file enqueued')
            assert app.q.index==-1 and app.selected() is None and not app.wants_play
            app.play()
            until(lambda:app.status=='Playing','actual WAV decode')
            until(output.ready,'full-gain real output PCM');reference=output.reference()
            generation=app.generation;selected=app.selected()
            assert app.file_drop.emit('drop',files,0.,0.)
            until(lambda:not app.drop_busy and len(app.q.items)==2,'second drop enqueued')
            assert app.generation==generation and app.selected()==selected and app.q.index==0
            # Headless Xvfb uses the real lockscreen lease below for live analysis.
            app.set_visual('Waterfall');app.toggle_visual();assert app.vis_expanded
            app.toggle_fullscreen();assert app.studio.opened and app.studio.fullscreen_requested
            app.studio.volume.set_value(.25);output.clear()
            until(lambda:output.matches(reference,.25),'quarter-volume PCM')
            app.vol.set_value(0.);output.clear()
            until(lambda:output.matches(reference,0.),'muted PCM')
            app.vol.set_value(.8);output.clear()
            until(lambda:output.matches(reference,.8),'restored PCM')
            app.studio.hide();assert not app.studio.bottom.get_visible()
            app.studio.reveal();assert app.studio.bottom.get_visible()
            app.studio.exit_button.emit('clicked');assert not app.studio.opened
            app.win.hide();app.visibility();assert app.playback_hold and not app.visual_active
            assert not call(VISUAL,'GetFrame')[0]
            app.lock_visual_enabled=True
            frame=call(VISUAL,'GetFrame');assert frame[0] and len(frame[2])==24 and len(frame[3])==128
            def live_visual():
                call(VISUAL,'GetFrame')
                return app.studio_state.phase>0 and max(app.visual_state.levels)>.1 and any(abs(v)>.04 for v in app.studio_state.wave)
            until(live_visual,'production PCM FFT and Studio state',8)
            until(lambda:not app.pcm_active,'lock frame lease expiry',5)
            assert not app.visual_active
            assert status()=='Playing'
            call(PLAYER,'Pause');until(lambda:app.status=='Paused','MPRIS pause while hidden');assert status()=='Paused'
            assert app.playback_hold
            call(PLAYER,'Play');until(lambda:app.status=='Playing','MPRIS resume while hidden');assert status()=='Playing'
            call(PLAYER,'Stop');until(lambda:app.status=='Stopped','MPRIS stop');assert not app.playback_hold
            folder=file.parent/'drop-folder'; nested=folder/'nested';nested.mkdir(parents=True,exist_ok=True)
            import shutil
            shutil.copyfile(file,folder/'a.wav');shutil.copyfile(file,nested/'b.WAV')
            (nested/'skip.txt').write_text('not audio')
            generation=app.generation;selected=app.selected();index=app.q.index
            folders=Gdk.FileList.new_from_array([Gio.File.new_for_path(str(folder))])
            assert app.file_drop.emit('drop',folders,0.,0.)
            until(lambda:not app.drop_busy and len(app.q.items)==4,'recursive folder enqueue')
            assert app.generation==generation and app.q.index==index and app.selected()==selected and not app.wants_play
            assert app.q.items[-2].endswith('/a.wav') and app.q.items[-1].endswith('/b.WAV')
            print('PASS: GTK UI, real WAV decoding/PCM FFT, enqueue/recursive folder, output gain/mute, Studio, hidden playback, MPRIS pause/play/stop')
        except Exception as e:
            traceback.print_exc();errors.append(e)
        finally:app.quit()
        return False
    app.connect('activate',lambda *_:GLib.idle_add(run))
    app.run(['nuxel-amp-runtime-smoke'])
    sys.exit(1 if errors else 0)
