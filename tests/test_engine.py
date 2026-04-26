import pytest
from src.engine.core import SHASNEngine
from src.models.game_state import PlayerState, ZoneState, VoterPeg
from src.api.local_player import LocalMockPlayer
from src.models.enums import ResourceType

def test_engine_initialization():
    players = [
        PlayerState(id="p1", name="Player 1", color="Red"),
        PlayerState(id="p2", name="Player 2", color="Blue")
    ]
    
    zones = {
        "z1": ZoneState(id="z1", capacity=11, adjacent_zones={"z2"}),
        "z2": ZoneState(id="z2", capacity=9, adjacent_zones={"z1"})
    }
    
    controllers = {
        "p1": LocalMockPlayer("p1"),
        "p2": LocalMockPlayer("p2")
    }
    
    engine = SHASNEngine(players, zones, controllers)
    engine.deck_manager.load_decks()
    
    # Check setup resources
    engine._setup_initial_resources()
    assert players[0].total_resources == 1
    assert players[1].total_resources == 2

def test_dilemma_resolution():
    players = [PlayerState(id="p1", name="Player 1", color="Red")]
    zones = {"z1": ZoneState(id="z1", capacity=11)}
    controllers = {"p1": LocalMockPlayer("p1")}
    
    engine = SHASNEngine(players, zones, controllers)
    engine.deck_manager.load_decks()
    
    # Run one dilemma
    engine._execute_phase_dilemma()
    
    # MockPlayer picks 'A', which gives 2 Funds in the template
    assert players[0].resources[ResourceType.FUNDS] == 2
    assert players[0].ideology_counts["Capitalist"] == 1

def test_majority_capture():
    players = [PlayerState(id="p1", name="Player 1", color="Red")]
    zones = {"z1": ZoneState(id="z1", capacity=3)} # 3 capacity, threshold is 2
    controllers = {"p1": LocalMockPlayer("p1")}
    
    engine = SHASNEngine(players, zones, controllers)
    
    # Manually place voters
    engine.state.zones["z1"].voters.append(VoterPeg(owner_id="p1"))
    engine.state.zones["z1"].voters.append(VoterPeg(owner_id="p1"))
    
    engine.board_manager.apply_capture_logic("z1")
    
    # Check if they are flipped to MAJORITY
    assert all(v.state == "Majority" for v in engine.state.zones["z1"].voters)
