from typing import Dict, List, Set, Tuple
from ..models.game_state import ZoneState, VoterPeg
from ..models.enums import VoterState
from loguru import logger

class BoardManager:
    def __init__(self, zones: Dict[str, ZoneState]):
        self.zones = zones

    def validate_gerrymander(self, player_id: str, from_zone_id: str, to_zone_id: str) -> Tuple[bool, str]:
        """
        Gerrymander Rules:
        - Only "Normal" (blank-side) voters can be moved.
        - Move from Majority Zone to Adjacent Zone.
        - Move from Adjacent Zone into Majority Zone.
        - Move between two Adjacent Zones sharing a border with the Majority Zone.
        """
        if from_zone_id not in self.zones or to_zone_id not in self.zones:
            return False, "Invalid zone IDs."

        from_zone = self.zones[from_zone_id]
        to_zone = self.zones[to_zone_id]

        # Rule 0: Check if player has a NORMAL, NON-VOLATILE voter in from_zone
        player_voters = [v for v in from_zone.voters if v.owner_id == player_id and v.state == VoterState.NORMAL and not v.is_volatile]
        if not player_voters:
            return False, "No moveable (non-volatile, normal) voters available in source zone."

        # Rule: Adjacency check
        if to_zone_id not in from_zone.adjacent_zones:
            return False, "Zones are not adjacent."

        # To simplify initial implementation, we check if either zone is a majority owned by the player
        # or if they both share a border with a majority zone owned by the player.
        
        owned_majorities = [z_id for z_id, z in self.zones.items() if z.get_majority_owner() == player_id]
        
        if not owned_majorities:
            return False, "Player does not own any majorities required for Gerrymandering."

        # Case 1: from_zone is a majority
        if from_zone_id in owned_majorities:
            return True, "Valid: Moving from owned majority."

        # Case 2: to_zone is a majority
        if to_zone_id in owned_majorities:
            return True, "Valid: Moving into owned majority."

        # Case 3: Both share a border with an owned majority
        for m_id in owned_majorities:
            m_zone = self.zones[m_id]
            if from_zone_id in m_zone.adjacent_zones and to_zone_id in m_zone.adjacent_zones:
                return True, f"Valid: Moving between zones adjacent to majority {m_id}."

        return False, "Move does not follow Gerrymandering rules (must involve or be adjacent to an owned majority)."

    def apply_capture_logic(self, zone_id: str):
        """
        When Current_Voters >= Majority_Threshold:
        - Flip precisely the threshold amount to the 'S' side.
        """
        zone = self.zones[zone_id]
        majority_owner = zone.get_majority_owner()
        
        if not majority_owner:
            return

        # Check if already captured (some pegs are in MAJORITY state)
        already_captured_count = sum(1 for v in zone.voters if v.owner_id == majority_owner and v.state == VoterState.MAJORITY)
        threshold = zone.majority_threshold

        if already_captured_count < threshold:
            logger.info(f"Zone {zone_id} captured by {majority_owner}!")
            # Flip threshold number of normal pegs to majority
            flipped = 0
            for v in zone.voters:
                if v.owner_id == majority_owner and v.state == VoterState.NORMAL:
                    v.state = VoterState.MAJORITY
                    flipped += 1
                    if flipped + already_captured_count >= threshold:
                        break
