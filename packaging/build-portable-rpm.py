#!/usr/bin/env python3
"""Build a conventional unsigned RPM v4 noarch archive without rpmbuild.
For production use the accompanying spec with Fedora rpmbuild instead.
"""
import gzip, hashlib, struct, stat, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
NAME="nuxel-amp"; VERSION="0.2.5"; RELEASE="1"; EPOCH=1796208000
def digest(b,algo="sha256"):return hashlib.new(algo,b).hexdigest()
def header(tags,region):
    data=bytearray(); idx=[]
    for tag,(typ,vals) in sorted(tags.items()):
        alignment={3:2,4:4,5:8}.get(typ,1)
        data.extend(b"\0"*((-len(data))%alignment)); off=len(data)
        if typ in (3,4,5):
            if isinstance(vals,int):vals=[vals]
            raw=struct.pack(">"+{3:"H",4:"I",5:"Q"}[typ]*len(vals),*vals); count=len(vals)
        elif typ==7:raw=vals;count=len(raw)
        elif typ==6:raw=vals.encode()+b"\0";count=1
        elif typ in (8,9):raw=b"".join(v.encode()+b"\0" for v in vals);count=len(vals)
        else:raise ValueError(typ)
        data.extend(raw);idx.append(struct.pack(">IIII",tag,typ,off,count))
    off=len(data); n=len(idx)+1
    data.extend(struct.pack(">IIiI",region,7,-16*n,16))
    indexes=struct.pack(">IIII",region,7,off,16)+b"".join(idx)
    return b"\x8e\xad\xe8\x01"+b"\0"*4+struct.pack(">II",n,len(data))+indexes+data
def cpio(entries):
    out=bytearray()
    for i,(path,mode,contents) in enumerate(entries+[("TRAILER!!!",0,b"")],1):
        name=("./"+path.lstrip("/") if path!="TRAILER!!!" else path).encode()+b"\0"
        vals=(i,mode,0,0,1,EPOCH,len(contents),0,0,0,0,len(name),0)
        out.extend(b"070701"+b"".join(f"{v:08x}".encode() for v in vals));out.extend(name)
        out.extend(b"\0"*((-len(out))%4));out.extend(contents);out.extend(b"\0"*((-len(out))%4))
    return bytes(out)
def build(target):
    files={}
    def add(src,dst,mode=0o644):files[dst]=(stat.S_IFREG|mode,(ROOT/src).read_bytes())
    for p in (ROOT/"nuxelamp").glob("*.py"):add(p.relative_to(ROOT),"/usr/share/nuxel-amp/nuxelamp/"+p.name)
    for n in ("classic.css","mascot.png"):add("assets/"+n,"/usr/share/nuxel-amp/assets/"+n)
    add("data/nuxel-amp","/usr/bin/nuxel-amp",0o755)
    add("packaging/register-nuxel-launcher.py","/usr/share/nuxel-amp/register-nuxel-launcher.py")
    add("data/org.nuxel.Amp.desktop","/usr/share/applications/org.nuxel.Amp.desktop")
    add("data/org.nuxel.Amp.metainfo.xml","/usr/share/metainfo/org.nuxel.Amp.metainfo.xml")
    add("assets/org.nuxel.Amp.png","/usr/share/icons/hicolor/512x512/apps/org.nuxel.Amp.png")
    for n in ("LICENSE","ASSET-NOTICE.md"):add(n,"/usr/share/licenses/nuxel-amp/"+n)
    add("README.md","/usr/share/nuxel-amp/README.md")
    add("CHANGELOG.md","/usr/share/nuxel-amp/CHANGELOG.md")
    for p in (ROOT/"packaging/nuxel/lockscreen").iterdir():
        if p.is_file():add(p.relative_to(ROOT),"/usr/share/nuxel-amp/lockscreen/"+p.name)
    add("packaging/nuxel/nuxel.json.in","/usr/share/nuxel-amp/nuxel.json.in")
    for d in ("/usr/share/nuxel-amp","/usr/share/nuxel-amp/nuxelamp","/usr/share/nuxel-amp/assets","/usr/share/nuxel-amp/lockscreen","/usr/share/licenses/nuxel-amp"):
        files[d]=(stat.S_IFDIR|0o755,b"")
    entries=[(p,*files[p]) for p in sorted(files)]
    raw=cpio(entries);payload=gzip.compress(raw,compresslevel=9,mtime=0)
    dirs=[];bases=[];di=[]
    for p,m,b in entries:
        d,n=p.rsplit("/",1);d+="/"
        if d not in dirs:dirs.append(d)
        di.append(dirs.index(d));bases.append(n)
    N=len(entries)
    req=["/bin/sh","gtk4","gstreamer1","gstreamer1-plugins-base","gstreamer1-plugins-good","python3","python3-gobject","python3-gstreamer1","rpmlib(CompressedFileNames)","rpmlib(FileDigests)","rpmlib(PayloadFilesHavePrefix)"]
    vers=[""]*8+["3.0.4-1","4.6.0-1","4.0-1"]
    flags=[0]*8+[0x100000a]*3
    tags={
      100:(8,["C"]),1000:(6,NAME),1001:(6,VERSION),1002:(6,RELEASE),
      1004:(9,["Native classic cyan GTK4 music player"]),1005:(9,["Local GTK4 music player with GStreamer DSP, playlists, SQLite and MPRIS."]),
      1006:(4,EPOCH),1007:(6,"nuxel-amp-build"),1009:(4,sum(len(b) for _,_,b in entries)),
      1014:(6,"MIT"),1016:(9,["Applications/Multimedia"]),1021:(6,"linux"),1022:(6,"noarch"),
      1028:(4,[len(b) for _,_,b in entries]),1030:(3,[m for _,m,_ in entries]),1033:(3,[0]*N),1034:(4,[EPOCH]*N),
      1035:(8,[digest(b) if stat.S_ISREG(m) else "" for _,m,b in entries]),1036:(8,[""]*N),
      1037:(4,[128 if p.startswith("/usr/share/licenses/") else 0 for p,_,_ in entries]),
      1039:(8,["root"]*N),1040:(8,["root"]*N),1044:(6,NAME+"-"+VERSION+"-"+RELEASE+".src.rpm"),1045:(4,[0xffffffff if stat.S_ISREG(m) else 0 for _,m,_ in entries]),
      1047:(8,[NAME]),1048:(4,flags),1049:(8,req),1050:(8,vers),
      1095:(4,[1]*N),1096:(4,list(range(1,N+1))),1097:(8,[""]*N),
      1112:(4,[8]),1113:(8,[VERSION+"-"+RELEASE]),1116:(4,di),1117:(8,bases),1118:(8,dirs),
      1124:(6,"cpio"),1125:(6,"gzip"),1126:(6,"9"),5011:(4,8),
      5092:(8,[digest(payload)]),5093:(4,8),5097:(8,[digest(raw)])
    }
    main=header(tags,63)
    sig=header({269:(6,digest(main,"sha1")),273:(6,digest(main)),1000:(4,len(main)+len(payload)),1004:(7,hashlib.md5(main+payload).digest()),1007:(4,len(raw))},62)
    lead=struct.pack(">4sBBHH66sHH16s",b"\xed\xab\xee\xdb",3,0,0,1,(NAME+"-"+VERSION+"-"+RELEASE).encode(),1,5,b"\0"*16)
    target.write_bytes(lead+sig+b"\0"*((-len(sig))%8)+main+payload)
    return entries
if __name__=="__main__":
    build(Path(sys.argv[1] if len(sys.argv)>1 else NAME+"-"+VERSION+"-"+RELEASE+".noarch.rpm"))
