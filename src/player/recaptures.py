"""Recaptures on the square just occupied, for the Rescue extension.

The separate escape generator remains responsible for other moves by a
threatened unit. The exhaustive checking-evasion generator is unchanged.
"""
from collections import defaultdict
from functools import lru_cache
from rules.board import SQUARES
from rules.replies import proposals
from font.opentype import class_rules, rule
from player.threats import RescueTree, Liberate


class FocusCounter(Liberate):
    @lru_cache(None)
    def recapture(self, distance, eligible, interior):
        # The direction and the destination address already enforce edges.
        # A single contextual lookup both lifts the origin and lands the unit.
        e = self.e
        origin = [g for g, (_, pc) in self.actors.items() if pc in eligible]
        destination = [g for g in e.white.men if g in self.targets]
        vacancy = [g for g, (_, pc) in self.targets.items() if pc == '.']
        source, target = max(0, -distance), max(0, distance)
        line = [self.cells] * (abs(distance) + 1)
        line[source] = origin
        line[target] = destination
        for d in interior:
            line[d] = vacancy
        ops = [(source, self.prep), (target, self.save), (target, self.role())]
        return e.p.match(rule(line[0], ops, rest=line[1:]), 'Test a direct recapture')

    def visit(self, judge, takes=False):
        e = self.e
        if self.w or not takes or not e.match_only:
            return super().visit(judge, takes)
        origins = defaultdict(set)
        for i, c in self.actors.values():
            origins[i].add(c)
        incoming = defaultdict(dict)
        for i in SQUARES:
            for c in sorted(origins[i]):
                for j, gaps, kind in proposals(i, c, 0):
                    if kind == 'push':
                        continue
                    path = tuple(k - min(i, j) for k in gaps)
                    pieces, interior = incoming[j].setdefault(i, (set(), path))
                    assert interior == path
                    pieces.add(c)
        where = {g: i + 1 for g, (i, _) in e.white.men.items() if g in self.targets}
        rows = []
        for j in SQUARES:
            steps = []
            for i, (pieces, path) in sorted(incoming[j].items()):
                play = self.recapture(j - i, ''.join(sorted(pieces)), path)
                steps.extend((e.ind(min(i, j), play), (0, judge),
                              e.ind(j, self.undo), e.ind(i, self.drop)))
            if not steps:
                continue
            visit = e.p.call(e.normal, steps, 'Recaptures on ' + str(j),
                             rest=[e.cells] * max(i for i, _ in steps))
            rows.append((0, (), (), (j + 1,), [visit]))
        return e.p.match(class_rules({}, rows, ahead=where, coverage=e.normal),
                         'Visit incoming recaptures', e.p.markfilter(where))


class TargetedTree(RescueTree):
    ply_type = FocusCounter


class Immediate:
    arithmetic = TargetedTree
