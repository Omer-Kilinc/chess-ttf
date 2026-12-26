"""Optional cache for the two-candidate Duo verifier.

Place RankedCache immediately before Duo. Use together with CheckWatch.
The first traversal charges the full static risk before comparing entries.
Moving an entry also moves its already evaluated reply amount.
"""
from functools import lru_cache
from rules.board import SKIP
from font.opentype import class_rules

class RankedCache:
    def __init__(self,*a,**kw):
        super().__init__(*a,**kw)
        assert self.a0==17 and self.compact_guard()
        self.reply_lane=len(self.trailer)+10
        self.trailer.append(self.debt[0])
        clear=self.p.set(self.debt.values(),self.debt[0])
        self.blanks.extend([(14,clear),(self.reply_lane,clear)])

    @lru_cache(None)
    def rotate(self):
        normal=super().rotate()
        if not self.verifies():return normal
        p=self.p
        step=self.reply_lane-14
        ids={g:k for k,g in enumerate(self.debt.values(),1)}
        setters={k:p.set(self.debt.values(),g) for g,k in ids.items()}
        cases=[(i,(),[0]*(step-1)+[j],(),[(0,setters[j]),(step,setters[i])])
               for i in setters for j in setters if i!=j]
        exchange=p.match(class_rules(ids,cases),'Exchange cached candidate prices',SKIP)
        return p.call(self.normal,[normal,self.reg_action(14,exchange)],'Exchange candidates and prices')
