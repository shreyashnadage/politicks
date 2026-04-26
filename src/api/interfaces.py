from abc import ABC, abstractmethod
from typing import List, Optional
from ..models.cards import IdeologyCard, VoteBankCard, ConspiracyCard
from ..models.enums import ResourceType

class AbstractPlayer(ABC):
    def __init__(self, player_id: str):
        self.player_id = player_id

    @abstractmethod
    def decide_dilemma(self, card: IdeologyCard) -> str:
        """Return 'A' or 'B'."""
        pass

    @abstractmethod
    def handle_discard(self, amount: int) -> List[ResourceType]:
        """Return list of resources to discard to meet the cap."""
        pass

    @abstractmethod
    def take_turn_actions(self):
        """The main loop where the player decides to influence, gerrymander, etc."""
        pass

    @abstractmethod
    def respond_to_conspiracy(self, card: ConspiracyCard) -> bool:
        """Return True to block/react, False to pass."""
        pass
