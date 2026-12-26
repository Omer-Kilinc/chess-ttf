"""Detect a White promotion that Black cannot take back on the next move."""

from rules.board import DIRS, KNIGHTS, fits, step
from font.opentype import cov, rule
from rules.replies import around


class PromotionGuard:
    """Mixin for a CheckWatch-compatible Guard player.

    Trial captures, source vacancies, promoted queens and a king changing
    squares all matter. Inspect White pawns only on the seventh rank. The
    detector charges a material risk only if the landing square has no
    Black defender after lifting the pawn.
    """

    promotion_cost = 80

    def threats(self):
        return self.p.call(
            self.normal,
            [super().threats(), self.guard_promotion()],
            "Material, checks and promotions",
        )

    def guard_promotion(self):
        b, p, f = self.b, self.p, self.f
        ranks = range(48, 56)
        pawns = {i: b.c0[i, "P"] for i in ranks}
        lifted = {v: f.g("promote." + str(i)) for i, v in pawns.items()}
        for g in lifted.values():
            p.gdef[g] = 3
        lift = p.single(lifted)
        lower = p.single({v: g for g, v in lifted.items()})
        cells = cov(range(min(b.c0.values()), len(f.names)))
        # The vacated pawn square can expose a rook on the same file or
        # a bishop on a diagonal through the promotion capture.
        clear = cov([*b.group("."), *self.active_s, *self.ep_blank.values(), *lifted.values()])
        vacancy = {g: i for (i, c), g in b.c0.items() if c == "." and i >= 56}
        vacancy.update({g: i for g, (i, c) in self.active_s.items() if i >= 56})
        capture = {g: i for (i, c), g in b.c0.items() if c in "pnbrqt" and i >= 56}
        movers = {}
        for (piece, old), g in self.shadow.items():
            i = self.active_d[old][0]
            movers[g] = "q" if piece == "p" and i < 8 else piece
            if piece != "k" and i >= 56:
                capture[g] = i
        address = {**vacancy, **capture}
        # Black pawns can never hit the eighth rank. The other four kinds
        # of attacks short-circuit before the square is priced.
        covered = p.single({g: g for g in address})
        tests = []
        for kinds, vectors, limit in (
            ("n", KNIGHTS, 1),
            ("ku", DIRS, 1),
            ("bq", DIRS[4:], 7),
            ("rtq", DIRS[:4], 7),
        ):
            attackers = cov([*b.group(kinds), *(g for g, c in movers.items() if c in kinds)])
            for x, y in vectors:
                d = step(x, y)
                for n in range(1, limit + 1):
                    at = [g for g, i in address.items() if fits(i, n * x, n * y)]
                    if not at:
                        break
                    path = {j * d: clear for j in range(1, n)}
                    path[n * d] = attackers
                    tests.append(around(cells, at, path, [covered]))
        # At most one mark has the selected board address. The price goes
        # to the same maximum-reply register as a loose major piece.
        for i in range(56, 64):
            address_i = [g for g, k in address.items() if k == i]
            cost = self.charge_reply(self.promotion_cost, address_i, p.markfilter(address_i))
            tests.append(rule(address_i, [cost]))
        inspect = p.match(tests, "Can Black take the promotion piece?")
        push = p.call(vacancy, [inspect], "Advance to the eighth")
        take = p.call(capture, [inspect], "Promotion capture")
        steps = []
        for i, g in pawns.items():
            targets = [(8, push), *((8 + x, take) for x in (-1, 1) if fits(i, x, 1))]
            trial = p.call(
                g,
                [lift, *targets, lower],
                "White can promote on " + str(i + 8),
                rest=[cells] * max(d for d, _ in targets),
            )
            steps.append(self.ind(i, trial))
        scan = self.absolute(steps, "White promotion threats")
        return p.match(
            rule(self.normal, [scan], ahead=[pawns.values()]),
            "White pawn on seventh",
            p.markfilter(pawns.values()),
        )
