# War Hawks

A turn-based strategy game of territory control and resource management for 2–4 players, built as a Python desktop application.

## Screenshots

### Main Game Window
![Main game window](docs/screenshots/main_window.png)

19-hex board at game start — **Turn 1 · Crimson Talons · Production**. Terrain types, faction ownership dots, the initial settlement (triangle), and starting road are all visible.

### After End Turn
![Board after Crimson Talons ends their first turn](docs/screenshots/after_end_turn.png)

Turn advances to **Azure Wings · Production**. Crimson Talons' road is drawn in red; the bottom log shows army spawns and VP totals from the end-of-turn rules.

## Documentation

- [Game Design Document](docs/war-hawks-design.md) — Full design spec: board layout, resources, units, turn structure, victory conditions, GUI architecture, implementation status, and screenshots.

## Project Structure

```
main.py            # Application entry point
core/              # Game logic (board, entities, rules, sample maps)
data/              # Terrain type definitions (terrain_types.json)
docs/              # Design documentation and screenshots
persistence/       # JSON save/load
ui/                # Tkinter GUI (main window, board view, panels, dialogs)
```

## Getting Started

```bash
python main.py
```

Requires Python 3.x — no third-party packages needed (Tkinter is included in the standard library).
