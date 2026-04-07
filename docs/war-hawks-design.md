# War Hawks — Game Design Document

## 1. High-Level Concept
- **Genre:** Turn-based strategy, territory control, and resource management.
- **Platform:** Desktop (Python GUI application).
- **Player Count:** 2–4 (local hot-seat to start; network play optional later).
- **Core Fantasy:** Players lead rival ground-based alliances (“War Hawks”) vying for dominance over a fragmented region by expanding territory, managing resources, and waging calculated wars. **There is no airspace layer or air combat; all units and interactions are ground-based.**

## 2. Design Pillars
- **Territory Matters:** Board position, borders, and chokepoints are central to success.
- **Resource-Driven Strategy:** Growth depends on collecting and trading resources to build infrastructure and forces.
- **Risk–Reward Conflict:** Combat is decisive but costly; players must balance aggression with long-term planning.
- **High Clarity, Low Complexity:** Rules should be learnable within minutes, with depth emerging from player interaction.

## 3. Inspirations (Abstract)
War Hawks combines elements from classic **resource-trading hex-board games** and **global territory-conquest wargames**, without copying any rules or content. The game blends:
- Hex-based **resource production and development**.
- **Area control and combat** on a world map of regions.
- **Negotiation and trade** between players.

All rules, names, layouts, and systems are original to this design.

## 4. Setting & Theme
- **World:** A fictional region composed entirely of ground hexes and strategic zones; there is **no separate airspace layer**.
- **Factions:** Each player controls an alliance with a unique emblem and color (e.g., Crimson Talons, Iron Falcons). Faction differences are primarily cosmetic in the base version.
- **Tone:** Semi-realistic military strategy with a stylized map; no graphic violence.

## 5. Game Board & Layout
### 5.1 Board Structure
- The board is composed of **hexagonal tiles** grouped into **regions**.
- For the standard demo layout, the map uses a **single radius-2 hex cluster** (19 hexes total).
- Each **tile** has a **terrain/resource type** that affects production and visuals. In the current implementation, the distribution is:
  - 4 × **Wood**
  - 4 × **Wheat**
  - 4 × **Sheep**
  - 3 × **Brick**
  - 3 × **Ore**
  - 1 × **Desert** (no regular production)
- Tile names, descriptions, and colors are defined in an external **JSON terrain configuration** so they can be easily re-themed without changing code.
- There is no air/sea layer; all tiles are ground terrain.
- **Regions** are contiguous groups of tiles. Controlling all tiles in a region can grant a bonus (e.g., extra production or defense) in future scenarios.

### 5.2 Settlements
- **Settlements** are permanent structures built at **vertices where three hexes meet**, not inside a hex itself.
- Each vertex lies at the intersection of up to three adjacent hex tiles. Settlements are anchored to a specific **vertex** and logically associated with one or more adjacent tiles.
- A settlement belongs to exactly one faction and is tied to:
  - The **vertex** where it is placed, and
  - The **resource hexes adjacent to that vertex** that were used to meet its build requirements (the “supporting resource hexes”).
- In the GUI, vertices are **clickable points**; players place settlements by clicking eligible vertices.
- Settlements cannot be moved once built, but can be captured or destroyed through combat.

### 5.3 Cities
- **Cities** are advanced urban centers that require more resources and conditions to build than settlements.
- A city, like a settlement, is placed at a **vertex where three hexes meet** rather than inside a tile.
- A city belongs to exactly one faction and is tied to:
  - The **vertex** where it is placed, and
  - The **resource hexes adjacent to that vertex** that were used to meet its build requirements (the city’s supporting resource hexes).
- In the GUI, players upgrade a settlement at a vertex to a city by clicking that vertex again (subject to rules and resources).
- Cities typically provide stronger bonuses (production, defense, and free armies) than settlements but are rarer and higher-value targets.

### 5.4 Castles
- **Castles** are fortified upgrades of cities and also occupy **vertices** rather than tile centers.
- If a player has an **army on all supporting resource hexes adjacent to a city’s vertex** (typically three hexes), that city is immediately upgraded to a castle.
- A castle is worth **one more victory point** than a city.
- Castles otherwise behave like cities for most rules (ownership, capture, destruction) but provide stronger end-of-turn army generation (see 6.5).

### 5.5 Roads
- **Roads** are links drawn exactly along the **edges between two adjacent hex tiles**.
- Each edge between two tiles can host **at most one road segment**, which has a **color/owner** indicating which faction currently controls it.
- Roads are **placed and interacted with by clicking edges** on the map in the GUI.
- Roads contribute to **logistics and scoring** (e.g., bonuses for the longest continuous road owned by a single faction).
- **Road color flip rule:** If a player has armies stationed on **resource hexes on both sides of a road segment** that is **not currently their color**, that road segment immediately switches to their color. This can change which player holds any "Longest Road"-style bonus.

### 5.6 Territories & Ownership
- Each tile has an **owner** or is **neutral**.
- Ownership is indicated by color shading and a faction emblem.
- Cities or bases on certain tiles can be **upgraded** to increase production or unit capacity.

## 6. Resources & Economy
### 6.1 Resource Types
Four main resources (all supporting **ground-based** units and structures):
- **Fuel:** Required for moving certain heavy ground units and running logistics.
- **Alloys:** Used to build and upgrade units and bases.
- **Electronics:** Unlocks advanced units and abilities; used for tech upgrades.
- **Supplies:** General logistics for maintaining larger forces and building defensive structures.

### 6.2 Production Phase
At the start of a player’s turn:
- Each owned resource tile produces a fixed amount of its resource **unless it is blocked by an enemy army** (see 6.6).
- City/base levels may modify production (future extension).
- Region control bonuses can give additional resources (future extension).
- The implementation tracks **per-hex production history**, so clicking a resource hex can show how much of each resource it has produced for each faction over the course of the game.

### 6.3 Settlements and Free Armies
- At the **end of a player’s turn**, for **each settlement** that player controls, they gain **one new army unit** (ground-based) that must be placed on a **resource hex adjacent to that settlement**.
- Only resource hexes that **contributed to meeting the build requirements** for that settlement (its supporting resource hexes) are valid placement targets.
- If multiple adjacent supporting resource hexes are available, the player chooses where to place the new army.
- If no eligible resource hex is available (e.g., all are occupied by maxed-out friendly stacks or are no longer valid), the free army from that settlement is skipped for that turn.

### 6.4 Cities and Free Armies
- At the **end of a player’s turn**, for **each city** that player controls, they gain **two new army units** (ground-based) that must be placed on **resource hexes adjacent to that city**.
- As with settlements, only resource hexes that **contributed to meeting the build requirements** for that city (its supporting resource hexes) are valid placement targets.
- The player may:
  - Place both armies on the **same eligible resource hex**, or
  - Split them across **two different eligible resource hexes**, if available.
- If fewer than two eligible placements exist, the player places as many of the two armies as possible; any remaining unplaceable armies from that city are skipped for that turn.

### 6.5 Castles and Free Armies
- At the **end of a player’s turn**, for **each castle** that player controls, they gain **three new army units** (ground-based) that must be placed on **resource hexes adjacent to that castle**.
- As with cities, only resource hexes that **contributed to meeting the build requirements** for that castle (its supporting resource hexes, inherited from the original city) are valid placement targets.
- The player may place these three armies in any combination across eligible resource hexes (all on one hex, split across multiple, etc.), subject to any future stacking limits.
- If fewer than three eligible placements exist, the player places as many of the three armies as possible; any remaining unplaceable armies from that castle are skipped for that turn.

### 6.6 Armies Blocking Resource Collection
- A resource hex that contains **one or more armies belonging to a faction** is treated as **secure for that faction** and **contested for all others**.
- During the Production Phase:
  - The **owning faction** of the armies on that hex may collect resources normally from that hex (subject to general ownership rules).
  - **Other factions** may **not** collect any resources from that hex, even if they have nominal ownership, until they **dislodge or destroy** the defending armies through combat.
- Combat that removes all defending armies from a resource hex immediately makes that hex eligible for production by the victor on subsequent turns (assuming they meet any ownership/control requirements).

### 6.7 Trading
- Players may **offer trades** during their turn:
  - Propose resource-for-resource trades with one other player.
  - Trades must be confirmed by the other player.
- Optional rule: “Market” mode where a neutral exchange sets dynamic prices (future enhancement).

## 7. Units & Combat
### 7.1 Unit Types
All units in War Hawks are **ground-based**; there is **no airspace layer** and no flying units.

Example ground unit categories:
- **Infantry / Ground Troops:** Required to claim and hold tiles and supporting resource hexes.
- **Heavy Units (Tanks, Mechs, etc.):** Slower, more powerful ground units for breaking strong positions.
- **Artillery / Static Defenses:** Stationary or slow-moving units that strengthen defense.
- **Elite Ground Units (e.g., Knights):** Count specially toward the "Dominant Army" VP bonus.

Each unit has stats:
- **Attack**, **Defense**, **Range**, **Move Points**, **Build Cost** (Alloys + Fuel), and **Upkeep** (Supplies).

### 7.2 Movement
- Units have a limited **movement range**, measured in ground tiles per turn.
- Movement cost may vary by terrain: rough or hazardous ground (e.g., mountains, deserts) can restrict or slow units.

### 7.3 Combat Resolution
- When a player moves units into an enemy-controlled tile with defending units:
  1. A **battle** is triggered.
  2. Combat is resolved using dice-like randomness combined with unit stats:
     - Base hit chance derived from Attack vs Defense.
     - Random factor (e.g., 1–100 roll) within bounds to ensure no automatic outcomes.
  3. Casualties are applied to both sides until one side retreats or is eliminated.
  4. If attackers win and have remaining ground troops, they may **occupy** the tile.
- Optional advanced rules: terrain modifiers, weather effects (future extensions).

### 7.4 Fortifications & Bases
- Players can build **fortifications** on certain tiles to increase defense and reduce damage from bombers.
- Upgraded bases increase unit capacity and production, making them prime targets.

## 8. Turn Structure
Each player’s turn consists of phases:
1. **Production Phase**
   - Collect resources from owned tiles and regions.
   - Apply upkeep costs; units in excess may be disbanded or suffer penalties.
2. **Trade/Negotiation Phase**
   - Propose and accept/reject trades with other players.
3. **Build & Upgrade Phase**
   - Spend resources to build units, upgrade bases, and construct fortifications.
4. **Movement & Combat Phase**
   - Move units according to movement rules.
   - Resolve all triggered battles.
5. **Consolidation Phase**
   - Assign occupation of captured tiles.
   - Check victory conditions.

## 9. Victory Conditions
Configurable options (select at game setup):
- **Victory Points (standard):** A player wins immediately when they reach a configurable **VP threshold** (default: **10 VP**).
- **Supremacy:** A player wins by controlling a target percentage of tiles or regions.
- **Capitals:** Each player starts with a capital; eliminating all other capitals wins.
- **Score Victory (extended):** After a fixed number of rounds, victory is determined by total VP from:
  - Structures controlled (settlements, cities, castles)
  - Road network bonuses (e.g., longest continuous controlled road network)
  - Military presence bonuses (largest active army on the board)
  - Special cards and scenario objectives

### 9.1 Victory Points System
- **Base VP threshold:** 10 VP to win by default (configurable in game setup).
- **Structure VP:**
  - Settlement: **1 VP**
  - City: **2 VP**
  - Castle: **3 VP**
- **Network VP:**
  - "Longest Route"-style bonus: **2 VP** awarded to the faction with the **longest continuous connected road network**. (Name/theme can be customized per scenario.)
- **Army VP:**
  - "Dominant Army" bonus: **2 VP** awarded to the faction with the **largest fielded force**, counting designated **elite units (e.g., knights)** plus **standing armies on the board**.
- **Card VP:**
  - Certain **Strategy/Progress cards** may grant **1 VP** each when revealed or conditions are met.

The exact naming of these bonuses (e.g., "Longest Route", "Dominant Army") can be themed per scenario, but the underlying VP values remain consistent unless customized.

## 10. Player Interaction
- **Negotiation & Alliances:** Players may form non-binding alliances and trade deals.
- **Betrayal / Breaking Alliances:** No formal enforcement; betrayal is allowed and becomes part of emergent gameplay.
- **Fog of War (Optional):** Advanced mode where players only see enemy units within sensor range.

## 11. Python GUI Architecture
### 11.1 Technology Choices
- **Language:** Python 3.x
- **GUI Toolkit:** TBD (likely one of):
  - Tkinter (standard library, simpler)
  - PyQt / PySide (richer widgets, better for complex UIs)
- **Data Storage:** In-memory game state with optional JSON save/load.

### 11.2 High-Level Modules
- `core/board.py`
  - Hex grid representation, tiles, regions.
- `core/entities.py`
  - Units, bases, factions, and their attributes.
- `core/rules.py`
  - Turn logic, resource production, combat resolution, victory conditions.
- `core/ai.py` (later)
  - Simple AI players for single-player mode.
- `ui/main_window.py`
  - Main application window, menus, and high-level navigation.
- `ui/board_view.py`
  - Rendering of hex map, tile ownership, and unit positions.
- `ui/panels.py`
  - Side panels for resources, selected tile info, unit build menus.
- `ui/dialogs.py`
  - Trade proposals, game setup, confirmation dialogs.
- `persistence/save_load.py`
  - Save/load game state to/from JSON.

### 11.3 Data Model Overview
- **Tile:**
  - `id`, `q, r` (axial hex coordinates)
  - `type` (resource/terrain type)
  - `owner` (faction id or None)
  - `base_level`, `fortification_level`
- **Unit:**
  - `id`, `type`, `owner`
  - `tile_id`
  - `hp`, `move_points_remaining`
- **Faction:**
  - `id`, `name`, `color`
  - Resource pools: fuel, alloys, electronics, supplies
- **GameState:**
  - Current player, turn number
  - Collections of tiles, units, factions
  - Global settings (victory condition, fog-of-war, etc.).

## 12. GUI Layout Concept
- **Top Bar:**
  - Current player, turn number, phase indicator.
  - Menu items: New Game, Save, Load, Settings.
- **Left Panel:**
  - Player resource summary (icons + values).
  - Active effects and region bonuses.
- **Center Area:**
  - Hex map view with zoom and pan.
  - Click tiles to select; show units and ownership.
- **Right Panel:**
  - Selected tile info: owner, type, production, stationed units.
  - Context actions: move units, build units, upgrade base, fortify.
- **Bottom Bar:**
  - Log of recent events (battles, trades, builds).
  - End Turn button.

## 13. Game Flow (Example Turn)
1. Player A’s Production Phase:
   - Resources are tallied and added to pools.
2. Player A proposes a trade to Player B for extra Fuel.
3. Player A builds 2 Fighters and upgrades a base.
4. Player A moves a group of units toward a contested region.
5. Combat occurs in one tile; results are shown in a battle dialog and log.
6. Player A secures a new region, gaining a bonus.
7. Player A ends turn; Player B begins.

## 14. AI (Future Work)
- **Difficulty Levels:** Simple heuristics initially (e.g., prioritize borders, defend capitals).
- **Behaviors:**
  - Evaluate border strength and odds of battle.
  - Choose trades that support medium-term goals.
  - Avoid overextending into multiple fronts.

## 15. Non-Functional Requirements
- **Performance:** Smooth interaction on typical laptops; modest board sizes.
- **Usability:** Clear visual feedback for ownership, movement range, and combat results.
- **Accessibility:** Colorblind-friendly palettes and readable fonts.
- **Modularity:** Separation between rules (core) and GUI so future versions can reuse the engine.

## 16. Future Extensions
- Online multiplayer (socket-based server or simple relay).
- Map editor for custom boards.
- Alternative scenarios with unique regional bonuses.
- Additional unit types and faction-specific perks.
- Campaign mode with linked scenarios.

---
This document defines an original strategy game concept inspired by broad mechanics from classic board and war games, without reusing any copyrighted rules, names, art, or text from existing titles.
