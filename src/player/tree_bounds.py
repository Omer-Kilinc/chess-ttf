"""Bounds for the alternating static extension.

For the older BoundTree and Forcing layouts, place before either class.
The Black and White generators and their legal attack rules are unchanged.
"""
from math import floor
from rules.board import SKIP
from player.tree_search import q
from font.opentype import class_rules

class FastTree:
    use_floor=True
    delay_white=True
    screen_black=False
    def inherited_risk(self):
        # Adjustment = weight * max(-reward, high - price). A lower
        # high value does not change it. Round toward minus infinity.
        p=self.p
        credit=getattr(self,'reward',0)
        codes={g:max(-45,int(5*floor((q(max(d,r))-credit)/5))) for (d,r),g in self.worst.items()}
        idx={n:i+1 for i,n in enumerate(sorted(set(codes.values())))}
        masks={g:idx[n] for g,n in codes.items()}
        rows=[]
        for n,i in idx.items():
            if n==-45:continue
            raise_to=p.single({g:self.high[max(h,n)] for h,g in self.high.items()})
            rows.append((i,(),[0]*3,(),[(3,raise_to)]))
        return self.reg_action(7,p.match(class_rules(masks,rows),'Reused reply bound',SKIP))
