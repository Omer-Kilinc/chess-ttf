"""One reversible undo slot replaces a product of piece identities.

The whole branch is single-threaded, so at most one captured White unit
must be restored during trial play. Its identity lives after the SEE tape.
"""
from functools import lru_cache
from collections import defaultdict
from player.fixed_board import Fixed
from rules.board import SKIP
from font.opentype import rule, class_rules

class Packed(Fixed):
    long_push=True

    def place(self,pc,j,c):
        return self.trial_cell(pc,j,'.')

    def __init__(self,b,*args,**kw):
        super().__init__(b,*args,**kw)
        self.capture={c:self.f.g('stored.'+('empty' if c=='.' else c)) for c in '.PNBRQTE'}

    @lru_cache(None)
    def remember(self):
        cls={c:q for q,c in enumerate(self.capture,1)}
        chosen={v:cls[c] for v,(i,c) in self.active_d.items()}
        cases=[(cls[c],(),[0]*9,(),[(9,self.p.set(self.capture.values(),g))])
                for c,g in self.capture.items()]
        return self.p.match(class_rules(chosen,cases),'What did the candidate capture?',self.df)

    def ready(self,pc):
        p=self.p
        conv={v:self.shadow[pc,g] for v,(g,status,role) in self.status.items()
              if (pc,g) in self.shadow}
        elevate=p.single(conv,'Candidate for second ply')
        steps=[self.remember(),elevate]
        if pc=='p':
            dbl={self.shadow[pc,self.d[i,'.']]:self.shadow['e',self.d[i,'.']] for i in range(32,40)}
            fathers=[self.s[i+16,'p'] for i in range(32,40)]
            steps.append(p.match(rule(dbl,[p.single(dbl)],ahead=[self.cells]*15+[fathers]),
                                 'Trial double push allows en passant'))
        tests=[rule(conv,steps,ahead=[self.cursors,self.launch.values()])]
        if pc!='k':
            tests.append(rule(conv,steps,ahead=[self.cursors,self.scores,self.bests,
                                               self.fs,self.ts,self.last,self.checking]))
        return p.match(tests,'Promising move',self.df)

    def undo_trial(self):
        p=self.p
        groups=defaultdict(dict)
        for (pc,v),placed in self.shadow.items():
            groups[self.active_d[v][1]][placed]=v
        classes={g:i for i,g in enumerate(self.capture.values(),1)}
        cases=[(0,(),(),[0]*8+[i],[p.single(groups[c])])
                for i,c in enumerate(self.capture,1)]
        return p.match(class_rules({},cases,ahead=classes,coverage=self.shadow.values()),
                       'Read saved occupant',p.markfilter(self.shadow.values()))

    def compile(self):
        p,b=self.p,self.b
        lastval=self.calculator.live
        blank=self.capture['.']
        regs=[self.score[0],self.none,self.nofrom,self.noto,self.last[64],self.worst[0,0],lastval,blank]
        trailer=getattr(self,'trailer',[])
        regs.extend(trailer)
        if hasattr(b,"events"):regs.append(b.events[0])
        p.run(p.multi({b.auto:regs},'Initialize search registers'))
        setup=[self.recency()] if self.prior.mode&2 else []
        reset=p.set([b.cur,*self.credit.values()],b.cur)
        last=p.set(self.last,b.blank)
        drop=p.liga({(v,b.blank,self.worst[0,0],lastval,blank,*trailer):v for v in [*self.to,self.noto]})
        clear=p.set([self.checking,*self.worst.values()],self.worst[0,0])
        close=p.call(self.normal,[(1,reset),(9,p.set(self.capture.values(),blank)),(7,clear),(6,last),(5,drop)],
                     'Free memory',rest=[self.cursors,self.scores,self.bests,self.fs,self.ts,self.last,self.register,
                                         lastval,self.capture.values()],flags=SKIP)
        program=[*setup,b.highlights(),self.generate(),close,*self.finish()]
        return p.match(rule(self.normal,program,ahead=[b.cells]*64+[b.cur,self.score[0],self.none]),'Black to move')
