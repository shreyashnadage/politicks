import queue
from typing import List, Optional
from .interfaces import AbstractPlayer
from ..models.cards import IdeologyCard, ConspiracyCard
from ..models.enums import ResourceType

class WebHumanPlayer(AbstractPlayer):
    """A player that waits for input from a web API."""
    def __init__(self, player_id: str):
        super().__init__(player_id)
        self.input_queue = queue.Queue()
        self.waiting_for = None # Metadata about what we are waiting for

    def decide_dilemma(self, card: IdeologyCard) -> str:
        self.waiting_for = {"type": "dilemma", "card": card.model_dump()}
        choice = self.input_queue.get() # Blocks until web API puts something here
        self.waiting_for = None
        return choice

    def handle_discard(self, amount: int) -> List[ResourceType]:
        self.waiting_for = {"type": "discard", "amount": amount}
        discarded = self.input_queue.get()
        self.waiting_for = None
        return discarded

    def take_turn_actions(self):
        # For the web UI, 'take_turn_actions' just signals that it's the player's turn to act freely.
        # We can wait for a 'end_turn' signal from the web.
        self.waiting_for = {"type": "main_actions"}
        while True:
            signal = self.input_queue.get()
            if signal == "end_turn":
                break
            # Other signals (like 'influence') are handled by the engine's direct API methods,
            # so we just stay in this loop until the player finishes their turn.
        self.waiting_for = None

    def respond_to_conspiracy(self, card: ConspiracyCard) -> bool:
        self.waiting_for = {"type": "conspiracy_reaction", "card": card.model_dump()}
        reaction = self.input_queue.get()
        self.waiting_for = None
        return reaction
