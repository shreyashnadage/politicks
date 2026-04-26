from typing import List, Dict
from loguru import logger

from ..models.game_state import GameState, PlayerState, ZoneState, VoterPeg
from ..models.enums import GamePhase, ResourceType, IdeologyType, VoterState
from .deck_manager import DeckManager
from .board_logic import BoardManager
from ..api.interfaces import AbstractPlayer

class SHASNEngine:
    def __init__(self, players: List[PlayerState], zones: Dict[str, ZoneState], player_controllers: Dict[str, AbstractPlayer]):
        self.state = GameState(
            game_id="shasn_01",
            players=players,
            zones=zones
        )
        self.deck_manager = DeckManager()
        self.board_manager = BoardManager(self.state.zones)
        self.controllers = player_controllers

    def start_game(self):
        logger.info("Starting SHASN Game...")
        self.deck_manager.load_decks()
        self._setup_initial_resources()
        self.run_turn_loop()

    def _setup_initial_resources(self):
        """Initial Resource Scaling: P1 gets 1, P2 gets 2, etc."""
        for i, player in enumerate(self.state.players):
            amount = i + 1
            logger.info(f"Setup: Player {player.id} selecting {amount} resources.")
            # In a real game, we'd prompt the player. For the engine, we'll default or provide a callback.
            # Default: Distribute evenly among types
            types = list(ResourceType)
            for j in range(amount):
                r_type = types[j % len(types)]
                player.resources[r_type] += 1

    @property
    def current_player(self) -> PlayerState:
        return self.state.players[self.state.current_player_index]

    @property
    def current_controller(self) -> AbstractPlayer:
        return self.controllers[self.current_player.id]

    def run_turn_loop(self):
        while not self.state.is_over:
            self._execute_phase_dilemma()
            self._execute_phase_passive_income()
            self._execute_phase_main_actions()
            self._execute_phase_cleanup()
            self._next_turn()

    def _execute_phase_dilemma(self):
        self.state.phase = GamePhase.DILEMMA
        card = self.deck_manager.ideology_deck.draw()
        if not card:
            return

        choice = self.current_controller.decide_dilemma(card)
        option = card.option_a if choice == 'A' else card.option_b
        
        # Apply rewards
        for res in option.resources:
            self.current_player.resources[res.type] += res.amount
        
        self.current_player.ideology_counts[option.ideology] += 1
        logger.info(f"Player {self.current_player.id} chose {choice} on dilemma {card.id}.")

    def _execute_phase_passive_income(self):
        self.state.phase = GamePhase.PASSIVE_INCOME
        # +1 resource per 2 cards of the same ideology
        for ideo_type, count in self.current_player.ideology_counts.items():
            income = count // 2
            if income > 0:
                # Map ideology to resource (Capitalist -> Funds, etc)
                res_map = {
                    IdeologyType.CAPITALIST: ResourceType.FUNDS,
                    IdeologyType.SHOWMAN: ResourceType.MEDIA,
                    IdeologyType.SUPREMO: ResourceType.CLOUT,
                    IdeologyType.IDEALIST: ResourceType.TRUST
                }
                self.current_player.resources[res_map[ideo_type]] += income
                logger.info(f"Passive Income: Player {self.current_player.id} gained {income} {res_map[ideo_type]}.")

        self._check_resource_cap()

    def _check_resource_cap(self):
        if self.current_player.total_resources > 12:
            overflow = self.current_player.total_resources - 12
            logger.warning(f"Player {self.current_player.id} over resource cap! Must discard {overflow}.")
            to_discard = self.current_controller.handle_discard(overflow)
            for res_type in to_discard:
                if self.current_player.resources[res_type] > 0:
                    self.current_player.resources[res_type] -= 1

    def _execute_phase_main_actions(self):
        self.state.phase = GamePhase.MAIN_ACTIONS
        # This is where the player would call various API methods.
        # For the headless engine, we trigger the controller's take_turn_actions.
        self.current_controller.take_turn_actions()

    def _execute_phase_cleanup(self):
        self.state.phase = GamePhase.CLEANUP
        # Resolve headlines
        while self.state.headline_queue:
            card_id = self.state.headline_queue.pop(0)
            logger.info(f"Resolving Headline: {card_id}")
            # Logic for headlines would go here
        
        # Refresh HQ Mat
        while len(self.deck_manager.open_vote_banks) < 3:
            card = self.deck_manager.vote_bank_deck.draw()
            if card:
                self.deck_manager.open_vote_banks.append(card)
            else:
                break

    def _next_turn(self):
        self.state.current_player_index = (self.state.current_player_index + 1) % len(self.state.players)
        if self.state.current_player_index == 0:
            self.state.turn_number += 1
        
        # Check for end game
        all_majorities = True
        for zone in self.state.zones.values():
            if not zone.get_majority_owner():
                all_majorities = False
                break
        
        if all_majorities:
            self.state.is_over = True
            # Calculate winner
            scores = {}
            for zone in self.state.zones.values():
                owner = zone.get_majority_owner()
                if owner:
                    scores[owner] = scores.get(owner, 0) + sum(1 for v in zone.voters if v.owner_id == owner and v.state == VoterState.MAJORITY)
            
            self.state.winner_id = max(scores, key=scores.get) if scores else None
            logger.info(f"Game Over! Winner: {self.state.winner_id}")

    # API Methods for Players
    def buy_influence(self, player_id: str, card_id: str, target_zone_id: str) -> bool:
        if self.current_player.id != player_id or self.state.phase != GamePhase.MAIN_ACTIONS:
            return False
        
        # Find card in HQ Mat
        card = next((c for c in self.deck_manager.open_vote_banks if c.id == card_id), None)
        if not card:
            return False

        # Check cost
        for res in card.cost:
            if self.current_player.resources[res.type] < res.amount:
                return False
        
        # Spend
        for res in card.cost:
            self.current_player.resources[res.type] -= res.amount
        
        # Place voters
        zone = self.state.zones[target_zone_id]
        for _ in range(card.yield_voters):
            if len(zone.voters) < zone.capacity:
                zone.voters.append(VoterPeg(owner_id=player_id))
        
        # Remove card from HQ
        self.deck_manager.open_vote_banks.remove(card)
        self.deck_manager.vote_bank_deck.discard(card)
        
        # Capture logic
        self.board_manager.apply_capture_logic(target_zone_id)
        
        return True

    def gerrymander(self, player_id: str, from_zone_id: str, to_zone_id: str) -> bool:
        if self.current_player.id != player_id or self.state.phase != GamePhase.MAIN_ACTIONS:
            return False
            
        valid, msg = self.board_manager.validate_gerrymander(player_id, from_zone_id, to_zone_id)
        if not valid:
            logger.warning(f"Gerrymander failed: {msg}")
            return False

        # Execute move
        from_zone = self.state.zones[from_zone_id]
        to_zone = self.state.zones[to_zone_id]
        
        voter = next(v for v in from_zone.voters if v.owner_id == player_id and v.state == VoterState.NORMAL)
        from_zone.voters.remove(voter)
        to_zone.voters.append(voter)
        
        # Capture logic for both
        self.board_manager.apply_capture_logic(from_zone_id)
        self.board_manager.apply_capture_logic(to_zone_id)
        
        return True
