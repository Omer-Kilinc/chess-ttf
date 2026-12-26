"""Exact retrograde play inside standard GSUB for KQ-K, KR-K and KP-K.

A move glyph temporarily addresses the 4,096 pairs of kings. The extra
Black man selects a single-substitution table. Folding the board under
its symmetries reduces 176 tables to 44. The move is unfolded before the
ordinary move interpreter sees it. No additional glyphs are required.
"""

from array import array
import gzip
from pathlib import Path
import sys

DATA=Path(__file__).resolve().parent.parent/'data'


def transform(s, i):
    x, y = i % 8, i // 8
    if s & 1:
        x = 7 - x
    if s & 2:
        y = 7 - y
    if s & 4:
        x, y = y, x
    return y * 8 + x


D4 = [tuple(transform(s, i) for i in range(64)) for s in range(8)]
INVERSE = [D4.index(tuple(v.index(j) for j in range(64))) for v in D4]


def representative(c, i):
    # Only a file reflection preserves pawn direction and promotion.
    limit = 2 if c == "p" else 8
    return min((D4[s][i], s) for s in range(limit))


SECTIONS = [
    (c, i)
    for c in "qrp"
    for i in (range(8, 56) if c == "p" else range(64))
    if representative(c, i)[0] == i
]
assert len(SECTIONS) == 44


def packed_moves(path):
    data = gzip.decompress(Path(path).read_bytes())
    if len(data) != len(SECTIONS) * 4096 * 2:
        raise ValueError("Unexpected endgame move-table size")
    moves = array("H", data)
    if sys.byteorder != "little":
        moves.byteswap()
    return moves


class ThreeMen:
    """Mixin before a Fixed-compatible player in the method resolution order."""

    three_data = DATA / "three_man.bin.gz"
    endings = "qrp"

    def three_registers(self):
        regs = [
            self.score[0],
            self.none,
            self.nofrom,
            self.noto,
            self.last[64],
            self.worst[0, 0],
            self.calculator.live,
        ]
        if hasattr(self, "capture"):
            regs.append(self.capture["."])
        return regs + getattr(self, "trailer", [])

    def compile(self):
        main = super().compile()
        if not self.endings:
            return main
        return self.p.call(self.normal, [self.three_men(), main], "Endgame or normal search")
