"""Count equal-valued pairwise features with independent GDEF mark sets.

For a selected route, a predicate set is one column of the quantized
interaction matrix. Each matching mark adds q to the origin or destination
score. The first nonmark is the fixed cursor. Its filtered index is one
plus the exact number of matched marks. No change of board state occurs.
"""
from functools import lru_cache
from player.pair_features import Interactions

class Counted(Interactions):

    @lru_cache(None)
    def add_context(self,q):
        return self.p.single({g:self.credit[max(min(self.credit),min(max(self.credit),v+q))]
                       for v,g in self.credit.items()},'Adjust context')
