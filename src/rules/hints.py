"""In-font legal move assistance when a source square has been typed.

Reuse the exact temporary board and king tests used by the terminal probe.
A slot for each target is exposed only during a partial move. Nothing gets
cached in the text. Deleting the source rank removes the whole layer.
"""
from collections import defaultdict
from rules.board import SKIP, SQUARES, men
from font.face import WIDTH, UNIT, X0, Y0, rect, sqname
from font.opentype import rule,class_rules,cov

def dot(pen,center=512,r=108):
    a=round(r*.41421356237)
    pen.moveTo((center,center+r))
    for ctrl,end in [((a,r),(round(.7071*r),round(.7071*r))),
                     ((r,a),(r,0)),((r,-a),(round(.7071*r),-round(.7071*r))),
                     ((a,-r),(0,-r)),((-a,-r),(-round(.7071*r),-round(.7071*r))),
                     ((-r,-a),(-r,0)),((-r,a),(-round(.7071*r),round(.7071*r))),
                     ((-a,r),(0,r))]:
        pen.qCurveTo(tuple(center+z for z in ctrl),tuple(center+z for z in end))
    pen.closePath()

def corners(pen,edge=47,leg=178):
    for x,y,dx,dy in [(edge,edge,leg,leg),(edge,UNIT-edge,leg,-leg),
                      (UNIT-edge,edge,-leg,leg),(UNIT-edge,UNIT-edge,-leg,-leg)]:
        pen.moveTo((x,y))
        pen.lineTo((x,y+dy))
        pen.lineTo((x+dx,y))
        pen.closePath()

def border(pen,h=40,offset=18):
    r=UNIT-2*offset
    rect(pen,offset,offset,r,h)
    rect(pen,offset,UNIT-offset-h,r,h)
    rect(pen,offset,offset+h,h,r-2*h)
    rect(pen,UNIT-offset-h,offset+h,h,r-2*h)

class Assistance:
    def __init__(self,b):
        self.b=b
        self.f=f=b.f
        self.p=p=b.ot
        self.flag={g:f.g('select.'+str(g)) for (m,w,phase),g in b.control.items() if phase in ('check','ready')}
        self.wait={w:[self.flag[b.control[m,w,ph]] for m in b.modes for ph in ('ready','check')] for w in (0,1)}
        self.empty=[f.g('unavailable.'+str(i)) for i in SQUARES]
        self.tokens={(i,kind):f.g('hint.'+sqname(i)+'.'+kind)
                     for kind in ('step','take') for i in SQUARES}
        self.origin={i:f.g('source.'+sqname(i)) for i in SQUARES}
        self.slots=cov([*self.empty,*self.tokens.values()])
        self.uses=defaultdict(list)
        self.draw()

    def draw(self):
        f=self.f
        if f.draft:return
        colors={}
        for name,art,major,minor in [
              ('step',dot,dict(r=122),dict(r=101)),
              ('take',corners,dict(edge=38,leg=210),dict(edge=55,leg=151)),
              ('from',border,dict(h=64,offset=10),dict(h=40,offset=22))]:
            large=f.g('hint.back.'+name)
            small=f.g('hint.front.'+name)
            f.draw(large,art,**major)
            f.draw(small,art,**minor)
            for i in SQUARES:
                g=self.origin[i] if name=='from' else self.tokens[i,name]
                x=X0-WIDTH+(i%8)*UNIT
                y=Y0+(i//8)*UNIT
                f.composite(g,[(small,x,y)])
                if f.enable_color:
                    bg=f.g('base.mark.'+name+str(i))
                    fg=f.g('face.mark.'+name+str(i))
                    f.composite(bg,[(large,x,y)])
                    f.composite(fg,[(small,x,y)])
                    colors[f.names[g]]=[(f.names[bg],2),(f.names[fg],7 if name!='take' else 8)]
        f.hint_colors=colors

    def record(self,probe,w):
        """A valid destination marker and no unsafe king authorize one dot."""
        b,p=self.b,self.p
        codes={}
        for old,d in [*probe.dst.items(),*probe.king.items()]:
            i,c=probe.map[old]
            codes[d]=i+1+64*int(c!='.')
        draw={kind:p.single({self.empty[j]:self.tokens[j,kind] for j in SQUARES})
              for kind in ('take','step')}
        def visitor(ep=False):
            cases=[]
            for (j,kind),dest in self.tokens.items():
                # Filtered positions are arrival, cursor, entered square,
                # origin outline and a bank of 64 fixed output slots.
                if ep and not (16<=j<24 or 40<=j<48):continue
                place=draw['take' if ep else kind]
                at=j+4
                if at>=64:
                    at=4
                    place=p.call(self.slots,[(j,place)],rest=[self.slots]*j)
                cases.append((j+1+64*int(kind=='take'),(),[0]*at,(),[(at,place)]))
            output=p.match(class_rules(codes,cases),'Mark legal destinations',probe.arrive)
            return p.call(self.wait[w],[(1,output)],'Allowed move',
                          rest=[probe.arrival,b.cur],flags=probe.arrive)
        victim=probe.ep.values()
        take=p.match(rule(self.wait[w],[visitor(True)],ahead=[victim]),'EP capture marker',
                     p.markfilter(victim))
        return p.call(self.wait[w],[take,visitor()],'Preview a legal move')

    def castles(self,probe,w,test,clear,judge):
        b,p=self.b,self.p
        ready=[self.flag[b.control[m,w,'ready']] for m in b.modes]
        i=4 if w else 60
        actions=[]
        for side in (-1,1):
            rook=i+(-4 if side<0 else 3)
            via=i+side
            goal=i+side*2
            # There is no legal castle when already in check. On the
            # transit and final squares use the ordinary king safety test.
            guard=[probe.cells]*(max(i,rook)+1)
            guard[i]=probe.group(men('U',w))
            guard[rook]=probe.group(men('T',w))
            for j in range(min(i,rook)+1,max(i,rook)):guard[j]=probe.group('.')
            finish=[probe.ind(via,probe.undo_d),probe.ind(goal,probe.make_k),
                    (0,judge),probe.ind(goal,probe.undo_d)]
            complete=p.call(ready,finish,rest=[probe.cells]*max(k for k,_ in finish))
            safe=p.match(rule(ready,[complete],ahead=[b.cur]),'Through safe square',SKIP)
            seq=[probe.ind(i,probe.make_s),probe.ind(via,probe.make_k),(0,test),(0,safe),
                 (0,clear),probe.ind(via,probe.undo_d),probe.ind(i,probe.undo_s)]
            action=p.call(ready,seq,rest=[probe.cells]*max(k for k,_ in seq))
            actions.append(p.match(rule(ready,[action],ahead=guard),'Consider castling'))
        self.uses[w,i].extend(actions)

    def compile(self,entries):
        p,b=self.p,self.b
        p.run(p.multi({g:[g,self.origin[i],*self.empty] for i,g in entries.items()},'Reveal preview slots'))
        ctrl={g:w+1 for w in (0,1) for g in self.wait[w]}
        choices=[]
        for w in (0,1):
            for i in SQUARES:
                choices.append((w+1,(),(),[0,i+1],self.uses[w,i]))
        routes={g:i+1 for i,g in entries.items()}
        dispatch=p.match(class_rules(ctrl,choices,ahead=routes),'Selected piece',SKIP)
        back=p.single({v:g for g,v in self.flag.items()})
        p.run(p.match(rule(self.flag,[p.single(self.flag),dispatch,back],ahead=[b.cur,entries.values()]),
                      'Move hints',SKIP))
