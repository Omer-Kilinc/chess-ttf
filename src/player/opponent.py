from player.check_evasion import Escape as Search,Lines
from player.threats import Threats,Rescue as BoundTree
from pathlib import Path
from player.blend import Blend
from player.undo_slot import Packed
from player.discovered_checks import Revealed
from player.ray_scans import Initiative
from player.safe_squares import Safe
from player.check_filter import CheckWatch
from endings import Endgames
from endings.three_man_lookup import ThreePages
from endings.minor_pieces import MinorMate
from player.piece_dispatch import Dispatch
from player.dot_pairs import Reader as Dot
from player.verify_winner import Lazy
from player.selected_target import Selected as Groups
from player.two_candidates import Duo
from player.credit_bounds import Margins
from player.candidate_cache import RankedCache
from player.search_budget import Meter
from endings.repetition import EndgameJournal
from endings.castling_rights import CastlingRights
from player.cutoffs import CounterBounds
from player.recaptures import Immediate
from player.attacked_units import DirectSurvey
from player.check_lines import Sight

DATA=Path(__file__).resolve().parent.parent/'data'

class Fighter(CounterBounds,Immediate,DirectSurvey,Sight,CastlingRights,EndgameJournal,Meter,Threats,Lines,Margins,RankedCache,Duo,Groups,Search,Lazy,BoundTree,Dispatch,MinorMate,ThreePages,Endgames,Dot,Revealed,Initiative,CheckWatch,Safe,Packed):
    score_range=range(-176,169)
    screen_one_pawn=True
    intercept=True
    take_attacker=False
    resolution=1
    white_presence=0
    data=str(DATA/'evaluation')
    profile=(2,2,3,1,2,4,2,3,2,3,1.4,1.4,0,.25,-.1,1,9,0,.1,8,8,1.4,1)
    weight=1.4
    pair_model=(data+'.bin',profile[19]*resolution,96,1)
    def __init__(self,b):
        super().__init__(b,Blend(self.data+'.tsv',self.profile))
