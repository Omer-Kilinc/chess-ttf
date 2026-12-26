"""Generate a reply by examining the immediate neighborhood of the destination.
A source has already been selected, so geometry and edge tests are implicit.
The type of that marked source chooses the arriving piece.
"""
from font.opentype import class_rules
from rules.replies import around
from player.tree_search import Ply
from functools import lru_cache

class Spatial(Ply):
    @lru_cache(None)
    def role(self):
        # Pass through every mark except the lifted unit of this ply.
        pcs='pnbrqk'
        table={self.lift[g]:pcs.index(c)+1 for g,(i,c) in self.actors.items()}
        roles=[]
        for n,c in enumerate(pcs,1):
            roles.append((0,(n,),(),(),[self.change(c)]))
            roles.append((0,(),(),(n,),[self.change(c)]))
        return self.e.p.match(class_rules({},roles,coverage=self.targets,ahead=table,back=table),
                               self.label+' place',self.e.p.markfilter(table))
    def play(self,pc,kind,delta,takes):
        v=0 if kind=='push' else 1 if takes or kind=='capture' else 2
        return self.filtered(v,delta)
    @lru_cache(None)
    def filtered(self,v,delta):
        empty=[v for v,(_,c) in self.targets.items() if c=='.']
        full=[v for v,(_,c) in self.targets.items() if c!='.']
        target=(empty,full,[*empty,*full])[v]
        effects=[self.save,self.role()]
        if not delta:return self.e.p.call(target,effects,'Unobstructed reply')
        return self.e.p.match(around(self.cells,target,{d:empty for d in delta},effects),
                    self.label+' unblocked')
