"""Avoid leaving a bare king with no legal moves except in check."""

from rules.board import SKIP
from font.opentype import cov, rule


class NoStalemate:
    """Use the existing legal-reply probe on promising quiet conversions."""

    screen_one_pawn = False

    def __init__(self, b, *args, **kwargs):
        super().__init__(b, *args, **kwargs)
        # The regular mate probe sees only direct checks. A quiet move can
        # relocate our king, so teach that probe about trial king squares too.
        probe = self.probe
        kings = {
            g: (self.active_d[base][0], "k") for (pc, base), g in self.shadow.items() if pc == "k"
        }
        probe.map.update(kings)
        probe.group.cache_clear()
        probe.cells = cov(range(min(probe.map), len(self.f.names)))

    def threats(self):
        p = self.p
        return p.call(
            self.normal,
            [super().threats(), self.end_stalemates()],
            "Check reply costs and stalemate",
        )

    def end_stalemates(self):
        b, p, f = self.b, self.p, self.f
        q = list(self.question.values())
        mated = {v: f.g("no.moves." + str(v)) for v in q}
        # After the legal-reply search either the control has already
        # changed to an answer, or there is no legal move. Distinguish
        # stalemate from a discovered checkmate in the latter case.
        ask = p.single(self.question)
        search = self.probe.scanner(1)
        inspect, clear = self.probe.danger(1, cov([*q, *mated.values()]))
        check = p.match(
            rule(q, [p.single(mated)], ahead=[self.probe.bad.values()]),
            "Discovered check and no replies",
            SKIP,
        )
        low = p.set(self.score.values(), self.score[self.points[0]])
        high = p.set(self.score.values(), self.score[self.points[-1]])
        reset = p.set(self.worst.values(), self.worst[0, 0])
        stalemate = p.call(
            q, [(2, low)], "Reject stalemate", rest=[self.cursors, self.scores], flags=SKIP
        )
        mate = p.call(
            mated.values(),
            [(2, high), (7, reset)],
            "Keep discovered mate",
            rest=[
                self.cursors,
                self.scores,
                self.bests,
                self.fs,
                self.ts,
                self.last,
                self.worst.values(),
            ],
            flags=SKIP,
        )
        close = p.single(
            {g: h for h, g in self.question.items()}
            | {self.answer[v]: h for h, v in self.question.items()}
            | {mated[v]: h for h, v in self.question.items()}
        )
        white = b.group("PNBRQTE")
        tails = [[self.cursors]]
        if self.screen_one_pawn:
            # A corner king can trap its own rook pawn. Screen the extra
            # unit only if it is an ordinary pawn. An en passant marker
            # has distinct source semantics in the trial move scanner.
            tails.append([b.group("P"), self.cursors])
        actions = [ask, search, inspect, check, clear, stalemate, mate, close]
        return p.match(
            [rule(self.normal, actions, ahead=tail) for tail in tails],
            "Bare White king",
            p.markfilter(white),
        )
