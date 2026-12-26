"""A local extension beyond captures and checks. After a possible White
reply, identify the Black unit directly attacked at greatest exchange loss.
Consider all captures plus quiet replies by that single threatened unit.
Keep the check path independent, with no option to pass.
"""
from functools import lru_cache
from collections import defaultdict
from rules.board import SKIP,SQUARES,DIRS,KNIGHTS,men,step,fits
from rules.replies import proposals, around
from player.exchange_tree import outcome
from font.opentype import rule, class_rules
from player.bounded_tree import BoundTree
from player.check_evasion import Evasive,EscapeTree

class Liberate(Evasive):
    def play(self,pc,kind,delta,takes):
        if takes and not self.w and self.e.match_only:
            return self.reclaim(delta)
        return super().play(pc,kind,delta,takes)
    def save_unit(self,judge):
        p=self.e.p
        e=self.e
        groups=defaultdict(dict)
        for v,(i,c)in self.actors.items():groups[i].setdefault(c,[]).append(v)
        cases=[]
        seen={g:i+1 for i,g in e.known.items() if i>=0}
        for i in SQUARES:
            codes={}
            rows=[]
            corner=[]
            for ct,(kind,men)in enumerate(groups[i].items(),1):
                if kind=='k':continue
                steps=[e.ind(i,self.prep)]
                for j,mids,t in proposals(i,kind,0):
                    if not e.match_only and t=='capture':continue
                    mode=(0 if t=='push' else 1 if t=='capture' else 2)if e.match_only else 0
                    reach=self.filtered(mode,tuple(v-j for v in mids))
                    steps.extend([e.ind(j,reach),(0,judge),e.ind(j,self.undo)])
                if len(steps)==1:continue
                steps.append(e.ind(i,self.drop))
                if i==63:
                    corner.append(rule(e.normal,[e.absolute(steps)],ahead=[e.cells]*63+[men]))
                    continue
                pos=[0]*max(k for k,op in steps)
                codes.update(dict.fromkeys(men,ct))
                pos[i]=ct
                rows.append((0,(),pos,(),steps))
            if rows:corner.append(class_rules(codes,rows,coverage=e.normal))
            if corner:
                op=p.match(corner,'Escapes from '+str(i))
                cases.append((0,(),(),[0]*(e.loc-1)+[i+1],[op]))
        return p.match(class_rules({},cases,ahead=seen,coverage=e.normal),'Rescue threatened man',SKIP)

class RescueTree(EscapeTree):
    ply_type=Liberate
    def scanner(self):
        self.focus.update({g:i for g,(i,c) in self.white.men.items()if c!='K'})
        return super().scanner()
    @lru_cache(None)
    def convert(self,victim):
        if victim>0:return super().convert(victim)
        return self.p.single({g:self.loss[outcome(-victim,b,w)] for (w,b),g in self.acc.items()},'Black wins the attacker')

class Threats:
    arithmetic=RescueTree
    take_attacker=False
    match_only=True
    pretest=True
    def __init__(self,*a,**kw):
        super().__init__(*a,**kw)
        self.loc=len(self.trailer)+10
        self.known={i:self.f.g('evacuate.'+str(i+1))for i in range(-1,64)}
        self.trailer.append(self.known[-1])
    def generate(self):
        op=super().generate()
        return self.p.call(self.normal,[op,self.reg_action(self.loc,self.write(self.known,-1))],'Release rescue register')

class Rescue(BoundTree):

    def dangerous(self):
        p=self.p
        # A direction code is live only while escaping check. Reuse it
        # to signal a direct attack on a major or minor piece.
        touch=self.reg_action(self.nreg,self.write(self.hunt,(1,0,1)),g=self.white.men)
        cases=[]
        targets=[g for g,(i,c) in self.leaf.items()if c!='p' and g not in self.black.men]
        empty=self.tree_group('.')
        for dx,dy in [*DIRS,*KNIGHTS]:
            d=step(dx,dy)
            for n in range(1,2 if (dx,dy)in KNIGHTS else 8):
                if (dx,dy) in KNIGHTS:roles='N'
                else:
                    roles='BQ' if dx*dy else 'RQ'
                    if n==1:roles+='K'+('P' if dx and dy==1 else '')
                pieces=[g for g,(i,c)in self.white.men.items()if c in roles and fits(i,n*dx,n*dy)]
                if not pieces:continue
                scan={j*d:empty for j in range(1,n)}
                scan[n*d]=targets
                cases.append(around(self.cells,pieces,scan,[touch]))
        flag=p.match(cases,'Attack on a non-pawn')
        return p.call(self.normal,[(1,flag)],'Trace attack from its origin',rest=[self.white.men],
                         flags=p.markfilter(self.white.men))
    def available(self,takes):
        # If no Black piece could attack the relocated unit at all,
        # do not even try a sequence of recaptures.
        p=self.p
        code=(1,0,1)
        cold=self.reg_action(self.nreg,self.write(self.hunt,(0,0,0)))
        mark=self.reg_action(self.nreg,self.write(self.hunt,code),g=self.white.men)
        where={g:i for g,(i,c) in self.white.men.items()if c!='K'}
        see=self.tree_attack(where,0,[mark],'Is recapture possible')
        probe=p.call(self.normal,[(1,see)],'Find attacker of last move',rest=[where],flags=p.markfilter(where))
        act=p.match(class_rules({},[(0,(),(),[0]*(self.nreg-1)+[1],[takes])],
                     coverage=self.normal,ahead={self.hunt[code]:1}),'Search for recaptures',SKIP)
        return p.call(self.normal,[cold,probe,act],'Only if threatened')
    def search(self):
        p=self.p
        reset=self.reg_action(14,self.write(self.debt,0))
        leaf=self.leaf_loss()
        reply=self.legal(self.black,[reset,leaf,self.update_b(),self.satisfied()])
        evasions=self.black.visit(reply)
        takes=self.available(self.black.visit(reply,True))
        flee=self.black.save_unit(reply)
        begin=self.reg_action(13,self.write(self.back,0))
        incheck=self.king_read(0,[self.reg_action(13,self.write(self.back,-100),g=self.kingmap[0])],'Check on Black')
        undo=p.single({h:g for g,h in self.cut.items()})
        finish=[self.update_w(),undo,begin]
        risk={g:2 for n,g in self.back.items()if n<0}
        full={g:1 for (n,k),g in self.white.tags.items() if n}
        empty=self.reg_action(self.loc,self.write(self.known,-1))
        escape=p.match(class_rules({},[(0,(),(),[0]*12+[2],[flee])],coverage=self.normal,ahead=risk),
                         'Try a withdrawal',SKIP)
        defense=[takes,flee if self.match_only else escape,*finish]
        # After a capture White may already be winning. With no
        # capture we need a real threat before trying responses.
        play=p.match(class_rules({},[(0,(),(),[0]*10+[1],defense),(0,(),(),[0]*12+[2],defense)],
                    coverage=self.normal,ahead=full|risk),'Forcing or threatening',SKIP)
        branch=[empty,self.survey()]
        if self.take_attacker:branch.append(self.survived())
        branch.append(play)
        if self.pretest:
            code=self.hunt[1,0,1]
            cold=self.reg_action(self.nreg,self.write(self.hunt,(0,0,0)))
            hot=p.match(class_rules({},[(0,(),(),[0]*(self.nreg-1)+[1],branch)],
                      coverage=self.normal,ahead={code:1}),'Search attacked pieces',SKIP)
            guard=class_rules({},[(0,(),(),[0]*10+[1,0,2],[evasions,*finish]),
                         (0,(),(),[0]*12+[2],[evasions,*finish]),
                         (0,(),(),[0]*10+[1],branch),(0,(),(),(),[cold,self.dangerous(),hot])],
                         coverage=self.normal,ahead=full|{self.back[-100]:2})
        else:
            guard=class_rules({},[(0,(),(),[0]*12+[1],[evasions,*finish]),(0,(),(),(),branch)],
                       coverage=self.normal,ahead={self.back[-100]:1})
        defend=p.match(guard,'Check, capture or threat',SKIP)
        white=self.legal(self.white,[incheck,defend])
        return p.call(self.normal,[begin,self.white.visit(white)],'Examine dangerous moves')
