"""Glyph allocator and deterministic TrueType builder."""
from __future__ import annotations
from pathlib import Path
import json
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib.tables.DefaultTable import DefaultTable
from font.opentype import Program

UPM, UNIT = 2048, 1024
WIDTH = 9 * UNIT
TOP, BOTTOM = 9990, -460
X0,Y0 = 512, 1088
REAL = '.PNBRQKpnbrqk'
SQUARES = range(64)
def sqname(s): return 'abcdefgh'[s%8]+str(1+s//8)
def named(s): return ord(s[0])-97+8*(int(s[1])-1)
def pos(pen,x,y): return TransformPen(pen,(1,0,0,1,x,y))
def rect(pen,x,y,w,h):
    pen.moveTo((x,y)); pen.lineTo((x,y+h)); pen.lineTo((x+w,y+h)); pen.lineTo((x+w,y)); pen.closePath()

class Face:
    enable_color=False
    color_layers=None
    def __init__(self,draft=False):
        self.program = Program()
        self.names = []
        self.nameset = set()
        self.cmap = {}
        self.widths = {}
        self.outlines = {}
        self.draft = draft
        self.g('.notdef')
        self.g('space',char=' ',advance=520)

    def g(self,name,char=None,advance=0):
        i = len(self.names)
        assert i<65535 and name not in self.nameset,(i,name)
        self.names.append(name)
        self.nameset.add(name)
        if char:
            for c in char: self.cmap[ord(c)] = name
        if advance: self.widths[i] = advance
        return i

    def draw(self,gid,fn,*args,**kwargs):
        if self.draft: return
        pen = TTGlyphPen(None)
        fn(pen,*args,**kwargs)
        self.outlines[gid] = pen.glyph()

    def composite(self,gid,parts):
        if self.draft:return
        pen=TTGlyphPen(self.nameset)
        for child,x,y in parts:
            if child is not None and child in self.outlines:
                if self.outlines[child].numberOfContours:
                    pen.addComponent(self.names[child],(1,0,0,1,x,y))
        self.outlines[gid]=pen.glyph()

    def draw_board(self,tiles,headers,cursor):
        from font import art
        self.widths[cursor]=WIDTH
        def frame(pen):
            art.draw_frame(pos(pen,X0,Y0),UNIT,sides='bltr',caps=True)
            # Four discreet entry slots. The right edge of the board is
            # the right edge of the text run, so the caret stays at its end.
            for k in range(4):
                rect(pen,7390+k*330,12,245,15)
        frame_id=self.g('frame')
        self.draw(frame_id,frame)
        tile_ids={}
        for piece in REAL:
            for dark in (0,1):
                for highlight in (0,1):
                    gid=self.g('design.'+str(REAL.index(piece))+str(dark)+str(highlight))
                    self.draw(gid,art.draw_tile,piece,dark,UNIT,highlight)
                    tile_ids[piece,dark,highlight]=gid
        coord={}
        for s in SQUARES:
            for role in ('f','t'):
                gid=self.g('label.'+role+sqname(s))
                cap=274
                text=sqname(s).upper()
                cx=3930 if role=='f' else 4970
                self.draw(gid,art.draw_text,text,cx-art.text_width(text,cap)/2,85,cap)
                coord[s,role]=gid
        arrow=self.g('arrow')
        cap=250
        self.draw(arrow,art.draw_text,'→',4450-art.text_width('→',cap)/2,96,cap)
        for (s,c,role),g in tiles.items():
            dark=int((s+s//8)%2==0)
            parts=[(tile_ids[c,dark,int(role!='n')],X0+(s%8)*UNIT,Y0+(s//8)*UNIT)]
            if role in ('f','t'):
                parts.append((coord[s,role],0,0))
                if role=='f': parts.append((arrow,0,0))
            self.composite(g,parts)
        if self.enable_color and not self.draft:
            from font import color as paint
            self.color_layers=paint.install(self,tiles,coord,arrow)
            self.color_layers.update(getattr(self,"hint_colors",{}))
        for g,label in headers.items():
            def head(pen):
                frame(pen)
                art.draw_text(pen,label,X0,94,219,tracking=.115)
            self.draw(g,head)

    def pending_input(self,board):
        from font import art
        from font.opentype import rule
        p=self.program
        keys='abcdefgh'
        def field(gid,caption,start):
            def draw(pen):
                for k,ch in enumerate(caption.upper(),start):
                    height=244
                    x=7390+k*330+122-art.text_width(ch,height)/2-WIDTH
                    art.draw_text(pen,ch,x,96,height)
            self.draw(gid,draw)
        pairs={}
        for i,v in board.sq.items():
            pairs[v]=self.g('entry.'+sqname(i))
            field(pairs[v],sqname(i),0)
        for j in (0,2):
            dest={}
            for ch in keys:
                v=board.letter[ch]
                dest[v]=self.g('entry.'+str(j)+ch)
                field(dest[v],ch,j)
            if not j:
                replace=p.single(pairs)
                p.run(p.match(rule(pairs,[replace],back=[board.cur]),'Show selected square'))
            p.run(p.match(rule(dest,[p.single(dest)],back=[board.cur if not j else list(pairs.values())]),'Show file'))

        self.second={}
        for i in SQUARES:
            self.second[i]=self.g('reject.'+sqname(i))
            field(self.second[i],sqname(i),2)
        return {i:pairs[v] for i,v in board.sq.items()}

    def save(self,path,family='Chess',debug_map=False,feature=b'rlig'):
        print(f'{len(self.names)} glyphs')
        program = self.program
        raw = program.link(tag=feature)
        fb = FontBuilder(UPM, isTTF=True)
        fb.setupGlyphOrder(self.names)
        edges = TTGlyphPen(None)
        rect(edges,0,0,100,100)
        self.outlines[0] = edges.glyph()
        empty=TTGlyphPen(None).glyph()
        glyphs = {n:self.outlines.get(i,empty) for i,n in enumerate(self.names)}
        fb.setupCharacterMap(self.cmap)
        fb.setupGlyf(glyphs)
        fb.setupHorizontalMetrics({n:(self.widths.get(i,0),getattr(glyphs[n],'xMin',0))
                                   for i,n in enumerate(self.names)})
        fb.setupHorizontalHeader(ascent=TOP,descent=BOTTOM,lineGap=0)
        fb.setupNameTable(dict(familyName=family,styleName='Regular',fullName=family,
           uniqueFontIdentifier='1.100;CHES;'+family.replace(' ','')+'-Regular',
           psName=family.replace(' ','')+'-Regular',version='Version 1.100',
           description='A chessboard, move interpreter and opponent in OpenType substitutions.'))
        fb.setupOS2(sTypoAscender=TOP,sTypoDescender=BOTTOM,sTypoLineGap=0,
            usWinAscent=TOP,usWinDescent=-BOTTOM,usMaxContext=128,fsType=0,
            fsSelection=0xc0,version=4,sCapHeight=1600,sxHeight=1100,achVendID='CHES')
        fb.setupPost(keepGlyphNames=True)
        fb.setupMaxp()
        fb.font.recalcTimestamp = False
        fb.font['head'].fontRevision=1.1
        fb.font['head'].created=fb.font['head'].modified=3881088000
        for tag,data in [('GSUB',raw),('GDEF',program.gdef_table())]:
            t=DefaultTable(tag); t.data=data; fb.font[tag]=t
        if self.color_layers:
            from font import color as paint
            paint.store(fb,self.color_layers)
        fb.save(str(path))
        if debug_map:
            Path(str(path)+'.json').write_text(json.dumps(dict(glyphs=self.names,
                lookups=program.names,active=program.active),separators=(',',':')))
