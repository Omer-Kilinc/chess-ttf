"""Build Chess.ttf."""
from __future__ import annotations
import argparse
import gzip
from pathlib import Path
from font.face import Face,named
from player.search_budget import Rated
from rules.hints import Assistance
from rules.notation import Notation
from player.opponent import Fighter
from font.registers import scopes
from font.opentype import rule
from font.opening_book import add_book
from rules.replies import Replies

HERE=Path(__file__).resolve().parent
TURNS=128

def graph(path,tokens,board):
    """Read the build-time graph. Font playback never accesses this file."""
    def code(t):
        return board.move[named(t[:2]),named(t[2:4]),t[4:]]
    rows=[]
    with gzip.open(path,'rt',encoding='ascii') as f:
        for line in f:
            row=[]
            for e in line.split():
                w,b,n=e.split(',')
                row.append((tokens[code(w)],code(b),int(n)))
            rows.append(row)
    return rows

def inputs(b):
    p=b.ot
    # In v mode, mark all complete input tokens as White requests. The
    # transducer converts its hits back to pairs of ordinary moves. Every
    # remaining request expands to a move followed by an engine invocation.
    inputs={g:b.f.g('request.'+str(g)) for g in b.token}
    mark=p.single(inputs)
    p.run(p.match(rule(b.token,[mark],back=[[b.letter['v'],*inputs.values()]]),'Follow v'))
    data=graph(HERE/'data'/'openings.gz',inputs,b)
    covered={v:t for t,v in inputs.items()}
    packed=add_book(b.f,data,anchor=b.letter['v'],turns=40,white_output=covered)
    print('Opening book',packed.transitions,'edges')
    p.run(p.multi({h:[t,b.auto] for t,h in inputs.items()},'General replies'))

def build(output):
    f=Face(False)
    f.program.registers=[]
    f.enable_color=True
    b=Rated(f,modes='pv')
    p=f.program
    for c in 'zZ':f.cmap[ord(c)]=f.names[b.auto]
    grammar=Notation(b)
    b.tokenize()
    inputs(b)
    b.expand()
    b.hints=Assistance(b)
    opponent=Fighter(b)
    ai=opponent.compile()
    probe=getattr(opponent,'probe',None) or Replies(b)
    ai=probe.before_search(ai,opponent.score[0])
    b.reply_probe=probe
    ply=p.match([b.turn(w) for w in (1,0)],'One ply')
    # The AI branch fires only when a think marker follows the board.
    both=[*b.pending[1],*b.pending[0]]
    b.process(ai,ply,both,TURNS,opponent.score[0])
    over=p.single({h:b.control[m,w,'limit'] for (m,w,ph),h in b.control.items() if ph=='ready'})
    p.run(p.match(rule(both,[over],ahead=[b.cells]*64+[b.cur,b.token]),'Reached limit'))
    grammar.validate(opponent.score[0])
    probe.adjudicate()
    b.claims(TURNS)
    entries=f.pending_input(b)
    b.hints.compile(entries)
    grammar.feedback(entries,f.second)
    b.display()
    if len(f.names)<getattr(f,'required_book_size',0):
        raise ValueError("The book requires more temporary glyphs.")
    p.registers=scopes(b,opponent)
    f.save(output)

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('-o','--output',type=Path,default=HERE.parent/'Chess.ttf')
    build(ap.parse_args().output)
