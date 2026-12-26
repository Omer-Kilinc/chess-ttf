"""Faster board interpreter using row-addressed memory and sparse visitors."""
from rules.board import Board, men, SKIP
from font.opentype import rule, class_rules, cov

class Courier(Board):
    def highlights(self):
        p=self.ot
        mapping={v:self.c0[i,c] for (i,c),v in self.hi.items()}
        mapping.update({v:self.c0[i,'.'] for i,v in self.fromhi.items()})
        clear=p.single(mapping,'Erase old highlights')
        return p.call(self.head,[(1,clear),(2,clear)],'Previous move',rest=[mapping,mapping],
                      flags=p.markfilter(mapping))

    def select(self):
        """Dispatch addresses by row then column. Each row asks if the next
        token addresses anything in it before issuing column-specific reads.
        The eighth row fits entirely inside a contextual input window."""
        p=self.ot
        reset=self.highlights()
        selectors=[]
        for slot,tab in enumerate((self.src,self.dst)):
            get=p.single({v:tab[k] for k,v in self.c0.items()},'Mark origin' if slot==0 else 'Mark destination')
            col={v:key[slot]%8+1 for key,v in self.move.items()}
            row={v:key[slot]//8+1 for key,v in self.move.items()}
            ic={v:i//8+1 for source in (self.c0,self.src) for (i,c),v in source.items() if i%8==0}
            inner=[(r+1,(),[0]*7,[0]*(57-r*8)+[j+1],[(j,get)]) for r in range(8) for j in range(8)]
            cols=p.match(class_rules(ic,inner,ahead=col),'Address file')
            outer=[(r+1,(),(),[0]*(64-r*8)+[r+1],[cols]) for r in range(8)]
            selectors.append(p.match(class_rules(ic,outer,ahead=row),'Address rank'))
        # The source and destination may be in either relative order.
        return p.call(self.head,[reset,self.sweep(selectors,'Address the next move',range(0,64,8))])

    def geometry(self,w):
        p=self.ot
        test=self.pseudo(w)
        cases=[]
        for rev in (0,1):
            pair=[self.src.values(),self.dst.values()][::(-1 if rev else 1)]
            cases.append(rule(self.pending[w],[(1+rev,test)],rest=pair))
        return p.match(cases,'Visit selected origin',SKIP)

    def explicit(self,w):
        # A promotion suffix requires an actual promoting pawn.
        p=self.ot
        nonpawns=[v for (i,c,k),v in self.good.items() if c.upper()!='P']
        suffixed=[v for (i,j,k),v in self.move.items() if k]
        reject=self.change(w,'try','error')
        cases=[]
        for rev in (0,1):
            pair=[nonpawns,[*self.dst.values(),*self.kdst.values()]][::(-1 if rev else 1)]
            cases.append(rule([self.control[m,w,'try'] for m in self.modes],[reject],
                              ahead=[*pair,self.cur,suffixed]))
        return p.match(cases,'Require a pawn for promotion',SKIP)


    def turn(self,w):
        p=self.ot
        if self.selection is None: self.selection=self.select()
        if self.invalid is None: self.invalid=self.sweep(p.single(self.restore,'Rollback proposed move'),'Restore')
        trial=[self.control[m,w,'try'] for m in self.modes]
        failure=[self.control[m,w,'error'] for m in self.modes]
        special=[v for (i,c,k),v in self.good.items() if k in ('long','short','ep')]
        arrivals=[*self.dst.values(),*self.kdst.values()]
        aux=self.extras(w)
        special_test=p.match([rule(trial,[aux],ahead=[special]),
                              rule(trial,[aux],ahead=[arrivals,special])],'Special moves',SKIP)
        check,fail_check=self.danger(w)
        proceed=p.call(trial,[special_test,check,fail_check],'Verify move')
        patch,commit=self.commit(w)
        suffix=[v for (i,j,k),v in self.move.items() if k and k!='q']
        explicit=p.match(rule([self.control[m,w,'pass'] for m in self.modes],[self.promote(w)],
                             ahead=[self.cur,suffix]),'Underpromotion',SKIP)
        apply=p.call(trial,[commit,explicit,self.advance(w)],'Play move')
        record=self.record(w,trial,apply)
        fail=p.call(failure,[self.invalid],'Abort')
        steps=[self.selection,self.geometry(w),self.prepare(w),self.change(w,'ready','error'),
               self.explicit(w),proceed,patch,*record,fail]
        return rule(self.pending[w],steps,ahead=[self.cells]*64+[self.cur,self.token])

    def target_king(self,op,w):
        # Ordinary squares are marks. The first three visible positions
        # include the king, plus the origin, destination or transit tests.
        # For a normal king move the third position is the read head.
        p=self.ot
        focus=self.group(men('KU',w))+[v for i,v in self.special.items() if i%8 in (3,5)]
        group=cov([*self.all_cells,self.cur])
        return p.call(self.head,[(i,op) for i in (1,2,3)],'Test exposed king',
                      rest=[group]*3,flags=p.markfilter(focus))

    def auxiliary(self,raw):
        # There are at most two rook cells and one expiring EP marker.
        # Two selected squares and two mandatory trailing glyphs provide
        # enough context whenever any of these need updating.
        p=self.ot
        group=cov([*self.all_cells,self.cur,*self.token])
        patch=p.single(raw,'Expire EP and move rook')
        return p.call(self.head,[(i,patch) for i in range(1,6)],'Apply secondary effects',
                      rest=[group]*5,flags=p.markfilter(raw))
