"""Variant that keeps every board address fixed during all nested decisions."""
from player.exchange_search import Ledger
from player.exchange_distant import Distant

class Fixed(Ledger):
    arithmetic=Distant
