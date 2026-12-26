"""A local alternating search. Move a piece in place, retain an index into the
previous square alphabet, recurse, restore by index and address, then unlift.
All accesses are standard chained context, single or context substitutions.
"""
from collections import defaultdict
from functools import lru_cache
from rules.board import BASE,SKIP,SQUARES,color,men
from font.opentype import cov,class_rules,rule
from rules.replies import proposals
from player.exchange_tree import Here,Direct,PRICE

PRICE={**PRICE,'.':0}
def q(v):return int(5*round(v/5))

class Ply:
    def __init__(self,e,w,available,offset):
        self.e=e
        self.w=w
        self.actors={g:(i,c.lower()) for g,(i,c) in available.items() if c!='.' and color(c)==w}
        self.targets={g:(i,c.lower()) for g,(i,c) in available.items() if c=='.' or (color(c)!=w and c.lower()!='k')}
        self.arrive={(i,pc):e.alloc('new'+str(w),i,pc) for i in SQUARES for pc in 'pnbrqk'}
        self.men={g:(i,men(c,w)) for (i,c),g in self.arrive.items()}
        self.lift={g:e.probe.src[g] for g in self.actors}
        self.hole={self.lift[g]:(i,'.') for g,(i,c) in self.actors.items()}
        self.prep=e.p.single(self.lift)
        self.drop=e.p.single({h:g for g,h in self.lift.items()})
        self.offset=offset
        index=defaultdict(int)
        self.code={}
        for g,(i,c) in self.targets.items():
            value=PRICE[c]
            self.code[g]=(value,index[i,value])
            index[i,value]+=1
        self.tags={v:e.f.g('replace.'+str(w)+'_'+str(k)) for k,v in enumerate(sorted(set(self.code.values())))}
        self.id={v:i for i,v in enumerate(self.tags,1)}
        self.cells=cov(range(min(e.b.c0.values()),len(e.f.names)))
        self.active=cov(self.men)
        self.flags=e.p.markfilter(self.men)
        self.label=('White' if w else 'Black')+' trial'
        self.saves()
    def saves(self):
        p=self.e.p
        read={g:self.id[c] for g,c in self.code.items()}
        rows=[];home=[]
        for k,g in self.tags.items():
            rows.append((self.id[k],(),[0]*self.offset,(),[(self.offset,p.set(self.tags.values(),g))]))
            prev={i:h for h,(i,_) in self.targets.items() if self.code[h]==k}
            undo=p.single({v:prev[i] for v,(i,_) in self.men.items() if i in prev})
            home.append((0,(),(),[0]*(self.offset-1)+[self.id[k]],[undo]))
        self.save=p.match(class_rules(read,rows),self.label+' save',SKIP)
        self.undo=p.match(class_rules({},home,coverage=self.men,ahead={g:self.id[k] for k,g in self.tags.items()}),
                          self.label+' restore',SKIP)
    @lru_cache(None)
    def change(self,pc):
        return self.e.p.single({g:self.arrive[i,'q' if pc=='p' and (i<8 or i>=56) else pc] for g,(i,c) in self.targets.items()})
    def visit(self,judge,takes=False):
        e=self.e
        groups=defaultdict(dict)
        p=e.p
        for v,(i,c) in self.actors.items():groups[i].setdefault(c,[]).append(v)
        checks=[]
        for i in SQUARES:
            cases=[];ids={}
            for cls,(pc,allowed) in enumerate(groups[i].items(),1):
                ops=[e.ind(i,self.prep)]
                for j,mids,kind in proposals(i,pc,self.w):
                    if kind=='push' and takes:continue
                    move=self.play(pc,kind,tuple(x-j for x in mids),takes)
                    ops.extend([e.ind(j,move),(0,judge),e.ind(j,self.undo)])
                ops.append(e.ind(i,self.drop))
                if i==63:
                    checks.append(p.match(rule(e.normal,[e.absolute(ops)],ahead=[e.cells]*i+[allowed]),self.label+' corner'))
                    continue
                ids.update(dict.fromkeys(allowed,cls))
                pos=[0]*max(z for z,_ in ops)
                pos[i]=cls
                cases.append((0,(),pos,(),ops))
            if cases:checks.append(p.match(class_rules(ids,cases,coverage=e.normal),self.label+' from '+str(i)))
        return p.call(e.normal,checks,self.label+'s')

class Tree(Direct):
    def __init__(self,e,focus,xray):
        cells={v:(i,c.translate(BASE)) for (i,c),v in e.b.c0.items()}
        cells.update({g:(i,c.translate(BASE)) for g,(i,c) in e.shadow_cell.items()})
        self.white=e.white=getattr(self,"ply_type",Ply)(e,1,cells,11)
        nextmap=cells|self.white.hole|self.white.men
        self.black=e.black=getattr(self,"ply_type",Ply)(e,0,nextmap,12)
        self.domain=e.space=nextmap|self.black.hole|self.black.men
        self.leaf=e.leaf={g:k for g,k in self.domain.items() if k[1] in 'pnbrq'}
        e.contest={g:e.alloc('call'+str(g),i,c) for g,(i,c) in self.leaf.items()}
        e.cells=cov(range(min(e.b.c0.values()),len(e.f.names)))
        super().__init__(e,focus|{v:self.leaf[g][0] for g,v in e.contest.items()},xray)
    def scanner(self):
        self.men.update(self.white.men)
        self.men.update(self.black.men)
        return super().scanner()

class Search(Here):
    arithmetic=Tree
    # Compute pressure on the hypothetical fourth ply.
    @lru_cache(None)
    def tree_group(self,chars):
        return [g for g,(i,c) in self.space.items() if c in chars]
    def leaf_loss(self):
        p=self.p
        t=self.calculator
        cases=[];classes={}
        for n,v in enumerate(self.losses):
            if not v:continue
            classes[t.loss[v]]=n
            more=p.single({g:self.debt[max(a,v)] for a,g in self.debt.items()})
            cases.append((n,(),[0]*14,(),[(14,more)]))
        event=p.match(class_rules(classes,cases),'Price exposed unit',SKIP)
        target={v:PRICE[self.leaf[g][1]] for g,v in self.contest.items()}
        see=t.evaluate(target,event)
        restore=p.single({v:g for g,v in self.contest.items()})
        at={g:i for g,(i,c) in self.leaf.items()}
        hit=self.tree_attack(at,True,[p.single(self.contest)],'New threat on Black')
        scan=p.call(at,[hit,see,restore],'Third-ply material')
        sweep=p.call(self.cells,[(i,scan) for i in SQUARES],'Revalue Black units',rest=[self.cells]*63)
        return p.call(self.normal,[(1,sweep)],'Evaluate third ply',rest=[self.cells])

class Quest:
    weight=.9
    def __init__(self,b,*a,**kw):
        super().__init__(b,*a,**kw)
        def reg(heading,values):
            return {c:self.f.g('tree.'+heading+'.'+str(c).replace('-','m')) for c in values}
        self.back=reg('black',[-100,*range(-90,91,5)])
        self.high=reg('white',range(-45,101,5))
        self.debt=reg('debt',self.losses)
        self.extra_regs=[self.high,self.white.tags,self.black.tags,self.back,self.debt]
        self.trailer=[next(iter(reg.values())) for reg in self.extra_regs]
        self.kingmap={w:{g:i for g,(i,c) in self.space.items() if c==men('k',w)} for w in [0,1]}
        self.unsafe={g:self.f.g('maybe.'+str(g)) for d in self.kingmap.values() for g in d}
        for g in self.unsafe.values():self.p.gdef[g]=1
    def reg_action(self,i,op,label='',g=None):
        return self.p.match(class_rules({},[(0,(),[0]*i,(),[(i,op)])],
                        coverage=g if g is not None else self.normal),label,SKIP)
    def write(self,reg,index):
        return self.p.set(reg.values(),reg[index])
    def king_read(self,w,effects,label):
        p=self.p
        at=self.kingmap[w]
        scan=self.tree_attack(at,1-w,effects,label)
        return p.call(self.normal,[(1,scan)],label,rest=[at],flags=p.markfilter(at))
    def legal(self,ply,actions):
        p=self.p
        test=self.king_read(ply.w,[p.single(self.unsafe)],ply.label+' legality')
        clear=p.call(self.normal,[(1,p.single({v:k for k,v in self.unsafe.items()}))],
                          rest=[self.unsafe.values()],flags=SKIP)
        ok=p.match(rule(self.normal,actions,ahead=[self.cursors]),ply.label+' legal',SKIP)
        return p.match(rule(self.normal,[test,ok,clear],ahead=[ply.active]),ply.label+' present',ply.flags)
    def update_w(self):
        p=self.p
        price={g:q(k[0])+1 for k,g in self.white.tags.items()}
        gain={g:i for i,g in enumerate(self.back.values(),1)}
        tests=[]
        for c in sorted(set(price.values())):
            for v,g in self.back.items():
                value=min(100,max(-45,c-1-v))
                update=p.single({f:self.high[max(h,value)] for h,f in self.high.items()})
                tests.append((0,(),[c,0,gain[g]],(),[update]))
        op=p.match(class_rules(price|gain,tests,coverage=self.high.values()),'White continuation')
        return self.reg_action(10,op)
    def adjustments(self):
        p=self.p
        classes={g:q(max(d,r))//5+1 for (d,r),g in self.worst.items()}
        codes={g:i for i,g in enumerate(self.high.values(),1)}
        rows=[]
        for i in sorted(set(classes.values())):
            for n,g in self.high.items():
                penalty=round(self.weight*max(0,n-(i-1)*5))
                if penalty:rows.append((0,(),(),[0]*4+[i,0,0,codes[g]],[self.add(-penalty),self.failed_bound()]))
        op=p.match(class_rules({},rows,ahead=classes|codes,coverage=self.scores),'Tactical adjustment')
        return self.reg_action(2,op)
    def extension(self,cool):
        p=self.p
        clear=[(i,p.set(reg.values(),start)) for i,(reg,start) in enumerate(zip(self.extra_regs,self.trailer),10)]
        done=p.match(class_rules({},[(0,(),[0]*14,(),clear)],coverage=self.normal),'Release search',SKIP)
        begin=self.reg_action(10,self.write(self.high,0))
        work=p.match(rule(self.normal,[cool,self.reopen(),begin,self.search(),self.adjustments(),done],
                 ahead=[self.cursors,self.launch.values()]),'Search forcing moves',SKIP)
        return [p.call(self.normal,[(2,self.upper_bound()),work],
                'Prune extension',rest=[self.cursors,list(self.score.values())[:-1],
                 self.bests,self.fs,self.ts,self.last,self.register],flags=SKIP)]
