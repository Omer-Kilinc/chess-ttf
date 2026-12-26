"""Verify the first pass's winner. Rerun only if its bound was optimistic.

All extensions are penalties. If the highest provisional score survives
verification at full value, no other full score can be higher. Break ties
in the same deterministic order. Revisit only that one origin and target
in the second pass, by reading the two address registers.
"""
from functools import lru_cache
from rules.board import SKIP, SQUARES
from font.opentype import class_rules
class Lazy:
    def __init__(self,b,*a,**kw):
        super().__init__(b,*a,**kw)
        self.phase0,self.phase1,self.phase2,self.true,self.false=[self.f.g('decision.'+v)
                    for v in ('fast','check','repeat','reopen','keep')]
        self.trailer.extend([self.phase0,self.false])
    @lru_cache(None)
    def failed_bound(self):
        return self.reg_action(14,self.p.single({self.false:self.true}),'Bound was optimistic',self.scores)
    def extension(self,cool):
        steps=super().extension(cool)
        check={self.phase1:1,self.phase2:1}
        return [self.p.match(class_rules({},[(0,(),(),[0]*14+[1],steps)],
                    ahead=check,coverage=self.normal),'Verify before accepting',SKIP)]
    @lru_cache(None)
    def only_best(self):
        p=self.p
        dst={v:i+1 for v,(i,c) in self.active_d.items()}
        pending={v:i+1 for i,v in enumerate(self.to)}
        cases=[]
        for i in SQUARES:
            cases.extend([(i+1,(),(),[0]*4+[i+1],[]),(i+1,(),(),(),[self.undo_d])])
        skip=p.match(class_rules(dst,cases,ahead=pending),'Only selected target',self.df)
        return p.match(class_rules({},[(0,(),(),[0]*14+[1],[skip])],ahead={self.phase1:1},
                      coverage=self.dsts),'Second pass only',self.df)
    def setup(self,pi,i,j):
        yield self.ind(j,self.only_best())
        yield from super().setup(pi,i,j)
