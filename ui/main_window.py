"""Main application window for War Hawks."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from core.sample_maps import create_demo_game_state
from core.rules import GameState, TurnPhase
from ui.board_view import BoardView
from ui.dialogs import SimpleMessageDialog


APP_TITLE = "War Hawks"


class MainWindow(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title(APP_TITLE)
        self.geometry("1024x768")

        # Demo game state for testing end-of-turn army generation.
        self.game_state: GameState = create_demo_game_state()

        self._create_widgets()
        self._refresh_turn_label()

    def _create_widgets(self) -> None:
        # Top bar
        top_bar = ttk.Frame(self)
        top_bar.pack(side=tk.TOP, fill=tk.X)

        self.turn_label = ttk.Label(top_bar, text="")
        self.turn_label.pack(side=tk.LEFT, padx=8, pady=4)

        end_turn_btn = ttk.Button(top_bar, text="End Turn", command=self._on_end_turn)
        end_turn_btn.pack(side=tk.RIGHT, padx=8, pady=4)

        # Left panel (resources)
        left_panel = ttk.Frame(self, width=200)
        left_panel.pack(side=tk.LEFT, fill=tk.Y)
        ttk.Label(left_panel, text="Resources", font=("Segoe UI", 10, "bold")).pack(anchor=tk.NW, padx=8, pady=(8, 4))

        # Center board area
        center_frame = ttk.Frame(self)
        center_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.board_view = BoardView(
            center_frame,
            self.game_state,
            on_tile_click=self._on_tile_click,
            on_road_click=self._on_place_road,
            on_vertex_click=self._on_vertex_click,
        )
        self.board_view.pack(fill=tk.BOTH, expand=True)

        # Right panel (tile / unit details)
        right_panel = ttk.Frame(self, width=260)
        right_panel.pack(side=tk.RIGHT, fill=tk.Y)
        ttk.Label(right_panel, text="Details", font=("Segoe UI", 10, "bold")).pack(anchor=tk.NW, padx=8, pady=(8, 4))

        # Bottom log
        bottom_bar = ttk.Frame(self)
        bottom_bar.pack(side=tk.BOTTOM, fill=tk.X)
        self.log_text = tk.Text(bottom_bar, height=4, state="disabled")
        self.log_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # After the board is drawn, place initial settlements and roads.
        self._place_initial_structures()

    def _on_end_turn(self) -> None:
        # Apply end-of-turn logic to the demo game state.
        before_units = len(self.game_state.units)
        self.game_state.end_turn()
        after_units = len(self.game_state.units)

        # Log any events generated during end_turn.
        for message in self.game_state.event_log:
            self._log(message + "\n")
        if after_units > before_units:
            self._log(f"Total units now: {after_units}.\n")

        # VP summary line for each faction.
        for faction_id, faction in self.game_state.factions.items():
            vp = self.game_state.calculate_faction_vp(faction_id)
            dom = "yes" if faction.has_dominant_army else "no"
            self._log(f"{faction.name}: {vp} VP (Dominant Army: {dom}).\n")

        # Refresh the board view to reflect updated owners, roads, etc.
        self.board_view.refresh()

        self._refresh_turn_label()

    def _log(self, message: str) -> None:
        self.log_text.configure(state="normal")
        self.log_text.insert(tk.END, message)
        self.log_text.configure(state="disabled")
        self.log_text.see(tk.END)

    def _on_tile_click(self, tile_id: int) -> None:
        """Show a report of resources generated from the clicked hex.

        In the demo, clicking any tile opens the resource-history report
        for that tile; you can still use the structure buttons to place
        settlements and cities.
        """

        history = self.game_state.resource_history.get(tile_id, {})
        if not history:
            message = f"Tile {tile_id}: no resources have been generated from this hex yet."
        else:
            lines: list[str] = [f"Resource history for tile {tile_id}:"]
            for faction_id, per_type in history.items():
                faction = self.game_state.factions.get(faction_id)
                name = faction.name if faction is not None else f"Faction {faction_id}"
                for tile_type, amount in per_type.items():
                    lines.append(f"- {name}: {amount} x {tile_type.name.title()}")
            message = "\n".join(lines)

        SimpleMessageDialog(self, title="Hex Resource Report", message=message)

    def _on_place_road(self, road_id: int) -> None:
        road = self.game_state.board.roads.get(road_id)
        if road is None or self.game_state.current_faction_id is None:
            return

        faction = self.game_state.factions[self.game_state.current_faction_id]
        if road.owner_id is None:
            road.owner_id = faction.id
            self._log(
                f"{faction.name} placed a road on edge {road.id} between tiles {road.tile_a_id} and {road.tile_b_id}.\n"
            )
        elif road.owner_id == faction.id:
            self._log(f"{faction.name} already controls road {road.id}.\n")
        else:
            self._log(
                f"Road {road.id} is controlled by another faction; cannot place here without combat.\n"
            )

    def _on_vertex_click(self, vertex_id: int, tile_ids: list[int]) -> None:
        """Handle clicks on a vertex where hexes meet.

        - If the current faction has no structure here and the vertex is empty,
          place a settlement for the current faction.
        - If the current faction already has a settlement here, upgrade it to a city.
        Structures are always anchored to vertices, not hex centers.
        """

        if self.game_state.current_faction_id is None:
            return

        faction = self.game_state.factions[self.game_state.current_faction_id]

        # See if any structure already exists at this vertex.
        current_settlement = None
        for s in self.game_state.settlements.values():
            if getattr(s, "vertex_id", None) == vertex_id:
                current_settlement = s
                break

        current_city = None
        for c in self.game_state.cities.values():
            if getattr(c, "vertex_id", None) == vertex_id:
                current_city = c
                break

        from core.board import TileType  # local import to avoid cycles
        from core.entities import Settlement, City  # local import

        # Determine supporting resource tiles: all adjacent non-neutral tiles.
        supporting_ids: list[int] = []
        for tid in tile_ids:
            tile = self.game_state.board.get_tile(tid)
            if tile is None:
                continue
            if tile.type != TileType.NEUTRAL:
                supporting_ids.append(tid)

        # Choose a representative tile_id adjacent to this vertex.
        tile_id = tile_ids[0] if tile_ids else 0

        if current_city is not None:
            # Already a city here; nothing more to do for now.
            self._log(f"There is already a city at this vertex.\n")
            return

        if current_settlement is not None:
            if current_settlement.owner_id != faction.id:
                self._log("Cannot upgrade another faction's settlement.\n")
                return
            # Upgrade settlement to city.
            new_id = (max(self.game_state.cities.keys(), default=0) or 0) + 1
            city = City(
                id=new_id,
                owner_id=faction.id,
                tile_id=tile_id,
                vertex_id=vertex_id,
                supporting_resource_tile_ids=supporting_ids,
            )
            self.game_state.cities[new_id] = city
            # Remove the old settlement.
            del self.game_state.settlements[current_settlement.id]
            self._log(
                f"{faction.name} upgraded Settlement {current_settlement.id} to City {new_id} at vertex {vertex_id}.\n"
            )
        else:
            # Place a new settlement here if vertex is empty.
            new_id = (max(self.game_state.settlements.keys(), default=0) or 0) + 1
            settlement = Settlement(
                id=new_id,
                owner_id=faction.id,
                tile_id=tile_id,
                vertex_id=vertex_id,
                supporting_resource_tile_ids=supporting_ids,
            )
            self.game_state.settlements[new_id] = settlement
            self._log(
                f"{faction.name} placed Settlement {new_id} at vertex {vertex_id} with supporting hexes {supporting_ids}.\n"
            )

        # Redraw to show the new or upgraded structure.
        self.board_view.refresh()

    def _refresh_turn_label(self) -> None:
        faction = None
        if self.game_state.current_faction_id is not None:
            faction = self.game_state.factions.get(self.game_state.current_faction_id)

        phase_name = self.game_state.phase.name.capitalize()
        if faction is not None:
            label = f"Turn {self.game_state.turn_number} — {faction.name} — {phase_name}"
        else:
            label = f"Turn {self.game_state.turn_number} — {phase_name}"
        self.turn_label.config(text=label)

    def _place_initial_structures(self) -> None:
        """Give each faction one starting settlement and one connected road.

        Settlements are placed on distinct vertices; each gets one adjacent
        road segment owned by that faction.
        """

        from core.board import TileType  # local import
        from core.entities import Settlement  # local import

        used_vertices: set[int] = set()

        for faction_id in sorted(self.game_state.factions.keys()):
            faction = self.game_state.factions[faction_id]

            chosen_vertex = None
            chosen_tiles: list[int] = []
            # Prefer vertices that touch at least two tiles.
            for vid, tiles in self.board_view.vertex_adjacent_tiles.items():
                if vid in used_vertices:
                    continue
                if len(tiles) >= 2:
                    chosen_vertex = vid
                    chosen_tiles = sorted(tiles)
                    break

            if chosen_vertex is None:
                continue

            used_vertices.add(chosen_vertex)

            # Supporting tiles: all adjacent non-neutral tiles.
            supporting_ids: list[int] = []
            for tid in chosen_tiles:
                tile = self.game_state.board.get_tile(tid)
                if tile is None:
                    continue
                if tile.type != TileType.NEUTRAL:
                    supporting_ids.append(tid)

            tile_id = chosen_tiles[0]

            new_id = (max(self.game_state.settlements.keys(), default=0) or 0) + 1
            settlement = Settlement(
                id=new_id,
                owner_id=faction.id,
                tile_id=tile_id,
                vertex_id=chosen_vertex,
                supporting_resource_tile_ids=supporting_ids,
            )
            self.game_state.settlements[new_id] = settlement

            # Choose a road connecting two tiles at this vertex.
            vertex_tile_set = set(chosen_tiles)
            chosen_road = None
            for road in self.game_state.board.all_roads():
                if {road.tile_a_id, road.tile_b_id}.issubset(vertex_tile_set):
                    chosen_road = road
                    break

            if chosen_road is not None:
                chosen_road.owner_id = faction.id
                self._log(
                    f"{faction.name} starts with Settlement {new_id} at vertex {chosen_vertex} and Road {chosen_road.id}.\n"
                )

        # Redraw to show starting structures.
        self.board_view.refresh()


def run_app() -> None:
    window = MainWindow()
    window.mainloop()
