"""Game entities for War Hawks: units and factions."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, Optional


class UnitType(str, Enum):
    FIGHTER = "fighter"
    BOMBER = "bomber"
    GUNSHIP = "gunship"
    GROUND_TROOPS = "ground_troops"
    ARTILLERY = "artillery"
    KNIGHT = "knight"


class StructureType(str, Enum):
    SETTLEMENT = "settlement"
    CITY = "city"
    CASTLE = "castle"


@dataclass
class UnitStats:
    attack: int
    defense: int
    range: int
    move_points: int
    cost_fuel: int
    cost_alloys: int
    upkeep_supplies: int


@dataclass
class Unit:
    id: int
    type: UnitType
    owner_id: int
    tile_id: int
    hp: int = 100
    move_points_remaining: int = 0


@dataclass
class Faction:
    id: int
    name: str
    color: str
    fuel: int = 0
    alloys: int = 0
    electronics: int = 0
    supplies: int = 0
    # VP-related fields
    vp_from_cards: int = 0
    has_longest_route: bool = False
    has_dominant_army: bool = False
    # Future: tech levels, perks, etc.


@dataclass
class Settlement:
        """Represents a permanent settlement tied to supporting resource hexes.

        - ``tile_id`` is one of the tiles adjacent to the settlement's vertex.
        - ``vertex_id`` identifies the board vertex (intersection of hexes) where
            the settlement is placed.
        - ``supporting_resource_tile_ids`` lists resource tiles that were used
            to satisfy its creation requirements and that it can draw free armies from.
        """

        id: int
        owner_id: int
        tile_id: int
        vertex_id: Optional[int] = None
        supporting_resource_tile_ids: list[int] = field(default_factory=list)


@dataclass
class City:
    """Represents a city built on a tile with supporting resource hexes.

    Cities are higher-value structures that grant two free armies at
    the end of the owning player's turn, placed on eligible supporting
    resource hexes.
    """

    id: int
    owner_id: int
    tile_id: int
    vertex_id: Optional[int] = None
    supporting_resource_tile_ids: list[int] = field(default_factory=list)


@dataclass
class Castle:
    """Represents a castle upgraded from a city.

    Castles are worth one more victory point than cities and
    grant three free armies at the end of each owning player's turn.
    """

    id: int
    owner_id: int
    tile_id: int
    vertex_id: Optional[int] = None
    supporting_resource_tile_ids: list[int] = field(default_factory=list)


def default_unit_stats() -> Dict[UnitType, UnitStats]:
    """Return baseline stats for each unit type.

    These values are placeholders and can be tuned later.
    """

    return {
        UnitType.FIGHTER: UnitStats(attack=4, defense=3, range=3, move_points=4, cost_fuel=2, cost_alloys=2, upkeep_supplies=1),
        UnitType.BOMBER: UnitStats(attack=6, defense=2, range=4, move_points=3, cost_fuel=3, cost_alloys=3, upkeep_supplies=2),
        UnitType.GUNSHIP: UnitStats(attack=5, defense=4, range=2, move_points=3, cost_fuel=2, cost_alloys=3, upkeep_supplies=2),
        UnitType.GROUND_TROOPS: UnitStats(attack=3, defense=4, range=1, move_points=2, cost_fuel=0, cost_alloys=1, upkeep_supplies=1),
        UnitType.ARTILLERY: UnitStats(attack=5, defense=5, range=2, move_points=1, cost_fuel=1, cost_alloys=3, upkeep_supplies=2),
        UnitType.KNIGHT: UnitStats(attack=4, defense=5, range=1, move_points=3, cost_fuel=0, cost_alloys=2, upkeep_supplies=1),
    }


def get_unit_stats(unit_type: UnitType, stats_map: Optional[Dict[UnitType, UnitStats]] = None) -> UnitStats:
    if stats_map is None:
        stats_map = default_unit_stats()
    return stats_map[unit_type]
