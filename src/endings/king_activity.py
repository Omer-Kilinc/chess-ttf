"""Coordinate the king and major pieces against White's most advanced pawn."""

from functools import lru_cache
from rules.board import BASE, SKIP
from font.opentype import class_rules, rule


class Activity:
    """Relevant only against a White king with one or more pawns."""

    approach = 8
    blockade = 12
    sideways = 5
    scope = "NBRQ"

    def __init__(self, b, *args, **kwargs):
        super().__init__(b, *args, **kwargs)
        # A zero-length move is not an executable action. Reuse these
        # spare letters in the recapture slot to record a runner instead.
        self.runner = {i: b.move[i, i, ""] for i in range(8, 56)}
        self.last.extend(self.runner.values())

    def compile(self):
        main = super().compile()
        b, p = self.b, self.p
        extended = {g: (i, c.translate(BASE)) for tab in (b.c0, b.hi) for (i, c), g in tab.items()}
        wait = [g for g, (_, c) in extended.items() if c in self.scope]
        pawns = {g: i + 1 for g, (i, c) in extended.items() if c == "P"}
        idle = self.last[64]
        seg = [b.move[i, i, ""] for i in range(64)]
        seed = p.single({idle: seg[0]})
        bits = {d: p.single(dict(zip(seg[:d], seg[d : 2 * d]))) for d in (1 << k for k in range(6))}
        cases = [
            (0, [0] * 5 + [i + 1], (), (), [seed, *(op for d, op in bits.items() if d & i)])
            for i in self.runner
        ]
        tag = p.match(
            class_rules({}, cases, back=pawns, coverage=idle),
            "Track the most advanced White pawn",
            p.markfilter(pawns),
        )
        remember = p.call(
            self.normal,
            [(6, tag)],
            "Keep runner file and rank",
            rest=[b.cur, self.score[0], self.none, self.nofrom, self.noto, idle],
            flags=SKIP,
        )
        before = p.match(
            rule(self.normal, [remember], ahead=[b.cur]), "White has only pawns", p.markfilter(wait)
        )
        return p.call(self.normal, [before, main], "Plan an endgame")

    def details(self, pc, ep=False):
        steps = super().details(pc, ep)
        if pc == "k" and self.approach:
            steps.extend([self.close_in(False), self.close_in(True)])
        if pc in "qr" and self.blockade:
            steps.append(self.alignment(False, self.blockade))
            if self.sideways:
                steps.append(self.alignment(True, self.sideways))
        return steps

    @lru_cache(None)
    def close_in(self, rank):
        """Prefer king moves reducing distance to the square ahead."""
        p = self.p

        def axis(i):
            return i // 8 if rank else i % 8

        where = {g: axis(i) + 1 for i, g in self.runner.items()}
        kings = {v: axis(i) + 1 for v, (i, c) in self.active_s.items() if c in "ku"}
        dst = {v: axis(i) + 1 for v, (i, c) in self.active_d.items() if self.status[v][2] == "k"}
        rules = []
        for start in range(8):
            for target in [start - 1, start + 1]:
                if not 0 <= target < 8:
                    continue
                for pawn in range(1, 7) if rank else range(8):
                    goal = pawn + int(rank)
                    delta = self.approach * (abs(start - goal) - abs(target - goal))
                    bonus = self.add(delta)
                    if not rank or target > start:
                        rules.append(
                            (target + 1, [start + 1], [0, 0], [0, 0, 0, pawn + 1], [(2, bonus)])
                        )
                    if not rank or target < start:
                        rules.append(
                            (target + 1, (), [start + 1, 0, 0], [0, 0, 0, pawn + 1], [(3, bonus)])
                        )
        return p.match(
            class_rules({**kings, **dst}, rules, back=kings, ahead=where, coverage=dst),
            "Bring the king to the runner",
            self.sdf,
        )

    @lru_cache(None)
    def alignment(self, rank, amount):
        p = self.p

        def axis(i):
            return i // 8 if rank else i % 8

        where = {g: axis(i) + 1 for i, g in self.runner.items()}
        dst = {v: axis(i) + 1 for v, (i, c) in self.active_d.items() if self.status[v][2] == "d"}
        bonus = self.add(amount)
        cases = [(i, (), [0, 0], [0, 0, 0, i], [(2, bonus)]) for i in sorted(set(where.values()))]
        return p.match(class_rules(dst, cases, ahead=where), "Pressure the advanced pawn", self.df)
