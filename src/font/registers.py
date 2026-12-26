"""A register address is implicit in the selected glyph. Pack independent
single substitutions into a union. The caller declares a register file.
No entry point may issue a write to a different register from its own.
This is an optional layout optimization, verified against separate tables.
"""
from collections import defaultdict
from struct import unpack_from,pack_into
from font.layout import positions
from font.opentype import singles
def scopes(b,e):
    lanes=[e.score.values(),e.credit.values(),[e.nofrom,*e.fr],[e.noto,*e.to],e.last,
        e.worst.values(),e.capture.values()]
    if hasattr(e,'extra_regs'):
        lanes.extend(v.values() for v in e.extra_regs)
    if hasattr(b,'orig'):
        lanes.extend([b.orig,b.end])
    # The compact tactical player keeps one directional register,
    # one square address, and temporary records for sorted alternatives.
    # These tables are always reached at their own fixed tape address.
    if hasattr(e,'hunt'):lanes.append(e.hunt.values())
    if hasattr(e,'known'):lanes.append(e.known.values())
    if hasattr(e,'lanes'):
        lanes.append(e.lanes[3])
        lanes.extend(v for k,v in e.lanes.items() if k>=e.a0)
    return lanes
def pack(p,lanes,ops):
    forms={}
    for n,items in enumerate(lanes):
        for g in items:
            assert g not in forms,(g,n,forms.get(g))
            forms[g]=n
    piles=defaultdict(list)
    for i,op in enumerate(p.ops):
        kind,parts,flags=op
        if i in p.active or kind!=1 or flags or op not in ops:continue
        mapping=ops[op]
        cls=forms.get(next(iter(mapping)))
        if cls is None:continue
        if any(forms.get(g)!=cls or forms.get(v)!=cls for g,v in mapping.items()):continue
        piles[cls].append((i,mapping))
    groups=defaultdict(list)
    for k,l in piles.items():
        for j,op in enumerate(l):
            groups[j].append(op)
    assigns={}
    for group in groups.values():
        if len(group)<2:continue
        new={}
        # Alignment is arbitrary. Distinct assigned registers have disjoint domains.
        index=group[0][0]
        for i,m in group:
            new.update(m)
            if i!=index:assigns[i]=index
        p.ops[index]=1,tuple(singles(new)),0
        p.names[index]='Packed register writes'
    print('Disjoint registers',dict((k,len(l)) for k,l in piles.items()),'saving',len(assigns))
    change={}
    def retarget(t,v):
        if t not in (5,6):return v
        key=(t,v)
        if key not in change:
            raw=bytearray(v)
            for i in set(positions(t,v)):
                a=unpack_from('>H',v,i)[0]
                if a in assigns:pack_into('>H',raw,i,assigns[a])
            change[key]=bytes(raw)
        return change[key]
    p.ops=[(t,tuple(retarget(t,b) for b in a),flags)for t,a,flags in p.ops]
