"""Dispatch interaction dot products at compile-time known square addresses."""
from player.feature_counts import Counted
from player.policy import FullPolicy

class Addressed(Counted):
    def apply_pairs(self,role):
        return None
    def for_source(self,i):
        return [(0,op) for op in self.operations(384+i)]
    def setup(self,pi,i,j):
        yield from FullPolicy.setup(self,pi,i,j)
        op=self.invoke(pi,j)
        if op is not None:yield (0,op)
