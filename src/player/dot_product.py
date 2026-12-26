"""Addressed signed dot products at fractional resolution.

A single mark filter per row suppresses zero terms. The position of
the cursor in the filtered sequence gives the number of matching terms.
Apply the same nested class switch to each visible mark. Its skip flag
lets it reach the right-hand accumulator directly. The board never
changes. This is a standard contextual count followed by single deltas.
"""
from player.feature_lookup import Addressed
from rules.board import BASE

class Dot(Addressed):
    resolution=1
    def setup_scans(self):
        b=self.b
        rows=[]
        for d in self.instrument:
            rows.append({g:d[i,c.translate(BASE)] for (i,c),g in b.c0.items() if (i,c.translate(BASE)) in d})
        return rows
