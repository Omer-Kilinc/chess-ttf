"""A fast quantized policy. This module emits only standard GSUB and GDEF data."""
from functools import lru_cache
from rules.board import DIRS,KNIGHTS,SQUARES,step,fits,BASE,SKIP
from player.policy_base import PolicyPlayer
from player.policy_weights import PCS,VCODE
from rules.rays import ray_attacks
from font.opentype import cov, rule, class_rules


class LocalPolicy(PolicyPlayer):
    def __init__(self,b,prior=None,rays=False,sort=False,compact=False):
        self.sorted=sort
        self.compact=compact
        super().__init__(b,prior,rays)
        p,f=self.p,self.f
        if self.prior.mode&8 and not hasattr(self,"doubles"):raise ValueError('Doubled pressure needs a different model')
        self.normal=self.ctrl
        self.risk={h:f.g('pin.'+str(h)) for h in self.normal}
        self.ctrl=[*self.normal,*self.risk.values()]
        self.last=[f.g('recent'+str(i)) for i in range(65)]
        self.memo={}
        for v,(i,c) in self.active_s.items():
            self.memo[v]=self.prior.save(PCS.index(c.translate(BASE)),self.status[v][1],self.doubles[v] if hasattr(self,"doubles") else 0)
        self.credit={q:f.g('credit.'+str(q).replace('-','m')) for q in sorted(set(self.memo.values()))}
        self.cursors=cov([b.cur,*self.credit.values()])
        self.credit_class={q:i for i,q in enumerate(self.credit,1)}
        self.base_k={v:i for (i,c),v in self.kd.items()}
        self.base_d={**self.base_dst,**self.base_k}
        self.qf=p.markfilter([*b.group('Q'),
                     *(v for v,(i,c) in self.active_d.items() if c=='Q')])

    def attacks(self,where,white,actions,empty=None):
        if self.rays:return ray_attacks(self,where,white,actions)
        return super().attacks(where,white,actions,empty)

    def recency(self):
        p,b=self.p,self.b
        # Keep the preceding arrival while normalizing all board cells.
        clips={v:i+1 for (i,c),v in b.hi.items() if c.isupper()}
        flags=p.markfilter(clips)
        memo=p.match(class_rules({},
            [(0,[0]*5+[i+1],(),(),[p.set([self.last[64]],self.last[i])]) for i in SQUARES],
            back=clips,coverage=self.last[64]),'Record last move',flags)
        return p.call(self.normal,[(6,memo)],'Capture context',
                      rest=[b.cur,self.scores,self.bests,self.fs,self.ts,self.last[64]],flags=SKIP)

    @lru_cache(None)
    def recapture(self,delta):
        if not delta:return None
        classes={v:i+1 for v,i in self.base_d.items()}
        classes.update({v:i+1 for i,v in enumerate(self.last)})
        rules=[(i+1,(),(0,0,0,0,0,i+1),(),[(2,self.add(delta))]) for i in SQUARES]
        return self.p.put(6,class_rules(classes,rules,coverage=self.base_d),'Recapture',self.df)


    @lru_cache(None)
    def force(self,pc):
        p=self.p
        mover=PCS.index(pc)
        if self.prior.mode&16:return None
        if pc=='k' and not self.prior.mode&1:return None
        groups=['KU','Q','RT','NB','PE'] if self.prior.mode&1 else ['KU']
        checks=[]
        def append(kind,group,rank,promotion=False):
            attack=cov(self.b.group(group))
            bonus=self.prior.force(mover,rank)
            effect=p.call(self.dsts,[(2,self.add(bonus))],'Threat bonus',
                          rest=[self.cursors,self.scores],flags=self.df)
            actions=[effect,*self.on_threat(pc,rank,promotion)]
            vecs=(DIRS if kind in 'qk' else DIRS[4:] if kind=='b' else DIRS[:4] if kind=='r' else
                  KNIGHTS if kind=='n' else [(1,-1),(-1,-1)])
            for dx,dy in vecs:
                d=step(dx,dy)
                for n in range(1,2 if kind in 'pnk' else 8):
                    where=self.base_k if pc=='k' else self.base_dst
                    legal=[v for v,i in where.items() if fits(i,n*dx,n*dy)
                           and (pc!='p' or (i<8)==promotion)]
                    if legal:
                        guards={j*d:self.vacant for j in range(1,n)}
                        guards[n*d]=attack
                        checks.append(self.nearby(legal,guards,actions))
        for j,group in enumerate(groups):
            append(pc,group,5-j)
            if pc=='p':append('q',group,5-j,True)
        return p.match(checks,'Threats with '+pc) if checks else None

    def destination(self,pc):
        slots=self.active_d
        pi=PCS.index(pc)
        return self.to_score(slots,lambda c,s,d=0:self.prior.take(pi,VCODE[c.translate(BASE)],s,d),
                             self.df,'Landing '+pc)

    def source(self):
        """Project source danger into the cursor once, before testing moves."""
        p=self.p
        ids={v:self.credit_class[q] for v,q in self.memo.items()}
        cases=[(self.credit_class[q],(),(0,),(),[(1,p.set([self.b.cur,*self.credit.values()],g))])
               for q,g in self.credit.items()]
        cache=p.put(6,class_rules(ids,cases),'Record danger',self.sf)
        self.enrich_source=p.call(self.srcs,[*self.pressure,cache],'Annotate source')
        self.take_credit=p.put(6,class_rules({g:self.credit_class[q] for q,g in self.credit.items()},
            [(self.credit_class[q],(),(0,),(),[(1,self.add(q))]) for q in self.credit]),'Escape cost')

    @lru_cache(None)
    def init_score(self,base):
        op=self.p.set(self.score.values(),self.score[base])
        return self.p.call(self.dsts,[(2,op)],'Landing prior',rest=[self.cursors,self.scores],flags=self.df)

    @lru_cache(None)
    def phase(self,delta):
        queens=[*self.b.group('Q'),*(v for v,(i,c) in self.active_d.items() if c=='Q')]
        op=self.p.match(rule(self.scores,[self.add(delta)],back=[self.cursors,queens]),'Queen on board',self.qf)
        return self.p.call(self.dsts,[(2,op)],'Phase',rest=[self.cursors,self.scores],flags=self.df)

    def winner(self):
        if not self.compact:return super().winner()
        # Consume the current and best score only when the new choice wins.
        p=self.p
        if self.compact==2:
            def transfer(src,dest,blank,flags,n):
                classes={v:i+1 for v,(i,c) in src.items()}
                classes[blank]=65
                cases=[(i+1,(),(0,)*(n-1)+(65,),(),[(n,p.single({blank:dest[i]}))]) for i in SQUARES]
                return p.put(6,class_rules(classes,cases,coverage=src),'Transfer choice',flags)
            self.store_from=transfer(self.active_s,self.fr,self.nofrom,self.sf,4)
            self.store_to=transfer(self.active_d,self.to,self.noto,self.df,5)
            fr=p.set([*self.fr,self.nofrom],self.nofrom)
            to=p.set([*self.to,self.noto],self.noto)
        else:
            fr=project(self.active_s,self.fr,self.nofrom,self.sf,2)
            to=project(self.active_d,self.to,self.noto,self.df,3)
        win={i:self.f.g('accept.'+str(i).replace('-','m')) for i in self.points}
        pairs={}
        values=[self.none]
        for i,s in self.score.items():
            for current in values:pairs[s,current]=win[i]
            values.append(self.best[i])
        compare=p.liga(pairs,'Pairwise maximum')
        record=p.multi({v:(self.score[0],self.best[i]) for i,v in win.items()},'Save maximum')
        keep=p.call(list(win.values()),[(1,fr),(2,to),(0,record)],rest=[self.fs,self.ts])
        return p.call(self.scores,[compare,keep],'Update best',rest=[self.bests])

    def decisions(self):
        p=self.p
        self.test,self.clear=self.safety()
        self.tag_pressure()
        self.source()
        best=self.winner();self.best_op=best
        self.quick={}
        self.safe={}
        for pi,pc in enumerate(PCS):
            actions=[]
            check=self.force(pc);bonus=self.recapture(self.prior.recent(pi))
            if bonus is not None:actions.append((0,bonus))
            if check is not None:actions.append((0,check))
            actions.extend((0,a) for a in self.pressure)
            actions.extend([(0,self.destination(pc)),(1,self.take_credit),(2,best),
                            *([(0,self.store_to)] if self.compact==2 else []),(0,self.undo_d)])
            quick=p.call(self.dsts,actions,'Local evaluation '+pc,
                   rest=[self.cursors,self.scores,self.bests,self.fs,self.ts],flags=self.df)
            self.quick[pc]=quick
            for reverse in (False,True):
                group=[self.srcs,self.dsts]
                if reverse:group.reverse()
                d=1 if reverse else 2
                valid=p.call(self.ctrl,[(d,quick)],'Legal candidate',
                     rest=[*group,self.cursors,self.scores],flags=self.sdf)
                self.safe[reverse,pc]=p.call(self.ctrl,[self.test,valid,self.clear],'Verify pinned move',
                     rest=[*group,self.cursors,self.scores],flags=self.sdf)
        undo=p.single({v:self.b.c0[k] for k,v in self.kd.items()})
        self.disallow=self.attacks(self.base_k,True,dict.fromkeys('pnbrqk',[undo]))
        self.endrisk=p.single({v:k for k,v in self.risk.items()})
        self.beginrisk=p.match(rule(self.normal,[p.single(self.risk),self.clear],
                              ahead=[self.bad.values()]),'Pin or check',SKIP)
