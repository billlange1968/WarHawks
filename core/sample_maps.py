"""Sample map and game-state factories for War Hawks.

Provides tiny demo setups useful for testing rules like
settlement/city army generation.
"""

from __future__ import annotations

from typing import Dict

from .board import GameBoard, Tile, TileType, Road
from .entities import Faction, Settlement, City
from .rules import GameState, TurnPhase


def create_demo_game_state() -> GameState:
    """Create a small demo game state with two factions,
    a few resource tiles, a settlement, and a city.

    This is intended for quick manual testing, not for
    production gameplay.
    """

    board = GameBoard()

    # Build a 19-hex board: all coordinates with hex distance <= 2.
    coords: list[tuple[int, int]] = []
    radius = 2
    for q in range(-radius, radius + 1):
        for r in range(-radius, radius + 1):
            s = -q - r
            if max(abs(q), abs(r), abs(s)) <= radius:
                coords.append((q, r))
    coords.sort(key=lambda qr: (qr[1], qr[0]))  # deterministic order

    # Define the terrain distribution: 4 wood, 4 wheat, 4 sheep,
    # 3 brick, 3 ore, 1 desert.
    terrain_sequence = (
        [TileType.WOOD] * 4
        + [TileType.WHEAT] * 4
        + [TileType.SHEEP] * 4
        + [TileType.BRICK] * 3
        + [TileType.ORE] * 3
        + [TileType.DESERT]
    )
    assert len(terrain_sequence) == len(coords)

    for idx, (q, r) in enumerate(coords, start=1):
        tile_type = terrain_sequence[idx - 1]
        board.add_tile(Tile(id=idx, q=q, r=r, type=tile_type))

    # Create simple roads between neighboring tiles for demo purposes
    road_id = 1
    seen_edges: set[tuple[int, int]] = set()
    for tile in board.all_tiles():
        for neighbor in board.neighbors_of(tile):
            a, b = sorted((tile.id, neighbor.id))
            edge = (a, b)
            if edge in seen_edges:
                continue
            seen_edges.add(edge)
            board.add_road(Road(id=road_id, tile_a_id=a, tile_b_id=b, owner_id=None))
            road_id += 1

    factions: Dict[int, Faction] = {
        1: Faction(id=1, name="Crimson Talons", color="#cc3333", fuel=5, alloys=5, electronics=3, supplies=5),
        2: Faction(id=2, name="Azure Wings", color="#3366cc", fuel=5, alloys=5, electronics=3, supplies=5),
    }

    # Assign initial ownership of some tiles to each faction.
    # First few resource tiles go to faction 1, next few to faction 2.
    owned_by_f1 = {2, 3, 4, 5}
    owned_by_f2 = {6, 7, 8, 9}
    for tid in owned_by_f1:
        if tid in board.tiles:
            board.tiles[tid].owner_id = 1
    for tid in owned_by_f2:
        if tid in board.tiles:
            board.tiles[tid].owner_id = 2

    settlements: Dict[int, Settlement] = {
        1: Settlement(
            id=1,
            owner_id=1,
            tile_id=1,
            supporting_resource_tile_ids=[2, 3],
        ),
    }

    cities: Dict[int, City] = {
        1: City(
            id=1,
            owner_id=1,
            tile_id=1,
            supporting_resource_tile_ids=[4, 5, 6],
        ),
    }

    state = GameState(
        board=board,
        factions=factions,
        settlements=settlements,
        cities=cities,
    )
    state.current_faction_id = 1
    state.phase = TurnPhase.PRODUCTION
    return state
