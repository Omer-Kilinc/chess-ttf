"""Optional correction for lone-rook endings retaining castling rights.

After ordinary table selection, the last register is already a move. Three
small position classes recognize exactly those layouts in which the
no-castling policy is suboptimal. One single substitution corrects all nine
distinct original moves. The independent rights_test.py regenerates these
exceptions from legal continuations.
"""

from font.opentype import class_rules


class CastlingRights:
    def compile(self):
        main = super().compile()
        return self.p.call(self.normal, [main, self.rook_endings()], "Allow final castling right")

    def rook_endings(self):
        b, p = self.b, self.p

        def move(i, j):
            return b.move[i, j, ""]

        corrections = {
            move(60, 51): move(60, 58),
            move(56, 59): move(60, 58),
            move(63, 61): move(60, 62),
        }
        # In six defensive positions, step to the d-file to deny an
        # accelerated White finish after queenside castling.
        defenders = []
        for rank in (5, 6, 7):
            for file in (2, 3):
                src = rank * 8 + file
                defenders.append(src)
                to = (rank - 1) * 8 + 2
                corrections[move(src, to)] = move(src, to + 1)
        repair = p.single(corrections, "Castling-sensitive endgame reply")
        ids = {b.cur: 9, **dict.fromkeys(corrections, 10)}
        men = []
        for cells in (b.c0, b.hi):
            for (i, c), gid in cells.items():
                if c == ".":
                    continue
                men.append(gid)
                if c == "K" and i in (10, 18, 26):
                    ids[gid] = 1
                elif c == "K" and i in (6, 14, 22, 30):
                    ids[gid] = 2
                elif c == "t" and i == 56:
                    ids[gid] = 3
                elif c == "u" and i == 60:
                    ids[gid] = 4
                elif c == "t" and i == 63:
                    ids[gid] = 5
                elif c == "T" and i == 0:
                    ids[gid] = 6
                elif c == "U" and i == 4:
                    ids[gid] = 7
                elif c == "k" and i in defenders:
                    ids[gid] = 8
        # Require both never-moved tags. A knight or extra pawn anywhere
        # in the position prevents a match, even if it carries class zero.
        cases = [
            (0, (), [*trio, 9, 10], (), [(5, repair)]) for trio in ((1, 3, 4), (2, 4, 5), (6, 7, 8))
        ]
        return p.match(
            class_rules(ids, cases, coverage=self.normal),
            "Exactly kings and unmoved rook",
            p.markfilter(men),
        )
