import threading
from fastapi import FastAPI, HTTPException, Body
from fastapi.middleware.cors import CORSMiddleware
from typing import Dict, List, Optional
from loguru import logger
from pydantic import BaseModel

from src.engine.core import SHASNEngine
from src.models.game_state import PlayerState, ZoneState
from src.api.web_player import WebHumanPlayer
from src.models.enums import ResourceType

app = FastAPI(title="SHASN Game Engine API")

# Enable CORS for the React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global Engine Instance
engine: Optional[SHASNEngine] = None
engine_thread: Optional[threading.Thread] = None

class PlayerConfig(BaseModel):
    name: str

class GameConfig(BaseModel):
    players: List[PlayerConfig]

@app.post("/game/init")
async def init_game(config: GameConfig):
    global engine, engine_thread
    
    # 2-4 players supported
    if len(config.players) < 2 or len(config.players) > 4:
        raise HTTPException(status_code=400, detail="Must have 2-4 players.")

    players = [
        PlayerState(id=f"p{i+1}", name=p.name, color=["#FF4D4D", "#4D79FF", "#4DFF88", "#FFD700"][i])
        for i, p in enumerate(config.players)
    ]
    
    # Full 9-zone SHASN board as per physical game map
    zones = {
        "NW": ZoneState(id="NW", name="North West", capacity=11, volatile_slots=1,
                        adjacent_zones={"N", "W"}),
        "N":  ZoneState(id="N",  name="North",      capacity=21, volatile_slots=1,
                        adjacent_zones={"NW", "NE", "W", "C", "E"}),
        "NE": ZoneState(id="NE", name="North East",  capacity=11, volatile_slots=1,
                        adjacent_zones={"N", "E"}),
        "W":  ZoneState(id="W",  name="West",        capacity=17, volatile_slots=1,
                        adjacent_zones={"NW", "SW", "N", "C", "S"}),
        "C":  ZoneState(id="C",  name="Central",     capacity=9,  volatile_slots=1,
                        adjacent_zones={"N", "S", "W", "E"}),
        "E":  ZoneState(id="E",  name="East",        capacity=17, volatile_slots=1,
                        adjacent_zones={"NE", "SE", "N", "C", "S"}),
        "SW": ZoneState(id="SW", name="South West",  capacity=11, volatile_slots=1,
                        adjacent_zones={"W", "S"}),
        "S":  ZoneState(id="S",  name="South",       capacity=21, volatile_slots=2,
                        adjacent_zones={"SW", "SE", "W", "C", "E"}),
        "SE": ZoneState(id="SE", name="South East",  capacity=11, volatile_slots=1,
                        adjacent_zones={"E", "S"}),
    }
    
    controllers = {p.id: WebHumanPlayer(p.id) for p in players}
    
    engine = SHASNEngine(players, zones, controllers)
    
    # Start engine in background thread
    engine_thread = threading.Thread(target=engine.start_game, daemon=True)
    engine_thread.start()
    
    return {"status": "initialized", "game_id": engine.state.game_id}

@app.get("/game/state")
async def get_state():
    if not engine:
        raise HTTPException(status_code=404, detail="Game not initialized")
    
    # Construct a UI-friendly state
    current_player = engine.current_player
    controller = engine.controllers[current_player.id]
    
    return {
        "state": engine.state.model_dump(),
        "waiting_for": controller.waiting_for if isinstance(controller, WebHumanPlayer) else None,
        "hq_mat": [c.model_dump() for c in engine.deck_manager.open_vote_banks]
    }

class PlayerInput(BaseModel):
    player_id: str
    value: str

@app.post("/game/input")
async def provide_input(payload: PlayerInput):
    if not engine:
        raise HTTPException(status_code=404, detail="Game not initialized")
    
    player_id = payload.player_id
    value = payload.value
    
    controller = engine.controllers.get(player_id)
    if not controller or not isinstance(controller, WebHumanPlayer):
        raise HTTPException(status_code=400, detail="Invalid player or controller")
    
    # Push input into the queue
    controller.input_queue.put(value)
    return {"status": "received"}

@app.post("/game/action/influence")
async def influence(player_id: str, card_id: str, zone_id: str):
    if not engine:
        raise HTTPException(status_code=404, detail="Game not initialized")
    
    success = engine.buy_influence(player_id, card_id, zone_id)
    if not success:
        raise HTTPException(status_code=400, detail="Action failed: check phase or resources")
    
    return {"status": "success"}

@app.post("/game/action/gerrymander")
async def gerrymander(player_id: str, from_zone: str, to_zone: str):
    if not engine:
        raise HTTPException(status_code=404, detail="Game not initialized")
    
    success = engine.gerrymander(player_id, from_zone, to_zone)
    if not success:
        raise HTTPException(status_code=400, detail="Action failed: invalid move")
    
    return {"status": "success"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
