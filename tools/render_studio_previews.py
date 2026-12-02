#!/usr/bin/env python3
"""Render exact Studio engine frames using deterministic synthetic test audio."""
import math,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
try: import cairo
except ImportError: import cairocffi as cairo
from nuxelamp.studio import StudioState, PRESETS, draw

def render(out):
    out.mkdir(parents=True,exist_ok=True)
    s=StudioState()
    for t in range(80):
        levels=[min(1,.17+.63*math.exp(-i/24)*(.55+.45*math.sin(i*.65+t*.14)**2)+.18*math.sin(t*.12+i)**2) for i in range(24)]
        wave=[.52*math.sin(i*.24+t*.17)+.25*math.sin(i*.71-t*.09)+.15*math.sin(i*1.5+t*.23) for i in range(128)]
        s.update(levels,wave)
    for i,name in enumerate(PRESETS):
        for w,h in ((420,760),(960,540)):
            surface=cairo.ImageSurface(cairo.FORMAT_ARGB32,w,h);cr=cairo.Context(surface)
            draw(cr,w,h,s,levels,name);surface.write_to_png(str(out/f'{i+1:02d}-{name.lower().replace(" ","-")}-{w}x{h}.png'))
if __name__=='__main__':render(Path(sys.argv[1] if len(sys.argv)>1 else 'previews'))
