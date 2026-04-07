"""Board and tile representations for War Hawks.

Defines a hex-based board using axial coordinates (q, r).
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import json


class TileType(str, Enum):
    # Legacy/demo types (may be phased out later)
    FUEL_FIELD = "fuel_field"
    ALLOY_MINE = "alloy_mine"
    ELECTRONICS_LAB = "electronics_lab"
    FOOD_FARM = "food_farm"
    NEUTRAL = "neutral"

    # Terrain types for the 19-hex board
    WOOD = "wood"
    WHEAT = "wheat"
    SHEEP = "sheep"
    BRICK = "brick"
    ORE = "ore"
    DESERT = "desert"


@dataclass
class Tile:
    id: int
    q: int
    r: int
    type: TileType
    owner_id: Optional[int] = None
    base_level: int = 0
    fortification_level: int = 0


@dataclass
class Road:
    """Represents a road segment between two adjacent tiles.

    ``owner_id`` is the faction that currently controls the road,
    or ``None`` if neutral.
    """

    id: int
    tile_a_id: int
    tile_b_id: int
    owner_id: Optional[int] = None


class GameBoard:
    """Hex-based board using axial coordinates.

    For now this is a simple container; map generation and region logic
    can be added later.
    """

    # Axial hex directions (q, r)
    _AXIAL_DIRECTIONS: Tuple[Tuple[int, int], ...] = (
        (1, 0),
        (1, -1),
        (0, -1),
        (-1, 0),
        (-1, 1),
        (0, 1),
    )

    def __init__(self) -> None:
        self.tiles: Dict[int, Tile] = {}
        # Map axial coordinates (q, r) to tile IDs for fast neighbor lookups.
        self._coord_index: Dict[Tuple[int, int], int] = {}
        # Road segments keyed by ID.
        self.roads: Dict[int, Road] = {}
        # Terrain metadata loaded from JSON (shared across boards).
        self._terrain_metadata: Dict[TileType, Dict[str, str]] = _load_terrain_metadata()

    def add_tile(self, tile: Tile) -> None:
        self.tiles[tile.id] = tile
        self._coord_index[(tile.q, tile.r)] = tile.id

    def add_road(self, road: Road) -> None:
        """Add a road segment to the board.

        The caller is responsible for ensuring the tiles are adjacent.
        """

        self.roads[road.id] = road

    def get_tile(self, tile_id: int) -> Optional[Tile]:
        return self.tiles.get(tile_id)

    def all_tiles(self) -> List[Tile]:
        return list(self.tiles.values())

    def all_roads(self) -> List[Road]:
        return list(self.roads.values())

    def neighbors_of(self, tile: Tile) -> List[Tile]:
        """Return all existing neighboring tiles around ``tile``.

        Uses axial coordinates with a precomputed coordinate index.
        """

        results: List[Tile] = []
        for dq, dr in self._AXIAL_DIRECTIONS:
            coord = (tile.q + dq, tile.r + dr)
            neighbor_id = self._coord_index.get(coord)
            if neighbor_id is not None:
                neighbor = self.tiles.get(neighbor_id)
                if neighbor is not None:
                    results.append(neighbor)
        return results

    def get_tile_by_coords(self, q: int, r: int) -> Optional[Tile]:
        """Look up a tile by axial coordinates, if present."""

        tile_id = self._coord_index.get((q, r))
        if tile_id is None:
            return None
        return self.tiles.get(tile_id)

    def terrain_info(self, tile_type: TileType) -> Dict[str, str]:
        """Return metadata (name, description, color) for a tile type."""

        return self._terrain_metadata.get(tile_type, {})


_TERRAIN_METADATA_CACHE: Optional[Dict[TileType, Dict[str, str]]] = None


def _load_terrain_metadata() -> Dict[TileType, Dict[str, str]]:
    global _TERRAIN_METADATA_CACHE
    if _TERRAIN_METADATA_CACHE is not None:
        return _TERRAIN_METADATA_CACHE

    result: Dict[TileType, Dict[str, str]] = {}
    try:
        base_dir = Path(__file__).resolve().parent.parent
        data_path = base_dir / "data" / "terrain_types.json"
        data = json.loads(data_path.read_text(encoding="utf-8"))
        for entry in data.get("tiles", []):
            key = entry.get("key")
            if not key:
                continue
            try:
                tt = TileType[key]
            except KeyError:
                # Ignore unknown keys
                continue
            result[tt] = {
                "name": entry.get("name", key.title()),
                "description": entry.get("description", ""),
                "color": entry.get("color", "#cccccc"),
            }
    except Exception:
        # If anything goes wrong, fall back to empty metadata.
        result = {}

    _TERRAIN_METADATA_CACHE = result
    return result
