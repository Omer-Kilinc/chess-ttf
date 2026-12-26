"""A local finite-state exchange calculator for a contested square.

The alphabet stores two cheapest attackers per color plus a bit for
additional pressure. Each direction reads the nearest visible unit(s).
After scoring a temporary register returns to its original single cell.
"""
from collections import defaultdict
from functools import lru_cache
from itertools import product,combinations_with_replacement
from rules.board import BASE,DIRS,KNIGHTS,SQUARES,SKIP,step,fits,men
from font.opentype import cov,class_rules,rule

VALUES=(10,31,50,90,256)
PRICE=dict(zip('pnbrqk',(10,31,31,50,90,256)))
def add_unit(row,v):
    q=tuple(sorted((*row,v)))
    return q if len(q)<=2 else (q[0],q[1],q[1])

def outcome(v,attack,defend):
    if not attack:return 0
    return max(0,v-outcome(attack[0],defend,attack[1:]))

class Direct:
    def __init__(self,owner,focus,xray=True):
        self.engine=e=owner
        self.b=e.b
        self.p=p=e.p
        self.focus=focus
        self.xray=xray
        # Sort two actual prices, and conservatively use the second
        # again for the last unit if there are three or more.
        rows=[()]+[(x,) for x in VALUES]+list(combinations_with_replacement(VALUES,2))
        rows+=[t+(t[1],) for t in rows if len(t)==2]
        self.acc={(w,b):e.f.g('join.'+str(i)) for i,(w,b) in enumerate(product(rows,repeat=2))}
        self.ids=cov(self.acc.values())
        self.losses=sorted({outcome(v,w,b) for w,b in self.acc for v in VALUES[:-1]})
        self.loss={v:e.f.g('bill.'+str(v)) for v in self.losses}
        for r in [*self.acc.values(),*self.loss.values()]:p.gdef[r]=1
        self.men={v:(i,c.translate(BASE)) for (i,c),v in e.b.c0.items() if c!='.'}
        for (pc,key),v in e.shadow.items():
            i=e.active_d[key][0]
            self.men[v]=(i,'q' if pc=='p' and i<8 else pc.translate(BASE))
        self.add={}
        for white in (True,False):
            for value in VALUES:
                self.add[white,value]=p.single({g:self.acc[add_unit(w,value),b] if white
                   else self.acc[w,add_unit(b,value)] for (w,b),g in self.acc.items()},'See another unit')
        self.hold=p.markfilter(self.focus.keys())
        self.live=self.acc[(),()]
        self.read=self.scanner()

    @lru_cache(None)
    def cross(self,op):
        return op

    def nearby(self,who,d,pcs,actions):
        target=cov(v for v,(i,c) in self.men.items() if c in pcs)
        q=[self.engine.cells]*(abs(d)-1)+[target]
        return rule(who,actions,ahead=q if d>0 else (),back=q if d<0 else ())

    def rays(self,dx,dy,line,direction):
        # A targeted mark set removes empty cells and all other lines.
        # The scratch register is a base so it sees through the cell
        # carrying it, including on the backward ray.
        p=self.p
        diagonal=dx*dy!=0
        slider='b' if diagonal else 'r'
        roles=slider+'q'+slider.upper()+'Q'
        family={c:i+1 for i,c in enumerate(roles)}
        value={i+1:self.add[c.isupper(),PRICE[c.lower()]] for i,c in enumerate(roles)}
        marks={g:c for g,(sq,c) in self.men.items() if sq in line}
        flags=p.markfilter(marks)
        classes={g:family[c] for g,c in marks.items() if c in family}
        def emit(cases,label):
            seq=[(0,() if direction>0 else path,(),path if direction>0 else (),[self.cross(op) for op in effects])
                 for path,effects in cases]
            return p.match(class_rules({},seq,back=classes if direction<0 else None,
                   ahead=classes if direction>0 else None,coverage=self.ids),label,flags)
        cases=[((0,),[])] if getattr(self.engine,'intercept',False) else []
        for r,a in value.items():
            if self.xray:
                if getattr(self.engine,'intercept',False):cases.append(((r,0),[a]))
                cases.extend([((r,s),[a,b]) for s,b in value.items()])
            cases.append(((r,),[a]))
        primary=emit(cases,'Exchange line')
        second=None
        if self.xray and diagonal:
            # Called only when the first adjacent unit is a pawn attacker.
            second=emit([((0,s),[a]) for s,a in value.items()],'Behind pawn')
        return primary,second

    def scanner(self):
        p=self.p
        order=defaultdict(list)
        # Leapers are matched by physical offset. A register sits immediately
        # on the right of the target, counted explicitly as the second input.
        for dx,dy in [*DIRS,*KNIGHTS]:
            knight=abs(dx)+abs(dy)==3
            chars='n' if knight else 'k'
            d=step(dx,dy)
            who=self.ids
            jumptest=p.match([self.nearby(who,d,men(chars,w),[self.cross(self.add[w,PRICE[chars]])])
                            for w in (True,False)],'Exchange leap')
            for i in SQUARES:
                if fits(i,dx,dy):order[i].append((0,jumptest))
        for dx,dy in [(1,0),(0,1),(1,1),(-1,1)]:
            d=step(dx,dy)
            for start in SQUARES:
                if fits(start,-dx,-dy):continue
                line=[start]
                while fits(line[-1],dx,dy):line.append(line[-1]+d)
                if len(line)<2:continue
                for sign in (1,-1):
                    lookup,pawn=self.rays(dx,dy,line,sign)
                    points=line[:-1] if sign==1 else line[1:]
                    leap=None
                    if dx*dy:
                        w=sign<0
                        actions=[self.cross(self.add[w,10])]
                        if pawn is not None:actions.append(pawn)
                        leap=p.match(self.nearby(self.ids,d*sign,men('p',w),actions),'Exchange pawn')
                    for i in points:
                        order[i].append((0,lookup))
                        if leap is not None:order[i].append((0,leap))
        return [p.call(self.ids,order[i],'Local exchange '+str(i)) for i in SQUARES]

    @lru_cache(None)
    def convert(self,victim):
        return self.p.single({g:self.loss[outcome(victim,w,b)] for (w,b),g in self.acc.items()},'Resolve swap')


    @lru_cache(None)
    def unroll(self):
        p=self.p
        states=sorted(self.focus)
        at={g:i for i,g in enumerate(states)}
        home=p.set(self.loss.values(),states[0])
        shifts=[]
        for j in range(len(states).bit_length()):
            d=1<<j
            shifts.append(p.single(dict(zip(states[:d],states[d:d*2])),'Original occupant bit'))
        return {g:[home,*(op for k,op in enumerate(shifts) if i&(1<<k))] for g,i in at.items()}
    def evaluate(self,targets,visitor):
        p=self.p
        initial=p.set(self.focus,self.live,'Move counter onto the target')
        homes=self.unroll()
        cases=[]
        for g,v in targets.items():
            ops=[initial,self.read[self.focus[g]],self.convert(v),visitor,*homes[g]]
            cases.append((g,(),ops))
        return p.switch(cases,'Read, charge and restore')

class Embedded(Direct):
    pass


class Here:
    arithmetic=Embedded

    @lru_cache(None)
    def record(self,landing):
        return self.deduct({v:k for k,v in self.calculator.loss.items()},SKIP,landing)


    def reopen(self):
        p=self.p
        t=self.calculator
        live={g:u for g,u in self.leaf.items() if g in self.shadow_cell}
        focus={self.contest[g]:PRICE[c] for g,(i,c) in live.items()}
        classes={g:i+1 for i,g in enumerate(t.loss.values())}
        cases=[(classes[g],(),[0]*7,(),[(7,p.set(self.worst.values(),self.worst[v,0]))])
               for v,g in t.loss.items()]
        recover=p.match(class_rules(classes,cases),'Reprice checking unit',SKIP)
        launch=p.call(live,[p.single(self.contest),t.evaluate(focus,recover),
              p.single({v:k for k,v in self.contest.items()})],'Destination on check')
        visit=p.call(self.normal,[(1,launch)],'Restore landing price',rest=[live],flags=p.markfilter(live))
        mark=p.single({self.checking:self.worst[0,0]})
        steps=[self.reg_action(7,mark),visit]
        return p.match(rule(self.normal,steps,ahead=[self.cursors,self.scores,self.bests,
            self.fs,self.ts,self.last,self.checking]),'Extend checking move',SKIP)
