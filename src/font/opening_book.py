"""Compile a sparse reply graph into ordinary GSUB lookups.

Each graph row is a list of (input_white_gid, reply_black_gid, next_state).
Use None for terminal transitions. States can be arbitrary hashable IDs and
can have multiple predecessors. Empty rows also mean termination. A row may
alternatively be a mapping from white_gid to (black_gid, next_state).

Simple usage after tokenization using face.Face:
    add_book(face, rows, anchor=v, root=0, turns=64)

Manual control with ot.Program:
    book = BankBook(rows, root=0)
    heads, slots, edges = [reserve(n) for n in book.sizes]
    # reserve(n) returns a list or range of n fresh glyph IDs.
    book.emit(p, heads, slots, edges, delimiter, anchor=v, turns=64)

For a stream [v, W, W, ...] the result is [v, W, B, W, B, ..., W, ...].
The first unmatched input and all later inputs pass through for live play.
Pass a white_output mapping to distinguish covered W from uncovered W.
Set initialize=False if you supply the starting [v, heads[0], slots[0]]
yourself. An anchor can also be the final glyph of a setup sequence.
"""
from __future__ import annotations
from collections.abc import Mapping
from itertools import chain
from font import opentype as ot


class BankBook:
    """Banks reuse slot IDs and edge IDs. Only the bank selector is global."""

    def __init__(self, graph, root=0, *, edge_limit=20000, slot_limit=12800):
        if not (1 <= edge_limit <= 30000 and 1 <= slot_limit <= 30000):
            raise ValueError("Choose limits in 1..30000")
        self.address = {}
        self.banks = []
        self.nedges = 0
        self.nslots = 0
        self.transitions = 0
        keys = graph.keys() if isinstance(graph, Mapping) else range(len(graph))
        if root is None or root not in keys or not graph[root]:
            raise ValueError("The book must have a nonempty root")
        used = 0
        for state in chain((root,), (x for x in keys if x != root)):
            if state is None:
                raise ValueError("None is reserved for terminal transitions")
            row = graph[state]
            if not row:
                continue
            if isinstance(row, Mapping):
                row = [(w, b, target) for w, (b, target) in row.items()]
            if len(row) > edge_limit:
                raise ValueError("The edge limit is smaller than one state's branching factor")
            if not self.banks or used + len(row) > edge_limit or len(self.banks[-1]) >= slot_limit:
                self.banks.append([])
                used = 0
            if len({w for w, b, nxt in row}) != len(row):
                raise ValueError(f"More than one reply for a White move at state {state!r}")
            for w, b, nxt in row:
                if nxt is not None and nxt not in keys:
                    raise KeyError(f"Unknown destination {nxt!r} at state {state!r}")
            self.address[state] = len(self.banks)-1, len(self.banks[-1])
            self.banks[-1].append(row)
            used += len(row)
            self.transitions += len(row)
            self.nedges = max(self.nedges, used)
            self.nslots = max(self.nslots, len(self.banks[-1]))
        self.sizes = len(self.banks), self.nslots, self.nedges

    def emit(self, p, heads, slots, edges, delimiter, *, anchor, turns=64,
             initialize=True, cleanup=True, white_output=None):
        """Append lookups to p. Temporary glyphs are disjoint from I/O glyphs.

        If cleanup=False each successful move emits [delimiter, W, B].
        A miss leaves [delimiter, slot, W...] and a truncated in-book prefix
        leaves [head, slot] before any incomplete input. Default cleanup
        absorbs these markers using ligatures only. No empty substitutions.
        """
        if turns < 1:
            raise ValueError("turns must be positive")
        groups = [tuple(group)[:n] for group, n in zip((heads, slots, edges), self.sizes)]
        if tuple(map(len, groups)) != self.sizes:
            raise ValueError(f"Insufficient work glyphs, need {self.sizes}")
        heads, slots, edges = groups
        work = {delimiter, *heads, *slots, *edges}
        if len(work) != 1 + sum(self.sizes) or anchor in work:
            raise ValueError("Temporary glyphs and anchor must be distinct")
        if initialize:
            p.run(p.multi({anchor: (anchor, heads[0], slots[0])}, "Book start"))

        clear = p.set(heads, delimiter, "Book delimiter")
        white, black, out = set(), set(), set()
        actions = []
        for bank_id, bank in enumerate(self.banks):
            transitions, responses = {}, {}
            for j, row in enumerate(bank):
                for w, b, nxt in row:
                    wo = white_output[w] if white_output is not None else w
                    white.add(w)
                    black.add(b)
                    out.add(wo)
                    seq = (wo, b)
                    if nxt in self.address:
                        hi, si = self.address[nxt]
                        seq += (heads[hi], slots[si])
                    if seq not in responses:
                        responses[seq] = edges[len(responses)]
                    transitions[slots[j], w] = responses[seq]
            lig = p.liga(transitions, f"Book {bank_id} select")
            exp = p.multi({e: seq for seq, e in responses.items()}, f"Book {bank_id} reply")
            actions.append([(1, lig), (1, exp), (0, clear)])
        if work.intersection(white | black | out) or anchor in white | black | out:
            raise ValueError("Reserve separate temporary and anchor glyphs")
        # Class 1..n identifies the bank. n+1 means any slot and n+2 any W.
        # The nested lookups run in order on the updated sequence.
        n = len(heads)
        classes = ot.cgroups([*heads, slots, white])
        cases = [(i+1, (), (n+1, n+2), (), record)
                 for i, record in enumerate(actions)]
        step = p.put(6, ot.class_rules(classes, cases, coverage=heads), "Book read one move")
        p.run(*([step] * turns))
        if cleanup:
            # One old selector per hit and two remaining markers on a miss.
            # A preceding frame or B absorbs at most two, in two passes.
            clear_all = p.set((*heads, *slots), delimiter, "Book close")
            trim = p.liga({(g, delimiter): g for g in sorted({anchor, *black})},
                          "Book trim")
            p.run(clear_all, trim, trim)


def add_book(face, graph, anchor, *, root=0, turns=64, white_output=None,
             edge_limit=20000, slot_limit=12800, prefix="book"):
    """Allocate work glyphs and install the complete [v,W,…] transducer."""
    book = BankBook(graph, root, edge_limit=edge_limit, slot_limit=slot_limit)
    h = [face.g(f"{prefix}.h{i}") for i in range(len(book.banks))]
    slots = [face.g(f"{prefix}.s{i}") for i in range(book.nslots)]
    delimiter = face.g(f"{prefix}.separator")
    # These edge symbols are produced and consumed by consecutive
    # records on a single cursor. Reuse IDs of later program stages.
    origin = len(face.names)
    edges = list(range(origin,origin + book.nedges))
    face.required_book_size = origin + book.nedges
    book.emit(face.program, h, slots, edges, delimiter, anchor=anchor, turns=turns, white_output=white_output)
    return book
