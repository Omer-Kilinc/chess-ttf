"""Price the units reached directly by the last White move.

This is a Rescue-compatible replacement for its survey only. A White
landing supplies the origin, color and unit type for the entire query.
Multiple equal losses retain the lowest board address, as in the sweep.
"""
from functools import lru_cache
from rules.board import SKIP,SQUARES
from rules.replies import proposals,around
from player.tree_search import PRICE,q
from font.opentype import class_rules

class DirectSurvey:
    @lru_cache(None)
    def survey(self):
        p,t=self.p,self.calculator
        pending={k:self.f.g('higher.'+str(-k)) for k in self.back if -90<=k<0}
        rates={t.loss[v]:q(v)//5+1 for v in self.losses if q(v)}
        cases=[]
        for k in sorted(set(rates.values())):
            z=-5*(k-1)
            record=p.single({g:pending[z] for v,g in self.back.items() if v>z})
            cases.append((k,(),[0]*13,(),[(13,record)]))
        report=p.match(class_rules(rates,cases),'Loss if ignored',SKIP)
        at={g:i for g,(i,c) in self.leaf.items() if g not in self.black.men}
        price={self.contest[g]:PRICE[self.leaf[g][1]] for g in at}
        see=t.evaluate(price,report)
        unflag=p.single({v:self.back[k] for k,v in pending.items()})
        markers={self.contest[g]:i+1 for g,i in at.items()}
        rows=[]
        for i in SQUARES:
            code=[0]*self.loc
            code[12]=65
            rows.append((i+1,(),code,(),[(13,unflag),(self.loc,self.write(self.known,i))]))
        addr=p.match(class_rules(markers|dict.fromkeys(pending.values(),65),rows,coverage=markers),
                     'Remember threatened unit',SKIP)
        # A ray may stop on a Black unit with no intervening occupant.
        # The White origin fixes geometry and prevents rank wraparound.
        undo=p.single({v:g for g,v in self.contest.items()})
        inspect=[p.single(self.contest),see,addr,undo]
        vacancy=self.tree_group('.')
        @lru_cache(None)
        def target(path):
            if not path:return p.call(at,inspect,'The adjacent or jumping attack')
            return p.match(around(self.cells,at,{d:vacancy for d in path},inspect),'No blocker on attack ray')
        options=[]
        for i in SQUARES:
            roles={}
            codes={}
            for g,(j,c) in self.white.men.items():
                if j==i:
                    codes[g]=roles.setdefault(c.lower(),len(roles)+1)
            rows=[]
            for c,r in roles.items():
                moves=[]
                for j,between,kind in sorted(proposals(i,c,1)):
                    if kind=='push':continue
                    move=target(tuple(k-j for k in between))
                    moves.append(self.ind(j,move))
                if not moves:continue
                pos=[0]*max(max(k for k,op in moves),min(i+1,63))
                if i<63:pos[i]=r
                rows.append((0,(),pos,[r] if i==63 else (),moves))
            check=p.match(class_rules(codes,rows,coverage=self.normal,ahead=codes if i==63 else None),
                          'Attacks from '+str(i))
            options.append((0,(),(),[i+1],[check]))
        where={g:i+1 for g,(i,c) in self.white.men.items()}
        return p.match(class_rules({},options,ahead=where,coverage=self.normal),
                       'Threats by a landed White piece',p.markfilter(where))
