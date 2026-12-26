"""A GSUB reply filter for a selective Black search.

After the candidate is on the board, trace checking destinations relative
to the Black king. An eight-bit temporary code records available king exits.
A checking move that covers every current exit may be mate. The filter also
looks for simultaneous attacks on a Black queen or rook. The search prices
each danger once using the maximum of the already scheduled White replies.
"""
from collections import defaultdict
from rules.replies import around
from functools import lru_cache
from rules.board import SKIP,DIRS,KNIGHTS,SQUARES,fits,step
from font.opentype import cov,rule,class_rules


def covers(kind,dx,dy):
    """Bits for king neighbors reached by a piece on (dx,dy), ignoring blockers."""
    code=0
    for j,(x,y) in enumerate(DIRS):
        a,b=abs(x-dx),abs(y-dy)
        if (a==b==0 or (kind in 'bq' and a==b) or
            (kind in 'rq' and a*b==0) or (kind=='n' and a*b==2)):
            code|=1<<j
    return code


class CheckWatch:
    """Mixin for a Guard-compatible search with a (destination, risk) register."""
    # Queen contact and major-piece fork prices transfer from the Fixed fit.
    # Use existing values of the material loss alphabet.
    # Change prices only to values allowed by the parent player.
    pawn_check_cost=10
    pawn_mate_cost=90
    pawn_queen_cost=50
    pawn_rook_cost=31
    knight_threat_cost=10
    pawn_threat_cost=10
    check_cost=19
    contact_cost=40
    trapped_contact_cost=90
    trapped_cost=19
    no_interpose_cost=90
    blockable_cost=0
    fork_cost=80
    rook_fork_cost=59
    loose_fork_cost=31
    # Include adjacent rook and bishop checks.
    nearby_minor=True

    # Optional integration with the Lazy verifier. Register 14, which
    # prices exchanges in a later search, is idle during the first pass.
    # Do not use this shortcut in a different layout.
    cache_leader=True

    def compact_guard(self):
        return (getattr(self,'compact',0)==2 and
                all(hasattr(self,k) for k in ('phase0','phase1','phase2',
                     'true','false','trailer','debt')) and
                self.trailer[4:7]==[self.debt[0],self.phase0,self.false])

    def verifies(self):
        # The provisional leader and a ranked short list do not share a
        # cache protocol. Leave unknown verifiers on the regular path.
        return (self.cache_leader and self.compact_guard() and
                (hasattr(self,'reply_lane') or
                 (len(self.trailer)==7 and not hasattr(self,'lanes') and
                  getattr(self,'reward',0)<=0)))

    def winner(self):
        """Cache the loss of a newly accepted first-pass leader."""
        accept=super().winner()
        if not self.verifies():return accept
        p=self.p
        blank=p.set(self.debt.values(),self.debt[0])
        classes={g:self.losses.index(v)+1 for (d,v),g in self.worst.items()}
        classes[self.checking]=self.losses.index(0)+1
        rows=[(i+1,(),[0]*7,(),[(7,p.set(self.debt.values(),self.debt[r]))])
                    for i,r in enumerate(self.losses)]
        remember=p.match(class_rules(classes,rows),'Save reply amount',SKIP)
        # From score at 2, the best, address and reply amount are
        # respectively 1, 3 and 5 places ahead. The debt slot is 12.
        compare={self.best[self.points[-1]]:1,self.noto:2}
        rows=[(0,(),[1,0,2]+[0]*9,(),[(12,blank)]),
              (0,(),[0,0,2,0,0],(),[(5,remember)])]
        if hasattr(self,'reply_lane'):
            # The ranked verifier also replays a maximum score.
            compare={self.noto:2}
            rows=rows[1:]
        store=p.match(class_rules(compare,rows,coverage=self.scores),
                'Remember new provisional winner',SKIP)
        during=p.match(class_rules({},[(0,(),(),[0]*12+[1],[store])],coverage=self.scores,
                   ahead={self.phase0:1}),'Only during first traversal',SKIP)
        return p.call(self.scores,[accept,during],'Accept and cache')

    def replay_loss(self,normal):
        """Reuse the leading move's loss only on the one-candidate replay."""
        if not self.verifies():return normal
        p=self.p
        cases=[]
        for i,r in enumerate(self.losses):
            money=p.single({g:self.worst[d,r] for (d,_),g in self.worst.items()})
            cases.append((0,(),(),[0]*6+[i+1],[money]))
        recall=p.match(class_rules({},cases,coverage=self.worst.values(),
                    ahead={self.debt[r]:i+1 for i,r in enumerate(self.losses)}),'Load provisional reply amount',SKIP)
        reset=p.set(self.debt.values(),self.debt[0])
        read=p.match(class_rules({},[(0,(),[0]*14,(),[(7,recall),(14,reset)])],coverage=self.normal),
                     'Read and release extension scratch',SKIP)
        return p.match([class_rules({},[(0,(),(),[0]*14+[1],[read])],coverage=self.normal,
                      ahead={self.phase1:1}),rule(self.normal,[normal])],
                       'Reprice only unseen contenders',SKIP)

    @lru_cache(None)
    def upper_bound(self):
        """Strict improvement using the most significant differing bit.

        The missing incumbent is zero. Actual scores use increasing
        codes starting at one. Each subtable compares equal high bits
        and opposite current bits. No pair of tied scores can match.
        """
        p=self.p
        mark=p.single(self.launch)
        cases=[]
        for bit in reversed(range(len(self.points).bit_length())):
            high={}
            low={self.none:1}
            for index,n in enumerate(self.points,1):
                prefix=(index>>(bit+1))+1
                if (index>>bit)&1:high[self.score[n]]=prefix
                else:low[self.best[n]]=prefix
            rules=[(k,(),(),(k,),[mark]) for k in sorted(set(high.values()))]
            cases.append(class_rules(high,rules,ahead=low))
        return p.match(cases,'Could improve after scoring')

    def threats(self):
        material=self.replay_loss(super().threats())
        guard=self.checking_replies()
        p=self.p
        # The reply accumulator can only increase. A score already
        # unable to beat the incumbent after the known material losses
        # cannot benefit from checking threats. Undo the temporary
        # subtraction because the caller applies the final maximum.
        # If a debit clips to the minimum, the final charge is at
        # least that debit and thus also returns to the minimum.
        adjusted={g:self.material_change(d,r) for (d,r),g in self.worst.items()}
        amounts=sorted(set(adjusted.values())-{0})
        popular=[self.material_change(0,r) for r in (10,31,19,50,40,90,59,80)]
        amounts.sort(key=lambda x:popular.index(x) if x in popular else 100+x)
        classes={g:amounts.index(v)+1 for g,v in adjusted.items() if v}
        def apply(sign):
            cases=[(0,(),(),[0]*4+[i],[self.add(sign*cost)]) for i,cost in enumerate(amounts,1)]
            # Material risk is usually zero. Match it immediately.
            cases.insert(0,(0,(),(),[0]*5,[]))
            return p.match(class_rules({},cases,ahead=classes,coverage=self.scores),'Temporary material charge')
        debit=apply(-1)
        refund=apply(1)
        gate=self.upper_bound()
        restore=p.single({v:k for k,v in self.launch.items()})
        choose=p.match([
            rule(self.normal,[(2,restore),(2,refund),guard],rest=[self.cursors,self.launch.values()]),
            rule(self.normal,[(2,refund)],rest=[self.cursors,self.scores])],
            'Only contenders need a check search',SKIP)
        if self.verifies():
            # In the one-leader verifier, the first pass omits these
            # nonnegative losses. If a check worsens the verified bound,
            # charge_reply requests the ordinary exact repeat traversal.
            search=p.call(self.normal,[(2,debit),(2,gate),choose],
                'Evaluate checks',rest=[self.cursors,self.scores],flags=SKIP)
            run={self.phase1:1,self.phase2:1}
            if hasattr(self,'reply_lane'):
                # A two-entry short list must be ranked with the full
                # static price. Reuse that price on both final visits.
                run={self.phase0:1}
            label='Rank with full check price' if hasattr(self,'reply_lane') else 'Defer check evaluation'
            search=p.match(class_rules({},[(0,(),(),[0]*14+[1],[search])],
                     ahead=run,coverage=self.normal),label,SKIP)
            return p.call(self.normal,[material,search],'Value threats and checks')
        return p.call(self.normal,[material,(2,debit),(2,gate),choose],
            'Value threats and checks',rest=[self.cursors,self.scores],flags=SKIP)

    def charge_reply(self,amount,tagged,flags):
        """Accumulate the highest observed reply risk."""
        change=self.p.single({g:self.worst[d,max(amount,old)]
                              for (d,old),g in self.worst.items()})
        if self.verifies() and not hasattr(self,'reply_lane'):
            p=self.p
            erodes=[g for (d,old),g in self.worst.items()
                      if self.material_change(d,max(amount,old))>self.material_change(d,old)]
            if erodes:
                fail=p.single({self.false:self.true})
                lower=p.match(class_rules({self.phase1:1},[(0,(),[0]*7+[1,0],(),[(9,fail)])],coverage=erodes),
                              'Bound eroded by check',SKIP)
                change=p.call(self.worst.values(),[lower,change])
        return self.p.call(tagged,[(7,change)],'Price a White check',
            rest=[self.cursors,self.scores,self.bests,self.fs,self.ts,self.last,self.register],
            flags=flags)

    def checking_replies(self):
        b,p,f=self.b,self.p,self.f
        compact=self.compact_guard()
        # One transient address tag is enough for all the inner tests.
        king=dict(self.knormal)
        site={g:i for (i,c),g in b.c0.items() if c in '.pnbrqt'}
        flight={g:i for (i,c),g in b.c0.items() if c in '.PNBRQTE'}
        empty={g:i for g,(i,c) in self.active_s.items()
               if self.status[g][1] in (0,2) or c=='u'}
        empty.update({g:i for i,g in self.ep_blank.items()})
        site.update(empty)
        flight.update(empty)
        moved={}
        for (piece,old),g in self.shadow.items():
            i=self.active_d[old][0]
            moved[g]='q' if piece=='p' and i<8 else piece
            if piece=='k':king[g]=i
            else:site[g]=i
        # A previous scoring stage has finished using the destination
        # status glyphs and capture tags. Their alphabets are idle until
        # we restore the board. Reuse them as scratch space.
        pool=iter(sorted(set(self.vuln.values()) |
            {h for h,(g,s,r) in self.status.items() if r in ('d','k') and s>0}))
        def scratch(prefix,g):
            v=next(pool,None)
            if v is None:
                v=f.g(prefix+'.'+str(g))
                p.gdef[v]=3
            return v
        pieces={g:c for (i,c),g in b.c0.items() if c in 'nbrqt'}
        pieces.update({g:c for g,c in moved.items() if c in 'nbrqt'})
        loose={}
        if self.loose_fork_cost:
            for g,c in sorted(pieces.items(),key=lambda z:z[1]):
                h=loose[g]=scratch('loose',g)
                site[h]=site[g]
                moved[h]=c
        tags={}
        at={}
        for g,i in sorted((site|flight).items(),key=lambda z:z[1]):
            t=tags[g]=scratch('watch',g)
            at[t]=i
        tag=p.single(tags,'Mark one potential checking square')
        clear=p.single({v:k for k,v in tags.items()},'Restore its original occupant')
        # The parent may label a Black unit as unreachable even with
        # all Black pieces transparent. White cannot land on those men.
        passive=set(getattr(b,'alias',{}).values())
        passive.update(loose[g] for g in list(passive) if g in loose)
        valid=cov(set(site)-passive)
        flagged=cov(at)
        only=p.markfilter(flagged)
        # The 64th square takes two nested reads from the control glyph.
        cells=cov(range(min(b.c0.values()),len(f.names)))
        def ind(i,op):
            if i<63:return i+1,op
            return 63,p.call(cells,[(1,op)],rest=[cells])
        entry={g:i for (i,c),g in b.c0.items() if c=='.'}
        entry.update(empty)
        # Each horizontal ray is contiguous in the serialized board.
        # A chain-context class table checks all seven lengths together.
        vacancy={g:1 for g in [*b.group('.'),*self.active_s,*self.ep_blank.values()]}
        def horizontal(where,dx,attackers,effect):
            reach={g:(7-(i&7) if dx>0 else (i&7)) for g,i in where.items()}
            targets=vacancy|{g:2 for g in attackers}
            rows=[]
            for n in range(1,8):
                for k in range(1,n+1):
                    path=(1,)*(k-1)+(2,)
                    rows.append((n,path if dx<0 else (),(),path if dx>0 else (),[effect]))
            return class_rules(reach,rows,back=targets if dx<0 else None,
                               ahead=targets if dx>0 else None)
        # Tag a square reachable by a White or Black piece. The origin of
        # the trial move is now empty. Its destination may be a defender.
        @lru_cache(None)
        def probe(white,roles,effect,untagged=False):
            where=site if untagged else at
            tests=[]
            def group(selection):
                if white:return b.group(selection.upper())
                return [*b.group(selection),*(g for g,c in moved.items() if c in selection)]
            for kinds,vecs,depth in [
                ('pe',((-1,-1 if white else 1),(1,-1 if white else 1)),1),
                ('n',KNIGHTS,1),('ku',DIRS,1),
                ('bq',DIRS[4:],7),('rtq',DIRS[:4],7)]:
                needed=''.join(c for c in kinds if c in roles)
                if not needed:continue
                raw=group(needed)
                attackers=cov(raw)
                for dx,dy in vecs:
                    if not dy and depth==7:
                        tests.append(horizontal(where,dx,raw,effect))
                        continue
                    d=step(dx,dy)
                    for n in range(1,depth+1):
                        who=[g for g,i in where.items() if fits(i,n*dx,n*dy)]
                        if not who:break
                        tests.append(around(cells,who,
                            {**{j*d:self.vacant for j in range(1,n)},d*n:attackers},[effect]))
            return p.match(tests,'Watch '+('White ' if white else 'Black ')+roles)
        invert=p.single(tags|{v:k for k,v in tags.items()})
        @lru_cache(None)
        def reaches(roles):
            return p.call(valid,[tag,probe(True,roles,clear),invert],
                          'White reaches this checking square')
        @lru_cache(None)
        def price(amount):
            return self.charge_reply(amount,flagged,only)

        # The exchange calculation has finished. Its trailing register
        # holds eight king flights, one interposition bit, and one bit
        # asking for the optional scan of loose pieces. Successful
        # probes write the bits directly and release their square tag.
        tape=self.calculator
        available=[tape.live]+[v for v in tape.acc.values() if v!=tape.live]
        for index in range(len(available),1024+len(self.normal)*63):
            v=f.g('reply.code.'+str(index))
            p.gdef[v]=1
            available.append(v)
        states=available[:1024]
        allcodes=cov(states)
        unmask=p.single({g:states[m&512] for m,g in enumerate(states)})
        reset=p.set(states,tape.live)
        budget={g:1 for (d,r),g in self.worst.items() if r<max(self.loose_fork_cost,self.knight_threat_cost)}
        requested=p.single({g:states[m|512] for m,g in enumerate(states) if not m&512})
        request=p.match(class_rules(budget,[(0,(),[0]*6+[1,0],(),[(8,requested)])],coverage=flagged),
                        'Look for a loose checking fork',only)
        prefix=[self.cursors,self.scores,self.bests,self.fs,self.ts,self.last,self.register]
        def clear_state(op):
            # The control can directly address g8. Only h8 remains
            # before the fixed register tape begins.
            if compact:
                return 63,p.match(class_rules({},[(0,(),[0]*9,(),[(9,op)])],coverage=cells))
            return 63,p.call(cells,[(9,op)],rest=[cells,*prefix,allcodes])
        escapes=probe(True,'penbrtqku',clear)
        remember=[]
        for index in range(9):
            add=p.single({g:states[m|(1<<index)] for m,g in enumerate(states)})
            remember.append(p.match(class_rules({},[(0,(),[0]*8,(),[(8,add),clear])],coverage=flagged),
                                    'Store a king flight',only))
        begin_ray=p.single({g:states[m&~256] for m,g in enumerate(states) if m&256})
        stop=cov([*b.group('p'),*(g for g,c in moved.items() if c in 'pe')])
        # A Black pawn blocks with a push. A non-king piece can interpose
        # exactly on the empty squares that its ordinary moves reach.
        pawn=p.match([around(cells,[g for g,i in entry.items() if i<56],{8:stop},[tag]),
                      around(cells,[g for g,i in entry.items() if i//8==4],
                             {8:self.vacant,16:stop},[tag])],'Pawn interposition')
        nonpawn=[tag,probe(False,'nbrtq',clear),invert]
        defended=probe(False,'pe',tag,untagged=True)
        unoccupied=p.single({tags[g]:g for g in site if g not in entry})
        # Only an adjacent checking piece needs support against the king.
        # The king itself is excluded from the Black defenders tested here.
        guarded=probe(False,'penbrtq',clear)
        # A queen may be defended only after she vacates her original
        # square. For each line ignore empty cells and examine the first
        # two sliders. A queen and its supporting rook or bishop can
        # then be detected without running a full second move generator.
        by_square=defaultdict(list)
        occupied={g:i for (i,c),g in b.c0.items() if c!='.'}
        occupied.update({g:(king[g] if g in king else site[g]) for g in moved})
        for dx,dy in ((1,0),(0,1),(1,1),(-1,1)):
            d=step(dx,dy)
            attackers={g:1 for g in b.group('BQ' if dx*dy else 'RTQ')}
            for a in SQUARES:
                if fits(a,-dx,-dy):continue
                line=[a]
                while fits(line[-1],dx,dy):line.append(line[-1]+d)
                if len(line)<3:continue
                visible=[*at,*(g for g,i in occupied.items() if i in line)]
                op=p.match(class_rules({},[(0,(),(),(1,1),[clear]),(0,(1,1),(),(),[clear])],
                    ahead=attackers,back=attackers,coverage=flagged),
                    'Two White sliders on one line',p.markfilter(visible))
                for i in line:by_square[i].append(op)
        battery=p.match(class_rules({t:i+1 for t,i in at.items()},
            [(i+1,(),(),(),by_square[i]) for i in SQUARES]),'Support behind a checking slider')
        @lru_cache(None)
        def rate(mask,ordinary,severe):
            def cost(code):
                covered=not ((code&255)&~mask)
                if code&256:return severe if covered else self.blockable_cost
                return self.no_interpose_cost if covered else ordinary
            prices={g:cost(m) for m,g in enumerate(states)}
            values=sorted(set(prices.values())-{0})
            classes={g:values.index(v)+1 for g,v in prices.items() if v}
            rows=[(0,(),(),[0]*7+[i+1],[price(v)]) for i,v in enumerate(values)]
            return p.match(class_rules({},rows,ahead=classes,coverage=flagged),
                            'Classify checking replies by escape routes',only)
        @lru_cache(None)
        def fork_rays(kind,fee,group):
            # A negative fee requests an exact second pass only if a
            # relevant target exists. Positive fees price known forks.
            if not fee or not group:return None
            cases=[]
            cost=request if fee<0 else price(fee)
            for dx,dy in (KNIGHTS if kind=='n' else DIRS[4:] if kind=='b' else DIRS[:4]):
                if not dy:
                    cases.append(horizontal(at,dx,group,cost))
                    continue
                d=step(dx,dy)
                for n in range(1,2 if kind=='n' else 8):
                    who=[g for g,i in at.items() if fits(i,n*dx,n*dy)]
                    if not who:break
                    cases.append(around(cells,who,
                        {**{d*j:self.vacant for j in range(1,n)},d*n:group},[cost]))
            return p.match(cases,'Checking fork')
        @lru_cache(None)
        def fork(kind):
            ops=[]
            targets={**pieces,**{v:pieces[g] for g,v in loose.items()}}
            if kind!='q':
                queens=tuple(g for g,c in targets.items() if c=='q')
                ops.append(fork_rays(kind,self.fork_cost,queens))
                if kind=='n':
                    rooks=tuple(g for g,c in targets.items() if c in 'rt')
                    ops.append(fork_rays('n',self.rook_fork_cost,rooks))
            for letter in ('rb' if kind=='q' else kind):
                ops.append(fork_rays(letter,self.loose_fork_cost,tuple(loose.values())))
                ops.append(fork_rays(letter,-1,tuple(loose)))
            return [op for op in ops if op is not None]
        @lru_cache(None)
        def inspect(kind,near,mask,free=False):
            pc='rt' if kind=='r' else kind
            reachable=reaches(pc)
            ops=[] if free else [guarded]
            if near:
                foot=probe(True,'penku',clear)
                allies=''.join(c for c in 'brtq' if c not in pc)
                support=probe(True,allies,clear)
                ops.append(p.call(flagged,[foot,support,battery,invert],'A second White piece supports the checker'))
            close=near and kind=='q'
            classify=rate(mask,self.contact_cost if close else self.check_cost,
                            self.trapped_contact_cost if close else self.trapped_cost)
            establish=[classify,*fork(kind),clear]
            if ops:ops.append(p.call(flagged,establish))
            else:ops.extend(establish)
            test=p.call(flagged,ops,'Can this check win material or trap the king?')
            return [reachable,test]
        # A White pawn checks from one of the two squares just below
        # the Black king. A push needs independent cover. For captures,
        # a second pawn or a supporting piece covers the checking square.
        whitep=cov(b.group('PE'))
        push=p.match([around(cells,[g for g,i in entry.items() if 16<=i<56],
                           {-8:whitep},[tag]),
                     around(cells,[g for g,i in entry.items() if i//8==3],
                           {-8:self.vacant,-16:whitep},[tag])],
                     'White pawn advance')
        take=p.match([around(cells,[g for g,i in site.items()
                         if g not in entry and 16<=i<56 and fits(i,dx,-1)],
                         {step(dx,-1):whitep},[tag]) for dx in (-1,1)],'Pawn capture')
        two=p.match(around(cells,[g for g,i in at.items() if (i&7) not in (0,7) and i>=16],
                       {-7:whitep,-9:whitep},[clear]),'Two White pawns')
        pushed=p.call(flagged,[probe(True,'penbrtqku',clear),invert])
        captured=p.call(flagged,[two,probe(True,'nku',clear),probe(True,'brt',clear),
                        probe(True,'q',clear),invert])
        advance=p.call(entry,[push,p.call(flagged,[guarded,pushed])])
        capture=p.call(set(site)-set(entry),[take,p.call(flagged,[guarded,captured])])
        targets={**pieces,**{v:pieces[g] for g,v in loose.items()}}
        queen=[g for g,c in targets.items() if c=='q']
        rook=[g for g,c in targets.items() if c in 'rt']
        danger=[]
        for dx in (-1,1):
            for fee,who in ((self.pawn_queen_cost,queen),(self.pawn_rook_cost,rook)):
                if fee:danger.append(around(cells,[g for g,i in at.items() if fits(i,dx,1)],
                        {step(dx,1):who},[price(fee)]))
        if danger:danger=[p.match(danger,'Pawn forks a major piece')]
        blocked=[states[0],states[512]]
        fees=[rule(flagged,[price(self.pawn_mate_cost)],ahead=[*prefix,blocked])]
        if self.pawn_check_cost:fees.append(rule(flagged,[price(self.pawn_check_cost)]))
        pawn_test=p.call(flagged,[p.match(fees,'Pawn check without a flight',only),*danger,clear])
        pawn_reply=p.call(valid,[advance,capture,pawn_test],'Look for pawn checks')
        @lru_cache(None)
        def check(dx,dy,n,more=False,q=1,other=1):
            jump=(dx,dy) in KNIGHTS
            near=n==1 and not jump
            kinds='n' if jump else 'q' if near and not self.nearby_minor else 'qb' if dx*dy else 'qr'
            ops=[]
            for kind in kinds:
                if not jump and not (q if kind=='q' else other):continue
                ops.extend(inspect(kind,near,covers(kind,n*dx,n*dy),more))
            if near and dy==-1 and dx:ops.append(pawn_reply)
            if more:
                # A nonpawn defender both prevents checks on this square
                # and, when the square is empty, can block a longer check.
                rest=p.call(valid,[defended,p.call(valid,ops),clear,pawn])
                ops=[*nonpawn,rest,unoccupied]
                ops.append(remember[8])
            if n>1:
                path={-step(dx,dy)*j:self.vacant for j in range(1,n)}
                return p.match(around(cells,valid,path,ops),'Open line to the king')
            return p.call(valid,ops,'Possible checking destination')

        # A bishop stays on one color. A knight that moves and then
        # attacks the king or queen must start on that target's color.
        # Six White material flags therefore select just sixteen king
        # programs at any address. Promotions and captures are already
        # reflected in the current trial glyphs.
        pool=iter(available[1024:])
        modes=range(16)
        patterns={(h,m):(h if not m else next(pool)) for h in self.normal for m in range(64)}
        active=cov(patterns.values())
        intro=[]
        restore_ctrl=p.single({v:h for (h,m),v in patterns.items()})
        def parity(i):return (i^(i>>3))&1
        def material(i,m):
            c=parity(i)
            return (m&3)|(4 if m&(4<<c) else 0)|(8 if m&(16<<c) else 0)
        @lru_cache(None)
        def add(mask):
            return p.single({v:patterns[h,m|mask] for (h,m),v in patterns.items()})
        def single(group,mask):
            intro.append(p.match(rule(active,[add(mask)],ahead=[group]),'White material',p.markfilter(group)))
        single(b.group('Q'),1)
        single(b.group('RT'),2)
        for pc,shift in [('B',2),('N',4)]:
            single(b.group(pc,lambda i:not parity(i)),1<<shift)
            single(b.group(pc,parity),2<<shift)

        def form(k,m):
            # All White units can cover king escapes, whatever their
            # colors, so use the full attack test for these neighbors.
            q,rook,bishop,jump=[bool(m&1<<i) for i in range(4)]
            ops=[]
            for index,(dx,dy) in enumerate(DIRS):
                if fits(k,dx,dy):
                    s=k+step(dx,dy)
                    ops.append(ind(s,p.call(flight,[tag,escapes,remember[index]])))
            for dx,dy in DIRS:
                if not fits(k,dx,dy):continue
                other=bishop if dx*dy else rook
                if not (q or other):
                    if dx and dy==-1:ops.append(ind(k+step(dx,dy),pawn_reply))
                    continue
                for n in range(1,8):
                    s=k+n*step(dx,dy)
                    more=fits(k,(n+1)*dx,(n+1)*dy)
                    # On the larger search layout, save lookup headers
                    # by sharing rare long rays and their edge cases.
                    q1,u=(True,True) if compact and n>2 else (q,other)
                    ops.append(ind(s,check(dx,dy,n,more or compact,q1,u)))
                    if not more:break
                if compact or fits(k,dx*2,dy*2):ops.append(clear_state(begin_ray))
            if jump:
                for dx,dy in KNIGHTS:
                    if fits(k,dx,dy):ops.append(ind(k+step(dx,dy),check(dx,dy,1)))
            ops.append(clear_state(unmask))
            return ops
        choices=[]
        for k in SQUARES:
            cols={v:material(k,m)+1 for (h,m),v in patterns.items()}
            rows=[(m+1,(),[0]*63,(),form(k,m)) for m in modes]
            visit=p.match(class_rules(cols,rows),'Inspect checks from '+str(k))
            choices.append((0,(),(),(k+1,),[visit]))
        decide=p.match(class_rules({},choices,ahead={g:i+1 for g,i in king.items()},
                         coverage=active),'Find Black king for White replies',p.markfilter(king))
        # Also ask if White can jump or advance to fork the Black queen
        # and another piece, even without checking. These discounts are
        # smaller because Black can respond with a counterthreat.
        if self.knight_threat_cost or self.pawn_threat_cost:
            targets={**pieces,**{v:pieces[g] for g,v in loose.items()}}
            queens={g:site[g] for g,c in targets.items() if c=='q'}
            pieces_at_risk=tuple(g for g,c in targets.items()
                if c in 'rt' or (c in 'nb' and g not in pieces))
            if self.knight_threat_cost:
                verify=fork_rays('n',self.knight_threat_cost,pieces_at_risk)
                investigate=fork_rays('n',-1,tuple(g for g,c in pieces.items() if c in 'nb'))
                king_defends=probe(False,'ku',clear)
                knight=p.call(valid,[reaches('n'),
                      p.call(flagged,[guarded,king_defends,p.call(flagged,[verify,investigate,clear])])],
                      'Fork the queen with a knight')
            if self.pawn_threat_cost:
                others=cov(g for g,c in targets.items() if c in 'nbrt')
                threaten=p.match([around(cells,[g for g,i in at.items() if fits(i,dx,1)],
                              {step(dx,1):others},[price(self.pawn_threat_cost)])
                              for dx in (-1,1)],'The pawn also attacks another piece')
                support=p.call(flagged,[probe(True,'penbrtqku',clear),invert,threaten],
                               'The White pawn has support')
                backlash=probe(False,'pe',clear)
                advance=p.call(entry,[push,p.call(flagged,[backlash,support,clear])],
                               'Fork the queen with a supported pawn')
            choices=[]
            groups={v:1+(m>>4) for (h,m),v in patterns.items()}
            for q in SQUARES:
                jumps=[ind(q+step(x,y),knight) for x,y in KNIGHTS if fits(q,x,y)] if self.knight_threat_cost else []
                pawns=[ind(q+step(x,-1),advance) for x in (-1,1) if fits(q,x,-1) and 16<=q+step(x,-1)<56] if self.pawn_threat_cost else []
                rows=[]
                for kbits in range(4):
                    jump=kbits&(1<<parity(q))
                    ops=sorted((jumps if jump else [])+pawns)
                    if not ops:continue
                    if compact:
                        rows.append((1+kbits,(),[0]*max(i for i,_ in ops),(),ops))
                    else:
                        visit=p.call(active,ops,rest=[cells]*max(i for i,_ in ops))
                        choices.append((1+kbits,(),(),(q+1,),[visit]))
                if rows:
                    visit=p.match(class_rules(groups,rows))
                    choices.append((0,(),(),(q+1,),[visit]))
            if compact:groups={}
            look=p.match(class_rules(groups,choices,ahead={g:q+1 for g,q in queens.items()},
                         coverage=active),'Locate Black queen',p.markfilter(queens))
            # Skip queen threats that cannot raise the current loss.
            eligible=[v for (d,r),v in self.worst.items() if r<max(self.knight_threat_cost,self.pawn_threat_cost)]
            look=p.match(rule(active,[look],ahead=[*prefix[:-1],eligible]),'Unpriced quiet threats',SKIP)
            decide=p.call(active,[decide,look],'Check and queen threats')

        # The first pass handles checks and clear forks without
        # testing every Black unit for support. If it found a fork
        # depending on an undefended target, mark those units, run
        # the same program once more and restore the search scratch.
        # Repeated prices cannot add up because every charge is a max.
        if not loose:
            return p.call(self.normal,[*intro,decide,clear_state(reset),restore_ctrl],rest=[cells]*63)
        highlight=p.single({tags[g]:h for g,h in loose.items()},'Note an undefended Black unit')
        find=p.call(loose,[tag,guarded,probe(False,'ku',clear),highlight],
                    'Can Black recapture?')
        clear_loose=p.single({h:g for g,h in loose.items()})
        def sweep(op):
            return p.call(cells,[(i,op) for i in SQUARES],rest=[cells]*63)
        investigate=p.call(active,[(1,sweep(find)),decide,(1,sweep(clear_loose)),clear_state(reset)],
                      'Locate possible fork targets',rest=[cells]*63)
        again=p.match(rule(active,[investigate],ahead=[*prefix,states[512]]),'Confirm a checking fork',SKIP)
        return p.call(self.normal,[*intro,decide,again,restore_ctrl],'Evaluate a possible fork twice')
