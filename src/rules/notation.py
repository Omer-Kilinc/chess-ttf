"""Interpret one uninterrupted ASCII word and report malformed suffixes."""
import string
from font.opentype import rule
from rules.board import SKIP

class Notation:
    def __init__(self,b):
        self.b=b
        p,f=b.ot,b.f
        for key in 'ost':
            b.letter[key]=f.g('key.'+key,char=key+key.upper())
        other=''.join(c for c in string.ascii_letters+string.digits if ord(c) not in f.cmap)
        self.bad=f.g('mistype',char=other)
        starts=[b.letter[m] for m in b.modes]
        alpha=[*b.letter.values(),b.auto,self.bad]
        k=b.letter
        aliases={'chess':'v','board':'p'}
        p.run(p.liga({tuple(k[c] for c in word):k[mode] for word,mode in aliases.items()},
                     'Optional full-word start'))
        # A bare file at the start of a run defaults to play against Black.
        # A contextual ignore rule protects later files in both modes.
        files=[k[v] for v in 'abcdefgh']
        launch=p.multi({g:[k['v'],g] for g in files})
        p.run(p.match([rule(files,[],back=[alpha]),rule(files,[launch])],'Start with a move'))
        # e2toe4 is a continuous Latin run. Collapse "to" before the
        # square ligatures, leaving the exact characters in the document.
        digits=[k[v] for v in '12345678']
        p.run(p.liga({(d,k['t'],k['o']):d for d in digits},'Optional to'))
        partial=p.liga({(d,k['t']):d for d in digits})
        p.run(p.match([rule(digits,[],ahead=[k['t'],alpha]),
                       rule(digits,[partial],rest=[k['t']])],'Unfinished to'))
        p.run(p.match(rule(starts,[p.set(starts,self.bad)],back=[alpha]),'Require one initial mode'))

    def validate(self,request):
        # At the first unmatched token the only valid starts are a file,
        # a file/rank pair, or a pair and a file.
        b=self.b
        p=b.ot
        pending=[*b.pending[0],*b.pending[1]]
        files=[b.letter[c] for c in 'abcdefgh']
        pairs=list(b.sq.values())
        invalid=[self.bad,request,*[g for c,g in b.letter.items() if g not in files]]
        any_key=[*invalid,*files,*pairs,*b.token]
        typo=p.single({b.control[m,w,'ready']:b.control[m,w,'format']
              for m in b.modes for w in (0,1)})
        tests=[rule(pending,[typo],ahead=[b.cur,*q]) for q in
               ([invalid],[files,any_key],[pairs,[*invalid,*pairs,*b.token]],[pairs,files,any_key])]
        p.run(p.match(tests,'Check unfinished input',SKIP))

    def feedback(self,first,second):
        b,p=self.b,self.b.ot
        mode=[v for (m,w,ph),v in b.control.items() if ph in ('error','limit')]
        read=p.multi({g:[first[i],second[j]] for (i,j,pr),g in b.move.items()},'Show rejected coordinates')
        p.run(p.call(mode,[(2,read)],'Rejected move in entry field',rest=[b.cur,b.token],flags=SKIP))
