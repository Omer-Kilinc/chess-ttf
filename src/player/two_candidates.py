"""Keep two static candidates and revisit just their routes, never a
second complete search. All operations use the ordinary contextual flag
for skipping marks. Stored registers are separate glyph alphabets.
"""
from functools import lru_cache
from rules.board import SKIP
from font.opentype import class_rules,rule,cov

class Duo:
    verify_both=False
    def __init__(self,*a,**kw):
        super().__init__(*a,**kw)
        self.a0=len(self.trailer)+10
        assert self.a0==17
        self.lanes={3:[self.none,*self.best.values()],4:[self.nofrom,*self.fr],5:[self.noto,*self.to]}
        self.blanks=[]
        for start in (self.a0,self.a0+3):
            for i in range(3):
                col=self.lanes[i+start]=[self.f.g(f'candidate.{i+start}_{k}') for k in range(len(self.lanes[i+3]))]
                self.trailer.append(col[0])
                self.blanks.append((start+i,self.p.set(col,col[0])))
    def cp(self,src,dst):
        """Write the register's high and low digits separately."""
        p=self.p
        old=self.lanes[src]
        new=self.lanes[dst]
        w=19 if len(old)>100 else 8
        assert len(old)==len(new)
        base=[p.set(new,v)for v in new[::w]]
        inc=[None]+[p.single(dict(zip(new[::w],new[j::w]))) for j in range(1,w)]
        cases=[]
        codes=dict((g,k+1)for k,g in enumerate(old))
        for k,g in enumerate(old):
            steps=[base[k//w]]
            if k%w:steps.append(inc[k%w])
            if dst>src:cases.append((k+1,(),[0]*(dst-src),(),[(dst-src,op)for op in steps]))
            else:cases.append((0,(),(),[0]*(src-dst-1)+[k+1],steps))
        if dst>src:tab=class_rules(codes,cases)
        else:tab=class_rules({},cases,ahead=codes,coverage=new)
        return min(src,dst),p.match(tab,'Move candidate register',SKIP)
    def seq(self,ops,label):
        return self.p.match(class_rules({},[(0,(),[0]*max(x for x,o in ops),(),ops)],coverage=self.normal),label,SKIP)
    @lru_cache(None)
    def rotate(self):
        a=self.a0
        ops=[self.cp(x+i,y+i) for x,y in [(a,a+3),(3,a),(a+3,3)]for i in range(3)]
        return self.seq(ops,'Exchange candidate records')
    def greater(self,actions,other=()):
        # Test most significant differing bit. Equality falls through.
        p=self.p
        a=self.a0
        tables=[]
        for q in reversed(range(len(self.lanes[3]).bit_length())):
            hi={g:(i>>q)+1 for i,g in enumerate(self.lanes[3]) if (i>>q)&1}
            lo={g:(i>>q)+1 for i,g in enumerate(self.lanes[a]) if not ((i>>q)&1)}
            cases=[(k,(),(),[0]*(a-4)+[k-1],actions)for k in sorted(set(hi.values()))]
            if cases:tables.append(class_rules(hi,cases,ahead=lo))
        if other:tables.append(rule(self.bests,other))
        return p.match(tables,'Compare two candidates',SKIP)
    def rank(self,up=True):
        p=self.p
        # Mark the score as signal, then invoke the exchange at the head.
        if not hasattr(self,'signal'):
            self.signal={v:self.f.g('signal.'+str(i)) for i,v in enumerate(self.lanes[3])}
        bit=p.single(self.signal)
        clear=p.single({v:g for g,v in self.signal.items()})
        cmp=self.greater([bit] if up else [],[] if up else [bit])
        act=p.match(rule(self.normal,[(3,clear),self.rotate()],rest=[self.cursors,self.scores,self.signal.values()]),'Apply exchange',SKIP)
        return self.seq([(3,cmp),(0,act)],'Rank candidates')
    def solve_candidates(self):
        p=self.p
        base=super().solve_candidates()
        store=p.call(self.normal,[(1,self.store_from)],rest=[self.srcs],flags=self.sf)
        guard=p.match(rule(self.normal,[store,self.rank()],ahead=[self.cursors,self.scores,
                    list(self.best.values()),self.nofrom,self.to,*([cov(range(1,len(self.f.names)))]*9),self.phase0]),
                    'Update short list',SKIP)
        return p.match(rule(self.normal,[base,guard],ahead=[self.shadow.values()]),'Evaluate and sort',p.markfilter(self.shadow.values()))
