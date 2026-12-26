"""Compile two sets of learned coefficients into the same integer tables.

The five feature groups are move and phase, source pressure, capture and
landing pressure, strongest threat and immediacy of the opponent's arrival.
"""
from player.exchange_search import LedgerPrior
from player.policy_weights import Prior

class Blend(LedgerPrior):
    def __init__(self,other,w,path=None):
        assert len(w)>=21
        self.human=tuple(w[:5])
        self.teacher=tuple(w[5:10])
        super().__init__(path=path,weights=(*([1]*5),*w[10:19]))
        engine=Prior(other)
        for j,label in enumerate(('base','src','dst','threat','recent')):
            projection=self.raw[label]
            for k,y in projection.items():
                projection[k]=round(y*self.human[j])+round(engine.raw[label][k]*self.teacher[j])
