"""Optional exact mate tables for an opposite bishop pair or bishop and knight.

Mix before compact.ThreeMen or project.Forecast. The sampler uses one shared
king address, then both minor placements select a D4-folded table. Only
theoretically won positions trigger the fast path. Drawn positions continue
through ordinary legal search.
"""

from array import array
from functools import lru_cache
import gzip
from pathlib import Path
import sys
from rules.board import BASE, SKIP, SQUARES
from endings.three_man import D4, INVERSE
from font.opentype import class_rules, rule, singles

DATA=Path(__file__).resolve().parent.parent/'data'


def color(i):
    return (i ^ (i >> 3)) & 1


@lru_cache(None)
def canonical(kind, x, y):
    entries = []
    for s, v in enumerate(D4):
        a, b = v[x], v[y]
        if kind == "bb" and color(a):
            a, b = b, a
        if not color(a):
            entries.append((a, b, s))
    return min(entries)


@lru_cache(None)
def sections(kind):
    rows = set()
    for x in SQUARES:
        for y in SQUARES:
            if x == y or (kind == "bb" and color(x) == color(y)):
                continue
            rows.add(canonical(kind, x, y)[:2])
    return sorted(rows)


def data(kind):
    path = DATA / ("minor_" + kind + ".bin.gz")
    result = array("H", gzip.decompress(path.read_bytes()))
    if sys.byteorder != "little":
        result.byteswap()
    if len(result) != len(sections(kind)) * 4096:
        raise ValueError("Unexpected minor table size")
    return result


class MinorMate:
    minor_endings = ("bb", "bn")
    bank_width = 8
    bridge = 3

    def pack_minor_rows(self, kind, pair, idle, base, bank_select, indices):
        """One sparse substitution can hold several pages of king addresses.

        White-king-major address order makes entire attacked squares
        consecutive holes. For a format-2 coverage it is cheaper to include
        a gap of one or two unused glyphs than to add another range record.
        """
        p = self.p
        source = data(kind)
        pages = sections(kind)
        choices = {}
        width = len(bank_select)

        def group(first, last):
            mapping = {}
            previous = -10
            for page in range(first, last):
                start = base + (page - first) * len(indices)
                rows = source[page * 4096 : (page + 1) * 4096]
                for slot, n in enumerate(indices):
                    code = rows[((n & 63) << 6) | (n >> 6)]
                    if not code:
                        continue
                    glyph = start + slot
                    if glyph - previous - 1 <= self.bridge:
                        for j in range(previous + 1, glyph):
                            mapping[j] = idle
                    previous = glyph
                    mapping[glyph] = pair[code]
            encoded = tuple(singles(mapping))
            if any(len(sub) > 65000 for sub in encoded):
                if last - first == 1:
                    raise ValueError("A page does not fit")
                middle = (first + last) // 2
                group(first, middle)
                group(middle, last)
                return
            table = p.put(1, encoded, kind + " endgame pages " + str(first))
            for page in range(first, last):
                choices[pages[page]] = [*bank_select[page - first], table]

        for start in range(0, len(pages), width):
            group(start, min(len(pages), start + width))
        return choices

    def compile(self):
        main = super().compile()
        return self.p.call(
            self.normal, [self.minor_mate(), main], "Minor-piece mate or normal search"
        )

    def minor_mate(self):
        b, p = self.b, self.p
        regs = [b.cur, *self.three_registers()]
        idle = regs[-1]
        pair = [b.move[bk, wk, ""] for bk in SQUARES for wk in SQUARES]
        visible = {g: (i, c.translate(BASE)) for tab in (b.c0, b.hi) for (i, c), g in tab.items()}
        nonkings = [g for g, (_, c) in visible.items() if c not in ".Kk"]

        def classify(source, c, branches):
            ids = {g: i + 1 for g, (i, pc) in visible.items() if pc == c}
            cases = [
                (0, [0] * (len(regs) - 1) + [key + 1], (), (), actions)
                for key, actions in branches.items()
                if actions
            ]
            code = class_rules({}, cases, back=ids, coverage=source)
            return p.match(code, "King address", p.markfilter(ids))

        seed = p.single({idle: pair[0]})
        masks = {
            d: p.single(dict(zip(pair[:d], pair[d : 2 * d]))) for d in (1 << k for k in range(12))
        }
        get_w = classify(
            idle, "K", {i: [seed, *(op for d, op in masks.items() if i & d)] for i in SQUARES}
        )
        get_b = classify(
            pair[:64], "k", {i: [op for d, op in masks.items() if (i << 6) & d] for i in SQUARES}
        )
        orient = {0: []}
        for s, v in enumerate(D4[1:], 1):
            change = {
                g: b.move[v[i], v[j], suffix]
                for (i, j, suffix), g in b.move.items()
                if suffix == "" or (s == 1 and suffix == "r")
            }
            orient[s] = [p.single(change, "Board symmetry " + str(s))]

        ids = {g: i + 1 + 64 * (c == "n") for g, (i, c) in visible.items() if c in "bn"}
        # These existing glyphs are used only between two substitutions.
        # None is a move glyph. Invalid addresses reset to the idle marker.
        # No additional glyphs or feature passes are needed.
        compact = hasattr(self, "_king_pages")
        if compact:
            # Reuse the same compression and page shifts as ThreePages.
            base, indices, bank_select = self._king_pages(pair, self.bank_width + 1)
        else:
            base = max(b.token) + 1
            width = min(self.bank_width, (len(self.f.names) - base) // 4096)
            if width < 1:
                raise ValueError("No temporary address page available")
            indices = range(4096)
            bank_select = [
                [p.single(dict(zip(pair, range(base + 4096 * k, base + 4096 * (k + 1)))))]
                for k in range(width)
            ]
        normalize = p.set(
            range(base, base + len(indices) * len(bank_select)),
            idle,
            "Miss resets the scratch register",
        )
        transpose = p.single(
            {pair[i * 64 + j]: pair[j * 64 + i] for i in SQUARES for j in SQUARES},
            "Group addresses by White king",
        )
        cases = []
        tests = []
        bishops = [
            [g for g, (i, c) in visible.items() if c == "b" and color(i) == parity]
            for parity in (0, 1)
        ]
        knights = [g for g, (_, c) in visible.items() if c == "n"]
        for kind in self.minor_endings:
            choices = self.pack_minor_rows(kind, pair, idle, base, bank_select, indices)
            for x in SQUARES:
                for y in SQUARES:
                    if x == y or (kind == "bb" and (y > x or color(x) == color(y))):
                        continue
                    a, c, s = canonical(kind, x, y)
                    actions = [*orient[s], *choices[a, c], *orient[INVERSE[s]]]
                    codes = [x + 1, y + 1 + 64 * (kind == "bn")]
                    if compact:
                        # First minor square indexes a short class-rule list.
                        # The second picks one of its minor-pair placements.
                        if x > y:
                            codes.reverse()
                        cases.append(
                            (
                                codes[0],
                                (),
                                [codes[1]] + [0] * len(regs),
                                (),
                                [(1 + len(regs), op) for op in [*actions, normalize]],
                            )
                        )
                        continue
                    if x < y:
                        codes.reverse()
                    cases.append((0, [0] * (len(regs) - 1) + codes, (), (), actions))
            if kind == "bb":
                tests.extend([bishops, bishops[::-1]])
            else:
                tests.extend([([[*bishops[0], *bishops[1]], knights])[::d] for d in (1, -1)])
        steps = [get_w, get_b, transpose]
        dispatch = []
        if compact:
            cases.sort(key=lambda row: row[0])
            # Some search backends append extra registers. A format-2
            # input rule must then traverse more slots before its action.
            chunk = min(960, 60000 // (36 + 2 * len(regs)))
            choose = p.match(
                [class_rules(ids, cases[i : i + chunk]) for i in range(0, len(cases), chunk)],
                "Two minor positions",
                p.markfilter(ids),
            )
            dispatch.append(
                p.call(
                    self.normal,
                    [(1, choose)],
                    "First minor selects the group",
                    rest=[ids],
                    flags=p.markfilter(ids),
                )
            )
        else:
            choose = p.match(
                [
                    class_rules({}, cases[i : i + 576], back=ids, coverage=pair)
                    for i in range(0, len(cases), 576)
                ],
                "Two minor positions",
                p.markfilter(ids),
            )
            steps.extend([choose, normalize])
        read = p.call(
            self.normal,
            [(len(regs), op) for op in steps],
            "Look up minor reply",
            rest=regs,
            flags=SKIP,
        )
        release = p.liga({tuple(regs[:-1]): b.cur}, "Discard unused registers")
        deliver = p.match(
            rule(self.normal, [(1, release)], rest=[b.cur], ahead=[*regs[1:-1], b.token]),
            "Deliver endgame move",
            SKIP,
        )
        return p.match(
            [
                rule(self.normal, [read, *dispatch, deliver], ahead=[*units, *regs])
                for units in tests
            ],
            "Only two mating minor pieces",
            p.markfilter(nonkings),
        )
