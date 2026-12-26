"""Optional COLR v0 treatment. The original engraved outlines remain intact."""
from font import art
from font.face import SQUARES, X0, Y0, UNIT, REAL, rect

# Board colors, white lacquer, black ink, motion squares, corner keys.
PALETTE=['F2EAD8','67948A','FFFDF4','172C2E','F5D58A','DBA958','8E5519','145447','AD3A23']

def install(face,tiles,labels,arrow):
    f=face
    def at(s):return (X0+(s%8)*UNIT,Y0+(s//8)*UNIT)
    def gv(tag):return f.g('paint.'+tag)
    def name(g):return f.names[g]
    def layer(g,k):return name(g),k
    def place(component,s,tag):
        g=gv(tag+str(s))
        f.composite(g,[(component,*at(s))])
        return g
    colors={}
    bases={}
    for pc in 'pnbrqk':
        assert art._OUTLINES['man'+pc][0]==art._OUTLINES['man'+pc.upper()][0]
        art._OUTLINES['fill'+pc]=[art._OUTLINES['man'+pc][0]]
        g=gv('shape'+pc)
        f.draw(g,art._paint,'fill'+pc,0,0,1)
        bases[pc]=g
    ink={}
    for c in REAL[1:]:
        g=gv('ink'+c)
        f.draw(g,art.draw_tile,c,False,UNIT)
        ink[c]=g
    corners=gv('corners')
    f.draw(corners,art.draw_highlight,UNIT)
    bodies={}
    squares={}
    marks={}
    for s in SQUARES:
        g=gv('ground'+str(s))
        x,y=at(s)
        f.draw(g,rect,x,y,UNIT+(8 if s%8<7 else 0),UNIT+(8 if s//8<7 else 0))
        squares[s]=g
        marks[s]=place(corners,s,'corner')
        shells={c:place(g,s,'body'+c) for c,g in bases.items()}
        for c in ink:
            bodies[s,c]=[layer(shells[c.lower()],2),layer(place(ink[c],s,'man'+c),3)]
    for (s,c,role),g in tiles.items():
        dark=int((s+s//8)%2==0)
        stack=[layer(squares[s],dark+(4 if role!='n' else 0))]
        if c!='.':stack.extend(bodies[s,c])
        if role!='n':
            stack.append(layer(marks[s],6))
            stack.append(layer(labels[s,role],0xffff))
            if role=='f':stack.append(layer(arrow,0xffff))
        colors[name(g)]=stack
    return colors

def store(fb,colors):
    from fontTools.colorLib.builder import buildCOLR,buildCPAL
    palette=[tuple(v/255 for v in bytes.fromhex(x))+(1.0,) for x in PALETTE]
    fb.font['CPAL']=buildCPAL([palette])
    fb.font['COLR']=buildCOLR(colors,version=0,glyphMap=fb.font.getReverseGlyphMap())
