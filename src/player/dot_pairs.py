"""Match a pair of adjacent nonzero terms at once, eliminating cancelling pairs."""
from functools import lru_cache
from player.dot_product import Dot
from font.opentype import class_rules
from rules.board import SKIP
class Reader(Dot):
    padded=True
    @lru_cache(None)
    def apply_pair(self,origin,value):
        d=1 if origin else 2
        adj=self.add_context(value) if origin else self.add(value)
        return self.p.match(class_rules({},[(0,(),[0]*d,(),[(d,adj)])],
           coverage=[g for key,g in self.b.c0.items()]),'Accumulate pair',SKIP)
    @lru_cache(None)
    def operations(self,key):
        p,b=self.p,self.b
        origin=key>=384
        row=self.instrument_slice[key]
        if not row:return []
        levels=sorted(set(row.values()),key=lambda n:(abs(n),n))
        codes={g:levels.index(v)+1 for g,v in row.items()}
        cases=[]
        for j,q in enumerate(levels,1):
            for k,r in enumerate([0,*levels]):
                cases.append((j,(),(),[k],[self.apply_pair(origin,q+r)] if q+r else []))
        flags=p.markfilter(row)
        # Fuse the two entries. The caller only accepts a control glyph,
        # the second entry only accepts one of the ordinary piece glyphs.
        # A nested call always targets a strictly later, different symbol.
        terms=class_rules(codes,cases,ahead=codes)
        read=len(p.ops)
        k=min(63 if origin else 62,len({i for (i,c) in self.instrument[key]}))
        def body(n):
            return [(i,read) for i in range(1,n+1,2)]
        if self.padded:
            # The last 8 registers are safe no-ops for the summation read.
            border={g:1 for g in self.calculator.acc.values()}
            lengths=list(range(63,0,-8))
            rows=[(0,(),[0]*n,(),body(n)) for n in lengths]
            tab=class_rules(border,rows,coverage=self.normal)
        else:
            border={g:1 for g in [b.cur,*self.credit.values()]}
            rows=[(0,(),[0]*n,[1],body(n)) for n in range(k+1)]
            tab=class_rules({},rows,ahead=border,coverage=self.normal)
        idx=p.match([terms,tab],'Batched correlations',flags)
        assert idx==read
        return [idx]
