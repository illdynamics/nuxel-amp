"""Fullscreen overlay within the existing undecorated player window."""
from gi.repository import Gtk, GLib, Pango
from .studio import PRESETS, draw
import sys
import cairo

class StudioView:
    def __init__(self,a):
        self.a=a;self.timeout=0;self.opened=False;self.fullscreen_requested=False;self.fullscreen_seen=False
        self.draw_count=0;self.drawn_audio_frame=0;self.last_draw_size=(0,0)
        self.frame_surface=None;self.frame_key=None
        self.stack=Gtk.Stack();self.stack.set_hhomogeneous(False);self.stack.set_vhomogeneous(False);self.stack.add_named(a.root,'player')
        self.overlay=Gtk.Overlay();self.stack.add_named(self.overlay,'studio');a.win.set_child(self.stack)
        self.canvas=Gtk.DrawingArea(hexpand=True,vexpand=True);self.canvas.set_draw_func(self.render);self.overlay.set_child(self.canvas)
        self.top=Gtk.Box(spacing=6,halign=Gtk.Align.FILL,valign=Gtk.Align.START);self.top.add_css_class('studio-controls');self.top.set_margin_top(12);self.top.set_margin_start(10);self.top.set_margin_end(10)
        self.exit_button=self.button('× Back',self.close);self.top.append(self.exit_button);self.fullscreen_button=self.button('Fullscreen',a.toggle_fullscreen);self.top.append(self.fullscreen_button);self.picker=Gtk.DropDown.new_from_strings(list(PRESETS));self.picker.set_hexpand(True);self.picker.set_selected(PRESETS.index(a.studio_preset));self.picker.connect('notify::selected',self.select);self.top.append(self.picker);self.overlay.add_overlay(self.top)
        self.bottom=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=6,halign=Gtk.Align.FILL,valign=Gtk.Align.END);self.bottom.add_css_class('studio-controls');self.bottom.set_margin_bottom(32);self.bottom.set_margin_start(10);self.bottom.set_margin_end(10)
        self.title=Gtk.Label();self.title.set_ellipsize(Pango.EllipsizeMode.END);self.bottom.append(self.title)
        self.seek=Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL,0,1,.1);self.seek.set_draw_value(False);self.seek.set_hexpand(True);self.seek.connect('change-value',a.user_seek);self.bottom.append(self.seek)
        volrow=Gtk.Box(spacing=6);volrow.append(Gtk.Label(label='VOL'));self.volume=Gtk.Scale.new(Gtk.Orientation.HORIZONTAL,a.vol.get_adjustment());self.volume.set_draw_value(False);self.volume.set_hexpand(True);volrow.append(self.volume);self.bottom.append(volrow)
        row=Gtk.Box(spacing=4,homogeneous=True);self.bottom.append(row)
        for name,fn in [('Prev',a.previous),('Play / Pause',a.toggle),('Next',a.next),('Stop',a.stop)]:row.append(self.button(name,fn))
        self.overlay.add_overlay(self.bottom)
        tap=Gtk.GestureClick.new();tap.connect('released',lambda *_:self.reveal());self.canvas.add_controller(tap)
        motion=Gtk.EventControllerMotion.new();motion.connect('motion',lambda *_:self.reveal());self.canvas.add_controller(motion)
        for control in (self.top,self.bottom):
            c=Gtk.EventControllerMotion.new();c.connect('enter',lambda *_:self.cancel());c.connect('leave',lambda *_:self.reveal());control.add_controller(c)
        self.stack.set_visible_child_name('player')
        a.win.connect('notify::fullscreened',self.fullscreen_changed)
    def fullscreen_changed(self,*_):
        full=self.a.win.is_fullscreen()
        if full:self.fullscreen_seen=True
        elif self.fullscreen_seen:
            self.fullscreen_seen=False;self.fullscreen_requested=False
        self.exit_button.set_label('× Exit fullscreen' if full or self.fullscreen_requested else '× Back')
        self.fullscreen_button.set_label('Exit fullscreen' if full or self.fullscreen_requested else 'Fullscreen')
        if full and not self.opened:self.a.win.unfullscreen()
    def button(self,name,fn):
        b=Gtk.Button(label=name);b.connect('clicked',lambda *_:(fn(),self.reveal() if self.opened else None));return b
    def select(self,w,*_):
        i=w.get_selected()
        if i<len(PRESETS):self.a.studio_preset=PRESETS[i];self.a.studio_state.reset();self.canvas.queue_draw();self.a.save()
        if self.opened:self.reveal()
    def show(self,fullscreen=False):
        if not self.opened:
            self.opened=True
            self.stack.set_visible_child_name('studio')
        if fullscreen:
            self.fullscreen_requested=True
            self.a.win.fullscreen()
        self.fullscreen_changed()
        self.reveal();self.update();self.a.visibility();self.canvas.queue_draw()
    def close(self):
        if not self.opened:return
        was_full=self.fullscreen_requested or self.a.win.is_fullscreen()
        self.opened=False;self.fullscreen_requested=False
        self.cancel();self.stack.set_visible_child_name('player')
        if was_full:self.a.win.unfullscreen()
        self.fullscreen_changed();self.a.visibility()
    def cancel(self):
        if self.timeout:GLib.source_remove(self.timeout);self.timeout=0
    def reveal(self):
        if not self.opened:return
        if not self.top.get_visible():self.top.set_visible(True)
        if not self.bottom.get_visible():self.bottom.set_visible(True)
        self.cancel()
        if self.a.studio_autohide:self.timeout=GLib.timeout_add_seconds(4,self.hide)
    def hide(self):
        self.timeout=0
        if self.opened and self.a.studio_autohide:
            self.top.set_visible(False);self.bottom.set_visible(False)
        return False
    def update(self,p=None,d=None):
        if not self.opened:return
        title=' – '.join(x for x in (self.a.artist,self.a.title) if x)+'  •  '+self.a.status
        if self.title.get_text()!=title:self.title.set_text(title)
        if p is not None:
            # Avoid invalidating the entire GTK layout each transport tick.
            if self.seek.get_adjustment().get_upper()!=max(1,d):self.seek.set_range(0,max(1,d))
            self.seek.set_value(p)
            self.seek.set_tooltip_text(f'{int(p)//60:02}:{int(p)%60:02} / {int(d)//60:02}:{int(d)%60:02}')
    def render(self,w,cr,width,height):
        if width<2 or height<2:return
        full=self.a.win.is_fullscreen()
        # Rasterize once at bounded resolution on Mac. Retina/fullscreen
        # software rendering no longer repeats huge vector strokes per frame.
        factor=min(1.,720/width,405/height) if sys.platform=='darwin' else 1.
        rw,rh=max(2,round(width*factor)),max(2,round(height*factor))
        key=(rw,rh,self.a.visual_frames,self.a.studio_preset,self.a.studio_state.phase,full)
        if self.frame_key!=key:
            if self.frame_surface is None or self.frame_surface.get_width()!=rw or self.frame_surface.get_height()!=rh:
                self.frame_surface=cairo.ImageSurface(cairo.FORMAT_RGB24,rw,rh)
            ctx=cairo.Context(self.frame_surface)
            if full:
                ctx.translate(rw/2,rh/2);ctx.scale(1.08,1.08);ctx.translate(-rw/2,-rh/2)
            draw(ctx,rw,rh,self.a.studio_state,self.a.visual_state.levels,self.a.studio_preset)
            self.frame_surface.flush()
            self.frame_key=key
        cr.save();cr.scale(width/rw,height/rh)
        cr.set_source_surface(self.frame_surface,0,0)
        cr.get_source().set_filter(cairo.FILTER_BILINEAR);cr.paint();cr.restore()
        self.draw_count+=1
        self.drawn_audio_frame=self.a.visual_frames
        self.last_draw_size=(width,height)
