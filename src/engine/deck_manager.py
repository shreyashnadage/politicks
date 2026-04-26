import json
import random
from pathlib import Path
from typing import List, Dict, Type, TypeVar, Generic, Optional
from pydantic import BaseModel
from loguru import logger

from ..models.cards import IdeologyCard, VoteBankCard, ConspiracyCard, HeadlineCard

T = TypeVar("T", bound=BaseModel)

class Deck(Generic[T]):
    def __init__(self, cards: List[T]):
        self.cards = cards
        self.discard_pile: List[T] = []
        self.active_cards = cards.copy()
        self.shuffle()

    def shuffle(self):
        random.shuffle(self.active_cards)

    def draw(self) -> Optional[T]:
        if not self.active_cards:
            if not self.discard_pile:
                return None
            logger.info("Reshuffling discard pile into deck.")
            self.active_cards = self.discard_pile.copy()
            self.discard_pile = []
            self.shuffle()
        
        return self.active_cards.pop()

    def discard(self, card: T):
        self.discard_pile.append(card)

class DeckManager:
    def __init__(self, data_path: str = "data/decks"):
        self.data_path = Path(data_path)
        self.ideology_deck: Deck[IdeologyCard] = Deck([])
        self.vote_bank_deck: Deck[VoteBankCard] = Deck([])
        self.conspiracy_deck: Deck[ConspiracyCard] = Deck([])
        self.headline_deck: Deck[HeadlineCard] = Deck([])
        
        # Open Vote Bank cards (HQ Mat slots)
        self.open_vote_banks: List[VoteBankCard] = []

    def load_decks(self):
        """Loads default decks from the data path."""
        self._load_deck("ideology.json", IdeologyCard, "ideology_deck")
        self._load_deck("vote_bank.json", VoteBankCard, "vote_bank_deck")
        self._load_deck("conspiracy.json", ConspiracyCard, "conspiracy_deck")
        self._load_deck("headline.json", HeadlineCard, "headline_deck")
        
        # Initialize open vote banks
        for _ in range(3):
            card = self.vote_bank_deck.draw()
            if card:
                self.open_vote_banks.append(card)

    def _load_deck(self, filename: str, model_class: Type[T], attr_name: str):
        file_path = self.data_path / filename
        if not file_path.exists():
            logger.warning(f"Deck file {file_path} not found. Initializing empty deck.")
            return

        try:
            with open(file_path, "r") as f:
                data = json.load(f)
                cards = [model_class(**item) for item in data]
                setattr(self, attr_name, Deck(cards))
                logger.info(f"Loaded {len(cards)} cards into {attr_name}.")
        except Exception as e:
            logger.error(f"Failed to load deck {filename}: {e}")

    def import_deck(self, deck_type: str, json_data: List[Dict]):
        """Hot-swappable import for user-provided JSON sets."""
        model_map = {
            "ideology": (IdeologyCard, "ideology_deck"),
            "vote_bank": (VoteBankCard, "vote_bank_deck"),
            "conspiracy": (ConspiracyCard, "conspiracy_deck"),
            "headline": (HeadlineCard, "headline_deck")
        }

        if deck_type not in model_map:
            raise ValueError(f"Invalid deck type: {deck_type}")

        model_class, attr_name = model_map[deck_type]
        cards = [model_class(**item) for item in json_data]
        setattr(self, attr_name, Deck(cards))
        logger.info(f"Imported {len(cards)} cards into {attr_name}.")
