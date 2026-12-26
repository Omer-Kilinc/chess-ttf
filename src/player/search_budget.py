"""Keep an estimated balance of search work while the history is replayed.
The estimate depends only on the current prefix. It is independent of the
shaper. It counts contact with the three hot paths rather than raw lookups.
"""
from rules.history import History
from player.tree_search import q
from rules.board import SKIP
from font.opentype import class_rules,rule
from functools import lru_cache

class Rated(History):
    def memory(self):
        super().memory()
        self.accounts={i:(self.lead if not i else self.f.g('creditleft.'+str(i).replace('-','m'))) for i in range(-48,126)}
        self.events=[self.f.g('searchwork.'+str(k))for k in range(310)]

    def process(self,ai,ply,both,turns,zero):
        p=self.ot
        balances=self.accounts
        levels=balances.values()
        inc=p.single({v:balances[min(max(balances),k+12)]for k,v in balances.items()})
        # Every complete White token adds approximately 240k units.
        # A manual Black token or z buys additional work in study mode.
        add=p.match([rule(levels,[inc],ahead=[self.pending[1],self.cur,self.token]),
              rule(levels,[inc],ahead=[self.control['p',0,'ready'],self.cur,[*self.token,zero]])],
              'Add one typed move',SKIP)
        charge={g:1+i//9 for i,g in enumerate(self.events)}
        wipe=p.set(self.events,self.blank)
        consume=p.liga({(g,self.blank):g for g in self.token},'Consume work marker')
        rows=[]
        for k in sorted(set(charge.values())):
            # Charge 120,000 plus 20,000 for each group of nine events.
            amount=k+5
            debit=p.single({g:balances[max(min(balances),i-amount)]for i,g in balances.items()})
            rows.append((0,(),[0,0,0,k],(),[debit,(4,wipe),(3,consume)]))
        settle=p.match(class_rules(charge,rows,coverage=levels),'Subtract work after search',SKIP)
        single=p.call(levels,[add,(1,ai),settle,(1,ply)],'Reach live board',rest=[both],flags=SKIP)
        block=p.match(rule(levels,[single]*8,ahead=[both,self.cur,[*self.token,zero]]),'Play four turns',SKIP)
        chunk=p.call(levels,[block]*3,'Advance at most 24 plies')
        p.run(*([chunk]*(turns//12)))
        remainder=turns%12
        if remainder:p.run(p.call(levels,[block]*(remainder//4)+[single]*(2*(remainder%4)),'Finish line'))
        p.run(p.set(levels,self.lead))

class Meter:
    guard_at=36
    def __init__(self,b,*a,**kw):
        super().__init__(b,*a,**kw)
        self.ncost=len(self.trailer)+10
        # Record a possible second ply while we are already writing the
        # price near the end of the tape. That adds only a short reach.
        t=self.white
        rows=[]
        read={g:t.id[k]for g,k in t.code.items()}
        for k,g in t.tags.items():
            actions=[(t.offset,self.p.set(t.tags.values(),g)),(self.ncost,self.adjust(1))]
            rows.append((t.id[k],(),[0]*self.ncost,(),actions))
        t.save=self.p.match(class_rules(read,rows),'White trial and charge',SKIP)

    @lru_cache(None)
    def adjust(self,n):
        regs=self.b.events
        return self.p.single({g:regs[min(i+n,len(regs)-1)] for i,g in enumerate(regs)})

    def update_b(self):
        p=self.p
        captured={g:q(k[0])+1 for k,g in self.black.tags.items()}
        cost={g:q(k)+1 for k,g in self.debt.items()}
        consider=[]
        for c in sorted(set(captured.values())):
            for v in sorted(set(cost.values())):
                increase=p.single({g:self.back[max(n,c-v)]for n,g in self.back.items()})
                consider.append((c,(),[0,v],(),[(1,increase)]))
        step=p.match(class_rules(captured|cost,consider,coverage=self.black.tags.values()),'Black continuation')
        return p.match(class_rules({},[(0,(),[0]*self.ncost,(),[(12,step),(self.ncost,self.adjust(2))])],
                         coverage=self.normal),'Black trial and charge',SKIP)

    @lru_cache(None)
    def spend(self,n):
        regs=self.b.events
        add=self.p.single({g:regs[min(i+n,len(regs)-1)] for i,g in enumerate(regs)})
        return self.reg_action(self.ncost,add,'Add search work '+str(n))

    def solve_candidates(self):
        op=super().solve_candidates()
        return self.p.match(rule(self.normal,[self.spend(2),op],ahead=[self.shadow.values()]),
            'Price first candidates',self.p.markfilter(self.shadow.values()))

    def extension(self,cool):
        op=super().extension(cool)
        allowed=[g for k,g in self.b.accounts.items() if k>=self.guard_at]
        return [self.p.match(rule(self.normal,op,back=[allowed]),'Search if work available',SKIP)]
