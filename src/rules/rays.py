"""Independent chess-line occupancy through GDEF mark filtering."""
from collections import defaultdict
from rules.board import fits,step,DIRS,SQUARES,KNIGHTS,men
from font.opentype import rule,cov,class_rules


def ray_attacks(self,where,white,actions):
    """The nearest occupied mark on a ray is the sole potential slider.

    Mark filtering is line-specific. The source is empty, including while
    checking king safety. The proposed destination blocks the line.
    """
    b,p=self.b,self.p
    table=defaultdict(list)
    square={i:[v for v,j in where.items() if i==j] for i in SQUARES}
    by={}
    for d in (1,8,9,7):
        dx,dy={1:(1,0),8:(0,1),9:(1,1),7:(-1,1)}[d]
        for i in SQUARES:
            if fits(i,-dx,-dy):continue
            line=[i]
            while fits(line[-1],dx,dy):line.append(line[-1]+d)
            if len(line)<2: continue
            for sq in line:by[d,sq]=tuple(line)
    def leapers(choices):
        tests=[]
        for kind,chars,pairs in choices:
            if kind not in actions:continue
            target=cov(b.group(men(chars,white)))
            for dx,dy in pairs:
                ids=[v for v,i in where.items() if fits(i,dx,dy)]
                if not ids:continue
                tests.append(self.nearby(ids,{step(dx,dy):target},actions[kind]))
        if tests:
            op=p.match(tests,'Jump attacks')
            for i in SQUARES:table[i].append(op)
    def sliders(ds,chars,kind):
        if kind not in actions:return
        target=cov(b.group(men(chars,white)))
        for d in ds:
            for line in sorted({line for (k,i),line in by.items() if k==d}):
                marks=[g for (i,c),g in b.c0.items() if i in line and c!='.']
                marks.extend(g for g,(i,c) in self.active_d.items() if i in line)
                flags=p.markfilter(marks)
                back=[g for i in line[1:] for g in square[i]]
                ahead=[g for i in line[:-1] for g in square[i]]
                rules=[]
                if back:rules.append(rule(back,actions[kind],back=[target]))
                if ahead:rules.append(rule(ahead,actions[kind],ahead=[target]))
                if not rules:continue
                op=p.match(rules,'Line '+chars+str(d)+' '+str(line[0]),flags)
                for i in line:table[i].append(op)
    leapers([('p','PE',[(dx,-1 if white else 1) for dx in (-1,1)]),('n','N',KNIGHTS)])
    homogeneous=len({tuple(x) for x in actions.values()})==1
    if homogeneous:
        sliders([1,8],'RTQ','r')
        sliders([9,7],'BQ','b')
    else:
        sliders([9,7],'B','b')
        sliders([1,8],'RT','r')
        sliders([1,8,9,7],'Q','q')
    leapers([('k','KU',DIRS)])
    classes={v:i+1 for v,i in where.items()}
    cases=[(i+1,(),(),(),ops) for i,ops in table.items() if square[i]]
    return p.put(6,class_rules(classes,cases),'Map occupied rays')
