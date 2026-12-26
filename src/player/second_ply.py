"""A selective second ply. Only a candidate that could beat the incumbent
gets a full scan of White's material threats. All direct checks are searched.
"""
from collections import defaultdict
from pathlib import Path
from player.mate_search import Hunter
from player.policy import FullPolicy
from player.move_generator import move_list
from player.policy_weights import Prior, PCS, PRICE, MINPRICE
from rules.board import SKIP, fits
from font.opentype import cov, rule, class_rules

DATA=Path(__file__).resolve().parent.parent/'data'

class Guard(Hunter):
    def __init__(self,b,prior=None,ratio=.48,**kwargs):
        model=prior or Prior(DATA/'policy.tsv',scale=5,mat=.36,escape=.55,activity=.2)
        super().__init__(b,model,**kwargs)
        self.ratio=ratio
        p,f=self.p,self.f
        for (j,c),g in self.kd.items():self.shadow['k',g]=self.place('k',j,c)
        self.launch={g:f.g('try.'+str(g)) for g in self.score.values()}
        self.checking=f.g('think.checking')
        self.losses=sorted({max(0,v-c) for v in PRICE[:5] for c in MINPRICE})
        self.landing_losses=[0]
        self.worst={(0,cost):f.g('think.worst'+str(cost)) for cost in self.losses}
        self.register=cov([*self.worst.values(),self.checking])
        self.eligible_risk={v:(i,c) for (i,c),v in b.c0.items() if c in 'pnbrqt' and v==b.c0[i,c]}
        self.vuln={(v,lva,d):f.g('target.'+str(v)+'_'+str(lva)+'_'+str(d))
                for lva in getattr(self,"attack_ranks",range(1,6)) for d in (0,1) for v in self.eligible_risk}
        for g in self.vuln.values():p.gdef[g]=3
        self.cells=cov(range(min(b.c0.values()),len(f.names)))

    def on_threat(self,pc,rank,promotion):
        if rank!=5:return []
        signal=self.p.single({self.worst[0,0]:self.checking})
        return [self.p.call(self.dsts,[(7,signal)],'Forcing move',
                 rest=[self.cursors,self.scores,self.bests,self.fs,self.ts,self.last,self.register],flags=self.df)]


    def solve_candidates(self):
        p,b=self.p,self.b
        into=p.single(self.question)
        close=p.single({g:h for h,g in self.question.items()}|
                       {self.answer[v]:h for h,v in self.question.items()})
        force=p.set(self.score.values(),self.score[self.points[-1]])
        mate=p.call(list(self.question.values()),[(2,force)],'Mate found',
                    rest=[self.cursors,self.scores],flags=SKIP)
        check=p.match(rule(self.normal,[into,self.probe.scanner(1),mate,close],
                     ahead=[self.cursors,self.scores,self.bests,self.fs,self.ts,self.last,self.checking]),
                     'Test forcing line',SKIP)
        by_cost=defaultdict(list)
        for (d,val),g in self.worst.items():
            cost=self.material_change(d,val)
            if cost:by_cost[cost].append(g)
        amounts=list(by_cost)
        table={v:i+1 for i,cost in enumerate(amounts) for v in by_cost[cost]}
        cases=[(0,(),(),[0]*4+[i+1],[self.add(-cost)]) for i,cost in enumerate(amounts)]
        subtract=p.match(class_rules({},cases,ahead=table,coverage=self.scores),'Worst-case material')
        price=p.call(self.normal,[self.threats(),(2,subtract)],'Refutations',
                 rest=[self.cursors,self.scores,self.bests,self.fs,self.ts,self.last,list(self.worst.values())],flags=SKIP)
        undo=self.undo_trial()
        shadow=cov(self.shadow.values())
        flags=p.markfilter(self.shadow.values())
        restore=p.call(self.normal,[(1,undo)],'Undo trial',rest=[shadow],flags=flags)
        back=p.single({v:k for k,v in self.launch.items()})
        cool=p.call(self.normal,[(2,back)],rest=[self.cursors,list(self.launch.values())],flags=SKIP)
        reset=p.set([self.checking,*self.worst.values()],self.worst[0,0])
        save=p.call(self.normal,[(3,self.best_op),(1,self.store_to),(1,self.undo_d),(8,reset)],
                    'Store highest lower bound',
                    rest=[self.dsts,self.cursors,self.scores,self.bests,self.fs,self.ts,self.last,self.register],
                    flags=self.df)
        extra=[self.extra_check()] if getattr(self,'discovers',False) else []
        deeper=self.extension(cool) if hasattr(self,'extension') else []
        return p.match(rule(self.normal,[cool,*extra,check,price,*deeper,restore,save],ahead=[shadow]),
                       'Evaluate second ply',flags)

    def decisions(self):
        FullPolicy.decisions(self)
        p=self.p
        self.solve=self.solve_candidates()
        gate=self.upper_bound()
        for pi,pc in enumerate(PCS):
            actions=self.fresh()
            check=self.force(pc)
            bonus=self.recapture(self.prior.recent(pi))
            if bonus is not None:actions.append(bonus)
            if check is not None:actions.append(check)
            actions.extend(self.pressure)
            actions.extend([self.destination(pc),*self.details(pc),(1,self.take_credit),(2,gate),self.ready(pc),self.undo_d])
            quick=p.call(self.dsts,actions,'Provisional evaluation '+pc,
                         rest=[self.cursors,self.scores,self.bests,self.fs,self.ts],flags=self.df)
            self.quick[pc]=quick
            for rev in [False,True]:
                d=1 if rev else 2
                group=[self.srcs,self.dsts][::(-1 if rev else 1)]
                sequence=[*group,self.cursors,self.scores]
                valid=p.call(self.ctrl,[(d,quick)],'Legal move',rest=sequence,flags=self.sdf)
                self.safe[rev,pc]=p.call(self.ctrl,[self.test,valid,self.clear],'Verify pinned move',
                     rest=sequence,flags=self.sdf)
        epvalue=self.to_score(self.active_d,lambda c,s:self.prior.take(0,0,s),self.df,'EP capture')
        moves=[*self.fresh(),self.force('p'),*self.pressure,epvalue,*self.details('p',True),(1,self.take_credit),(2,gate),self.ready('p'),self.undo_d]
        quick=p.call(self.dsts,moves,'EP decision',rest=[self.cursors,self.scores,self.bests,self.fs,self.ts],flags=self.df)
        valid=p.call(self.ctrl,[(1,quick),self.solve],'Legal EP',rest=[self.dsts,self.srcs,self.cursors,self.scores],flags=self.sdf)
        self.ep_safe=p.call(self.ctrl,[self.test,valid,self.clear],'EP exposure',rest=[self.dsts,self.srcs,self.cursors,self.scores],flags=self.sdf)

    def castle_reply(self,short):
        p,b=self.p,self.b
        i=63 if short else 56
        j=61 if short else 59
        a={b.c0[i,'t']:b.c0[i,'.'],b.c0[j,'.']:b.c0[j,'r']}
        def apply(op):
            return self.absolute([self.ind(i,op),self.ind(j,op)])
        shadow=cov(self.shadow.values())
        return p.match(rule(self.normal,[apply(p.single(a)),self.solve,apply(p.single({v:k for k,v in a.items()}))],
                            ahead=[shadow]),'Move rook in trial',p.markfilter(shadow))

    def kernel_records(self,i,pc,pinned=False):
        ops=[];pi=PCS.index(pc)
        for j,mids,typ in sorted(move_list(i,pc)):
            take=self.propose(tuple(k-j for k in mids),typ)
            ops.append(self.ind(j,take))
            if typ=='king':ops.append(self.ind(j,self.disallow))
            ops.extend(self.setup(pi,i,j))
            if pinned:
                ops.extend([(0,self.safe[j<i,pc]),(0,self.solve),self.ind(j,self.undo_d)])
            else:
                ops.extend([self.ind(j,self.quick[pc]),(0,self.solve)])
        if i==60 and pc=='k':
            ops.extend(self.castle(True)+[(0,self.castle_reply(True))])
            ops.extend(self.castle(False)+[(0,self.castle_reply(False))])
        if 24<=i<32 and pc=='p':
            for dx in (-1,1):
                if fits(i,dx,-1):ops.extend(self.ep_move(i,i+dx-8))
        return ops

    def kernel(self,i,pc,pinned=False):
        return self.absolute(self.kernel_records(i,pc,pinned),'Evaluate '+str(i)+pc)
