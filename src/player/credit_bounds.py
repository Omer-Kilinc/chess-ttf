"""Bound the second candidate by the greatest possible continuation credit.

The second static move must strictly beat the verified leader. If the search
can only apply penalties, its provisional score is already an upper bound.
With a bounded reward, a nonchecking move bearing no charge still has no
upside. The remaining moves receive the full possible credit in the bound.
"""
from collections import defaultdict
from functools import lru_cache
from rules.board import SKIP,SQUARES,BASE
from font.opentype import class_rules,rule

class Margins:
    detect_free=True
    def __init__(self,*a,**kw):
        super().__init__(*a,**kw)
        assert self.weight>=0 and self.a0==17
        self.greatest=max(0,round(self.weight*getattr(self,'reward',0)))
        if self.greatest and self.detect_free:
            self.price_slot=len(self.trailer)+10
            self.flat=self.f.g('margin.flat')
            self.bonus=self.f.g('margin.bonus')
            self.trailer.extend([self.bonus,self.bonus])
            reset=self.p.single({self.flat:self.bonus})
            self.blanks.extend([(self.price_slot,reset),(self.price_slot+1,reset)])

    def winner(self):
        take=super().winner()
        if not hasattr(self,'price_slot'):return take
        p=self.p
        classes={self.noto:1,self.worst[0,0]:2,self.phase0:3}
        cases=[]
        for risk,dest in ((2,self.flat),(0,self.bonus)):
            write=p.set([self.flat,self.bonus],dest)
            cells=[0,0,1,0,risk]+[0]*7+[3]+[0]*(self.price_slot-15)
            cases.append((0,(),cells,(),[(self.price_slot-2,write)]))
        note=p.match(class_rules(classes,cases,coverage=self.scores),'Record maximum possible credit',SKIP)
        return p.call(self.scores,[take,note],'Save credit class')

    @lru_cache(None)
    def rotate(self):
        change=super().rotate()
        if not hasattr(self,'price_slot'):return change
        p=self.p
        flip=p.single({self.bonus:self.flat,self.flat:self.bonus})
        rows=[(c,(),[3-c],(),[(0,flip),(1,flip)]) for c in (1,2)]
        swap=p.match(class_rules({self.flat:1,self.bonus:2},rows),'Exchange possible credit')
        return p.call(self.normal,[change,self.reg_action(self.price_slot,swap)],'Move the credit class')

    def may_win(self,bonus,alt):
        # The address and the score remain available until the conditional
        # rotation. Zero encodes a missing entry. A tie keeps the leader.
        p=self.p
        a=self.a0
        left=self.lanes[3]
        right=self.lanes[a]
        assert list(self.points)==list(range(self.points[0],self.points[-1]+1))
        mark=p.single(self.signal)
        clear=p.single({v:k for k,v in self.signal.items()})
        tables=[]
        raised={g:min(len(right)-1,i+bonus) for i,g in enumerate(right) if i}
        for bit in reversed(range((len(left)-1).bit_length())):
            lo={g:1+(i>>(bit+1)) for i,g in enumerate(left) if not ((i>>bit)&1)}
            hi={g:1+(i>>(bit+1)) for g,i in raised.items() if (i>>bit)&1}
            rows=[(k,(),(),[0]*(a-4)+[k],[mark]) for k in sorted(set(lo.values())&set(hi.values()))]
            if rows:tables.append(class_rules(lo,rows,ahead=hi))
        cmp=p.match(tables,'Strict challenger bound '+str(bonus),SKIP)
        run=p.match(rule(self.normal,[(3,clear),alt],rest=[self.cursors,self.scores,self.signal.values()]),
                    'Revisit competitive candidates only',SKIP)
        return self.seq([(3,cmp),(0,run)],'Compare verified and provisional scores')

    def worthwhile(self,alt):
        p=self.p
        generous=self.may_win(self.greatest,alt)
        if not hasattr(self,'price_slot'):return generous
        exact=self.may_win(0,alt)
        masks={self.flat:1}
        ask=class_rules({},[(0,(),(),[0]*self.price_slot+[1],[exact])],ahead=masks,coverage=self.normal)
        return p.match([ask,rule(self.normal,[generous])],'Can the second candidate win?',SKIP)

    def generate(self):
        # Same two-entry verifier as Duo. Only the second visit is gated.
        self.decisions()
        p,b=self.p,self.b
        groups=defaultdict(dict)
        for v,(i,c) in self.active_s.items():groups[i].setdefault(c.translate(BASE),[]).append(v)
        seq=[];visits=[]
        for i in SQUARES:
            select=self.dispatch(i,groups[i])
            body=self.absolute([self.ind(i,self.make_s),self.ind(i,self.enrich_source),
                    *self.for_source(i),(0,self.test),(0,self.beginrisk),(0,select),
                    self.ind(i,self.store_from),self.ind(i,self.undo_s)],'Search from '+str(i))
            wants=[g for k,g in b.c0.items() if k[0]==i and k in self.s]
            seq.append(p.match(rule(self.normal,[body],ahead=[self.cells]*i+[wants]),'Occupancy'))
            visits.append((0,(),(),[0,0,0,i+1],[body]))
        main=p.call(self.normal,seq,'Provisional winner')
        visit=p.match(class_rules({},visits,ahead={g:i+1 for i,g in enumerate(self.fr)},coverage=self.normal),
                     'Travel to selected origin',SKIP)
        reset=self.reg_action(3,p.set(self.best.values(),self.none))
        stage=self.reg_action(15,p.single({self.phase0:self.phase1}))
        done=self.seq([(15,p.single({self.phase1:self.phase0})),(16,p.single({self.true:self.false})),*self.blanks],'Clear verification')
        a=self.a0
        top=p.match(class_rules({},[(0,(),(),[0]*(a-1)+[1],[self.rotate(),reset,visit])],
                     coverage=self.normal,ahead=dict.fromkeys(self.lanes[a][1:],1)),'Score first candidate',SKIP)
        gate=[0]*(a-1)+[1]
        keys=dict.fromkeys(self.lanes[a][1:],1)
        if not self.verify_both:
            keys[self.true]=1;gate[15]=1
        alt=p.match(class_rules({},[(0,(),(),gate,[self.rotate(),reset,visit,self.rank(False)])],
                     coverage=self.normal,ahead=keys),'Score second candidate',SKIP)
        return p.call(self.normal,[b.sweep(self.screen),main,stage,top,self.worthwhile(alt),done,b.sweep(self.unscreen)],
                      'Examine all black pieces')
