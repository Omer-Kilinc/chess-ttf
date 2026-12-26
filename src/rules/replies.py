"""An existential search for a legal reply. Works on display states and
on the temporary pieces of a hypothetical position during engine search.
A hit turns off all remaining tests by changing the control glyph.
"""
from collections import defaultdict
from functools import lru_cache
from rules.board import BASE,SQUARES,men,color,fits,SKIP,DIRS,KNIGHTS,step
from player.move_generator import move_list
from font.opentype import cov,rule,class_rules

def proposals(i,pc,white):
    if not white or pc!='p':
        yield from move_list(i,pc)
    else:
        for j,gaps,kind in move_list(i^56,pc):
            yield j^56,tuple(k^56 for k in gaps),kind

def around(cells,where,tests,actions):
    sides=[[],[]]
    for off,v in tests.items():
        q=sides[off>0]
        q += [cells]*(abs(off)-len(q))
        q[abs(off)-1]=v
    return rule(where,actions,back=sides[0],ahead=sides[1])

def attacked(p,cells,where,enemy,empty,group,actions,title='Checks'):
    """A direct attack on any of the mobile king glyphs."""
    cases=[]
    def emit(chars,dx,dy,n=1):
        start=[v for v,i in where.items() if fits(i,n*dx,n*dy)]
        if not start: return
        d=step(dx,dy)
        tests={j*d:empty for j in range(1,n)}
        tests[n*d]=group(men(chars,enemy))
        cases.append(around(cells,start,tests,actions))
    for x in (-1,1):emit('PE',x,-1 if enemy else 1)
    for x,y in KNIGHTS:emit('N',x,y)
    for x,y in DIRS:
        emit('KU',x,y)
        for n in range(1,8):emit('Q'+('B' if x*y else 'RT'),x,y,n)
    return p.match(cases,title)

class Replies:
    def __init__(self,board,extra=None):
        self.b=b=board
        self.p=p=b.ot
        self.f=f=b.f
        self.map={v:k for k,v in b.c0.items()}
        self.map.update({v:k for k,v in b.hi.items()})
        self.map.update({v:(i,'.') for i,v in b.fromhi.items()})
        if extra:self.map.update(extra)
        def tags(base,ok):
            out={}
            for v,(i,c) in self.map.items():
                if ok(c):
                    g=f.g('probe.'+base+str(v))
                    p.gdef[g]=3
                    out[v]=g
            return out
        self.src=tags('s',lambda c:c!='.' )
        self.dst=tags('d',lambda c:c not in 'KkUu')
        self.king=tags('k',lambda c:c not in 'KkUu')
        self.ep=tags('e',lambda c:c in 'Ee')
        self.bad={v:f.g('probe.hit'+str(v)) for v in [*self.group('KkUu'),*self.king.values()]}
        for v in self.bad.values():p.gdef[v]=1
        # Gap entries occur strictly inside the 64 fixed-length cells.
        self.cells=cov(range(min(self.map),max(self.bad.values())+1))
        self.empty=cov([*self.group('.'),*self.src.values(),*self.ep.values()])
        self.make_s=p.single(self.src,'Lift an evader')
        self.make_d=p.single(self.dst,'Try a reply')
        self.make_k=p.single(self.king,'Try a king escape')
        self.make_ep=p.single(self.ep,'Remove the EP victim')
        self.undo_s=p.single({v:k for k,v in self.src.items()})
        self.undo_d=p.single({v:k for t in [self.dst,self.king] for k,v in t.items()})
        self.undo_ep=p.single({v:k for k,v in self.ep.items()})
        self.flag=p.single(self.bad,'King can be taken')
        self.arrival=[*self.dst.values(),*self.king.values()]
        self.arrive=p.markfilter(self.arrival)
        self.queries={}
        self.readers=[]
        self.scanners={}

    @lru_cache(None)
    def group(self,chars):
        return [v for v,(i,c) in self.map.items() if c in chars]

    def ind(self,i,op):
        if i<63:return i+1,op
        return 63,self.p.call(self.cells,[(1,op)],rest=[self.cells])

    @lru_cache(None)
    def propose(self,w,kind,gaps):
        others=men('PNBRQET',1-w)
        allow=self.group('.' if kind in ('push','ep') else others if kind=='capture' else '.'+others)
        mark=self.make_k if kind=='king' else self.make_d
        tests={g:self.group('.') for g in gaps}
        if kind=='ep':tests[-8 if w else 8]=list(self.ep.values())
        return self.p.match(around(self.cells,allow,tests,[mark]),'Reachable')

    @lru_cache(None)
    def danger(self,w,ctrl):
        p=self.p
        where={v:i for v,(i,c) in self.map.items() if c in men('KU',w)}
        where.update({v:self.map[k][0] for k,v in self.king.items()})
        test=attacked(p,self.cells,where,1-w,self.empty,self.group,[self.flag])
        inspect=p.call(ctrl,[(1,test)],'Find king',rest=[where],flags=p.markfilter(where))
        clear=p.call(ctrl,[(1,p.single({v:k for k,v in self.bad.items()}))],
                          rest=[self.bad.values()],flags=SKIP)
        return inspect,clear

    def scanner(self,w):
        if w in self.scanners:return self.scanners[w]
        b=self.b
        goals={}
        for m in b.modes:
            goals[b.control[m,w,'draw']]=b.control[m,w,'ready']
            goals[b.control[m,w,'mate']]=b.control[m,w,'check']
        cursors=[b.cur]
        if w:
            goals.update(self.queries)
            cursors+=self.readers
        self.scanners[w]=self.find(w,goals,cursors)
        return self.scanners[w]

    def find(self,w,goals,cursors):
        """goals maps searching states to their respective success states.
        Castling cannot be the only legal move. A legal castle always
        implies a legal one-square king move onto the transit square.
        Choice of promotion piece cannot affect one's own king safety."""
        p=self.p
        waiting=list(goals)
        hints=getattr(self.b,"hints",None)
        if hints:waiting.extend(hints.wait[w])
        test,clear=self.danger(w,cov(waiting))
        yes=p.match(rule(waiting,[p.single(goals)],ahead=[cursors]),'Reply exists',SKIP)
        preview=[hints.record(self,w)] if hints else []
        judge=p.match(rule(waiting,[test,yes,*preview,clear],ahead=[self.arrival]),'Test reply',self.arrive)
        if hints:hints.castles(self,w,test,clear,judge)
        classes=defaultdict(list)
        for v,(i,c) in self.map.items():
            if c!='.' and color(c)==w and v in self.src:
                classes[i,c.translate(BASE).lower()].append(v)
        seq=[]
        kings=[]
        for i in (SQUARES if w else reversed(SQUARES)):
            choices=[]
            # For squares 0..62, branch to the complete trial program in a
            # single contextual class table. Only the chosen cell has an
            # assigned input class. Leave h8 its own one-cell read window.
            categories={}
            branches=[]
            for pc in 'kpnbrq':
                allowed=classes.get((i,pc))
                if not allowed:continue
                ops=[self.ind(i,self.make_s)]
                for j,mids,kind in proposals(i,pc,w):
                    pick=self.propose(w,kind,tuple(x-j for x in mids))
                    ops.extend([self.ind(j,pick),(0,judge),self.ind(j,self.undo_d)])
                    if kind=='capture' and i//8==(4 if w else 3):
                        victim=j+(-8 if w else 8)
                        ops.extend([self.ind(victim,self.make_ep),self.ind(j,self.propose(w,'ep',())),
                            (0,judge),self.ind(j,self.undo_d),self.ind(victim,self.undo_ep)])
                ops.append(self.ind(i,self.undo_s))
                if pc=='k' or i==63:
                    trial=p.call(waiting,ops,'Try '+pc+str(i),rest=[self.cells]*max(k for k,_ in ops))
                    if hints and pc=='k':
                        choices.append(rule(hints.wait[w],[trial],ahead=[self.cells]*i+[allowed]))
                    (kings if pc=='k' else choices).append(rule(waiting,[trial],ahead=[self.cells]*i+[allowed]))
                    continue
                key=len(branches)+1
                categories.update(dict.fromkeys(allowed,key))
                inputs=[0]*max(i+1,max(k for k,_ in ops))
                inputs[i]=key
                branches.append((0,(),inputs,(),ops))
            if branches:choices.append(class_rules(categories,branches,coverage=waiting))
            seq.append(p.match(choices,'Possible origins'))
            if hints:hints.uses[w,i].append(seq[-1])
        return p.call(waiting,[p.match(kings,'Try king escapes'),*seq],'Find one legal reply')

    def terminal(self,w):
        b,p=self.b,self.p
        state=lambda ph:[b.control[m,w,ph] for m in b.modes]
        def trans(src,dest):return dict(zip(state(src),state(dest)))
        # No response to check is mate. No response otherwise is stalemate.
        start=p.single(trans('ready','draw')|trans('stop','draw'))
        danger,clear=self.danger(w,cov(state('draw')+state('mate')))
        check=p.match(rule(state('draw'),[p.single(trans('draw','mate'))],
                      ahead=[self.bad.values()]),'In check',SKIP)
        find=self.scanner(w)
        return rule(state('ready')+state('stop'),[start,danger,check,clear,find])

    @lru_cache(None)
    def insufficient(self):
        b,p=self.b,self.p
        valid={g:b.control[m,w,'dead'] for (m,w,ph),g in b.control.items() if ph in ('ready','check')}
        dead=p.single(valid,'Insufficient material')
        # K against K, one minor piece, or bishops all on the same color.
        pieces={v:(i,c) for v,(i,c) in self.map.items() if c not in '.KkUu'}
        one=p.match(rule(valid,[dead],ahead=[self.group('NnBb'),b.cur]),
                    'Single minor',p.markfilter(pieces))
        steps=[one]
        for parity in (0,1):
            other=[v for v,(i,c) in pieces.items() if c not in 'Bb' or (i+i//8)%2!=parity]
            steps.append(p.match(rule(valid,[dead],ahead=[b.cur]),'Same color bishops',p.markfilter(other)))

        return steps

    def before_search(self,engine,first):
        b,p=self.b,self.p
        # Keep the preceding arrival in place when there is no Black reply.
        # A check with at least one evasion is still a normal search.
        terminal=p.match(self.terminal(0),'Adjudicate before reply')
        resume=b.change(0,'check','ready')
        return p.match(rule(b.pending[0],[terminal,*self.insufficient(),resume,engine],
                                  ahead=[b.cur,first]),'Automatic Black move',SKIP)

    def adjudicate(self):
        b,p=self.b,self.p
        p.run(p.match([self.terminal(w) for w in [1,0]],'Checkmate and stalemate'))
        p.run(*self.insufficient())
