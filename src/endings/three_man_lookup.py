"""Optional short-lookup encoding of the same three-man actions.

Place ThreePages before Endgames. This changes only the GSUB encoding.
It removes overlapping and adjacent king squares from a pair address,
then uses existing temporary glyphs to hold several pages at once.
"""

from rules.board import BASE, SKIP, SQUARES
from endings.three_man import D4, INVERSE, SECTIONS, packed_moves, representative
from font.opentype import class_rules, rule


def apart(a, b):
    return abs(a % 8 - b % 8) > 1 or abs(a // 8 - b // 8) > 1


class ThreePages:
    # Legal ordered king placements exclude equal and adjacent squares.
    # Eight such pages occupy 28,896 temporary IDs. Each resulting format-2
    # SingleSubst table and its coverage remain below the Offset16 limits.
    three_page_width = 8

    def _king_pages(self, pair, preferred):
        b, p = self.b, self.p
        indices = [k * 64 + w for k in SQUARES for w in SQUARES if apart(k, w)]
        size = len(indices)
        assert size == 3612
        base = max(b.token) + 1
        width = min(preferred, (len(self.f.names) - base) // size)
        if width < 1:
            raise ValueError("No temporary address page available")
        # No temporary ID can escape. Every legal address expands to an
        # action or the idle marker, even if a larger projected ending
        # creates a layout which the three-man table regards as impossible.
        squeeze = p.single({pair[j]: base + n for n, j in enumerate(indices)}, "Compact king pairs")
        offsets = [[squeeze]]
        for k in range(1, width):
            shift = p.single(
                {g: g + size * k for g in range(base, base + size)}, "Select temporary page"
            )
            offsets.append([squeeze, shift])
        return base, indices, offsets

    def _rows(self, idle, defense):
        b, p = self.b, self.p
        pair = [b.move[k, w, ""] for k in SQUARES for w in SQUARES]
        source = packed_moves(self.defend_data if defense else self.three_data)
        kinds = self.defend_pieces.lower() if defense else self.endings
        pages = [(section, key) for section, key in enumerate(SECTIONS) if key[0] in kinds]
        base, indices, offsets = self._king_pages(pair, self.three_page_width)
        width, size = len(offsets), len(indices)
        translate = {0: idle}
        for (i, j, suffix), g in b.move.items():
            code = i * 64 + j
            if i != j and not suffix:
                translate[code] = translate[code | 4096] = g
            elif suffix == "r":
                translate[code | 8192] = g
        choices = {}
        for start in range(0, len(pages), width):
            batch = pages[start : start + width]
            mapping = {}
            for k, (section, key) in enumerate(batch):
                first = base + k * size
                pos = section * 4096
                mapping.update(
                    {first + n: translate[source[pos + j]] for n, j in enumerate(indices)}
                )
            table = p.single(mapping, "Three-man pages " + str(start))
            for k, (_, key) in enumerate(batch):
                choices[key] = [*offsets[k], table]
        return pair, choices

    def three_reads(self, regs, requests, defense=False):
        b, p = self.b, self.p
        idle = regs[-1]
        pair, choices = self._rows(idle, defense)
        visible = {g: (i, c.translate(BASE)) for tab in (b.c0, b.hi) for (i, c), g in tab.items()}
        nonkings = [g for g, (_, c) in visible.items() if c not in ".Kk"]
        white = [g for g in nonkings if visible[g][1].isupper()]

        def classify(source, select, branches, name):
            ids = {g: k + 1 for g, k in select.items()}
            cases = [
                (0, [0] * (len(regs) - 1) + [k + 1], (), (), actions)
                for k, actions in branches.items()
                if actions
            ]
            code = class_rules({}, cases, back=ids, coverage=source)
            return p.match(code, name, p.markfilter(ids))

        seed = p.single({idle: pair[0]})
        masks = {
            d: p.single(dict(zip(pair[:d], pair[d : 2 * d]))) for d in (1 << k for k in range(12))
        }
        get_w = classify(
            idle,
            {g: i for g, (i, c) in visible.items() if c == "K"},
            {i: [seed, *(op for d, op in masks.items() if i & d)] for i in SQUARES},
            "White king address",
        )
        get_b = classify(
            pair[:64],
            {g: i for g, (i, c) in visible.items() if c == "k"},
            {i: [op for d, op in masks.items() if (i << 6) & d] for i in SQUARES},
            "Black king address",
        )
        orient = {0: []}
        for s, v in enumerate(D4[1:], 1):
            change = {
                g: b.move[v[i], v[j], suffix]
                for (i, j, suffix), g in b.move.items()
                if suffix == "" or (s == 1 and suffix == "r")
            }
            orient[s] = [p.single(change, "Board symmetry " + str(s))]
        reads = []
        for kinds in requests:
            select = {
                g: "qrp".index(c.lower()) * 64 + i for g, (i, c) in visible.items() if c in kinds
            }
            branches = {}
            for key in sorted(set(select.values())):
                kind = "qrp"[key // 64]
                square, s = representative(kind, key % 64)
                branches[key] = [*orient[s], *choices[kind, square], *orient[INVERSE[s]]]
            choose = classify(pair, select, branches, "Index by extra piece")
            read = p.call(
                self.normal,
                [(len(regs), op) for op in (get_w, get_b, choose)],
                "Look up three-man reply",
                rest=regs,
                flags=SKIP,
            )
            reads.append((select, read))
        return reads, nonkings, white

    def defense(self):
        b, p = self.b, self.p
        regs = [b.cur, *self.three_registers()]
        reads, nonkings, _ = self.three_reads(regs, [self.defend_pieces], True)
        select, read = reads[0]
        release = p.liga({tuple(regs[:-1]): b.cur}, "Discard unused registers")
        deliver = p.match(
            rule(self.normal, [(1, release)], rest=[b.cur], ahead=[*regs[1:-1], b.token]),
            "Deliver endgame move",
            SKIP,
        )
        return p.match(
            rule(self.normal, [read, deliver], ahead=[select, *regs]),
            "Exactly one extra White unit",
            p.markfilter(nonkings),
        )
