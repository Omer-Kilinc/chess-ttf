"""Endgame play, mixed into the main player at build time."""

from endings.king_activity import Activity
from endings.lone_king import Defend
from endings.projection import Forecast
from endings.promotion_guard import PromotionGuard
from endings.stalemate import NoStalemate


class Endgames(Defend, Activity, PromotionGuard, NoStalemate, Forecast):
    """Recommended full specialist, including lone Black king defense."""
