"""Native desktop smoke probe; exercises real GTK/GStreamer with a fake sink.

No hardware is touched: audio goes to a clocked fakesink. Production UI state must advance from real decoded PCM.
"""
import math
import sys
import struct
import time
import wave
from pathlib import Path


def run(progress=lambda stage: None):
    if sys.platform=='darwin':
        from .macos_probe import run as run_mac
        return run_mac(progress)
    progress('Importing GTK/GStreamer')
    from .app import Amp, GLib, Gst, HOME, LINUX, Gdk, Gio
    from .studio import PRESETS
    from .probe_audio import OutputProbe
    assert not LINUX, 'Use tests/runtime_smoke.py for Linux'
    tone=Path(HOME)/'tone test é.wav'
    tone.parent.mkdir(parents=True,exist_ok=True)
    with wave.open(str(tone),'wb') as f:
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(16000)
        f.writeframes(b''.join(struct.pack('<h',int(12000*math.sin(2*math.pi*440*i/16000))) for i in range(16000*90)))
    app=Amp(); errors=[]; completed=[]; spectrum=[]; gst_errors=[]; ctx=GLib.MainContext.default()
    def until(pred,label,timeout=30):
        deadline=time.monotonic()+timeout
        while time.monotonic()<deadline:
            if pred():return
            if ctx.pending():
                ctx.iteration(False)
            else:
                time.sleep(.01)
        pos,dur=(app.engine.timing() if app.engine else (0,0))
        raise AssertionError(f'Timeout: {label} status={app.status} pos={pos:.2f} dur={dur:.2f} gst_errors={gst_errors[-3:]}')
    def exercise():
        try:
            assert app.engine and app.win.get_decorated()
            assert app.mpris is None and app.session_lock is None
            assert len(PRESETS)==14
            progress('Native bridge registration')
            until(lambda:app.native_media is not None,'native media bridge')
            output=OutputProbe(Gst,app.engine);app.vol.set_value(1.)
            original=app.engine.callback
            def event(kind,value):
                if kind=='spectrum':spectrum.append(value)
                if kind=='error':gst_errors.append(value)
                original(kind,value)
            app.engine.callback=event
            progress('Clocked WAV playback')
            files=Gdk.FileList.new_from_array([Gio.File.new_for_path(str(tone))])
            assert app.file_drop.emit('drop',files,0.,0.), 'native file drop rejected'
            until(lambda:not app.drop_busy and len(app.q.items)==1,'dropped file enqueued')
            assert app.q.index==-1 and app.selected() is None and not app.wants_play
            app.play()
            until(lambda:app.status=='Playing','WAV decode')
            until(output.ready,'real output PCM at full gain');reference=output.reference()
            generation=app.generation;selected=app.selected()
            assert app.file_drop.emit('drop',files,0.,0.)
            until(lambda:not app.drop_busy and len(app.q.items)==2,'second drop enqueued')
            assert app.generation==generation and app.selected()==selected and app.q.index==0
            progress('Live compact spectrum from production visual timer')
            until(lambda:app.visual_timer and max(app.visual_state.levels)>.1,'live spectrum')
            progress('Studio render and transport controls')
            app.toggle_fullscreen(); assert app.studio.opened and app.studio.fullscreen_requested
            until(lambda:app.win.is_fullscreen(),'native visualizer fullscreen')
            rendered=app.studio.drawn_audio_frame;phase=app.studio_state.phase
            until(lambda:app.studio_state.phase!=phase and app.studio.drawn_audio_frame>rendered+2 and max(map(abs,app.studio_state.wave))>.02,'live mapped Studio redraws/PCM')
            progress('Real PCM master gain and mute')
            app.studio.volume.set_value(.25);output.clear()
            until(lambda:output.matches(reference,.25),'quarter-volume output PCM')
            app.vol.set_value(0.);output.clear()
            until(lambda:output.matches(reference,0.),'muted output PCM')
            app.vol.set_value(.8);output.clear()
            until(lambda:output.matches(reference,.8),'restored volume output PCM')
            waves=[list(app.studio_state.wave)]
            visual_frames=len(app.visual_state.history)
            assert visual_frames>=1
            assert app.visual_active
            progress('Native metadata publication')
            until(lambda:app.native_media.last is not None and app.native_media.last[0]==1,'native metadata publication')
            from .studio import draw as draw_preset
            import cairo
            surface=cairo.ImageSurface(cairo.FORMAT_ARGB32,320,200)
            cr=cairo.Context(surface)
            images=set()
            import hashlib
            for name in PRESETS:
                app.studio_preset=name
                draw_preset(cr,320,200,app.studio_state,app.visual_state.levels,name)
                surface.flush()
                images.add(hashlib.sha256(bytes(surface.get_data())).hexdigest())
            assert len(images)==len(PRESETS), 'Studio presets produced identical rendered frames'
            app.studio.hide(); assert not app.studio.bottom.get_visible()
            app.studio.reveal(); assert app.studio.exit_button.get_visible();app.studio.exit_button.emit('clicked')
            until(lambda:not app.win.is_fullscreen() and not app.studio.opened,'exit fullscreen to player')
            from .native_media import dispatch
            dispatch(app,2);until(lambda:app.status=='Paused','pause')
            until(lambda:app.native_media.last[0]==2,'native paused state')
            app.play();until(lambda:app.status=='Playing','resume')
            app.stop();assert app.status=='Stopped'
            folder=tone.parent/'drop-folder'; nested=folder/'nested';nested.mkdir(parents=True,exist_ok=True)
            import shutil
            shutil.copyfile(tone,folder/'a.wav');shutil.copyfile(tone,nested/'b.WAV')
            (nested/'skip.txt').write_text('not audio')
            generation=app.generation;selected=app.selected();index=app.q.index
            folders=Gdk.FileList.new_from_array([Gio.File.new_for_path(str(folder))])
            assert app.file_drop.emit('drop',folders,0.,0.)
            until(lambda:not app.drop_busy and len(app.q.items)==4,'recursive folder enqueue')
            assert app.generation==generation and app.q.index==index and app.selected()==selected and not app.wants_play
            assert app.q.items[-2].endswith('/a.wav') and app.q.items[-1].endswith('/b.WAV')
            completed.append((len(waves),visual_frames))
        except BaseException as e:errors.append(e)
        finally:app.quit()
        return False
    app.connect('activate',lambda *_:GLib.idle_add(exercise))
    app.run(['nuxel-amp-probe'])
    if errors:raise errors[0]
    assert completed,'Probe did not run'
    waves,visual_frames=completed[0]
    return {'pcm_frames':waves,'visual_frames':visual_frames}


if __name__ == '__main__':
    import json,sys
    print(json.dumps(run()))
    sys.exit(0)
