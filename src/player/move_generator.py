"""In-font legal move generation and evaluation, built from GSUB records.

A row of score and coordinate registers replaces a think marker. Visit a
piece once. Its type and address select a program of potential targets.
Mark an origin as empty and arrival as occupied. The original pieces
remain encoded for rollback until the best move is known.
"""
from __future__ import annotations
from functools import lru_cache
from font.opentype import cov, rule
from rules.board import DIRS, KNIGHTS, SQUARES, step, fits, SKIP


MATERIAL={'.':0,'p':10,'n':31,'b':32,'r':50,'q':90,'k':120}

def move_list(i,pc):
    """Absolute targets, intermediate empties, and special cases."""
    if pc=='p':
        for dx in (0,-1,1):
            if fits(i,dx,-1): yield i+step(dx,-1),(),('capture' if dx else 'push')
        if i//8==6:yield i-16,(i-8,),'push'
    else:
        vecs = KNIGHTS if pc=='n' else DIRS[:4] if pc=='r' else DIRS[4:] if pc=='b' else DIRS
        for dx,dy in vecs:
            between=[]
            for count in range(1,2 if pc in 'kn' else 8):
                if not fits(i,dx*count,dy*count):break
                j=i+step(dx,dy)*count
                yield j,tuple(between),('king' if pc=='k' else 'normal')
                between.append(j)


class Player:
    def __init__(self,b,level=1):
        self.b=b
        self.p=p=b.ot
        self.f=f=b.f
        self.level=level
        self.ctrl=b.pending[0]
        self.s = {(i,c):self.alloc('src',i,c) for i,c in b.pc if c.islower() and c!='e'}
        self.d = {(i,c):self.alloc('dst',i,c) for i,c in b.pc if c in '.PNBRQTE'}
        self.kd = {(i,c):self.alloc('king',i,c) for i,c in self.d}
        self.active_s = {v:(i,c) for (i,c),v in self.s.items()}
        self.active_d = {v:(i,c) for (i,c),v in [*self.d.items(),*self.kd.items()]}
        self.knormal={v:i for (i,c),v in b.c0.items() if c in 'ku'}
        self.king={**self.knormal,**{v:i for (i,c),v in self.kd.items()}}
        self.bad={v:f.g('engine.unsafe'+str(v)) for v in self.king}
        for v in self.bad.values(): p.gdef[v]=1
        self.extra={}
        self.points=getattr(self,"score_range",range(-110,121))
        self.score={i:f.g('eval.'+str(i).replace('-','m')) for i in self.points}
        self.best={i:f.g('best.'+str(i).replace('-','m')) for i in self.points}
        self.none=f.g('noBest')
        self.fr=[f.g('choice.from'+str(i)) for i in SQUARES]
        self.to=[f.g('choice.to'+str(i)) for i in SQUARES]
        self.nofrom=f.g('noFrom')
        self.noto=f.g('noTo')
        self.scores=cov(self.score.values())
        self.bests=cov([self.none,*self.best.values()])
        self.fs=cov([self.nofrom,*self.fr])
        self.ts=cov([self.noto,*self.to])
        self.groom()

    def alloc(self,tag,i,c):
        x=self.f.g('engine.'+tag+str(i)+'.'+('0' if c=='.' else c))
        self.p.gdef[x]=3
        return x

    def groom(self):
        p,b=self.p,self.b
        self.srcs=cov(self.active_s)
        self.dsts=cov(self.active_d)
        self.sdf=p.markfilter([*self.active_s,*self.active_d])
        self.sf=p.markfilter(self.active_s)
        self.df=p.markfilter(self.active_d)
        self.kf=p.markfilter(self.king)
        self.cells=cov([*b.all_cells,*self.active_s,*self.active_d,*self.bad.values(),*self.extra])
        self.vacant=cov([*b.group('.'),*self.active_s])
        self.make_s=p.single({b.c0[k]:v for k,v in self.s.items()},'Pick piece')
        self.undo_s=p.single({v:b.c0[i,c] for v,(i,c) in self.active_s.items()},'Return piece')
        self.make_d=p.single({b.c0[k]:v for k,v in self.d.items()},'Pick target')
        self.make_kd=p.single({b.c0[k]:v for k,v in self.kd.items()},'Move king')
        self.undo_d=p.single({v:b.c0[i,c] for v,(i,c) in self.active_d.items()},'Return target')
        self.eligible=b.group('.PNBRQTE')
        self.reset=p.single({v:b.c0[i,c] for (i,c),v in b.hi.items()}|
                         {v:b.c0[i,'.'] for i,v in b.fromhi.items()},'Erase old highlights')
        self.neutral=p.set(self.score.values(),self.score[0])

    def ind(self,i,op):
        """The 64th board square needs a two-cell window from square 63."""
        if i<63: return i+1,op
        return 63,self.p.call(self.cells,[(1,op)],rest=[self.cells])

    def absolute(self,ops,name=''):
        return self.p.call(self.ctrl,ops,name,rest=[self.cells]*max(i for i,op in ops))

    def nearby(self,src,tests,actions):
        back,ahead=[],[]
        for off,v in tests.items():
            q=back if off<0 else ahead
            q += [self.cells]*(abs(off)-len(q))
            q[abs(off)-1]=v
        return rule(src,actions,back=back,ahead=ahead)


    def safety(self):
        p=self.p
        bad=p.single(self.bad,'King under attack')
        check=self.attacks(self.king,True,dict.fromkeys('pnbrqk',[bad]))
        test=p.call(self.ctrl,[(1,check)],'Find own king',rest=[cov(self.king)],flags=self.kf)
        undo=p.single({v:k for k,v in self.bad.items()},'Restore king')
        clear=p.call(self.ctrl,[(1,undo)],'End king test',rest=[cov(self.bad.values())],flags=SKIP)
        return test,clear

    @lru_cache(None)
    def add(self,d):
        low,high=self.points[0],self.points[-1]
        return self.p.single({v:self.score[min(high,max(low,n+d))] for n,v in self.score.items()},'Score '+str(d))


    @lru_cache(None)
    def propose(self,gaps,kind):
        if kind=='king': return self.make_kd
        if kind=='normal' and not gaps: return self.make_d
        wants = self.b.group('.' if kind=='push' else 'PNBRQTE') if kind!='normal' else self.eligible
        return self.p.match(self.nearby(wants,{k:self.b.group('.') for k in gaps},[self.make_d]),'Reachable target')


    def finish(self):
        p,b=self.p,self.b
        combine=p.liga({(self.fr[i],self.to[j]):b.move[i,j,''] for i in SQUARES for j in SQUARES},'Assemble reply')
        clear1=p.set(self.score.values(),b.blank)
        clear2=p.set(self.best.values(),b.blank)
        eat=p.liga({(b.cur,b.blank,b.blank):b.cur},'Remove scratch space')
        success=p.call(self.ctrl,[(4,combine),(3,clear2),(2,clear1),(1,eat)],
                    'Queue reply',rest=[b.cur,self.scores,list(self.best.values()),self.fr,self.to],flags=SKIP)
        stop=p.match(rule(self.ctrl,[b.change(0,'ready','stop')],ahead=[b.cur,self.scores,self.none]),'No reply',SKIP)
        return success,stop
