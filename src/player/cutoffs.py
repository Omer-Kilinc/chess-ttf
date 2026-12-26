"""Exact search cutoffs for Rescue with a nonnegative penalty and no refund.

The incumbent White gain H is at least the charged static risk. For this
White continuation, let W be the immediate capture and B Black's best
response so far. The continuation contributes at most W - B. If H is
already that high, the remaining defenses cannot change the result.
"""
from functools import lru_cache
from rules.board import SKIP
from font.opentype import class_rules, rule
from player.tree_search import q
from player.tree_bounds import FastTree


class CounterBounds:
    screen_black = True

    def search(self):
        assert self.weight >= 0 and not getattr(self, 'reward', 0)
        return self.p.call(self.normal, [FastTree.inherited_risk(self), super().search()],
                           'Reapply the static charge before examining threats')

    @lru_cache(None)
    def satisfied(self):
        p = self.p
        cutoff = p.single(self.cut)
        white = {g: q(k[0]) for k, g in self.white.tags.items()}
        high = {g: 1 + n // 5 for n, g in self.high.items() if n >= 0}
        # Position the comparison at register 10. Its operands are adjacent.
        # Repeated comparisons from the cursor would cross all 64 board
        # marks on every failed bit test.
        stamp = {g:self.f.g('incumbent.' + str(n)) for n,g in self.high.items() if n >= 0}
        mark = p.single(stamp)
        clear = p.single({h:g for g,h in stamp.items()})
        cases = []
        for price in sorted(set(white.values())):
            # The shifted strict comparison also handles equality.
            signal = {g: 32 for g, w in white.items() if w == price}
            limit = {g: max(0, (price - b) // 5) for b, g in self.back.items()}
            for bit in reversed(range(max(high.values()).bit_length())):
                hi = {g: 1 + (n >> (bit + 1)) for g, n in high.items() if n >> bit & 1}
                lo = {g: 1 + (n >> (bit + 1)) for g, n in limit.items()
                      if n < max(high.values()) and not (n >> bit & 1)}
                rows = [(k, (), (), [32, 0, k], [mark])
                        for k in sorted(set(hi.values()) & set(lo.values()))]
                if rows:
                    cases.append(class_rules(hi, rows, ahead=lo | signal))
        compare = self.reg_action(10, p.match(cases, 'Cannot improve on incumbent gain'))
        rows = [(0, (), [0] * 9 + [1], (), [(10, clear), (0, cutoff)])]
        release = p.match(class_rules(dict.fromkeys(stamp.values(), 1), rows, coverage=self.normal),
                          'Release the response bound', SKIP)
        return p.call(self.normal, [compare, release], 'Threat or adequate defense')

    def available(self, takes):
        # The possible exchange loss is already present in B here.
        return self.p.call(self.normal, [self.satisfied(), super().available(takes)],
                           'Skip harmless threats')

    def legal(self, ply, actions):
        if ply.w or not self.screen_black:
            return super().legal(ply, actions)
        p = self.p
        test = self.king_read(0, [p.single(self.unsafe)], 'Black trial legality')
        ok = p.match(rule(self.normal, actions, ahead=[self.cursors]), 'Black trial legal', SKIP)
        clear = p.call(self.normal, [(1, p.single({v:k for k,v in self.unsafe.items()}))],
                       rest=[self.unsafe.values()], flags=SKIP)
        def case(classes, pattern):
            rows = [(0, (), (), pattern, [test, ok, clear])]
            return class_rules({}, rows, ahead=classes, coverage=self.normal)
        # Active escape trials remain necessary whenever B is negative.
        options = [case({g:1 for k,g in self.back.items() if k < 0}, [0]*12+[1])]
        values = {g:q(k[0]) for k,g in self.black.tags.items()}
        for least in sorted(set(values.values())):
            if least > 0:
                pairs = {g:1 for g,n in values.items() if n >= least}
                pairs.update({g:2 for n,g in self.back.items() if n < least})
                options.append(case(pairs, [0]*11+[1, 2]))
        scan = p.match(options, 'Promising captures and checking escapes', SKIP)
        return p.match(rule(self.normal, [scan], ahead=[ply.active]), 'Black trial present', ply.flags)
