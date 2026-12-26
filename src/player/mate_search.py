"""Look one ply deeper on direct checks. Both players are simulated in GSUB."""
from functools import lru_cache
from player.policy import FullPolicy
from rules.replies import Replies
from player.policy_weights import Prior
from pathlib import Path

DATA=Path(__file__).resolve().parent.parent/'data'


class Hunter(FullPolicy):
    @lru_cache(None)
    def trial_cell(self,pc,j,c):
        return self.alloc('place'+pc,j,c)


    def __init__(self,b,prior=None,rays=True,sort=True,compact=2):
        model=prior or Prior(DATA/'policy.tsv',scale=5,mat=.2,activity=.2)
        super().__init__(b,model,rays=rays,sort=sort,compact=compact)
        assert self.compact==2
        f,p=self.f,self.p
        # The trial position is the combination of an empty source and a
        # destination that remembers both its former occupant and the attacker.
        self.shadow={}
        self.shadow_cell={}
        extra={v:(i,'.') for (i,c),v in self.s.items()}
        extra.update({v:(i,'.') for i,v in self.ep_blank.items()})
        for pc in 'pnbrq':
            for (j,c),v in self.d.items():
                if pc=='p' and j>=48:continue
                g=self.place(pc,j,c)
                self.shadow[pc,v]=g
                extra[g]=(j,'q' if pc=='p' and j<8 else pc)
        if getattr(self,'long_push',False):
            for j in range(32,40):
                g=self.place('e',j,'.')
                self.shadow['e',self.d[j,'.']]=g
                extra[g]=(j,'e')
        if getattr(self,'discovers',False):
            extra.update({v:(i,'.') for v,(i,c) in self.active_s.items()
                          if c=='u' or self.status[v][1]==2})
            extra.update({self.place('k',j,c):(j,'k') for j,c in self.kd})
        self.shadow_cell=extra
        self.probe=Replies(b,extra)
        self.probe.readers=list(self.credit.values())
        self.question={h:f.g('ask.'+str(h)) for h in self.normal}
        self.answer={v:f.g('escape.'+str(h)) for h,v in self.question.items()}
        self.probe.queries.update(self.answer)

    def source(self):
        # Once the source cost is cached the status tags are redundant for
        # non-kings. Keeping a small alphabet also reduces the reply probe.
        super().source()
        p=self.p
        plain=p.single({v:g for v,(g,x,role) in self.status.items() if role=='s' and self.active_s[g][1]!='u'})
        self.enrich_source=p.call(self.srcs,[self.enrich_source,plain],'Keep source only')
