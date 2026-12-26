"""An exact check detector for alternating continuations.

Generate four line-specific GDEF masks and a fifth for adjacent attackers.
Each line reads its nearest occupied square in either direction. No move
origin is needed. The selected king or material target provides the address.
"""
from rules.board import SQUARES,men,fits,step,DIRS,KNIGHTS
from font.opentype import rule,class_rules,cov

def leap(i,j,pc,w):
    x=j%8-i%8;y=j//8-i//8
    if pc=='n':return abs(x*y)==2
    if pc=='k':return max(abs(x),abs(y))==1
    if pc=='p':return (abs(x)==1 and y==(-1 if w else 1))
    return False

class Sight:
    route=3
    mark_leap=True

    def tree_attack(self,at,by,actions,name):
        king=at is self.kingmap[0] or at is self.kingmap[1]
        if not self.route&(1 if king else 2):
            return super().tree_attack(at,by,actions,name)
        p=self.p
        where=cov(at)
        lines={i:[] for i in SQUARES}
        live={g:v for g,v in self.space.items() if v[1]!='.'}
        def any_mark(allowed,targets,caption):
            return p.match([rule(where,actions,back=[targets]),rule(where,actions,ahead=[targets])],
                           caption,p.markfilter(allowed))
        if self.mark_leap:
            men0={g:(i,c.lower()) for g,(i,c) in live.items() if c in men('npk',by)}
            attacks=cov(men0)
            for i in SQUARES:
                marks=[g for g,(j,c) in men0.items() if leap(i,j,c,by)]
                lines[i].append(any_mark(marks,attacks,'Leaper or adjacent king'))
        else:
            from rules.replies import around
            cases=[]
            for pcs,vecs in (('k',DIRS),('p',((-1,-1 if by else 1),(1,-1 if by else 1))),('n',KNIGHTS)):
                target=self.tree_group(men(pcs,by))
                for x,y in vecs:
                    valid=[v for v,i in at.items() if fits(i,x,y)]
                    cases.append(around(self.cells,valid,{step(x,y):target},actions))
            read=p.match(cases,'Nearby attackers')
            for i in SQUARES:lines[i].append(read)
        for x,y in ((1,0),(0,1),(1,1),(-1,1)):
            attacks=cov(self.tree_group(men('bq' if x*y else 'rq',by)))
            for i in SQUARES:
                if fits(i,-x,-y) or not fits(i,x,y):continue
                line=[i]
                while fits(line[-1],x,y):line.append(line[-1]+step(x,y))
                allowed=[g for g,(j,pc) in live.items() if j in line]
                scan=any_mark(allowed,attacks,'Check line')
                for j in line:lines[j].append(scan)
        ids={g:i+1 for g,i in at.items()}
        return p.match(class_rules(ids,[(i+1,(),(),(),seq) for i,seq in lines.items()]),name)
