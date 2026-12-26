from functools import lru_cache
from font.opentype import rule
from player.target_groups import Groups
class Selected(Groups):
    @lru_cache(None)
    def invoke(self,pi,j):
        return self.gated(pi)
    @lru_cache(None)
    def gated(self,pi):
        return self.p.match(rule(self.normal,[self.choose(pi)],ahead=[self.dsts]),'Check target',self.df)
