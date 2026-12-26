"""Bilinear policy terms evaluated on the board without a position identifier.

A different linear functional of the board is associated with each origin
and each (piece, destination). A lifted origin is absent from both terms,
a captured unit is absent from the second. A scan labels contributing cells.
A reverse fold walks just the nonzero terms, restores the ordinary glyph and
adds that cell's signed cost to a cursor or score immediately to its right.
"""
from pathlib import Path
from array import array
import sys
from rules.board import BASE,SQUARES,START
from font.opentype import cov

def quantize(path,scale=6,clip=5,mask=1):
    raw=array('f',Path(path).read_bytes())
    if sys.byteorder!='little':raw.byteswap()
    assert len(raw)==448*832
    return [{(i,piece):q for j,piece in enumerate('PNBRQKpnbrqk.') for i in SQUARES
        if not (mask&1 and START[i].translate(BASE)==piece or mask&2 and piece=='.')
        if (q:=min(clip,max(-clip,round(raw[k*832+j*64+i]*scale))))} for k in range(448)]

class Interactions:
    def __init__(self,b,*args,**kw):
        super().__init__(b,*args,**kw)
        f,p=self.f,self.p
        self.instrument=quantize(*self.pair_model)
        self.instrument_slice=self.setup_scans()
        if any(self.instrument[384:]):
            for q in range(-48,49):
                if q not in self.credit:
                    self.credit[q]=f.g('credit.'+str(q).replace('-','m'))
            self.credit=dict(sorted(self.credit.items()))
            self.cursors=cov([b.cur,*self.credit.values()])
            self.credit_class={q:i for i,q in enumerate(self.credit,1)}
            self.probe.readers=list(self.credit.values())


    def source(self):
        super().source()
        op=self.apply_pairs(6)
        self.origin_weights=[(0,op)] if op is not None else []
