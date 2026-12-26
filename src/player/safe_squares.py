"""Read-only alias for Black units that no White piece could currently hit.
If a White slider is behind any Black units, still count it. This avoids
false negatives when a unit is lifted. An ordinary White blocker can only be
removed by capture, which puts another unit in its place, except en passant.
"""
from rules.replies import attacked
from font.opentype import rule
class Aliases(dict):
    def __init__(self,ordinary,extra):
        super().__init__(ordinary)
        self.extra=extra
    def items(self):
        yield from super().items()
        yield from self.extra.items()

class View:
    def __init__(self,b):
        self.underlying=b
        self.alias={k:g for k,g in b.hi.items() if k[1] in 'pnbrq'}
        self.c0=Aliases(b.c0,self.alias)
    def __getattr__(self,k):
        return getattr(self.underlying,k)
    def group(self,chars,cond=None,source=None):
        return self.underlying.group(chars,cond,self.c0 if source is None else source)
class Safe:
    def __init__(self,b,*args,**kw):
        b=View(b)
        super().__init__(b,*args,**kw)
        p=self.p
        self.make_s=p.single({v:self.s[k] for k,v in b.c0.items() if k in self.s})
        possible={b.c0[k]:k[0] for k in b.alias}
        mask=p.single({b.c0[k]:g for k,g in b.alias.items()})
        clear=p.single({g:b.c0[k] for k,g in b.alias.items()})
        danger=attacked(p,self.cells,{g:k[0] for k,g in b.alias.items()},True,
                 b.group('.pnbrqtkuE'),b.group,[clear],'Potential White capture')
        self.screen=p.call(possible,[mask,danger],'Identify passive men')
        self.unscreen=clear
        self.undo_s=p.call(self.srcs,[self.undo_s,self.screen],'Return unit')


    def dispatch(self,i,groups):
        choices=[]
        for pc,src in groups.items():
            choices.append(rule(self.normal,[self.kernel(i,pc)],ahead=[src]))
            if pc!='k':
                choices.append(rule(self.risk.values(),[self.endrisk,self.kernel(i,pc,True)],ahead=[src]))
        return self.p.match(choices,'Dispatch '+str(i),self.sf)
