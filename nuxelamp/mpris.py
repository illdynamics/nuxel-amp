from gi.repository import Gio, GLib
ROOT="org.mpris.MediaPlayer2"
PLAYER=ROOT+".Player"
PATH="/org/mpris/MediaPlayer2"
XML="""<node>
<interface name="org.mpris.MediaPlayer2">
<method name="Raise"/><method name="Quit"/>
<property name="CanQuit" type="b" access="read"/><property name="CanRaise" type="b" access="read"/>
<property name="HasTrackList" type="b" access="read"/><property name="Identity" type="s" access="read"/>
<property name="DesktopEntry" type="s" access="read"/><property name="SupportedUriSchemes" type="as" access="read"/>
<property name="SupportedMimeTypes" type="as" access="read"/>
</interface>
<interface name="org.mpris.MediaPlayer2.Player">
<method name="Next"/><method name="Previous"/><method name="Pause"/><method name="PlayPause"/><method name="Stop"/><method name="Play"/>
<method name="Seek"><arg type="x" direction="in"/></method>
<method name="SetPosition"><arg type="o" direction="in"/><arg type="x" direction="in"/></method>
<method name="OpenUri"><arg type="s" direction="in"/></method>
<signal name="Seeked"><arg type="x"/></signal>
<property name="PlaybackStatus" type="s" access="read"/><property name="LoopStatus" type="s" access="readwrite"/>
<property name="Rate" type="d" access="readwrite"/><property name="Shuffle" type="b" access="readwrite"/>
<property name="Metadata" type="a{sv}" access="read"/><property name="Volume" type="d" access="readwrite"/>
<property name="Position" type="x" access="read"/><property name="MinimumRate" type="d" access="read"/>
<property name="MaximumRate" type="d" access="read"/><property name="CanGoNext" type="b" access="read"/>
<property name="CanGoPrevious" type="b" access="read"/><property name="CanPlay" type="b" access="read"/>
<property name="CanPause" type="b" access="read"/><property name="CanSeek" type="b" access="read"/>
<property name="CanControl" type="b" access="read"/>
</interface></node>"""
V=GLib.Variant
class Mpris:
    def __init__(self,a):
        self.a=a; self.bus=None; self.ids=[]
        self.node=Gio.DBusNodeInfo.new_for_xml(XML)
        self.owner=Gio.bus_own_name(Gio.BusType.SESSION,ROOT+".NuxelAmp",Gio.BusNameOwnerFlags.NONE,self.acquired,None,None)
    def acquired(self,bus,name):
        self.bus=bus
        for iface in self.node.interfaces:
            self.ids.append(bus.register_object(PATH,iface,self.method,self.get,self.set))
    def close(self):
        if self.bus:
            for i in self.ids: self.bus.unregister_object(i)
        Gio.bus_unown_name(self.owner)
    def trackid(self):
        return PATH+"/track/t"+str(self.a.generation) if self.a.q.current else PATH+"/TrackList/NoTrack"
    def props(self,iface):
        a=self.a; q=a.q
        if iface==ROOT:
            return {k:V(t,v) for k,t,v in [
                ("CanQuit","b",True),("CanRaise","b",True),("HasTrackList","b",False),
                ("Identity","s","Nuxel Amp"),("DesktopEntry","s","org.nuxel.Amp"),
                ("SupportedUriSchemes","as",["file"]),("SupportedMimeTypes","as",["audio/mpeg","audio/flac","audio/ogg","audio/x-wav"])]}
        meta={"mpris:trackid":V("o",self.trackid())}
        if q.current:
            meta.update({"xesam:title":V("s",a.title),"xesam:artist":V("as",[a.artist] if a.artist else []),"xesam:album":V("s",a.album),"xesam:url":V("s",q.current),"mpris:length":V("x",int(a.duration*1e6))})
        return {k:V(t,v) for k,t,v in [
            ("PlaybackStatus","s",a.status),("LoopStatus","s",q.repeat),("Rate","d",1.0),("Shuffle","b",q.shuffle),
            ("Metadata","a{sv}",meta),("Volume","d",a.volume),("Position","x",int(a.engine.timing()[0]*1e6) if a.status!="Stopped" else 0),
            ("MinimumRate","d",1.0),("MaximumRate","d",1.0),("CanGoNext","b",bool(q.items and (q.index+1<len(q.items) or q.repeat=="Playlist" or q.shuffle))),
            ("CanGoPrevious","b",bool(q.items)),("CanPlay","b",bool(q.items)),("CanPause","b",a.status!="Stopped"),
            ("CanSeek","b",a.duration>0 and a.status!="Stopped"),("CanControl","b",True)]}
    def get(self,c,s,p,i,n): return self.props(i).get(n)
    def set(self,c,s,p,i,n,v):
        x=v.unpack(); a=self.a
        if n=="Volume": a.vol.set_value(max(0,min(1,x)))
        elif n=="Shuffle": a.shuffle.set_active(x)
        elif n=="LoopStatus" and x in ("None","Track","Playlist"): a.set_repeat(x)
        elif n=="Rate" and x==1.0: pass
        else: return False
        return True
    def method(self,c,s,p,i,n,args,inv):
        a=self.a; args=args.unpack()
        try:
            if i==ROOT:
                if n=="Raise": a.activate()
                elif n=="Quit": a.quit()
            elif n=="Seek": a.seek(a.engine.timing()[0]+args[0]/1e6)
            elif n=="SetPosition":
                if args[0]==self.trackid(): a.seek(args[1]/1e6)
            elif n=="OpenUri": a.add_paths([args[0]],True)
            else:
                {"Next":a.next,"Previous":a.previous,"Pause":a.pause,"PlayPause":a.toggle,"Stop":a.stop,"Play":a.play}[n]()
            inv.return_value(None)
        except Exception as e: inv.return_dbus_error(ROOT+".Error.Failed",str(e))
    def changed(self):
        if self.bus:
            props=self.props(PLAYER); props.pop("Position",None)
            self.bus.emit_signal(None,PATH,"org.freedesktop.DBus.Properties","PropertiesChanged",V("(sa{sv}as)",(PLAYER,props,[])))
    def seeked(self,seconds):
        if self.bus: self.bus.emit_signal(None,PATH,PLAYER,"Seeked",V("(x)",(int(seconds*1e6),)))
