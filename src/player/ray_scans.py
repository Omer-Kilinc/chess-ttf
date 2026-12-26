"""Share four piece-ray scans between all candidate origins and unit prices."""
from collections import defaultdict
from functools import lru_cache
from rules.board import KNIGHTS, SQUARES, fits, step
from player.policy_weights import PCS
from font.opentype import cov, class_rules
from player.second_ply import Guard

class Initiative:
    @lru_cache(None)
    def observers(self):
        p,b=self.p,self.b
        self.prizes={v:r for r,c in enumerate(['','PE','NB','RT','Q','KU']) for v in b.group(c)}
        self.prize_states={h:(v,s) for h,(v,s,k) in self.status.items() if k=='d' and s<10}
        self.prize_group=cov(self.prize_states)
        def combine(v,s,r):
            q=(5 if (s>=5 or r==5) else 0)+max(s%5,r%5)
            return self.tagged[v,q]
        self.countprize={r:p.single({h:combine(v,s,r) for h,(v,s) in self.prize_states.items() if h!=combine(v,s,r)},
                                    'Raise the best threat') for r in range(1,6)}
        self.zero_prize=p.single({h:v for h,(v,s) in self.prize_states.items() if s})
        old={v:i for (i,c),v in b.c0.items() if c!='.'}
        old.update({h:self.active_d[h][0] for h in self.prize_states})
        beams=defaultdict(list)
        for sign in (1,-1):
            tests=[(0,() if sign>0 else (r,),(),(r,) if sign>0 else (),[op])
                   for r,op in self.countprize.items()]
            table=class_rules({},tests,ahead=self.prizes if sign>0 else None,
                                    back=self.prizes if sign<0 else None,coverage=self.prize_group)
            for dx,dy in ((1,0),(0,1),(1,1),(-1,1)):
                for i in SQUARES:
                    if fits(i,-dx,-dy) or not fits(i,dx,dy):continue
                    line=[i]
                    while fits(line[-1],dx,dy):line.append(line[-1]+step(dx,dy))
                    flags=p.markfilter(g for g,j in old.items() if j in line)
                    read=p.match(table,'Read nearest White unit',flags)
                    for j in (line[:-1] if sign>0 else line[1:]):
                        beams[bool(dx*dy),j].append(read)
        return beams

    @lru_cache(None)
    def force(self,pc):
        if pc=='k':return super().force(pc)
        beams=self.observers()
        p,b=self.p,self.b
        prior=self.prior
        pi=PCS.index(pc)
        pre=[]
        if pc in 'pn':
            tests=[]
            for dx,dy in (KNIGHTS if pc=='n' else ((-1,-1),(1,-1))):
                ready=[h for h in self.prize_states if fits(self.active_d[h][0],dx,dy)]
                rules=[self.nearby(ready,{step(dx,dy):[g for g,rk in self.prizes.items() if rk==r]},[op])
                    for r,op in self.countprize.items()]
                pre.append(p.match(rules,'Leap target'))
        if pc!='n':
            cases=[]
            for j in SQUARES:
                if pc=='p' and j>=8:continue
                ops=[]
                if pc in 'rqp':ops+=beams[False,j]
                if pc in 'bqp':ops+=beams[True,j]
                if ops:cases.append((j+1,(),(),(),ops))
            pre.append(p.match(class_rules({g:i+1 for g,i in self.base_dst.items()},cases),'Threat rays'))
        scores=[]
        signal=Guard.on_threat(self,pc,5,False)
        for s in range(1,10):
            inc=prior.force(pi,min(s,5))
            if s>5:inc+=prior.fork(pi,s%5)
            actions=list(signal) if s>=5 else []
            if inc:actions.append((2,self.add(inc)))
            actions.append(self.zero_prize)
            scores.append((s,(),(0,0),(),actions))
        code={h:v for h,(g,v) in self.prize_states.items() if v}
        pre.append(p.match(class_rules(code,scores),'Account for threats',self.df))
        return p.call(self.base_dst,pre,'Threats with '+pc)
