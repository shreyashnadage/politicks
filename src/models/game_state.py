from typing import List, Dict, Set, Optional
from pydantic import BaseModel, Field
from .enums import ResourceType, IdeologyType, VoterState, GamePhase

class VoterPeg(BaseModel):
    owner_id: str
    state: VoterState = VoterState.NORMAL
    is_volatile: bool = False  # Volatile pegs cannot be Gerrymandered

class ZoneState(BaseModel):
    id: str
    name: str = ""
    capacity: int
    volatile_slots: int = 0  # Number of volatile voter slots in this zone
    voters: List[VoterPeg] = []
    adjacent_zones: Set[str] = set()

    @property
    def majority_threshold(self) -> int:
        return (self.capacity // 2) + 1

    def get_owner_counts(self) -> Dict[str, int]:
        counts = {}
        for v in self.voters:
            counts[v.owner_id] = counts.get(v.owner_id, 0) + 1
        return counts

    def get_majority_owner(self) -> Optional[str]:
        threshold = self.majority_threshold
        counts = self.get_owner_counts()
        for owner, count in counts.items():
            if count >= threshold:
                return owner
        return None

class PlayerState(BaseModel):
    id: str
    name: str
    color: str
    resources: Dict[ResourceType, int] = {
        ResourceType.FUNDS: 0,
        ResourceType.MEDIA: 0,
        ResourceType.CLOUT: 0,
        ResourceType.TRUST: 0
    }
    ideology_counts: Dict[IdeologyType, int] = {
        IdeologyType.CAPITALIST: 0,
        IdeologyType.SHOWMAN: 0,
        IdeologyType.SUPREMO: 0,
        IdeologyType.IDEALIST: 0
    }
    conspiracy_cards: List[str] = []  # IDs of cards held
    voter_pegs_in_bag: int = 50  # Arbitrary default

    @property
    def total_resources(self) -> int:
        return sum(self.resources.values())

class GameState(BaseModel):
    game_id: str
    players: List[PlayerState]
    zones: Dict[str, ZoneState]
    current_player_index: int = 0
    phase: GamePhase = GamePhase.SETUP
    headline_queue: List[str] = []  # Card IDs
    turn_number: int = 1
    is_over: bool = False
    winner_id: Optional[str] = None
