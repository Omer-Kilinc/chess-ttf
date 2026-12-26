"""Reversible plies, legal en passant and castling rights, repetition and clocks.

The temporary record is a glyph triple. Walk it backwards only after the
forward simulation has completed. GSUB discards the log before display.
"""
from rules.board import SQUARES, men, color, SKIP, BASE
from rules.fast_board import Courier
from font.opentype import rule, class_rules, cov

class History(Courier):
    def __init__(self,*a,**kw):
        super().__init__(*a,**kw)
        self.memory()

    def memory(self):
        p,f=self.ot,self.f
        self.pieces='NBRQKnbrqk'
        self.lead=f.g('clock.master')
        self.gate=f.g('clock.read')
        self.r={k:f.g('log.'+k) for k in [*self.pieces,'rights','zero','double','initial']}
        self.orig=[f.g('log.from'+str(i)) for i in SQUARES]
        self.end=[f.g('log.to'+str(i)) for i in SQUARES]
        for g in [*self.r.values(),*self.orig,*self.end]:p.gdef[g]=3

    def expand(self):
        super().expand()
        p=self.ot
        p.run(p.multi({ctrl:[self.lead,ctrl] for ctrl in self.pending[1]},'History leader'))

    def record(self,w,trial,apply):
        # At entry the move has passed king safety. The source and the
        # arrival are the only two non-mark glyphs among the board cells.
        p=self.ot
        tag=self.r['initial']
        orig,end=self.orig,self.end
        insert=p.multi({v:[tag,orig[0],end[0],v] for v in trial},'Remember one move')
        kinds={}
        roles=[]
        for (i,c,k),g in self.good.items():
            if color(c)!=w:continue
            label='zero' if c.upper() in 'PE' else 'rights' if k in ('short','long') else c.translate(BASE)
            if label not in roles:roles.append(label)
            kinds[g]=roles.index(label)+1
        captures=[g for table in [self.dst,self.kdst] for (i,c),g in table.items() if c!='.']
        cls={**kinds,**dict.fromkeys(captures,15)}
        cases=[]
        mark=lambda k:p.single({tag:self.r[k]})
        for i,k in enumerate(roles,1):
            for q,role in [(15,'zero'),(0,k)]:
                for a,b in [(q,i),(i,q)]:
                    cases.append((0,(),(),[0,a,b],[mark(role)]))
        actor=p.match(class_rules({},cases,ahead=cls,coverage=[tag]),'Record moving unit',SKIP)
        special=[]
        for active,other in [('U','T'),('T','U')]:
            lifts=[v for (i,c,k),v in self.good.items() if c==men(active,w)]
            kept=self.group(men(other,w))
            kind=self.r[men(active,w).translate(BASE)]
            flag=p.single({kind:self.r['rights']})
            held={v:1 for v in lifts}|{v:2 for v in kept}
            rows=[]
            import itertools
            for a,b,c in sorted(set(itertools.permutations([0,1,2]))):
                rows.append((0,(),(),[0,a,b,c],[flag]))
            if other=='T':
                for a,b,c in sorted(set(itertools.permutations([2,1,2]))):
                    rows.append((0,(),(),[0,a,b,c],[flag]))
            special.append(p.match(class_rules({},rows,ahead=held,coverage=[kind]),'Castling right lost',p.markfilter(kept)))
        def address(tags,slots):
            ids={g:i+1 for (i,c,*tail),g in tags}
            change=[p.single({slots[0]:v}) for v in slots]
            rows=[(0,(),(),a,[change[i]]) for i in SQUARES for a in ([0,i+1],[0,0,i+1])]
            return p.match(class_rules({},rows,coverage=[slots[0]],ahead=ids),'Remember address',SKIP)
        a=address(list(self.good.items()),orig)
        b=address([*self.dst.items(),*self.kdst.items()],end)
        fill=p.call([tag],[actor,*special,(1,a),(2,b),(3,apply),self.en_passant_right(w)],'Log and commit',
                    rest=[orig[0],end[0],trial])
        return [insert,fill]


    def replay(self):
        # Reconstruct differences, not another copy of the board. On the
        # first reverse visit a source is empty in the final position, a
        # target holds the arriving piece. Store that final type and one
        # mismatch bit for each of the 64 cells.
        f,p=self.f,self.ot
        fresh=f.g('old.unvisited')
        echo={(k,s):f.g('old.'+('empty' if k=='.' else k)+str(s)) for k in self.pieces+'.' for s in (0,1)}
        states=[fresh,*echo.values()]
        diff=[g for (k,s),g in echo.items() if s]
        for g in states:p.gdef[g]=3
        rep={(n,v):f.g('seen.'+str(n)+'_'+str(v)) for n in range(1,6) for v in (0,1,2)}
        # v=0 or 1 tracks even/odd ply. v=2 freezes on a rights change.
        ticks=[f.g('ticks.'+str(k)) for k in range(151)]
        frozen=[f.g('clock.latched'+str(k)) for k in range(3)]
        gate=self.gate
        begin=rep[1,0]
        p.run(p.multi({g:[gate,*([fresh]*64),begin,ticks[0],g] for g in self.head},'Set up repetition scan'))
        def assign(source):
            tags=self.orig if source else self.end
            offset=3 if source else 2
            symbols={v:i+1 for i,v in enumerate(tags)}
            roles={self.r[c]:i+1 for i,c in enumerate(self.pieces)}
            rows=[]
            for pc in self.pieces:
                prev='.' if source else pc
                new=pc if source else '.'
                assign={fresh:echo[prev,int(new!=prev)]}
                assign.update({v:echo[k,int(new!=k)] for (k,s),v in echo.items()})
                write=p.single(assign,'Undo one square')
                for i in SQUARES:
                    j=i+offset
                    n=min(j,63)
                    op=write if n==j else p.call(states,[(j-n,write)],rest=[states]*(j-n))
                    back=([0] if not source else [])+[roles[self.r[pc]]]
                    rows.append((i+1,back,[0]*n,(),[(n,op)]))
            body=[class_rules(symbols,rows[k:k+320],back=roles) for k in range(0,len(rows),320)]
            return p.match(body,'Reconstruct source' if source else 'Reconstruct target')
        reverse_from=assign(True)
        reverse_to=assign(False)
        reverse_move=p.call([self.r[k] for k in self.pieces],[(1,reverse_from),(2,reverse_to)],
                           'Reverse the selected move',rest=[self.orig,self.end])
        same=p.single({v:rep[min(5,n+int(j==1)),1-j] for (n,j),v in rep.items() if j<2})
        other=p.single({v:rep[n,1-j] for (n,j),v in rep.items() if j<2})
        all_reps=list(rep.values())
        # For a mismatch the counter lies behind one or more marked
        # cells. Reach it by ignoring all marks rather than just equals.
        fallback=p.call(gate,[(1,other)],rest=[all_reps],flags=SKIP)
        count=p.match([rule(gate,[(1,same)],rest=[all_reps]),rule(gate,[fallback],ahead=[diff])],
                      'Every square back home',p.markfilter(diff))
        ready=[g for (n,j),g in rep.items() if j!=2]
        rollback=p.match(rule(self.r.values(),[reverse_move],ahead=[gate,ready]),'Active move history',SKIP)
        restore=p.match(rule(gate,[count],ahead=[ready]),'Undo a reversible move',SKIP)
        finish=p.single({g:rep[n,2] for (n,j),g in rep.items()})
        stop=p.call(gate,[(1,finish)],rest=[all_reps],flags=SKIP)
        tick=p.single({v:ticks[min(150,i+1)] for i,v in enumerate(ticks)})
        halt=p.single({v:frozen[int(i>=100)+int(i>=150)] for i,v in enumerate(ticks)})
        clock=[*ticks,*frozen]
        def timer(op):
            return p.call(gate,[(2,op)],rest=[all_reps,clock],flags=SKIP)
        # Current record is directly to the left of the scan head.
        rules=[rule(gate,[stop,timer(halt)],back=[self.end,self.orig,[self.r['zero'],self.r['double']]]),
               rule(gate,[stop,timer(tick)],back=[self.end,self.orig,self.r['rights']]),
               rule(gate,[restore,timer(tick)])]
        reverse=p.match(rules,'Read earlier ply')
        clean=p.set([*self.r.values(),*self.orig,*self.end],self.blank)
        remove=p.liga({(self.blank,self.blank,self.blank,gate):gate},'Forget one move')
        step=p.call(self.r.values(),[rollback,(3,reverse),(2,clean),(1,clean),clean,remove],
                        'Unwind the latest move',rest=[self.orig,self.end,gate])
        return step,states,rep,ticks,frozen

    def claims(self,turns):
        p,f=self.ot,self.f
        active=[self.r[k] for k in self.pieces]
        p.run(p.match(rule(active,[p.set(active,self.r['rights'])],back=[self.end,self.orig,self.r['double']]),
                      'Expired en passant option'))
        step,states,rep,ticks,frozen=self.replay()
        def unwind(n):
            r=[self.r.values(),self.orig,self.end]*n+[self.gate]
            return p.call(r[0],[(3*i,step) for i in reversed(range(n))],
                          'Unwind '+str(n)+' plies',rest=r[1:])
        p.run(*([unwind(16)]*((2*turns)//16)),unwind(8),unwind(4),unwind(2),step)
        live={v:(m,w) for (m,w,s),v in self.control.items() if s in ('ready','check')}
        counters=list(rep.values())
        clock=ticks+frozen
        self.labelmap={}
        cases=[]
        for tag,label,rc,tc in [('five','FIVEFOLD DRAW',5,0),('long','75 MOVE DRAW',0,150),
                                ('repeat','THREEFOLD',3,0),('fifty','50 MOVES',0,100)]:
            ids={(m,w):f.g('state.'+m+('w' if w else 'b')+'.'+tag) for m in self.modes for w in (0,1)}
            self.labelmap.update({v:label for v in ids.values()})
            remap=p.single({v:ids[mw] for v,mw in live.items()})
            r=[v for (n,q),v in rep.items() if n>=rc]
            t=ticks[tc:]+frozen[int(tc>=100)+int(tc>=150):]
            cases.append(rule(r,[(2,remap)],rest=[t,live]))
        p.run(p.match(cases,'Current draw claims'))
        p.run(p.set([*states,*counters,*clock,self.gate,self.lead],self.blank))
        p.run(p.liga({(self.blank,)*34:self.blank},'Collapse status scratch'))
        p.run(p.liga({(self.blank,self.blank,g):g for g in [*self.head,*self.labelmap]},'Remove status scratch'))

    def en_passant_right(self,w):
        """Record lost en passant access only when the capture was legal.

        Query up to two opposing pawns after a double step. Temporarily change
        the turn label if any trial leaves the moving side's king safe. Both
        trial and original cells are rolled back before processing continues.
        """
        b,p=self,self.ot
        r=self.reply_probe
        us=1-w
        who=self.pending[us]
        yes=[self.control[m,us,'pass'] for m in self.modes]
        test,clear=r.danger(us,cov(who))
        possible=p.match(rule(who,[self.change(us,'ready','pass')],ahead=[self.cur]),'Legal EP for repetition',SKIP)
        source=self.group(men('P',us))
        targets=self.group('.')
        victim=self.group(men('E',w),source=self.hi)
        options=[]
        for i in range(24 if w else 32,32 if w else 40):
            j=i+(-8 if w else 8)
            for x in (-1,1):
                if i//8!=(i+x)//8:continue
                masks={i:victim,j:targets,i+x:source}
                words=[masks.get(k,r.cells) for k in range(max(masks)+1)]
                ops=[r.ind(i,r.make_ep),r.ind(i+x,r.make_s),r.ind(j,r.make_d),
                     (0,test),(0,possible),(0,clear),r.ind(j,r.undo_d),r.ind(i+x,r.undo_s),r.ind(i,r.undo_ep)]
                options.append(p.match(rule(who,ops,rest=words),'Try EP for repetition'))
        moved=self.r['zero']
        note=p.single({moved:self.r['double']})
        check=p.call(moved,[(1,x) for x in options],rest=[who],flags=SKIP)
        found=p.call(moved,[(1,self.change(us,'pass','ready')),note],rest=[yes],flags=SKIP)
        return p.match(rule(moved,[check,found],ahead=[who,victim]),'Was EP possible?',p.markfilter(victim))
