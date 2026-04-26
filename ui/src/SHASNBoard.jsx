import React from 'react';

/**
 * SHASN Board Map - SVG Implementation
 * Layout based on physical game board. All coordinates in a 1000x600 viewBox.
 *
 * Zone layout (approximate screen positions):
 *
 *        [NW]     [  N  ]     [NE]
 *        [W ]   [C][E]
 *        [SW]     [  S  ]     [SE]
 *
 * The board is organized as a 3-column layout:
 *   Left col: NW (top), W (mid), SW (bot)
 *   Center:   N (top spans), C (center), S (bot spans)
 *   Right col: NE (top), E (mid), SE (bot)
 */

// ─── Zone polygon paths (in a 1000×580 coordinate space) ──────────────────────
// These roughly match the physical map's irregular boundaries
const ZONE_PATHS = {
  NW: "M 30,60  L 195,60  L 195,245 L 30,245 Z",
  N:  "M 200,30 L 600,30  L 600,260 L 200,260 Z",
  NE: "M 605,60  L 770,60  L 770,245 L 605,245 Z",
  W:  "M 30,250  L 305,250 L 305,335 L 30,335 Z",
  C:  "M 310,265 L 495,265 L 495,335 L 310,335 Z",
  E:  "M 500,250 L 770,250 L 770,335 L 500,335 Z",
  SW: "M 30,340  L 195,340 L 195,520 L 30,520 Z",
  S:  "M 200,340 L 600,340 L 600,560 L 200,560 Z",
  SE: "M 605,340 L 770,340 L 770,520 L 605,520 Z",
};

// ─── Label positions (center of each zone) ────────────────────────────────────
const ZONE_LABELS = {
  NW: { x: 112, y: 152, abbr: "NW", name: "NORTH\nWEST",    cap: "6/11" },
  N:  { x: 400, y: 145, abbr: "N",  name: "NORTH",           cap: "11/21" },
  NE: { x: 687, y: 152, abbr: "NE", name: "NORTH\nEAST",    cap: "6/11" },
  W:  { x: 167, y: 292, abbr: "W",  name: "WEST",            cap: "9/17" },
  C:  { x: 402, y: 300, abbr: "C",  name: "CENTRAL",         cap: "5/9" },
  E:  { x: 635, y: 292, abbr: "E",  name: "EAST",            cap: "9/17" },
  SW: { x: 112, y: 430, abbr: "SW", name: "SOUTH\nWEST",    cap: "6/11" },
  S:  { x: 400, y: 450, abbr: "S",  name: "SOUTH",           cap: "11/21" },
  SE: { x: 687, y: 430, abbr: "SE", name: "SOUTH\nEAST",    cap: "6/11" },
};

// ─── Voter peg grid generators ─────────────────────────────────────────────────
// Generates a grid of peg positions for a rectangular zone area.
function makeGrid(x0, y0, cols, rows, spacing = 28) {
  const spots = [];
  for (let r = 0; r < rows; r++) {
    for (let c = 0; c < cols; c++) {
      spots.push({ cx: x0 + c * spacing, cy: y0 + r * spacing });
    }
  }
  return spots;
}

// Pre-computed peg positions per zone (laid inside each polygon)
const ZONE_PEGS = {
  NW: makeGrid(50,  80,  3, 4),                 // 11 -> use 11 of 12
  N:  makeGrid(225, 50,  7, 3),                 // 21
  NE: makeGrid(625, 80,  3, 4),                 // 11 -> use 11 of 12
  W:  [...makeGrid(50,  262, 5, 1, 46), ...makeGrid(50, 308, 4, 1, 46)], // 9
  C:  makeGrid(325, 270, 3, 3, 28),             // 9
  E:  [...makeGrid(520, 262, 5, 1, 46), ...makeGrid(520, 308, 4, 1, 46)], // 9
  SW: makeGrid(50,  355, 3, 4),                 // 11 -> use 11 of 12
  S:  makeGrid(225, 355, 7, 3),                 // 21
  SE: makeGrid(625, 355, 3, 4),                 // 11 -> use 11 of 12
};

// Trim to actual capacity (the grid generators may produce 1 extra)
const ZONE_CAPACITIES = { NW:11, N:21, NE:11, W:17, C:9, E:17, SW:11, S:21, SE:11 };
const ZONE_VOLATILE_COUNTS = { NW:1, N:1, NE:1, W:1, C:1, E:1, SW:1, S:2, SE:1 };

Object.keys(ZONE_PEGS).forEach(zid => {
  ZONE_PEGS[zid] = ZONE_PEGS[zid].slice(0, ZONE_CAPACITIES[zid]);
  // Mark the last N slots as volatile
  const vCount = ZONE_VOLATILE_COUNTS[zid];
  ZONE_PEGS[zid].forEach((peg, i) => {
    peg.isVolatile = i >= ZONE_PEGS[zid].length - vCount;
  });
});

// ─── Main Map Component ─────────────────────────────────────────────────────────
export default function SHASNBoard({ zones, players, onZoneClick, selectedZone }) {
  // Build a lookup: zone_id -> { voters, owner color per slot }
  const playerColorMap = {};
  if (players) players.forEach(p => { playerColorMap[p.id] = p.color; });

  function getZoneFillColor(zoneId) {
    if (!zones || !zones[zoneId]) return 'rgba(255,255,255,0.03)';
    const zone = zones[zoneId];
    // Find majority owner
    const counts = {};
    zone.voters.forEach(v => { counts[v.owner_id] = (counts[v.owner_id] || 0) + 1; });
    const threshold = Math.floor(zone.capacity / 2) + 1;
    const majorityOwner = Object.entries(counts).find(([, c]) => c >= threshold)?.[0];
    if (majorityOwner) {
      const col = playerColorMap[majorityOwner] || '#ffffff';
      return col + '28'; // ~15% alpha
    }
    return 'rgba(255,255,255,0.03)';
  }

  function getZoneStrokeColor(zoneId) {
    if (!zones || !zones[zoneId]) return 'rgba(255,255,255,0.2)';
    const zone = zones[zoneId];
    const counts = {};
    zone.voters.forEach(v => { counts[v.owner_id] = (counts[v.owner_id] || 0) + 1; });
    const threshold = Math.floor(zone.capacity / 2) + 1;
    const majorityOwner = Object.entries(counts).find(([, c]) => c >= threshold)?.[0];
    if (majorityOwner) return playerColorMap[majorityOwner] || '#ffffff';
    if (selectedZone === zoneId) return '#4d79ff';
    return 'rgba(255,255,255,0.2)';
  }

  function getPegColor(zoneId, pegIndex) {
    if (!zones || !zones[zoneId]) return null;
    const voter = zones[zoneId].voters[pegIndex];
    if (!voter) return null;
    return playerColorMap[voter.owner_id] || '#888';
  }

  function isPegMajority(zoneId, pegIndex) {
    if (!zones || !zones[zoneId]) return false;
    const voter = zones[zoneId].voters[pegIndex];
    return voter?.state === 'Majority';
  }

  return (
    <svg
      viewBox="0 0 800 590"
      width="100%"
      height="100%"
      style={{ display: 'block' }}
      xmlns="http://www.w3.org/2000/svg"
    >
      {/* ── Background tint ─────────────────────────────────────────── */}
      <rect width="800" height="590" fill="#0d0d10" rx="16"/>

      {/* ── Zones ───────────────────────────────────────────────────── */}
      {Object.entries(ZONE_PATHS).map(([zid, path]) => (
        <g key={zid} onClick={() => onZoneClick && onZoneClick(zid)} style={{ cursor: 'pointer' }}>
          <path
            d={path}
            fill={getZoneFillColor(zid)}
            stroke={getZoneStrokeColor(zid)}
            strokeWidth={selectedZone === zid ? 2.5 : 1.5}
            rx="4"
          />
        </g>
      ))}

      {/* ── Voter Pegs ──────────────────────────────────────────────── */}
      {Object.entries(ZONE_PEGS).map(([zid, pegs]) =>
        pegs.map((peg, i) => {
          const color = getPegColor(zid, i);
          const isMaj = isPegMajority(zid, i);
          const isVol = peg.isVolatile;
          return (
            <g key={`${zid}_${i}`}>
              {/* Volatile ring */}
              {isVol && (
                <circle
                  cx={peg.cx} cy={peg.cy} r={10}
                  fill="none"
                  stroke="rgba(255,220,100,0.7)"
                  strokeWidth={2}
                  strokeDasharray="4 2"
                />
              )}
              {/* Peg base */}
              <circle
                cx={peg.cx} cy={peg.cy} r={8}
                fill={color || 'rgba(255,255,255,0.08)'}
                stroke={color ? (isMaj ? '#fff' : 'rgba(255,255,255,0.3)') : 'rgba(255,255,255,0.15)'}
                strokeWidth={isMaj ? 2 : 1}
              />
              {/* Majority square marker */}
              {isMaj && (
                <rect
                  x={peg.cx - 3} y={peg.cy - 3} width={6} height={6}
                  fill="#fff" rx={1}
                />
              )}
            </g>
          );
        })
      )}

      {/* ── Zone Labels ─────────────────────────────────────────────── */}
      {Object.entries(ZONE_LABELS).map(([zid, lbl]) => (
        <g key={`lbl_${zid}`} pointerEvents="none">
          <text
            x={lbl.x} y={lbl.y - 8}
            textAnchor="middle"
            fill="rgba(255,255,255,0.5)"
            fontSize="9"
            fontFamily="Inter, sans-serif"
            letterSpacing="1"
          >
            {lbl.name.replace('\n', ' ')}
          </text>
          <text
            x={lbl.x} y={lbl.y + 4}
            textAnchor="middle"
            fill="rgba(255,255,255,0.8)"
            fontSize="11"
            fontWeight="bold"
            fontFamily="Outfit, sans-serif"
          >
            {lbl.cap}
          </text>
        </g>
      ))}

      {/* ── Adjacency connectors (decorative dashed lines) ──────────── */}
      <line x1="195" y1="152" x2="200" y2="145" stroke="rgba(255,255,255,0.07)" strokeDasharray="3 3"/>
      <line x1="600" y1="145" x2="605" y2="152" stroke="rgba(255,255,255,0.07)" strokeDasharray="3 3"/>
      <line x1="112" y1="245" x2="112" y2="250" stroke="rgba(255,255,255,0.07)" strokeDasharray="3 3"/>
      <line x1="687" y1="245" x2="687" y2="250" stroke="rgba(255,255,255,0.07)" strokeDasharray="3 3"/>
      <line x1="112" y1="335" x2="112" y2="340" stroke="rgba(255,255,255,0.07)" strokeDasharray="3 3"/>
      <line x1="687" y1="335" x2="687" y2="340" stroke="rgba(255,255,255,0.07)" strokeDasharray="3 3"/>
      <line x1="195" y1="430" x2="200" y2="450" stroke="rgba(255,255,255,0.07)" strokeDasharray="3 3"/>
      <line x1="600" y1="450" x2="605" y2="430" stroke="rgba(255,255,255,0.07)" strokeDasharray="3 3"/>

      {/* ── Legend ──────────────────────────────────────────────────── */}
      <g transform="translate(12, 556)">
        <circle cx={8} cy={8} r={6} fill="rgba(255,255,255,0.1)" stroke="rgba(255,255,255,0.2)" strokeWidth={1}/>
        <text x={18} y={12} fill="rgba(255,255,255,0.4)" fontSize="9" fontFamily="Inter">Empty</text>

        <circle cx={65} cy={8} r={6} fill="#4d79ff" stroke="rgba(255,255,255,0.3)" strokeWidth={1}/>
        <text x={75} y={12} fill="rgba(255,255,255,0.4)" fontSize="9" fontFamily="Inter">Occupied</text>

        <circle cx={135} cy={8} r={6} fill="#4d79ff"/>
        <rect x={132} y={5} width={6} height={6} fill="#fff" rx={1}/>
        <text x={145} y={12} fill="rgba(255,255,255,0.4)" fontSize="9" fontFamily="Inter">Majority</text>

        <circle cx={205} cy={8} r={8} fill="none" stroke="rgba(255,220,100,0.7)" strokeWidth={2} strokeDasharray="4 2"/>
        <text x={218} y={12} fill="rgba(255,255,255,0.4)" fontSize="9" fontFamily="Inter">Volatile</text>
      </g>
    </svg>
  );
}
