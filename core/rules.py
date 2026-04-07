"""Core rules and game state for War Hawks."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Dict, List, Optional

from .board import GameBoard, Tile, Road, TileType
from .entities import Faction, Unit, Settlement, City, Castle, UnitType


class TurnPhase(Enum):
    PRODUCTION = auto()
    TRADE = auto()
    BUILD = auto()
    MOVEMENT = auto()
    CONSOLIDATION = auto()


@dataclass
class GameState:
    board: GameBoard
    factions: Dict[int, Faction]
    units: Dict[int, Unit] = field(default_factory=dict)
    settlements: Dict[int, Settlement] = field(default_factory=dict)
    cities: Dict[int, City] = field(default_factory=dict)
    castles: Dict[int, Castle] = field(default_factory=dict)
    current_faction_id: Optional[int] = None
    turn_number: int = 1
    phase: TurnPhase = TurnPhase.PRODUCTION
    next_unit_id: int = 1
    event_log: List[str] = field(default_factory=list)
    vp_target: int = 10
    # resource_history[tile_id][faction_id][tile_type] = amount produced
    resource_history: Dict[int, Dict[int, Dict[TileType, int]]] = field(default_factory=dict)

    # --- Turn flow helpers ---

    def log(self, message: str) -> None:
        self.event_log.append(message)

    def next_phase(self) -> None:
        """Advance to the next phase, or next player's turn if done."""

        order = [
            TurnPhase.PRODUCTION,
            TurnPhase.TRADE,
            TurnPhase.BUILD,
            TurnPhase.MOVEMENT,
            TurnPhase.CONSOLIDATION,
        ]
        idx = order.index(self.phase)
        if idx < len(order) - 1:
            self.phase = order[idx + 1]
        else:
            self.phase = TurnPhase.PRODUCTION
            self._advance_player()

    def end_turn(self) -> None:
        """Handle end-of-turn effects and advance to the next player.

        For now this focuses on free armies from settlements and cities,
        then rotates to the next faction and resets the phase to
        ``PRODUCTION``.
        """

        if self.current_faction_id is None:
            return

        # Start fresh for this turn's log messages.
        self.event_log.clear()

        # Apply production for the current faction before structural
        # upgrades and free armies.
        self.apply_production()

        # First, upgrade any qualifying cities to castles based on
        # armies already present on their supporting hexes.
        self.upgrade_cities_to_castles(self.current_faction_id)

        # Then apply end-of-turn free armies from all structures.
        self.grant_settlement_armies()
        self.grant_city_armies()
        self.grant_castle_armies()

        # After armies have been placed, update road ownership
        # based on armies on adjacent resource hexes.
        self.update_roads_from_armies(self.current_faction_id)

        # Recompute largest-army style bonus before checking VP.
        self.recompute_dominant_army_bonus()

        # After end-of-turn effects, check for VP-based victory.
        winner_id = self.check_victory()
        if winner_id is not None:
            vp = self.calculate_faction_vp(winner_id)
            self.log(
                f"Faction {winner_id} has reached {vp} VP (target {self.vp_target}) and meets the victory condition."
            )

        # Move to next player's production phase.
        self.phase = TurnPhase.PRODUCTION
        self._advance_player()

    def _advance_player(self) -> None:
        if not self.factions:
            self.current_faction_id = None
            return
        ids = sorted(self.factions.keys())
        if self.current_faction_id is None:
            self.current_faction_id = ids[0]
            return
        try:
            idx = ids.index(self.current_faction_id)
        except ValueError:
            self.current_faction_id = ids[0]
            return
        if idx < len(ids) - 1:
            self.current_faction_id = ids[idx + 1]
        else:
            self.current_faction_id = ids[0]
            self.turn_number += 1

    def apply_production(self) -> None:
        """Apply resource production for the current faction.

        Simplified demo implementation:
        - Each owned, non-neutral resource tile produces a fixed amount
          of its resource type.
        - Production is blocked if any enemy army is present on that tile.
        - Production is added to the faction pools and recorded in
          ``resource_history`` so the UI can report per-hex totals.
        """

        if self.current_faction_id is None:
            return

        faction = self.factions[self.current_faction_id]

        for tile in self.board.all_tiles():
            if tile.owner_id != self.current_faction_id:
                continue
            if tile.type == TileType.NEUTRAL:
                continue

            # Check for blocking enemy armies on this tile.
            blocked = any(
                u.owner_id != self.current_faction_id and u.tile_id == tile.id
                for u in self.units.values()
            )
            if blocked:
                continue

            # Apply production to faction resource pools.
            if tile.type == TileType.FUEL_FIELD:
                faction.fuel += 1
            elif tile.type == TileType.ALLOY_MINE:
                faction.alloys += 1
            elif tile.type == TileType.ELECTRONICS_LAB:
                faction.electronics += 1
            elif tile.type == TileType.FOOD_FARM:
                faction.supplies += 1

            self._record_production(tile, self.current_faction_id)

    # --- Unit creation helpers ---

    def _record_production(self, tile: Tile, faction_id: int) -> None:
        tile_hist = self.resource_history.setdefault(tile.id, {})
        faction_hist = tile_hist.setdefault(faction_id, {})
        current = faction_hist.get(tile.type, 0)
        faction_hist[tile.type] = current + 1

    def _spawn_army(self, owner_id: int, tile_id: int, source_label: str) -> Unit:
        """Create a ground-troop army unit on the given tile and log it."""

        unit_id = self.next_unit_id
        self.next_unit_id += 1

        unit = Unit(
            id=unit_id,
            type=UnitType.GROUND_TROOPS,
            owner_id=owner_id,
            tile_id=tile_id,
            hp=100,
            move_points_remaining=0,
        )
        self.units[unit_id] = unit

        self.log(f"{source_label}: spawned army #{unit_id} for faction {owner_id} on tile {tile_id}.")
        return unit

    def grant_settlement_armies(self) -> None:
        """Grant one free army per settlement at end of the faction's turn.

        For each settlement owned by the current faction, the rules specify that
        one army is created and placed on an adjacent supporting resource hex.
        The exact choice of which eligible hex to use will be driven by player
        input via the UI; this method should be called from the end-of-turn
        flow and provided with, or derive, that choice in a later iteration.
        """

        if self.current_faction_id is None:
            return

        for settlement in self.settlements.values():
            if settlement.owner_id != self.current_faction_id:
                continue

            # Eligible tiles are the settlement's supporting resource tiles
            # that still exist on the board.
            candidates: List[int] = [
                tile_id
                for tile_id in settlement.supporting_resource_tile_ids
                if self.board.get_tile(tile_id) is not None
            ]
            if not candidates:
                self.log(
                    f"Settlement {settlement.id}: no eligible resource hexes; no free army this turn."
                )
                continue

            # For now choose the first eligible tile deterministically.
            chosen_tile_id = candidates[0]
            self._spawn_army(settlement.owner_id, chosen_tile_id, source_label=f"Settlement {settlement.id}")

    def grant_city_armies(self) -> None:
        """Grant two free armies per city at end of the faction's turn.

        Mirrors ``grant_settlement_armies`` but creates two armies for each
        city, placed on eligible supporting resource hexes adjacent to the city.
        The exact tile choices will be handled in coordination with the UI.
        """

        if self.current_faction_id is None:
            return

        for city in self.cities.values():
            if city.owner_id != self.current_faction_id:
                continue

            candidates: List[int] = [
                tile_id
                for tile_id in city.supporting_resource_tile_ids
                if self.board.get_tile(tile_id) is not None
            ]
            if not candidates:
                self.log(
                    f"City {city.id}: no eligible resource hexes; no free armies this turn."
                )
                continue

            armies_to_place = 2
            idx = 0
            while armies_to_place > 0 and candidates:
                tile_id = candidates[idx % len(candidates)]
                self._spawn_army(city.owner_id, tile_id, source_label=f"City {city.id}")
                armies_to_place -= 1
                idx += 1

    def grant_castle_armies(self) -> None:
        """Grant three free armies per castle at end of the faction's turn."""

        if self.current_faction_id is None:
            return

        for castle in self.castles.values():
            if castle.owner_id != self.current_faction_id:
                continue

            candidates: List[int] = [
                tile_id
                for tile_id in castle.supporting_resource_tile_ids
                if self.board.get_tile(tile_id) is not None
            ]
            if not candidates:
                self.log(
                    f"Castle {castle.id}: no eligible resource hexes; no free armies this turn."
                )
                continue

            armies_to_place = 3
            idx = 0
            while armies_to_place > 0 and candidates:
                tile_id = candidates[idx % len(candidates)]
                self._spawn_army(castle.owner_id, tile_id, source_label=f"Castle {castle.id}")
                armies_to_place -= 1
                idx += 1

    def update_roads_from_armies(self, faction_id: int) -> None:
        """Apply the road-color flip rule for a given faction.

        If the faction has armies on resource hexes on both sides of a road
        segment that is not currently their color, that road switches to
        their color.
        """

        for road in self.board.all_roads():
            if road.owner_id == faction_id:
                continue

            tile_a = self.board.get_tile(road.tile_a_id)
            tile_b = self.board.get_tile(road.tile_b_id)
            if tile_a is None or tile_b is None:
                continue

            # Only consider roads between resource hexes.
            if tile_a.type == TileType.NEUTRAL or tile_b.type == TileType.NEUTRAL:
                continue

            a_has_army = any(
                u.owner_id == faction_id and u.tile_id == road.tile_a_id
                for u in self.units.values()
            )
            b_has_army = any(
                u.owner_id == faction_id and u.tile_id == road.tile_b_id
                for u in self.units.values()
            )

            if a_has_army and b_has_army:
                previous_owner = road.owner_id
                road.owner_id = faction_id
                if previous_owner is None:
                    self.log(
                        f"Road {road.id} between tiles {road.tile_a_id} and {road.tile_b_id} "
                        f"now belongs to faction {faction_id} due to armies on both adjacent resource hexes."
                    )
                else:
                    self.log(
                        f"Road {road.id} between tiles {road.tile_a_id} and {road.tile_b_id} "
                        f"changes from faction {previous_owner} to faction {faction_id} "
                        f"due to armies on both adjacent resource hexes."
                    )

    # --- Victory point helpers ---

    def _count_structures(self, faction_id: int) -> tuple[int, int, int]:
        settlements = sum(1 for s in self.settlements.values() if s.owner_id == faction_id)
        cities = sum(1 for c in self.cities.values() if c.owner_id == faction_id)
        castles = sum(1 for k in self.castles.values() if k.owner_id == faction_id)
        return settlements, cities, castles

    def calculate_faction_vp(self, faction_id: int) -> int:
        """Compute total VP for a faction based on current state.

        Includes structure VP, road-network and army bonuses, and VP from
        special cards. Algorithms for longest-route and dominant-army
        detection are assumed to set the boolean flags on the Faction.
        """

        faction = self.factions[faction_id]
        settlements, cities, castles = self._count_structures(faction_id)

        vp = settlements * 1 + cities * 2 + castles * 3
        if faction.has_longest_route:
            vp += 2
        if faction.has_dominant_army:
            vp += 2
        vp += faction.vp_from_cards
        return vp

    def check_victory(self) -> Optional[int]:
        """Return the ID of a faction that meets the VP target, if any."""

        for faction_id in self.factions.keys():
            if self.calculate_faction_vp(faction_id) >= self.vp_target:
                return faction_id
        return None

    def recompute_dominant_army_bonus(self) -> None:
        """Update has_dominant_army flags based on units on the board.

        For now, the "army size" is the count of ground-troop-style
        units (GROUND_TROOPS and KNIGHT). If exactly one faction has the
        highest positive count, it holds the dominant-army bonus.
        Ties or zero counts clear the bonus for all factions.
        """

        # Count relevant units per faction.
        counts: Dict[int, int] = {fid: 0 for fid in self.factions.keys()}
        for unit in self.units.values():
            if unit.type not in (UnitType.GROUND_TROOPS, UnitType.KNIGHT):
                continue
            if unit.owner_id in counts:
                counts[unit.owner_id] += 1

        if not counts:
            return

        max_count = max(counts.values())
        if max_count <= 0:
            # No armies on the board; clear the bonus.
            for faction in self.factions.values():
                faction.has_dominant_army = False
            return

        leaders = [fid for fid, c in counts.items() if c == max_count]
        if len(leaders) != 1:
            # Tie: no dominant army bonus.
            for faction in self.factions.values():
                faction.has_dominant_army = False
            return

        winner_id = leaders[0]
        for fid, faction in self.factions.items():
            faction.has_dominant_army = (fid == winner_id)

    def upgrade_cities_to_castles(self, faction_id: int) -> None:
        """Upgrade cities to castles when armies cover all supporting hexes.

        If a player has an army on all supporting resource hexes adjacent to a
        city, that city becomes a castle. The castle inherits the city's
        supporting resource hex list.
        """

        to_upgrade: List[int] = []
        for city_id, city in self.cities.items():
            if city.owner_id != faction_id:
                continue

            if not city.supporting_resource_tile_ids:
                continue

            all_covered = True
            for tile_id in city.supporting_resource_tile_ids:
                has_army = any(
                    u.owner_id == faction_id and u.tile_id == tile_id
                    for u in self.units.values()
                )
                if not has_army:
                    all_covered = False
                    break

            if all_covered:
                to_upgrade.append(city_id)

        for city_id in to_upgrade:
            city = self.cities.pop(city_id)
            castle = Castle(
                id=city.id,
                owner_id=city.owner_id,
                tile_id=city.tile_id,
                supporting_resource_tile_ids=list(city.supporting_resource_tile_ids),
            )
            self.castles[castle.id] = castle
            self.log(
                f"City {city.id} upgraded to Castle {castle.id} for faction {castle.owner_id} "
                f"(armies on all adjacent supporting resource hexes)."
            )

    def resolve_combat(self) -> None:
        """Resolve any outstanding combats.

        Actual combat resolution will be implemented later.
        """

        pass
