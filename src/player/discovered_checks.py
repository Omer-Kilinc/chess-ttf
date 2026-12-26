"""Selective check detection. A direct attack is scored at the destination.
For a discovery, first find any king-slider line through a lifted piece.
Recheck those candidates after actually placing the unit and moving the
castling rook or removing an en passant victim.
"""
from rules.board import SQUARES,step,fits,SKIP
from functools import lru_cache
from font.opentype import cov,class_rules,rule

class Revealed:
    discovers=True

    @lru_cache(None)
    def unexpected(self):
        return {v for v,(g,s,k) in self.status.items()
                if k=='s' and (s==2 or self.active_s[v][1]=='u')} | set(self.ep_blank.values())

    def source(self):
        super().source()
        p,b=self.p,self.b
        base=[g for (i,c),g in self.s.items() if c!='u']
        mark=p.single({g:self.tagged[g,2] for g in base})
        pieces={g:i for (i,c),g in b.c0.items() if c!='.'}
        pieces.update({g:self.active_s[g][0] for g in base})
        for_square={i:[] for i in SQUARES}
        king=b.group('KU')
        for x,y in ((1,0),(0,1),(1,1),(-1,1)):
            sliders=b.group('bq' if x*y else 'rtq')
            tables=[rule(base,[mark],back=[king],ahead=[sliders]),rule(base,[mark],back=[sliders],ahead=[king])]
            for i in SQUARES:
                if fits(i,-x,-y) or not fits(i,2*x,2*y):continue
                line=[i]
                while fits(line[-1],x,y):line.append(line[-1]+step(x,y))
                flags=p.markfilter(g for g,j in pieces.items() if j in line)
                op=p.match(tables,'White king behind a blocker',flags)
                for j in line[1:-1]:for_square[j].append(op)
        by={g:self.active_s[g][0]+1 for g in base}
        scan=p.match(class_rules(by,[(i+1,(),(),(),a) for i,a in for_square.items() if a]),'Possible discovery')
        self.enrich_source=p.call(self.srcs,[self.enrich_source,scan],'Annotate revealed checks')

    def ready(self,pc):
        ordinary=super().ready(pc)
        p=self.p
        conv={v:self.shadow[pc,g] for v,(g,s,r) in self.status.items() if (pc,g) in self.shadow}
        steps=[self.remember(),p.single(conv)]
        if pc=='p':
            dbl={self.shadow[pc,self.d[i,'.']]:self.shadow['e',self.d[i,'.']] for i in range(32,40)}
            fathers=[self.s[i+16,'p'] for i in range(32,40)]+[self.tagged[self.s[i+16,'p'],2] for i in range(32,40)]
            steps.append(p.match(rule(dbl,[p.single(dbl)],ahead=[self.cells]*15+[fathers])))
        special=self.unexpected()
        flags=p.markfilter([*special,*conv])
        check=p.match([rule(conv,steps,ahead=[special]),rule(conv,steps,back=[special])],
                      'Do not prune a possible discovery',flags)
        return p.call(conv,[check,ordinary],'Prepare promising moves and discoveries')

    def extra_check(self):
        p,b=self.p,self.b
        test,clear=self.probe.danger(1,cov(self.normal))
        signal=p.set(self.worst.values(),self.checking)
        mark=p.call(self.normal,[(3,self.add(8)),(8,signal)],'Discovered check',
               rest=[self.probe.bad.values(),self.cursors,self.scores,self.bests,
                     self.fs,self.ts,self.last,self.worst.values()],flags=SKIP)
        return p.match(rule(self.normal,[test,mark,clear],ahead=[self.unexpected()]),
                       'Additional check possibilities',p.markfilter(self.unexpected()))
