"""Guide legal search by projecting a larger bare-king ending onto three men."""

from functools import lru_cache
from rules.board import SKIP, SQUARES
from font.opentype import class_rules, rule
from endings.three_man import ThreeMen


class Forecast(ThreeMen):
    """Return exact table replies or use a table action as an ordering bonus.

    A recommendation in a position with extra men must pass the complete
    normal legality and tactical evaluator. No recommended move can jump
    over an intervening piece. The ordinary mate search still takes priority.
    """

    forecast_bonus = 55

    def __init__(self, b, *args, **kwargs):
        super().__init__(b, *args, **kwargs)
        self.projection = {}
        for (i, j, suffix), g in b.move.items():
            x, y = abs(i % 8 - j % 8), abs(i // 8 - j // 8)
            if i != j and suffix in ("", "r") and (x == y or x * y == 0):
                self.projection[g] = (i, j)
        # With a bare White king no recapture target exists. Its ordinary
        # slot may instead hold one action predicted by the three-man table.
        self.last.extend(self.projection)

    @lru_cache(None)
    def recapture(self, delta):
        old = self.last
        self.last = old[:65]
        try:
            return super().recapture(delta)
        finally:
            self.last = old

    def details(self, pc, ep=False):
        actions = super().details(pc, ep)
        if pc in "kqrp":
            actions.append(self.apply_recommendation())
        return actions

    @lru_cache(None)
    def apply_recommendation(self):
        # Compare current destination first. A match delegates to a second
        # class rule comparing the source, exploiting the separate filters
        # for those two marks. Both must equal the suggested move.
        p = self.p
        src = {v: i + 1 for v, (i, c) in self.active_s.items()}
        dst = {v: i + 1 for v, (i, c) in self.active_d.items()}
        left = {g: i + 1 for g, (i, j) in self.projection.items()}
        right = {g: j + 1 for g, (i, j) in self.projection.items()}
        add = self.add(self.forecast_bonus)
        origin = p.match(
            class_rules(
                {},
                [(0, [0, i + 1], (), [0, 0, 0, i + 1], [add]) for i in SQUARES],
                back=src,
                ahead=left,
                coverage=self.scores,
            ),
            "Recommended origin",
            self.sf,
        )
        return p.match(
            class_rules(
                dst,
                [(j + 1, (), [0, 0], [0, 0, 0, j + 1], [(2, origin)]) for j in SQUARES],
                ahead=right,
            ),
            "Recommended target",
            self.df,
        )

    def three_men(self):
        b, p = self.b, self.p
        regs = [b.cur, *self.three_registers()]
        index = 6
        idle = self.last[64]
        assert regs[index - 1] == idle
        results, others, white = self.three_reads(regs[:index], self.endings)
        select_all = []
        reads = []
        for kind, (select, read) in zip(self.endings, results):
            reads.append(
                p.match(
                    rule(self.normal, [read], ahead=[select]), "Try " + kind, p.markfilter(select)
                )
            )
            select_all.extend(select)

        # Exact hits consume the remaining registers. In larger positions,
        # leave the action in the recency slot and search normally.
        drop = p.liga({(g, *regs[index:]): g for g in self.projection}, "Discard postamble")
        release = p.liga({tuple(regs[: index - 1]): b.cur}, "Discard preamble")
        deliver = p.match(
            rule(
                self.normal,
                [(index, drop), (1, release)],
                rest=[*regs[: index - 1], self.projection],
                ahead=regs[index:],
            ),
            "Deliver endgame move",
            SKIP,
        )
        exact = p.match(
            rule(self.normal, [deliver], ahead=[select_all, b.cur]),
            "Exactly one extra black unit",
            p.markfilter(others),
        )
        return p.match(
            rule(self.normal, [*reads, exact], ahead=[b.cur]), "Bare king plan", p.markfilter(white)
        )
