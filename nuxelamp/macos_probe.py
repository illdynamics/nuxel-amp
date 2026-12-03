"""Native Mac runtime/installer gate. Drive GTK from its ordinary main loop."""
import hashlib
import math
import struct
import time
import wave
from pathlib import Path

def run(progress=lambda stage: None):
    progress('Importing macOS GTK/GStreamer')
    from .app import Amp, GLib, Gst, HOME, Gdk, Gio
    from .studio import PRESETS, draw
    from .native_media import dispatch
    from .probe_audio import OutputProbe
    import cairo
    tone=Path(HOME)/'tone test é.wav'
    tone.parent.mkdir(parents=True,exist_ok=True)
    # Long clocked fixture allows slow native Spaces transitions without EOS.
    # Write bounded chunks; playback and visual evidence still come from real PCM.
    with wave.open(str(tone),'wb') as f:
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(16000)
        chunk=b''.join(struct.pack('<h',int(12000*math.sin(math.tau*440*i/16000))) for i in range(16000))
        for _ in range(180):f.writeframesraw(chunk)
    app=Amp()
    errors=[];completed=[];gst_errors=[]
    def exercise():
        assert app.engine and app.win.get_decorated()
        assert app.mpris is None and app.session_lock is None
        assert len(PRESETS)==14
        yield 'Native bridge registration',lambda:app.native_media is not None and app.native_media.ready and app.native_media.last is not None,75
        output=OutputProbe(Gst,app.engine);app.vol.set_value(1.)
        original=app.engine.callback
        def event(kind,value):
            if kind=='error':gst_errors.append(value)
            original(kind,value)
        app.engine.callback=event
        files=Gdk.FileList.new_from_array([Gio.File.new_for_path(str(tone))])
        assert app.file_drop.emit('drop',files,0.,0.),'native file drop rejected'
        yield 'Dropped file enqueued',lambda:not app.drop_busy and len(app.q.items)==1,45
        assert app.q.index==-1 and app.selected() is None and not app.wants_play
        app.play()
        yield 'Clocked WAV playback',lambda:app.status=='Playing',60
        yield 'Full-gain output PCM',output.ready,45
        reference=output.reference();generation=app.generation;selected=app.selected()
        assert app.file_drop.emit('drop',files,0.,0.)
        yield 'Second drop enqueued',lambda:not app.drop_busy and len(app.q.items)==2,45
        assert app.generation==generation and app.selected()==selected and app.q.index==0
        def live(after):
            return (app.visual_frames>=after+2 and app.visual_active
                    and max(app.visual_state.levels)>.1
                    and max(map(abs,app.studio_state.wave))>.02)
        before=app.visual_frames
        yield 'Live compact spectrum',lambda:live(before),45
        app.toggle_studio();assert app.studio.opened
        before=app.visual_frames
        yield 'Mapped Studio and live PCM',lambda:app.studio.canvas.get_mapped() and live(before),45
        yield 'Native metadata',lambda:app.native_media.last is not None and app.native_media.last[0]==1,45
        # Explicit fullscreen action is the same one used by the real button/F11.
        # Do not nest a GLib event loop inside Cocoa's fullscreen transition.
        app.toggle_fullscreen()
        yield 'Native fullscreen entered',lambda:app.win.is_fullscreen() and app.studio.canvas.get_mapped(),60
        before=app.visual_frames;drawn=app.studio.drawn_audio_frame
        yield 'Live Studio PCM and mapped redraws in fullscreen',lambda:live(before) and app.studio.drawn_audio_frame>drawn+2,45
        # Sustained cadence, not two lucky frames across a long timeout.
        # Allow native Spaces transition/overlay layout to settle before measuring.
        settled=time.monotonic()
        yield 'Fullscreen transition settled',lambda:time.monotonic()-settled>=2,8
        start=time.monotonic();draws=app.studio.draw_count;frames_start=app.visual_frames
        packets=app.engine.pcm_packets;ticks=app.visual_ticks
        yield 'Sustained Studio animation',lambda:time.monotonic()-start>=5,8
        elapsed=time.monotonic()-start
        pcm_hz=(app.visual_frames-frames_start)/elapsed
        draw_hz=(app.studio.draw_count-draws)/elapsed
        packet_hz=(app.engine.pcm_packets-packets)/elapsed
        tick_hz=(app.visual_ticks-ticks)/elapsed
        cadence=f'PCM={pcm_hz:.2f} Hz draws={draw_hz:.2f} FPS packets={packet_hz:.2f} Hz UI timer={tick_hz:.2f} Hz over {elapsed:.2f}s'
        progress(cadence)
        assert pcm_hz>=5, 'PCM analysis below 5 Hz: '+cadence
        assert draw_hz>=5, 'Visible rendering below 5 FPS: '+cadence
        app.studio.volume.set_value(.25);output.clear()
        yield 'Quarter-volume output PCM',lambda:output.matches(reference,.25),45
        app.vol.set_value(0.);output.clear()
        yield 'Muted output PCM',lambda:output.matches(reference,0.),45
        app.vol.set_value(.8);output.clear()
        yield 'Restored volume output PCM',lambda:output.matches(reference,.8),45
        frames=app.visual_frames
        surface=cairo.ImageSurface(cairo.FORMAT_ARGB32,320,200)
        cr=cairo.Context(surface);images=set()
        for name in PRESETS:
            draw(cr,320,200,app.studio_state,app.visual_state.levels,name)
            surface.flush()
            images.add(hashlib.sha256(bytes(surface.get_data())).hexdigest())
        assert len(images)==len(PRESETS),'Studio presets produced identical rendered frames'
        app.studio.hide();assert not app.studio.bottom.get_visible()
        app.studio.reveal();assert app.studio.bottom.get_visible()
        assert app.studio.exit_button.get_visible()
        app.studio.exit_button.emit('clicked')
        yield 'Native fullscreen exited',lambda:not app.win.is_fullscreen() and not app.studio.opened,60
        yield 'Restored player mapping',lambda:app.root.get_mapped(),45
        dispatch(app,2)
        yield 'Pause',lambda:app.status=='Paused',45
        yield 'Native paused state',lambda:app.native_media.last is not None and app.native_media.last[0]==2,45
        app.play()
        yield 'Resume',lambda:app.status=='Playing',45
        app.stop();assert app.status=='Stopped'
        folder=tone.parent/'drop-folder'; nested=folder/'nested';nested.mkdir(parents=True,exist_ok=True)
        import shutil
        shutil.copyfile(tone,folder/'a.wav');shutil.copyfile(tone,nested/'b.WAV')
        (nested/'skip.txt').write_text('not audio')
        generation=app.generation;selected=app.selected();index=app.q.index
        folders=Gdk.FileList.new_from_array([Gio.File.new_for_path(str(folder))])
        assert app.file_drop.emit('drop',folders,0.,0.)
        yield 'Recursive folder enqueue',lambda:not app.drop_busy and len(app.q.items)==4,45
        assert app.generation==generation and app.q.index==index and app.selected()==selected and not app.wants_play
        assert app.q.items[-2].endswith('/a.wav') and app.q.items[-1].endswith('/b.WAV')
        completed.append({'pcm_frames':frames,'visual_frames':frames,'cadence':cadence})
    steps=exercise()
    current=None;deadline=0.
    def tick():
        nonlocal current,deadline
        try:
            if gst_errors:raise AssertionError('GStreamer: '+str(gst_errors[-3:]))
            if current is not None:
                label,pred,_=current
                if not pred():
                    if time.monotonic()>=deadline:
                        pos,dur=app.engine.timing() if app.engine else (0,0)
                        raise AssertionError(f'Timeout: {label} status={app.status} pos={pos:.2f} dur={dur:.2f} mapped={app.win.get_mapped()} fullscreen={app.win.is_fullscreen()} visual={app.visual_active} frames={app.visual_frames} pcm={app.pcm_active} bridge={getattr(app.native_media,"error","not started")} feedback={app.feedback.get_text()}')
                    return True
            current=next(steps)
            label,_,seconds=current
            progress(label)
            deadline=time.monotonic()+seconds
            return True
        except StopIteration:
            app.quit();return False
        except BaseException as e:
            errors.append(e);app.quit();return False
    app.connect('activate',lambda *_:GLib.timeout_add(25,tick))
    app.run(['nuxel-amp-macos-probe'])
    if errors:raise errors[0]
    assert completed,'Mac probe did not complete'
    return completed[0]
