"""Eliminate unreachable lookup bodies before assigning physical offsets.

Only GSUB 5 and 6 contain child lookup indices. The reachable graph starts
with the indices scheduled by the feature. Other tables contain glyphs,
classes and byte offsets, none of which changes in this pass.
"""
from struct import unpack_from,pack_into

def positions(kind,body):
    def uint(i):
        return unpack_from('>H',body,i)[0]
    def seek(i):
        return i+2+uint(i)*2
    def records(i,count):
        yield from range(i+2,i+4*count,4)
    def array(head,field):
        for i in range(head+field+2,head+field+2+2*uint(head+field),2):
            if uint(i):
                yield head+uint(i)
    fmt=uint(0)
    if kind==5:
        if fmt==3:
            yield from records(6+2*uint(2),uint(4))
        elif fmt==1:
            for start in array(0,4):
                for rule in array(start,0):
                    yield from records(rule+2+2*uint(rule),uint(rule+2))
        else:raise ValueError((kind,fmt))
    elif kind==6:
        if fmt==3:
            count=seek(seek(seek(2)))
            yield from records(count+2,uint(count))
        elif fmt==2:
            for start in array(0,10):
                for rule in array(start,0):
                    count=seek(seek(seek(rule))-2)
                    yield from records(count+2,uint(count))
        else:raise ValueError((kind,fmt))

def discard_unused(p):
    wanted=set()
    index={}
    todo=p.active[:]
    while todo:
        i=todo.pop()
        if i in wanted:continue
        wanted.add(i)
        kind,parts,_=p.ops[i]
        if kind not in (5,6):continue
        for blob in parts:
            if (kind,blob) in index:continue
            items=[(pos,unpack_from('>H',blob,pos)[0]) for pos in set(positions(kind,blob))]
            index[kind,blob]=items
            todo.extend(value for pos,value in items)
    if len(wanted)==len(p.ops):return 0
    order=sorted(wanted)
    remap={v:i for i,v in enumerate(order)}
    written={}
    def change(kind,blob):
        key=(kind,blob)
        if not index.get(key):return blob
        if key not in written:
            q=bytearray(blob)
            for j,n in index[key]:pack_into('>H',q,j,remap[n])
            written[key]=bytes(q)
        return written[key]
    p.active=[remap[v] for v in p.active]
    out=[]
    for i in order:
        kind,parts,flag=p.ops[i]
        out.append((kind,tuple(change(kind,b) for b in parts),flag))
    p.names=[p.names[i] for i in order]
    before=len(p.ops)
    p.ops=out
    p.uses={}
    for i,op in enumerate(out):p.uses.setdefault(op,i)
    return before-len(out)
