"""A local finite-state exchange calculator for a contested square.

The alphabet stores two cheapest attackers per color plus a bit for
additional pressure. Each direction reads the nearest visible unit(s).
After scoring a temporary register returns to its original single cell.
"""


VALUES=(10,31,50,90,256)
PRICE=dict(zip('pnbrqk',(10,31,31,50,90,256)))


class Distant:
    pass
