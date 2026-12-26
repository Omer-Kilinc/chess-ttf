"""OpenType linker. All offsets except extensions are 16 bit."""
from __future__ import annotations
from collections import defaultdict
from functools import lru_cache
from itertools import chain
from struct import pack

def H(*v):
    return pack(f'>{len(v)}H', *v)
def I(n):
    return pack('>I', n)
def counted(vals):
    return H(len(vals), *vals)

def offsets(blobs, offset):
    """Intern equal blobs. None is the null offset."""
    loc = {None: 0}
    nos, put = [], []
    for b in blobs:
        if b not in loc:
            if offset > 65535:
                raise OverflowError(f'Offset16 overflow: {offset}')
            loc[b] = offset
            put.append(b)
            offset += len(b)
        nos.append(loc[b])
    return H(*nos), b''.join(put)

def packed(blobs, base=0):
    idx, raw = offsets(blobs, base + 2 + 2 * len(blobs))
    return H(len(blobs)) + idx + raw

def runs(seq):
    start = end = seq[0]
    j = 0
    for n in seq[1:]:
        if n != end+1:
            yield start, end, j
            j += end+1-start
            start = n
        end = n
    yield start, end, j

@lru_cache(3000)
def _coverage(seq):
    assert seq and len(seq) <= 65535
    r = list(runs(seq))
    if 3*len(r) < len(seq):
        return H(2,len(r), *chain.from_iterable(r))
    return H(1, len(seq), *seq)

def cov(g):
    if type(g) is int: return H(1,1,g)
    if type(g) is bytes: return g
    if type(g) is range and g.step == 1 and g:
        return H(2,1,g.start,g.stop-1,0)
    return _coverage(tuple(sorted(set(g))))

def classdef(data):
    sr = sorted((g,c) for g,c in data.items() if c)
    if not sr: return H(2,0)
    r = []
    for g,c in sr:
        if r and r[-1][1] == g-1 and r[-1][2] == c:
            r[-1][1] = g
        else:
            r.append([g,g,c])
    length = sr[-1][0] - sr[0][0] + 1
    if length+1 <= 3*len(r):
        return H(1,sr[0][0],length,*(data.get(i,0) for i in range(sr[0][0],sr[-1][0]+1)))
    return H(2,len(r), *chain.from_iterable(r))

def cgroups(groups):
    """Mutually exclusive glyph classes. Class zero is the complement."""
    d = {}
    for i, group in enumerate(groups,1):
        for g in ([group] if isinstance(group,int) else group):
            assert g not in d, (i,g,d[g])
            d[g] = i
    return d

def singles(d):
    items = sorted(d.items())
    assert items
    if len(set(v-k for k,v in items)) == 1:
        delta = items[0][1] - items[0][0]
        if -32768 <= delta < 32768:
            yield H(1,6,delta & 65535) + cov(d)
            return
    for off in range(0,len(items),30000):
        a,b = zip(*items[off:off+30000])
        yield H(2,6+len(b)*2,len(b),*b) + cov(a)

def split_pack(items, encode):
    """Split disjoint rule sets without guessing their final byte sizes."""
    try: raw = encode(items)
    except OverflowError:
        if len(items) < 2: raise
        m = len(items)//2
        yield from split_pack(items[:m],encode)
        yield from split_pack(items[m:],encode)
    else: yield raw

def by_first(blobs):
    coverage,data = zip(*blobs)
    header = 6 + 2*len(data)
    if header >= 65536: raise OverflowError
    idx,body = offsets([cov(coverage),*data], header)
    return H(1)+idx[:2]+H(len(data))+idx[2:]+body

def ligatures(d):
    store = defaultdict(list)
    for parts,out in d.items():
        assert 2 <= len(parts) <= 64
        store[parts[0]].append((parts[1:],out))
    entries = []
    for first,cases in sorted(store.items()):
        cases.sort(key=lambda p:-len(p[0]))
        bucket, size = [], 2
        for rest,out in cases:
            rule = H(out,len(rest)+1,*rest)
            if size+len(rule)+2 >= 65000:
                if entries:
                    yield from split_pack(entries,by_first)
                    entries = []
                yield by_first([(first,packed(bucket))])
                bucket,size = [],2
            bucket.append(rule)
            size += len(rule)+2
        entries.append((first,packed(bucket)))
    if entries: yield from split_pack(entries,by_first)

def multiples(d):
    assert all(seq for seq in d.values()), 'OpenType requires nonempty sequences'
    yield from split_pack([(g,counted(seq)) for g,seq in sorted(d.items())],by_first)

def records(actions):
    return b''.join(H(0,act) if isinstance(act,int) else H(*act) for act in actions)

def ctx(ins, actions):
    assert 0 < len(ins) <= 64
    rr = records(actions)
    idx,raw = offsets(map(cov,ins),6+len(rr)+2*len(ins))
    return H(3,len(ins),len(rr)//4)+idx+rr+raw

def rule(g, actions, *, back=(), ahead=(), rest=()):
    """GSUB 6.3. Back is in nearest-first order."""
    assert len(rest)<64
    rr = records(actions)
    n = len(back)+1+len(rest)+len(ahead)
    idx,raw = offsets(map(cov,chain(back,[g],rest,ahead)),10+2*n+len(rr))
    b = len(back)*2
    a = b+2*(1+len(rest))
    return (H(3,len(back))+idx[:b]+H(1+len(rest))+idx[b:a]+
            H(len(ahead))+idx[a:]+H(len(rr)//4)+rr+raw)

def class_rules(ins, cases, *, back=None, ahead=None, coverage=None):
    """GSUB 6.2. A case is (input class, backtrack, rest, lookahead, actions)."""
    buckets = defaultdict(list)
    for c,b,remain,a,act in cases:
        assert len(remain)<64
        rr = records(act)
        blob = counted(b)+H(len(remain)+1,*remain)+counted(a)+H(len(rr)//4)+rr
        buckets[c].append(blob)
    n = max([0,*ins.values(),*buckets.keys()])+1
    if coverage is None: coverage = [g for g,c in ins.items() if c in buckets]
    defs = [cov(coverage),classdef(back or {}),classdef(ins),classdef(ahead or {})]
    sets = [packed(buckets[i]) if i in buckets else None for i in range(n)]
    head,body = offsets([*defs,*sets],12+2*n)
    return H(2)+head[:8]+H(n)+head[8:]+body

def by_glyph(cases):
    """GSUB 5.1. Compact switch for a known first glyph."""
    buckets = defaultdict(list)
    for first,remain,act in cases:
        rr = records(act)
        buckets[first].append(H(1+len(remain),len(rr)//4,*remain)+rr)
    return list(split_pack([(g,packed(v)) for g,v in sorted(buckets.items())],by_first))


class Program:
    def __init__(self):
        self.ops = []
        self.names = []
        self.uses = {}
        self.active = []
        self.marksets = []
        self.gdef = {}
        self.registers = None
        self.small = {}

    def put(self, kind, subs, name='', flags=0):
        if type(subs) is bytes: subs = (subs,)
        code = kind,tuple(subs),flags
        assert code[1], name
        if code not in self.uses:
            self.uses[code] = len(self.ops)
            self.ops.append(code)
            self.names.append(name or f'L{len(self.names)}')
        return self.uses[code]

    def run(self, *steps):
        """Keep feature indices increasing, even when the code repeats."""
        for op in steps:
            if not self.active or op > self.active[-1]: self.active.append(op)
            else:
                self.active.append(len(self.ops))
                self.ops.append(self.ops[op])
                self.names.append(self.names[op])

    def single(self,d,name=''):
        n=self.put(1,singles(d),name)
        if self.registers is not None and len(d)<800:
            self.small[self.ops[n]]=dict(d)
        return n
    def set(self,glyphs,value,name=''): return self.single(dict.fromkeys(glyphs,value),name)
    def multi(self,d,name=''): return self.put(2,multiples(d),name)
    def liga(self,d,name=''): return self.put(4,ligatures(d),name)
    def call(self,g,actions,name='',rest=(),flags=0):
        return self.put(5,ctx([g,*rest],actions),name,flags)
    def match(self,rules,name='',flags=0): return self.put(6,rules,name,flags)
    def switch(self,cases,name=''): return self.put(5,by_glyph(cases),name)
    def markfilter(self,gids):
        data = cov(gids)
        if data not in self.marksets: self.marksets.append(data)
        return 0x10 | (self.marksets.index(data)<<16)

    def gdef_table(self):
        cdef = classdef(self.gdef)
        if self.marksets:
            p = 4+4*len(self.marksets)
            offs = []
            for s in self.marksets:
                offs.append(I(p))
                p += len(s)
            md = H(1,len(offs))+b''.join(offs)+b''.join(self.marksets)
            return H(1,2,14,0,0,0,14+len(cdef))+cdef+md
        return H(1,0,12,0,0,0)+cdef

    def link(self, tag=b'rlig', verbose=True):
        """Resolve Offset16 headers and Offset32 extension payloads."""
        from font.layout import discard_unused
        if self.registers:
            from font.registers import pack
            pack(self,self.registers,self.small)
        removed=discard_unused(self)
        if removed and verbose:print(f"Removed {removed} dead lookups")
        # Both scripts deliberately use the same default language system.
        script = H(2)+b'DFLT'+H(14)+b'latn'+H(14)+H(4,0,0,0xffff,1,0)
        feature = H(1)+tag+H(8,0)+counted(self.active)
        gsub = H(1,0,10,10+len(script),10+len(script)+len(feature))+script+feature
        # The LookupList can address 64 KiB of headers. Each header can in
        # turn address another 64 KiB of extension records, measured from
        # its own position. Schedule a short prefix of extension records
        # between headers when the final records would be too far away.
        codes = sorted(self.uses, key=lambda e:len(e[1]))
        n = sum(len(op[1]) for op in self.ops)
        start=2+2*len(self.ops)
        def plan(split):
            loc={}
            pos=start
            banks=[]
            for group in (codes[:split],codes[split:]):
                tags={}
                for code in group:
                    t,body,flag=code
                    loc[code]=pos
                    pos+=6+2*len(body)+2*bool(flag&16)
                    for b in body:tags[t,b]=None
                for k in tags:
                    tags[k]=pos
                    pos+=8
                banks.append((group,tags))
            reach=max(exts[t,b]-loc[t,body,f] for group,exts in banks
                      for t,body,f in group for b in body)
            return pos,loc,banks,reach
        split=0
        pos,loc,banks,reach=plan(split)
        while reach>65535 and split+1<len(codes):
            # The prefix normally consists almost entirely of singletons.
            # Move enough stubs into it to shorten the second group.
            split+=max(1,(reach-65535+7)//8)
            if split>=len(codes):break
            pos,loc,banks,reach=plan(split)
            if max(loc.values())>65535:break
        largest=max(loc.values())
        unique=dict.fromkeys(k for group,exts in banks for k in exts)
        if verbose:
            print(f'GSUB {len(self.ops)} indices, {len(self.active)} passes, {len(codes)} bodies, '
                  f'{n} subtables ({len(unique)} unique), offsets {largest}/{reach}, '
                  f'{pos+len(gsub)+sum(len(b) for t,b in unique):,} bytes, split {split}')
        if largest>65535 or reach>65535:
            raise OverflowError((largest,reach))
        if n>=16384:raise OverflowError(f'Logical subtable total {n} exceeds HarfBuzz budget')
        ll=bytearray(counted([loc[c] for c in self.ops]))
        data=[]
        for group,exts in banks:
            for t,body,flag in group:
                assert len(ll)==loc[t,body,flag]
                ll+=H(7,flag&65535,len(body),*(exts[t,b]-len(ll) for b in body))
                if flag&16:ll+=H(flag>>16)
            for (t,b),ex in exts.items():
                assert len(ll)==ex
                if unique[t,b] is None:
                    unique[t,b]=pos
                    data.append(b)
                    pos+=len(b)
                ll+=H(1,t)+I(unique[t,b]-ex)
        return gsub+bytes(ll)+b''.join(data)
