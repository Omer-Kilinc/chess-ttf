"""Discourage repeating a quiet Black action from two Black turns ago.

Place EndgameJournal before the existing player. The recommended reader
uses the existing History records in place and needs no new glyphs,
registers or feature passes.
An explicit move, a book move and a computed reply all leave the same
records. Exact table actions bypass ordinary evaluation.

The journal stores (role, from, to) just before the live control for each
completed ply. The move to compare is four records back. A mark filter
reads only origins or only destinations, plus the candidate. The compact
reader compares rank and file independently and accepts any intervening
squares. The earlier reader enumerates three intervening digits per rule.
"""

from functools import lru_cache
from rules.board import SQUARES
from font.opentype import rule


class Journal:
    cycle_penalty = 6
    cycle_radix = 4
    cycle_white_return = False
    cycle_margin = None

    def details(self, pc, ep=False):
        actions = super().details(pc, ep)
        if pc in "nbrqk":
            actions.append(self.cycle_test())
        return actions


class CompactJournal(Journal):
    """Use rank and file coverages to skip the intervening records.

    Format 3 chained contexts accept a distinct coverage for each position.
    Each of four lookups compares one axis of an address. The eight rules
    per lookup replace the explicit triples of intervening digits.
    """

    cycle_scope = ""

    @lru_cache(None)
    def cycle_test(self):
        from font.opentype import cov

        def bands(mapping, stride):
            return [
                cov([g for g, sq in mapping.items() if (sq // stride) % 8 == i]) for i in range(8)
            ]

        b, p = self.b, self.p
        src = {v: i for v, (i, c) in self.active_s.items()}
        dst = {v: i for v, (i, c) in self.active_d.items() if c == "."}
        sf = p.markfilter([*src, *b.orig])
        df = p.markfilter([*dst, *b.end, *b.group(self.cycle_scope)])
        op = self.add(-self.cycle_penalty)
        if self.cycle_margin is not None:
            op = self.cycle_material(op)
        previous = dict(zip(b.orig, SQUARES))
        for stride in (1, 8):
            rules = []
            for now, old in zip(bands(src, stride), bands(previous, stride)):
                rules.append(
                    rule(self.scores, [op], back=[self.cursors, now, self.ctrl, *[b.orig] * 3, old])
                )
            op = p.match(rules, "Compare journal origin", sf)
        # The quiet destination sits between the control and cursor.
        # When the filter includes protected White piece types, a man of
        # that type anywhere on the board interrupts this adjacency.
        previous = dict(zip(b.end, SQUARES))
        for stride in (1, 8):
            rules = []
            for now, old in zip(bands(dst, stride), bands(previous, stride)):
                test = [self.ctrl, *[b.end] * 3, old]
                if stride == 1:
                    item = rule(now, [(2, op)], back=test, rest=[self.cursors, self.scores])
                else:
                    item = rule(now, [op], back=test)
                rules.append(item)
            op = p.match(rules, "Compare journal destination", df)
        return op


class EndgameJournal(CompactJournal):
    """Prefer a new line only against a bare White king or king and pawns."""

    cycle_scope = "NBRQT"
