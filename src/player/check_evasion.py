"""Trace a direct check once, then constrain the set of reply targets.
With a double check we may use either checker for this exclusion test.
A separate king-safety test still examines *all* attacks on each move.
"""
from functools import lru_cache
from rules.board import SQUARES, DIRS, KNIGHTS, fits, step
from font.opentype import class_rules
from rules.replies import around,proposals
from player.tree_search import Search, Tree
from player.neighborhood import Spatial

class Evasive(Spatial):
    @lru_cache(None)
    def shields(self):
        e=self.e
        p=e.p
        # Only the king and the direction register have non-zero classes.
        # The control and the adjacent register set stop the backward walk.
        rows=[[] for j in range(8)]
        marks={v:i+1 for v,i in e.kingmap[0].items()}
        vectors={g:i for i,g in enumerate(e.hunt.values())}
        addr={v:i+1 for v,(i,c) in self.targets.items()}
        permitted=[self.save,self.role()]
        for (dx,dy,n),g in e.hunt.items():
            if not n:continue
            for k in SQUARES:
                if not fits(k,dx*n,dy*n):continue
                for j in range(1,n+1):
                    i=k+j*step(dx,dy)
                    # If the king is to the left, exactly nreg-1
                    # registers precede the direction. Otherwise the
                    # first visible glyph is the king itself.
                    back,ahead=([k+1],[]) if k<i else ([],[k+1])
                    test=[*ahead,*([0]*(e.nreg-1)),vectors[g]]
                    rows[i//8].append((i+1,back,[],test,permitted))
        return p.match([class_rules(addr,part,coverage=[v for v,(i,c)in self.targets.items() if i//8==j],
                       back=marks,ahead=marks|vectors) for j,part in enumerate(rows)],
                       'Block the line or capture the checker',p.markfilter(marks))
    @lru_cache(None)
    def play(self,pc,kind,delta,takes):
        if takes or self.w or pc=='k' or not self.e.check_paths:
            return super().play(pc,kind,delta,takes)
        empty=[v for v,(_,c) in self.targets.items() if c=='.']
        target=empty if kind=='push' else [v for v,(_,c)in self.targets.items()if c!='.'] if kind=='capture' else self.targets
        if not delta:return self.e.p.call(target,[self.shields()],'Reach the checking line')
        return self.e.p.match(around(self.cells,target,{d:empty for d in delta},[self.shields()]),'Reach checking line')
    def visit(self,judge,takes=False):
        if self.w or takes or not self.e.king_first:return super().visit(judge,takes)
        e=self.e
        p=e.p
        self.role()  # cache every role, including the separately visited king
        current=self.actors
        self.actors={v:(i,c)for v,(i,c)in current.items()if c!='k'}
        other=super().visit(judge,takes)
        self.actors=current
        seen={v:i+1 for v,(i,c) in current.items() if c=='k'}
        cases=[]
        for i in SQUARES:
            ops=[e.ind(i,self.prep)]
            for j,mids,kind in proposals(i,'k',0):
                move=self.play('k',kind,tuple(x-j for x in mids),False)
                ops.extend([e.ind(j,move),(0,judge),e.ind(j,self.undo)])
            ops.append(e.ind(i,self.drop))
            cases.append((0,(),(),[i+1],[e.absolute(ops)]))
        king=p.match(class_rules({},cases,coverage=e.normal,ahead=seen),'King evades first',p.markfilter(seen))
        return p.call(e.normal,[king,other],'Check evasions')
class EscapeTree(Tree):
    ply_type=Evasive
class Escape(Search):
    arithmetic=EscapeTree
class Lines:
    king_first=True
    check_paths=True
    def __init__(self,*a,**kw):
        super().__init__(*a,**kw)
        self.nreg=len(self.trailer)+10
        self.hunt={(0,0,0):self.f.g('strike.none')}
        for x,y in [*DIRS,*KNIGHTS]:
            for n in range(1,2 if (x,y) in KNIGHTS else 8):
                self.hunt[x,y,n]=self.f.g('strike.'+str(len(self.hunt)))
        self.trailer.append(self.hunt[0,0,0])
    def king_read(self,w,effects,label):
        if label!='Check on Black' or not self.check_paths:return super().king_read(w,effects,label)
        p=self.p
        at=self.kingmap[0];empty=self.tree_group('.')
        tests=[]
        for (dx,dy,n),g in self.hunt.items():
            if not n:continue
            d=step(dx,dy)
            if (dx,dy) in KNIGHTS:chars='N'
            else:
                chars='BQ' if dx*dy else 'RQ'
                if n==1:
                    chars+='K'
                    if dx*dy and dy==-1:chars+='P'
            allowed=[v for v,k in at.items() if fits(k,n*dx,n*dy)]
            cells={d*j:empty for j in range(1,n)}
            cells[d*n]=self.tree_group(chars)
            flag=self.reg_action(self.nreg,p.set(self.hunt.values(),g),g=at)
            tests.append(around(self.cells,allowed,cells,[*effects,flag]))
        scan=p.match(tests,'Locate checker')
        return p.call(self.normal,[(1,scan)],label,rest=[at],flags=p.markfilter(at))
    def generate(self):
        ops=super().generate()
        n=self.nreg
        restore=self.reg_action(n,self.write(self.hunt,(0,0,0)))
        return self.p.call(self.normal,[ops,restore],'Release direction register')
