import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { motion, AnimatePresence } from 'framer-motion';
import { Wallet, Users, Zap, Shield, Activity } from 'lucide-react';
import SHASNBoard from './SHASNBoard';

const API_BASE = 'http://localhost:8000';

function App() {
  const [gameState, setGameState] = useState(null);
  const [waitingFor, setWaitingFor] = useState(null);
  const [hqMat, setHqMat] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [selectedZone, setSelectedZone] = useState(null);
  const [pendingInfluenceZone, setPendingInfluenceZone] = useState(null);

  // Configuration State
  const [isConfiguring, setIsConfiguring] = useState(false);
  const [playerCount, setPlayerCount] = useState(2);
  const [playerNames, setPlayerNames] = useState(['Player 1', 'Player 2']);

  const fetchState = async () => {
    try {
      const res = await axios.get(`${API_BASE}/game/state`);
      setGameState(res.data.state);
      setWaitingFor(res.data.waiting_for);
      setHqMat(res.data.hq_mat);
      setLoading(false);
      setIsConfiguring(false);
    } catch (err) {
      if (err.response?.status === 404) {
        setIsConfiguring(true);
        setLoading(false);
      } else {
        setError("Backend not reachable. Start the Python server first.");
        setLoading(false);
      }
    }
  };

  const initGame = async () => {
    setLoading(true);
    try {
      const config = {
        players: playerNames.slice(0, playerCount).map(name => ({ name }))
      };
      await axios.post(`${API_BASE}/game/init`, config);
      await fetchState();
    } catch (err) {
      setError("Failed to initialize game.");
      setLoading(false);
    }
  };

  useEffect(() => {
    if (!isConfiguring) {
      const interval = setInterval(fetchState, 1000);
      return () => clearInterval(interval);
    }
  }, [isConfiguring]);

  const handleInput = async (value) => {
    const currentPlayerId = gameState.players[gameState.current_player_index].id;
    try {
      await axios.post(`${API_BASE}/game/input`, { player_id: currentPlayerId, value });
      // Instant refetch for snappy UI
      fetchState();
    } catch (err) {
      console.error(err);
    }
  };

  const handleZoneClick = (zoneId) => {
    if (gameState?.phase !== 'Main Actions') return;
    setSelectedZone(zoneId);
    if (hqMat.length > 0) {
      setPendingInfluenceZone(zoneId);
    }
  };

  const handleInfluenceCard = async (cardId) => {
    if (!pendingInfluenceZone) return;
    const currentPlayerId = gameState.players[gameState.current_player_index].id;
    try {
      await axios.post(`${API_BASE}/game/action/influence?player_id=${currentPlayerId}&card_id=${cardId}&zone_id=${pendingInfluenceZone}`);
      setPendingInfluenceZone(null);
      setSelectedZone(null);
      fetchState();
    } catch (err) {
      alert('Influence failed: check resources or phase.');
    }
  };

  if (loading) return <div className="modal-overlay"><h1>Initializing Political Engine...</h1></div>;
  if (error) return <div className="modal-overlay"><h1>{error}</h1></div>;

  if (isConfiguring) {
    return (
      <div className="modal-overlay" style={{ background: 'var(--bg-color)' }}>
        <div className="glass card" style={{ padding: '40px', width: '400px' }}>
          <h2 style={{ color: 'var(--accent-blue)' }}>Game Configuration</h2>
          <div style={{ marginBottom: '20px' }}>
            <label>Number of Players:</label>
            <select 
              value={playerCount} 
              onChange={e => setPlayerCount(Number(e.target.value))}
              style={{ background: 'rgba(255,255,255,0.1)', color: 'white', padding: '8px', width: '100%', marginTop: '8px', border: 'none', borderRadius: '4px' }}
            >
              {[2, 3, 4].map(n => <option key={n} value={n}>{n} Players</option>)}
            </select>
          </div>
          
          <div style={{ marginBottom: '24px' }}>
            <label>Player Names:</label>
            {Array.from({ length: playerCount }).map((_, i) => (
              <input 
                key={i}
                type="text" 
                value={playerNames[i] || `Player ${i+1}`}
                onChange={e => {
                  const newNames = [...playerNames];
                  newNames[i] = e.target.value;
                  setPlayerNames(newNames);
                }}
                style={{ background: 'rgba(255,255,255,0.05)', color: 'white', padding: '8px', width: '100%', marginTop: '8px', border: '1px solid var(--border-color)', borderRadius: '4px', boxSizing: 'border-box' }}
              />
            ))}
          </div>

          <div style={{ fontSize: '0.8rem', color: 'var(--text-dim)', marginBottom: '20px' }}>
            Initial Resources will be scaled based on turn order (P1 gets 1, P2 gets 2, etc.) to offset First Player Advantage.
          </div>

          <button onClick={initGame} style={{ width: '100%' }}>Start Campaign</button>
        </div>
      </div>
    );
  }

  const currentPlayer = gameState.players[gameState.current_player_index];

  return (
    <div className="shasn-grid">
      {/* Sidebar: Player Info & HQ Mat */}
      <div className="sidebar">
        <div className="glass card" style={{ borderColor: currentPlayer.color }}>
          <h2 style={{ color: currentPlayer.color, margin: 0 }}>{currentPlayer.name}'s Turn</h2>
          <p style={{ color: 'var(--text-dim)', fontSize: '0.8rem' }}>Phase: {gameState.phase}</p>
          
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '8px', marginTop: '16px' }}>
            <ResourceItem icon={<Wallet size={16}/>} label="Funds" value={currentPlayer.resources.Funds} />
            <ResourceItem icon={<Activity size={16}/>} label="Media" value={currentPlayer.resources.Media} />
            <ResourceItem icon={<Zap size={16}/>} label="Clout" value={currentPlayer.resources.Clout} />
            <ResourceItem icon={<Shield size={16}/>} label="Trust" value={currentPlayer.resources.Trust} />
          </div>
        </div>

        <h3 style={{ margin: '8px 0' }}>HQ Mat (Open Influences)</h3>
        {hqMat.map(card => (
          <motion.div 
            key={card.id} 
            className="glass card"
            whileHover={{ scale: 1.02 }}
            style={{ borderColor: pendingInfluenceZone ? '#4dff88' : 'transparent', cursor: 'pointer' }}
            onClick={() => {
              if (pendingInfluenceZone) {
                handleInfluenceCard(card.id);
              } else {
                alert('Click a zone on the map first, then select this card to place voters there.');
              }
            }}
          >
            <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '8px' }}>
              <span style={{ fontWeight: 'bold' }}>Yield: {card.yield_voters} Voters</span>
              <span style={{ color: 'var(--accent-blue)' }}>{card.cost.map(c => `${c.amount} ${c.type}`).join(', ')}</span>
            </div>
            <div style={{ fontSize: '0.8rem', color: 'var(--text-dim)' }}>
              Target any zone to occupy slots.
            </div>
          </motion.div>
        ))}

        {pendingInfluenceZone && (
          <motion.div
            initial={{ opacity: 0, y: -8 }} animate={{ opacity: 1, y: 0 }}
            style={{
              background: 'rgba(77,255,136,0.12)',
              border: '1px solid #4dff88',
              borderRadius: '8px',
              padding: '10px 14px',
              fontSize: '0.82rem',
              color: '#4dff88',
              marginBottom: '8px',
            }}
          >
            🗺️ Zone <strong>{pendingInfluenceZone}</strong> selected. Now click a card above to place voters there.
            <button 
              className="secondary" 
              style={{ marginLeft: '8px', padding: '2px 8px', fontSize: '0.7rem' }}
              onClick={() => { setPendingInfluenceZone(null); setSelectedZone(null); }}
            >Cancel</button>
          </motion.div>
        )}

        {gameState.phase === 'Main Actions' && (
           <button onClick={() => handleInput("end_turn")} style={{ marginTop: '10px' }}>End Turn</button>
        )}
      </div>

      {/* Board Visualization */}
      <div className="board-container">
        <SHASNBoard
          zones={gameState.zones}
          players={gameState.players}
          selectedZone={selectedZone}
          onZoneClick={handleZoneClick}
        />
      </div>

      {/* Modals for Waiting State */}
      <AnimatePresence>
        {waitingFor && waitingFor.type === 'dilemma' && (
          <motion.div 
            initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}
            className="modal-overlay"
          >
            <motion.div 
              initial={{ y: 50 }} animate={{ y: 0 }}
              className="glass dilemma-card"
            >
              <h4 style={{ color: 'var(--accent-blue)', textTransform: 'uppercase' }}>Ideology Dilemma</h4>
              <h2 style={{ fontSize: '1.8rem', margin: '24px 0' }}>{waitingFor.card.question}</h2>
              
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '16px' }}>
                <button className="secondary" onClick={() => handleInput("A")}>
                  <div style={{ fontSize: '0.7rem', opacity: 0.6 }}>OPTION A</div>
                  {waitingFor.card.option_a.text}
                </button>
                <button className="secondary" onClick={() => handleInput("B")}>
                  <div style={{ fontSize: '0.7rem', opacity: 0.6 }}>OPTION B</div>
                  {waitingFor.card.option_b.text}
                </button>
              </div>
              <div style={{ marginTop: '20px', fontSize: '0.8rem', color: 'var(--text-dim)' }}>
                * Rewards are hidden (Secret Yield)
              </div>
            </motion.div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}

function ResourceItem({ icon, label, value }) {
  const [isHovered, setIsHovered] = useState(false);

  return (
    <div 
      className="resource-pill" 
      onMouseEnter={() => setIsHovered(true)}
      onMouseLeave={() => setIsHovered(false)}
      style={{ cursor: 'help', position: 'relative' }}
    >
      <span style={{ opacity: 0.7 }}>{icon}</span>
      <span>{value}</span>
      
      <AnimatePresence>
        {isHovered && (
          <motion.div
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: 10 }}
            style={{
              position: 'absolute',
              bottom: '100%',
              left: '50%',
              transform: 'translateX(-50%)',
              marginBottom: '8px',
              padding: '4px 8px',
              background: 'var(--accent-blue)',
              color: 'white',
              fontSize: '0.7rem',
              borderRadius: '4px',
              whiteSpace: 'nowrap',
              zIndex: 10,
              boxShadow: '0 4px 12px rgba(0,0,0,0.5)'
            }}
          >
            {label}
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}

export default App;
