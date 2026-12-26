"""Compile the position reconstructor. Nothing in this module runs during play.

An uninterrupted Latin run is tokenized, then the first glyph expands to
a control, 64 independent cells in a1..h8 order, and a read head. Each
ply consumes exactly one token after that read head. A cell carries its
address, piece, rights, and (temporarily) a transaction tag.
"""
from __future__ import annotations
from itertools import product
from font.face import SQUARES, REAL, sqname
from font.opentype import rule, cov

SKIP = 8                 # OpenType IgnoreMarks
# U and T have never moved, E can be taken en passant on this ply only.
PIECES = '.PNBRQKUTEpnbrqkute'
START = 'TNBQUBNTPPPPPPPP'+'.'*32+'pppppppptnbqubnt'
BASE = str.maketrans('UTEute','KRPkrp')
DIRS = [(1,0),(-1,0),(0,1),(0,-1),(1,1),(-1,-1),(-1,1),(1,-1)]
KNIGHTS = [(a,b) for a in (-2,-1,1,2) for b in (-2,-1,1,2) if abs(a)+abs(b)==3]
def step(dx,dy):
    return dx+8*dy

def fits(i,dx,dy):
    return 0<=i%8+dx<8 and 0<=i//8+dy<8

def men(c,white):
    return c.upper() if white else c.lower()

def color(c):
    return c.isupper()

def pawn_square(i,white):
    return 8<=i<56

def possible(i):
    for c in PIECES:
        k = c.upper()
        if k=='U' and i!=(4 if color(c) else 60): continue
        if k=='T' and i not in ((0,7) if color(c) else (56,63)): continue
        if k=='E' and i//8!=(3 if color(c) else 4): continue
        if k=='P' and not pawn_square(i,color(c)): continue
        yield c


class Board:
    def __init__(self, face, modes='p'):
        self.f=face
        self.ot=p=face.program
        self.modes=modes
        g=face.g
        self.letter = {x:g('key.'+x,char=x+x.upper() if x.isalpha() else x)
                       for x in 'abcdefgh12345678nrlq'+modes}
        self.sq = {i:g('pair.'+sqname(i)) for i in SQUARES}
        self.move = {(i,j,''):g('move.'+sqname(i)+sqname(j))
                     for i,j in product(SQUARES,repeat=2)}
        for i in SQUARES:
            for j in SQUARES:
                if (i//8,j//8) in ((1,0),(6,7)) and abs(i%8-j%8)<=1:
                    for pr in 'nrbq':
                        self.move[i,j,pr] = g('move.'+sqname(i)+sqname(j)+pr)
        self.token=list(self.move.values())
        self.blank = g('take')
        self.cur = g('cursor')
        self.auto = g('think')
        self.control = {(m,w,ph):g('state.'+m+('w' if w else 'b')+'.'+ph)
                        for m in modes for w in (0,1)
                        for ph in ['ready','try','pass','error','stop','mate','draw','dead','check','limit','format']}
        self.head = list(self.control.values())
        self.pending = {w:[self.control[m,w,'ready'] for m in modes] for w in (0,1)}
        self.pc = [(i,c) for c in PIECES for i in SQUARES if c in set(possible(i))]
        self.all_cells = []
        self.restore = {}
        self.finish = {}
        self.c0 = {}
        self.c1 = {}
        self.dst = {}
        self.src = {}
        self.hi = {}
        self.fromhi = {}
        self.kdst = {}
        for i,c in self.pc:
            self.c0[i,c] = self.cell('cell',i,c)
        for i in SQUARES:
            self.fromhi[i] = self.cell('oldfrom',i,'.')
        for i,c in self.pc:
            if c!='.':
                self.hi[i,c] = self.cell('oldto',i,c)
        for role,store in [('from',self.src),('to',self.dst),('kingto',self.kdst)]:
            for i,c in self.pc:
                store[i,c] = self.cell(role,i,c,False)
        self.good = {}
        for i,c in self.pc:
            if c=='.': continue
            kinds=['normal']
            if c.upper()=='P':
                if i//8==(1 if color(c) else 6): kinds.append('two')
                if i//8==(4 if color(c) else 3): kinds.append('ep')
            if c.upper()=='U': kinds+=['long','short']
            for k in kinds:
                self.good[i,c,k] = self.cell('valid'+k,i,c,False)
        self.special = {}
        for offset,white in ((0,1),(56,0)):
            for left in (0,1):
                self.special[offset+(0 if left else 7)] = self.cell('castle',offset+(0 if left else 7),men('T',white))
                self.special[offset+(3 if left else 5)] = self.cell('transit',offset+(3 if left else 5),'.')
        self.ep = {(i,c):self.cell('removed',i,c) for i,c in self.pc if c.upper()=='E'}
        self.unsafe = {}
        for base in [*self.group('KUku'),*self.kdst.values(),
                     *(v for (i,c,k),v in self.good.items() if k in ('long','short')),
                     *(v for i,v in self.special.items() if i%8 in (3,5))]:
            x = g('danger.'+str(base))
            self.unsafe[base]=x
            self.all_cells.append(x)
            self.restore[x]=self.restore.get(base,base)
            p.gdef[x]=1
        self.cells=cov(self.all_cells)
        self.tags = {}
        self.selection = None
        self.invalid = None

    def cell(self,role,i,c,mark=True):
        x = self.f.g(role+'.'+sqname(i)+('.'+c if c!='.' else '.empty'))
        self.all_cells.append(x)
        if (i,c) in self.c0: self.restore[x]=self.c0[i,c]
        self.ot.gdef[x]=3 if mark else 1
        return x

    def group(self,chars=PIECES,cond=None,source=None):
        source = self.c0 if source is None else source
        return [v for (i,c),v in source.items() if c in chars and (not cond or cond(i))]

    def change(self,white,phase,target,flip=False):
        return self.ot.single({self.control[m,white,phase]:self.control[m,white^flip,target]
                               for m in self.modes},f'{white}:{phase}-{target}')

    def tokenize(self):
        p=self.ot
        k=self.letter
        p.run(p.liga({tuple(k[x] for x in sqname(i)):v for i,v in self.sq.items()},'Square coordinates'))
        p.run(p.liga({(self.sq[i],self.sq[j])+((k['l' if pr=='b' else pr],) if pr else ()):v
                      for (i,j,pr),v in self.move.items()},'Coordinate moves'))

    def expand(self):
        p=self.ot
        self.initial = [self.c0[i,c] for i,c in enumerate(START)]
        p.run(p.multi({self.letter[m]:[self.control[m,1,'ready'],*self.initial,self.cur]
                       for m in self.modes},'Set up the board'))

    def sweep(self,op,name='',which=SQUARES):
        """From the control, run a subprogram once at each requested cell."""
        p=self.ot
        if type(op) is int: op=[op]
        scan=p.call(self.cells,[(i,k) for i in which for k in op],name+'.cells',rest=[self.cells]*63)
        return p.call(self.head,[(1,scan)],name,rest=[self.cells])


    def pseudo(self,w):
        """Mark the source valid when the piece can reach the destination."""
        p=self.ot
        C=self.cells
        enemy = men('pnbqrte',1-w)
        target = cov(self.group('.'+enemy,source=self.dst))
        capture = cov(self.group(enemy,source=self.dst))
        vacant = cov(self.group('.',source=self.dst))
        empty = cov(self.group('.'))
        acts={}
        for k in ('normal','ep','two','short','long'):
            acts[k] = p.single({self.src[i,c]:v for (i,c,s),v in self.good.items()
                                if s==k and color(c)==w},'Legal geometry '+k)
        cases = []
        def emit(chars,dx,dy,check,kind='normal',allowed=None):
            who = self.group(men(chars,w),lambda i:fits(i,dx,dy) and (allowed is None or allowed(i)),self.src)
            if not who: return
            before,after = [],[]
            for off,group in check.items():
                line = before if off<0 else after
                line += [C]*(abs(off)-len(line))
                line[abs(off)-1] = group
            cases.append(rule(who,[acts[kind]],back=before,ahead=after))
        pawn = 1 if w else -1
        push = 8*pawn
        emit('P',0,pawn,{push:vacant})
        emit('P',0,pawn*2,{push:empty,push*2:vacant},'two',lambda i:i//8==(1 if w else 6))
        for side in (-1,1):
            emit('P',side,pawn,{push+side:capture})
            emit('P',side,pawn,{push+side:vacant,side:self.group(men('E',1-w))},'ep',lambda i:i//8==(4 if w else 3))
        for dx,dy in KNIGHTS:
            emit('N',dx,dy,{step(dx,dy):target})
        for dx,dy in DIRS:
            d=step(dx,dy)
            emit('KU',dx,dy,{d:target})
            rays='Q'+('B' if dx*dy else 'RT')
            for n in range(1,8):
                cs={j*d:empty for j in range(1,n)}
                cs[n*d]=target
                emit(rays,dx*n,dy*n,cs)
        off = 0 if w else 56
        emit('U',2,0,{1:empty,2:vacant,3:self.c0[off+7,men('T',w)]},'short')
        emit('U',-2,0,{-1:empty,-2:vacant,-3:empty,-4:self.c0[off,men('T',w)]},'long')
        return p.match(cases,'Piece movement '+str(w))

    def prepare(self,w):
        p=self.ot
        success = self.change(w,'ready','try')
        dk = p.single({v:self.kdst[k] for k,v in self.dst.items()},'Flag king arrival')
        v_head=self.pending[w]
        dst=cov(self.dst.values())
        hit=[]
        for king in (True,False):
            good=cov(v for (i,c,k),v in self.good.items() if color(c)==w and (c.upper() in 'KU')==king)
            for rev in (0,1):
                seq=[good,dst][::(-1 if rev else 1)]
                actions=[(2-rev,dk)] if king else []
                hit.append(rule(v_head,[*actions,success],rest=seq))
        # All ordinary cells are GDEF marks. Ignoring them makes the two
        # selected cells adjacent, regardless of their original distance.
        return p.match(hit,'Authorize proposed move',SKIP)

    def extras(self,w):
        p=self.ot
        cases=[]
        off = 0 if w else 56
        for i,v in self.special.items():
            if i//8!=off//8: continue
            pc=men('T',w) if i%8 in (0,7) else '.'
            delta=off+4-i
            trail=[self.cells]*(abs(delta)-1)+[self.good[off+4,men('U',w),'long' if delta>0 else 'short']]
            g=self.c0[i,pc]
            cases.append(rule(g,[p.single({g:v})],back=trail if delta<0 else (),ahead=trail if delta>0 else ()))
        epmark = p.single({self.c0[i,c]:v for (i,c),v in self.ep.items()},'Set aside captured pawn')
        victims=self.group(men('E',1-w))
        ep_src = [v for (i,c,k),v in self.good.items() if k=='ep' and color(c)==w]
        d = cov(self.group('.',source=self.dst))
        for side in (-1,1):
            delta=8 if w else -8
            # The double-step marker is unique. The target is one rank past it.
            ahead=[self.cells]*max(0,delta)
            back=[self.cells]*max(0,-delta)
            (ahead if w else back)[-1]=d
            ls=back if side<0 else ahead
            if not ls: ls.append(ep_src)
            else: ls[0]=ep_src
            cases.append(rule(victims,[epmark],back=back,ahead=ahead))
        return self.sweep(p.match(cases,'En passant and castling'), 'Auxiliary movement',
                          list(range(8))+list(range(24,40))+list(range(56,64)))


    def danger(self,w):
        """Find enemy attacks on the king after the proposed move.

        An origin and a removed EP pawn are empty. A target interrupts
        sliders and no longer attacks as the captured piece. During castling
        we also test the origin and the crossed square.
        """
        p=self.ot
        where = {v:i for (i,c),v in self.c0.items() if c in men('KU',w)}
        where.update({v:i for (i,c),v in self.kdst.items()})
        where.update({v:i for (i,c,k),v in self.good.items() if k in ('long','short') and color(c)==w})
        where.update({v:i for i,v in self.special.items() if i%8 in (3,5)})
        change = p.single(self.unsafe,'Unsafe king')
        empty = cov([*self.group('.'),*self.good.values(),*self.ep.values()])
        cases=[]
        def emit(chars,dx,dy,n=1):
            who = [v for v,i in where.items() if fits(i,dx*n,dy*n)]
            if not who: return
            d=step(dx,dy)
            path=[self.cells]*(abs(n*d)-1)+[self.group(men(chars,1-w))]
            for j in range(1,n): path[j*abs(d)-1]=empty
            cases.append(rule(who,[change],back=path if d<0 else (),ahead=path if d>0 else ()))
        for dx in (-1,1): emit('PE',dx,1 if w else -1)
        for dx,dy in KNIGHTS: emit('N',dx,dy)
        for dx,dy in DIRS:
            emit('KU',dx,dy)
            for n in range(1,8): emit('Q'+('B' if dx*dy else 'RT'),dx,dy,n)
        scan=self.target_king(p.match(cases,'Detect check'),w)
        partial=[self.control[m,w,'try'] for m in self.modes]
        veto=self.change(w,'try','error')
        danger=cov(self.unsafe.values())
        exposed=cov([*self.dst.values(),*self.kdst.values(),*self.good.values()])
        fail=p.match([rule(partial,[veto],ahead=[exposed]*n+[danger]) for n in range(3)],'King in check',SKIP)
        return scan,fail

    def commit(self,w):
        p=self.ot
        raw={}
        for (i,c),v in self.ep.items():
            raw[v]=self.c0[i,'.']
            raw[self.c0[i,c]]=self.c0[i,men('P',color(c))]
        for i,v in self.special.items():
            raw[v]=self.c0[i,'.' if i%8 in (0,7) else men('R',i<8)]
        # King safety can reject a trial after its rook / en passant
        # victim has been tagged. Leave those tags intact for rollback.
        heads=[self.control[m,w,'try'] for m in self.modes]
        patch=p.call(heads,[self.auxiliary(raw)],'Apply only after king safety')
        clear = p.single({v:self.fromhi[i] for (i,c,k),v in self.good.items()},'Leave square')
        arr = {}
        for pc in 'PNBRQKE':
            c=men(pc,w)
            tab = self.kdst if pc=='K' else self.dst
            if pc=='E':
                targets = {v:self.hi[i,c] for (i,old),v in tab.items() if (i,c) in self.hi}
            else:
                targets = {v:self.hi[i,c if (i,c) in self.hi else men('Q',w)] for (i,old),v in tab.items()}
            arr[pc] = p.single(targets,'Put '+c)
        go=self.change(w,'try','pass')
        cases=[]
        for pc in 'PNBRQKE':
            src = [v for (i,c,k),v in self.good.items() if color(c)==w and
                   ('E' if k=='two' else c.upper().translate(BASE))==pc]
            dst = cov(self.kdst.values() if pc=='K' else self.dst.values())
            for rev in (0,1):
                seq=[src,dst][::(-1 if rev else 1)]
                # All three are independent writes. Use increasing buffer
                # addresses for shapers that copy across a moving cursor.
                first,second = (arr[pc],clear) if rev else (clear,arr[pc])
                cases.append(rule(heads,[go,(1,first),(2,second)],rest=seq))
        commit=p.match(cases,'Commit move',SKIP)
        return patch,commit

    def promote(self,w):
        p=self.ot
        cs=[]
        for pr in ('n','r','b'):
            target=men(pr,w)
            promote=p.single({self.hi[i,men('Q',w)]:self.hi[i,target]
                              for i in SQUARES if i//8==(7 if w else 0)},'Promote to '+target)
            ts=[v for (i,j,k),v in self.move.items() if k==pr]
            # Only a just-promoted pawn has an arrival on the last rank.
            for i in range(56 if w else 0,64 if w else 8):
                cs.append(rule(self.hi[i,men('Q',w)],[promote],ahead=[self.cells]*(63-i)+[self.cur,ts]))
        return self.sweep(p.match(cs,'Promotion suffix'),'Choose promotion',range(56 if w else 0,64 if w else 8))

    def advance(self,w):
        p=self.ot
        discard=p.set(self.token,self.blank,'Discard completed token')
        read=p.liga({(self.cur,self.blank):self.cur},'Pop input')
        switch=self.change(w,'pass','ready',True)
        done=[self.control[m,w,'pass'] for m in self.modes]
        return p.call(done,[(2,discard),(1,read),switch],'Advance queue',rest=[self.cur,self.token],flags=SKIP)


    def display(self):
        p=self.ot
        g=self.f.g
        tiles={(i,c,'n'):g('tile.'+sqname(i)+'.'+('0' if c=='.' else c))
               for c in REAL for i in SQUARES}
        tiles.update({(i,'.','f'):g('left.'+sqname(i)+'.0') for i in SQUARES})
        tiles.update({(i,c,'t'):g('last.'+sqname(i)+'.'+c) for c in REAL[1:] for i in SQUARES})
        out={v:tiles[i,c.translate(BASE),'n'] for (i,c),v in self.c0.items()}
        out.update({v:tiles[i,'.','f'] for i,v in self.fromhi.items()})
        out.update({v:tiles[i,c.translate(BASE),'t'] for (i,c),v in self.hi.items()})
        p.run(p.single(out,'Draw 64 squares'))
        messages={'error':'ILLEGAL MOVE','stop':'GAME OVER','mate':'CHECKMATE','draw':'STALEMATE',
                  'dead':'DRAW','limit':'MOVE LIMIT','format':'CHECK INPUT'}
        labels={v:messages.get(phase,('CHECK' if m=='v' else 'WHITE IN CHECK' if w else 'BLACK IN CHECK')
                 if phase=='check' else 'YOUR MOVE' if m=='v' else 'WHITE TO PLAY' if w else 'BLACK TO PLAY')
                for (m,w,phase),v in self.control.items()}
        labels.update(getattr(self,'labelmap',{}))
        self.f.draw_board(tiles,labels,self.cur)
