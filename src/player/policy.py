"""Extend the independent local player with Black castles and en passant."""
from player.policy_local import LocalPolicy
from font.opentype import cov


class FullPolicy(LocalPolicy):
    def __init__(self,b,*args,**kwargs):
        super().__init__(b,*args,**kwargs)
        self.ep_blank={i:self.alloc('epblank',i,'.') for i in range(24,32)}
        self.cells=cov([*b.all_cells,*self.active_s,*self.active_d,*self.bad.values(),*self.ep_blank.values()])
        self.vacant=cov([*b.group('.'),*self.active_s,*self.ep_blank.values()])

    def decisions(self):
        super().decisions()
        p=self.p
        # Use the exact same pawn danger and direct attack tables. The target
        # is physically empty but costs one white pawn.
        ep_value=self.to_score(self.active_d,lambda c,s,d=0:self.prior.take(0,0,s,d),self.df,'EP capture')
        actions=[]
        threat=self.force('p')
        if threat is not None:actions.append((0,threat))
        actions.extend((0,a) for a in self.pressure)
        actions.extend([(0,ep_value),(1,self.take_credit),(2,self.best_op),
                        *([(0,self.store_to)] if self.compact==2 else []),(0,self.undo_d)])
        quick=p.call(self.dsts,actions,'Evaluate EP',
                     rest=[self.cursors,self.scores,self.bests,self.fs,self.ts],flags=self.df)
        valid=p.call(self.ctrl,[(1,quick)],'Legal EP',rest=[self.dsts,self.srcs,self.cursors,self.scores],flags=self.sdf)
        self.ep_safe=p.call(self.ctrl,[self.test,valid,self.clear],'EP king safety',
                         rest=[self.dsts,self.srcs,self.cursors,self.scores],flags=self.sdf)

    def setup(self,pi,i,j):
        base=self.prior.start(pi,i,j,0)
        delta=self.prior.start(pi,i,j,1)-base
        yield self.ind(j,self.init_score(base))
        if delta:yield self.ind(j,self.phase(delta))

    def ep_move(self,i,j):
        p,b=self.p,self.b
        k=j+8
        remove=p.single({b.c0[k,'E']:self.ep_blank[k]})
        permit=p.match(self.nearby(b.c0[j,'.'],{8:self.ep_blank[k]},[self.make_d]),'En passant')
        restore=p.single({self.ep_blank[k]:b.c0[k,'E']})
        return [self.ind(k,remove),self.ind(j,permit),*self.setup(0,i,j),
                (0,self.ep_safe),self.ind(j,self.undo_d),self.ind(k,restore)]

    def castle(self,short):
        p,b=self.p,self.b
        i=60;j=62 if short else 58;k=61 if short else 59
        mid=p.single({b.c0[k,'.']:self.kd[k,'.']})
        safe=[v for v,(g,s,r) in self.status.items() if g==self.s[60,"u"] and s<2]
        targets={i-j:safe,k-j:self.kd[k,'.']}
        if short:targets[1]=b.c0[63,'t']
        else:targets.update({-1:b.c0[57,'.'],-2:b.c0[56,'t']})
        permit=p.match(self.nearby(b.c0[j,'.'],targets,[self.make_kd]),'Unmoved king and rook')
        return [self.ind(k,mid),self.ind(k,self.disallow),self.ind(j,permit),
                self.ind(k,self.undo_d),self.ind(j,self.disallow),*self.setup(5,i,j),
                self.ind(j,self.quick['k'])]
