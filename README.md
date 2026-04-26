# SHASN Digital Engine

A headless Python-based game engine for the SHASN board game with a premium React frontend.

## Features
- **Headless Engine**: Robust logic for game mechanics, ideology tracking, and resource management.
- **Dynamic Deck Management**: Data-driven card system for dilemmas and mandates.
- **Premium UI**: Modern React frontend built with Vite and TailwindCSS (planned/integrated).
- **Extensible Architecture**: Easy to add new ideologies, cards, and game modes.

## Structure
- `src/`: Python game engine source code.
- `ui/`: React frontend source code.
- `tests/`: Engine unit tests.
- `data/`: Game data including card definitions.

## Getting Started

### Engine
1. Install dependencies: `pip install -r requirements.txt`
2. Run the game: `python src/main.py`

### UI
1. Navigate to `ui/`: `cd ui`
2. Install dependencies: `npm install`
3. Run dev server: `npm run dev`

## Documentation
- [SHASN Digital Implementation Guide.md](SHASN%20Digital%20Implementation%20Guide.md)
- [ideology_details.md](ideology_details.md)
