"""Second-ply search with a finite static exchange evaluator."""
from collections import defaultdict
from functools import lru_cache
from pathlib import Path
from player.second_ply import Guard
from player.policy_weights import Prior, PRICE, exposure, pst
from rules.board import BASE, SQUARES
from rules.replies import attacked
from player.exchange import Swaps,PRICE as VALUE
from font.opentype import rule,cov,class_rules

DATA=Path(__file__).resolve().parent.parent/'data'

class LedgerPrior(Prior):
    def __init__(self,path=None,weights=None):
        super().__init__(path or DATA/'policy.tsv')
        self.w=weights or (5,4,4,4,7,.90,.90,-.03,.32,-.05,1,4,.22,.43)
    def start(self,p,i,j,phase=0):
        return (round(self.w[0]*self.raw['base'][p,i,j,phase])+
                round(self.w[3]*self.raw['threat'][p,0])+
                round(self.w[10]*(pst(p,j)-pst(p,i)))+
                round(self.w[5]*80)*int(p==0 and j<8))
    def save(self,p,s,doubled=0):
        return round(self.w[1]*self.raw['src'][p,s])+round(self.w[9]*exposure(p,s))
    def take(self,p,v,d,doubled=0):
        return round(self.w[2]*self.raw['dst'][p,v,d])+round(self.w[5]*PRICE[v])
    def force(self,p,value):
        w=self.w[3]
        return round(w*self.raw['threat'][p,value])-round(w*self.raw['threat'][p,0])+self.w[11]*int(value==5)
    def recent(self,p):
        return round(self.w[4]*self.raw['recent'][p,])
    def arrival(self,d):
        return round(self.w[6]*d)+round(self.w[7]*d)
    def reply_cost(self,d,r):
        return round(self.w[8]*r)+round(self.w[6]*max(r,d))-round(self.w[6]*d)
    def fork(self,p,rank):
        return round(self.w[12]*10*rank)
    def passed(self,rank):
        return round(self.w[13]*(0,35,15,7,4,2,0,0)[rank])

class Ledger(Guard):
    attack_ranks=(1,)
    def __init__(self,b,prior=None,xray=True,**kw):
        super().__init__(b,prior or LedgerPrior(),**kw)
        p,f=self.p,self.f
        self.watch={h:self.active_d[h][0] for h,(g,s,r) in self.status.items() if r=='d' and s>=3 and s%2}
        self.examine={g:self.eligible_risk[v] for (v,x,d),g in self.vuln.items() if d}
        self.calculator=getattr(self,"arithmetic",Swaps)(self,{**self.watch,**{g:i for g,(i,c) in self.examine.items()}},xray)
        self.losses=self.calculator.losses
        for d in self.losses:
            for r in self.losses:
                if (d,r) not in self.worst:self.worst[d,r]=f.g(f'refute.{d}_{r}')
        self.worst={(d,r):g for (d,r),g in self.worst.items() if d in self.losses and r in self.losses}
        self.register=cov([*self.worst.values(),self.checking])

    def material_change(self,destination,other):
        return self.prior.reply_cost(destination,other)

    @lru_cache(None)
    def zero(self):
        reset=self.p.set([self.checking,*self.worst.values()],self.worst[0,0])
        return self.p.call(self.dsts,[(7,reset)],'Start reply estimate',
              rest=[self.cursors,self.scores,self.bests,self.fs,self.ts,self.last,self.register],flags=self.df)

    def fresh(self):
        return [self.zero()]

    def deduct(self,costs,flags,landing):
        """Write the higher price to the scratch register, or to the score
        and the initial cost when this is the piece on the destination."""
        p=self.p
        choices=sorted(set(costs.values())-{0})
        cases=[]
        classes={g:choices.index(n)+1 for g,n in costs.items() if n}
        for i,cost in enumerate(choices,1):
            if landing:
                adjust=self.prior.arrival(cost)
                actions=[(2,self.add(-adjust)),(7,p.single({self.worst[0,0]:self.worst[cost,0]}))]
            else:
                update=p.single({v:self.worst[d,max(cost,r)] for (d,r),v in self.worst.items()})
                actions=[(7,update)]
            cases.append((i,(),[0]*7,(),actions))
        return p.match(class_rules(classes,cases),'Account for possible capture',flags)


    def details(self,pc,ep=False):
        if pc=='k':return []
        def val(h):
            return VALUE['q' if pc=='p' and self.active_d[h][0]<8 else pc]
        unguarded={h:val(h) for h,(g,s,r) in self.status.items() if r=='d' and s>=2 and s%2==0}
        contested={h:val(h) for h in self.watch}
        seq=[self.deduct(unguarded,self.df,True),self.calculator.evaluate(contested,self.record(True))]
        if pc=='p':seq.append(self.runners())
        return seq

    @lru_cache(None)
    def runners(self):
        p=self.p
        choices=defaultdict(list)
        for j in range(8,48):
            x,y=j%8,j//8
            bonus=self.prior.passed(y)
            pawns=self.b.group('PE',lambda i:abs(i%8-x)<=1 and i//8<y)
            effects=[(2,self.add(bonus))] if bonus else []
            probe=p.call(self.dsts,effects,'Passed pawn bonus',rest=[self.cursors,self.scores],flags=self.df)
            if pawns:
                # A mark set sees only enemy pawns in front of this pawn.
                # In their absence the control word is the nearest base.
                probe=p.match(rule(self.dsts,[probe],back=[self.normal]),'Clear files',
                              self.p.markfilter(pawns))
            choices[j].append(probe)
        ids={g:i+1 for g,(i,c) in self.active_d.items() if i in choices}
        return p.match(class_rules(ids,[(j+1,(),(),(),actions) for j,actions in choices.items()]),'Runners')


    def on_threat(self,pc,rank,promotion):
        if rank!=5 or pc=='k':return []
        fork=self.fork(pc,promotion)
        return super().on_threat(pc,rank,promotion)+([fork] if fork is not None else [])

    def threats(self):
        p,b=self.p,self.b
        raw=self.eligible_risk
        tags=self.vuln
        flag=p.single({g:tags[g,1,0] for g in raw})
        attack=attacked(p,self.cells,{g:i for g,(i,c) in raw.items()},True,
                        self.vacant,b.group,[flag],'White can capture')
        where={x:raw[g][0] for (g,lv,d),x in tags.items() if not d}
        mark=p.single({x:tags[g,lv,1] for (g,lv,d),x in tags.items() if not d})
        def group(chars):
            placed=[v for (role,base),v in self.shadow.items()
                    if ('q' if role=='p' and self.active_d[base][0]<8 else role) in chars]
            return [*b.group(chars),*placed]
        shield=attacked(p,self.cells,where,False,self.vacant,group,[mark],'Black defends')
        costs={x:VALUE[raw[g][1].translate(BASE)] for (g,lv,d),x in tags.items() if not d}
        hanging=self.deduct(costs,p.markfilter(costs.keys()),False)
        contested={x:VALUE[c.translate(BASE)] for x,(i,c) in self.examine.items()}
        swaps=self.calculator.evaluate(contested,self.record(False))
        clear=p.single({v:g for (g,l,d),v in tags.items()})
        inspect=p.call(where,[shield,hanging,swaps,clear],'Estimate reply')
        score=p.call(raw,[attack,inspect],'Look for captures')
        scan=p.call(self.cells,[(i,score) for i in SQUARES],'Black units',rest=[self.cells]*63)
        return p.call(self.normal,[(1,scan)],'Value material replies',rest=[self.cells])
