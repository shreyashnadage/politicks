from typing import List
from .interfaces import AbstractPlayer
from ..models.cards import IdeologyCard, ConspiracyCard
from ..models.enums import ResourceType

class LocalMockPlayer(AbstractPlayer):
    """A mock player for testing the engine without real human input."""
    def decide_dilemma(self, card: IdeologyCard) -> str:
        # Simple heuristic: always pick A
        return 'A'

    def handle_discard(self, amount: int) -> List[ResourceType]:
        # Discard the first 'amount' types found
        return [ResourceType.FUNDS] * amount

    def take_turn_actions(self):
        # In mock, we do nothing or just pass
        pass

    def respond_to_conspiracy(self, card: ConspiracyCard) -> bool:
        return False
