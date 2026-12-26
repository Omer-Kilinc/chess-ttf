from functools import lru_cache
from font.opentype import class_rules
class Groups:
    @lru_cache(None)
    def choose(self,pi):
        p=self.p
        ids={v:i+1 for v,(i,c) in self.active_d.items()}
        cases=[(0,(),(),[0],[])]
        for j in range(64):
            acts=self.operations(pi*64+j)
            if acts:cases.append((0,(),(),[j+1],acts))
        return p.match(class_rules({},cases,ahead=ids,coverage=self.normal),
                    'Read selected target',self.df)
