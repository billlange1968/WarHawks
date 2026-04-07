"""Hex board view widget.

Renders a simple clickable hex grid using the current GameState.
Clicking tiles or roads notifies callbacks provided by the main
window.
"""

from __future__ import annotations

import math
import tkinter as tk
from tkinter import ttk

from core.board import TileType
from core.rules import GameState


class BoardView(tk.Canvas):
    def __init__(
        self,
        master: tk.Misc | None,
        game_state: GameState,
        on_tile_click,
        on_road_click,
        on_vertex_click,
        hex_size: int = 60,
    ) -> None:
        super().__init__(master, background="white", width=800, height=600)
        self.game_state = game_state
        self.on_tile_click = on_tile_click
        self.on_road_click = on_road_click
        self.on_vertex_click = on_vertex_click
        self.hex_size = hex_size

        self.tile_items: dict[int, int] = {}
        self.road_items: dict[int, int] = {}
        self.tile_centers: dict[int, tuple[float, float]] = {}
        self.vertex_items: dict[int, int] = {}
        self.vertex_centers: dict[int, tuple[float, float]] = {}
        self.vertex_adjacent_tiles: dict[int, set[int]] = {}

        self._draw_board()

        self.tag_bind("tile", "<Button-1>", self._handle_tile_click)
        self.tag_bind("road", "<Button-1>", self._handle_road_click)
        self.tag_bind("vertex", "<Button-1>", self._handle_vertex_click)

    def _axial_to_pixel(self, q: int, r: int) -> tuple[float, float]:
        size = self.hex_size
        x = size * (math.sqrt(3) * q + math.sqrt(3) / 2 * r)
        y = size * (1.5 * r)
        # Center the grid roughly in the middle of the canvas
        return x + 400, y + 300

    def _hex_corners(self, x: float, y: float) -> list[float]:
        size = self.hex_size
        corners: list[float] = []
        for i in range(6):
            angle_deg = 60 * i - 30
            angle_rad = math.radians(angle_deg)
            cx = x + size * math.cos(angle_rad)
            cy = y + size * math.sin(angle_rad)
            corners.extend([cx, cy])
        return corners

    def _tile_fill(self, tile_type: TileType) -> str:
        info = self.game_state.board.terrain_info(tile_type)
        color = info.get("color") if info else None
        if color:
            return color
        # Fallbacks for legacy/demo types.
        fallback = {
            TileType.FUEL_FIELD: "#ffd27f",
            TileType.ALLOY_MINE: "#cccccc",
            TileType.ELECTRONICS_LAB: "#a0c4ff",
            TileType.FOOD_FARM: "#b9fbc0",
            TileType.NEUTRAL: "#eeeeee",
        }
        return fallback.get(tile_type, "#dddddd")

    def _draw_board(self) -> None:
        self.delete("all")
        self.tile_items.clear()
        self.road_items.clear()
        self.tile_centers.clear()
        self.vertex_items.clear()
        self.vertex_centers.clear()
        self.vertex_adjacent_tiles.clear()

        # Temporary map from rounded corner coordinates to vertex IDs.
        vertex_key_to_id: dict[tuple[float, float], int] = {}

        # Draw tiles
        for tile in self.game_state.board.all_tiles():
            x, y = self._axial_to_pixel(tile.q, tile.r)
            self.tile_centers[tile.id] = (x, y)
            coords = self._hex_corners(x, y)
            item_id = self.create_polygon(
                coords,
                fill=self._tile_fill(tile.type),
                outline="black",
                width=1,
                tags=("tile", f"tile_{tile.id}"),
            )
            self.tile_items[tile.id] = item_id

            # Register vertices for this hex.
            for i in range(0, len(coords), 2):
                cx = coords[i]
                cy = coords[i + 1]
                key = (round(cx, 1), round(cy, 1))
                vid = vertex_key_to_id.get(key)
                if vid is None:
                    vid = len(vertex_key_to_id) + 1
                    vertex_key_to_id[key] = vid
                    self.vertex_centers[vid] = (cx, cy)
                    self.vertex_adjacent_tiles[vid] = set()
                self.vertex_adjacent_tiles[vid].add(tile.id)

            # Text inside the hex: ID on top line, resource label below.
            # Hex ID number
            self.create_text(
                x,
                y - self.hex_size * 0.2,
                text=str(tile.id),
                fill="black",
                font=("TkDefaultFont", 9, "bold"),
            )

            # Resource name label
            info = self.game_state.board.terrain_info(tile.type)
            if info and info.get("name"):
                label = info["name"]
            else:
                label = tile.type.name.title()
            self.create_text(
                x,
                y + self.hex_size * 0.1,
                text=label,
                fill="black",
                font=("TkDefaultFont", 8),
            )

            # Owner indicator (small circle), offset toward upper-left so it
            # does not overlap the ID or label text.
            if tile.owner_id is not None and tile.owner_id in self.game_state.factions:
                faction = self.game_state.factions[tile.owner_id]
                ox = x - self.hex_size * 0.35
                oy = y - self.hex_size * 0.25
                self.create_oval(
                    ox - 6,
                    oy - 6,
                    ox + 6,
                    oy + 6,
                    fill=faction.color,
                    outline="black",
                )

        # Draw clickable vertices at intersections where tiles meet.
        for vid, (vx, vy) in self.vertex_centers.items():
            item_id = self.create_oval(
                vx - 4,
                vy - 4,
                vx + 4,
                vy + 4,
                fill="white",
                outline="black",
                tags=("vertex", f"vertex_{vid}"),
            )
            self.vertex_items[vid] = item_id

        # Draw structures (settlements/cities/castles) on vertices.
        for settlement in self.game_state.settlements.values():
            vid = getattr(settlement, "vertex_id", None)
            if vid is None:
                continue
            center = self.vertex_centers.get(vid)
            if center is None:
                continue
            sx, sy = center
            faction = self.game_state.factions.get(settlement.owner_id)
            color = faction.color if faction is not None else "black"
            # Triangle for settlement
            self.create_polygon(
                sx,
                sy - 7,
                sx - 6,
                sy + 5,
                sx + 6,
                sy + 5,
                fill=color,
                outline="black",
            )

        for city in self.game_state.cities.values():
            vid = getattr(city, "vertex_id", None)
            if vid is None:
                continue
            center = self.vertex_centers.get(vid)
            if center is None:
                continue
            sx, sy = center
            faction = self.game_state.factions.get(city.owner_id)
            color = faction.color if faction is not None else "black"
            # Square for city
            self.create_rectangle(
                sx - 6,
                sy - 6,
                sx + 6,
                sy + 6,
                fill=color,
                outline="black",
            )

        for castle in self.game_state.castles.values():
            vid = getattr(castle, "vertex_id", None)
            if vid is None:
                continue
            center = self.vertex_centers.get(vid)
            if center is None:
                continue
            sx, sy = center
            faction = self.game_state.factions.get(castle.owner_id)
            color = faction.color if faction is not None else "black"
            # Circle for castle
            self.create_oval(
                sx - 7,
                sy - 7,
                sx + 7,
                sy + 7,
                fill=color,
                outline="black",
            )

        # Draw roads along hex edges between vertices.
        bg_color = self.cget("background")
        for road in self.game_state.board.all_roads():
            tiles_for_edge = {road.tile_a_id, road.tile_b_id}

            # Find the two vertices that are shared by both tiles.
            shared_vertices: list[int] = []
            for vid, tiles in self.vertex_adjacent_tiles.items():
                if tiles_for_edge.issubset(tiles):
                    shared_vertices.append(vid)
            if len(shared_vertices) < 2:
                # Fallback: draw between tile centers if we cannot locate vertices.
                a_center = self.tile_centers.get(road.tile_a_id)
                b_center = self.tile_centers.get(road.tile_b_id)
                if a_center is None or b_center is None:
                    continue
                x1, y1 = a_center
                x2, y2 = b_center
            else:
                v1, v2 = shared_vertices[0], shared_vertices[1]
                c1 = self.vertex_centers.get(v1)
                c2 = self.vertex_centers.get(v2)
                if c1 is None or c2 is None:
                    continue
                x1, y1 = c1
                x2, y2 = c2

            # Neutral roads are invisible but still clickable; owned roads are colored.
            if road.owner_id is not None and road.owner_id in self.game_state.factions:
                color = self.game_state.factions[road.owner_id].color
                width = 5
            else:
                color = bg_color
                width = 3

            item_id = self.create_line(
                x1,
                y1,
                x2,
                y2,
                width=width,
                fill=color,
                tags=("road", f"road_{road.id}"),
            )
            self.road_items[road.id] = item_id

    def refresh(self) -> None:
        """Redraw roads (and owners) to reflect updated state."""

        # For now, simply redraw everything for simplicity.
        self._draw_board()

    def _handle_tile_click(self, event: tk.Event) -> None:
        current = self.find_withtag("current")
        if not current:
            return
        item_id = current[0]
        tags = self.gettags(item_id)
        tile_id = None
        for tag in tags:
            if tag.startswith("tile_"):
                try:
                    tile_id = int(tag.split("_", 1)[1])
                except ValueError:
                    tile_id = None
                break
        if tile_id is not None:
            self.on_tile_click(tile_id)

    def _handle_road_click(self, event: tk.Event) -> None:
        current = self.find_withtag("current")
        if not current:
            return
        item_id = current[0]
        tags = self.gettags(item_id)
        road_id = None
        for tag in tags:
            if tag.startswith("road_"):
                try:
                    road_id = int(tag.split("_", 1)[1])
                except ValueError:
                    road_id = None
                break
        if road_id is not None:
            self.on_road_click(road_id)

    def _handle_vertex_click(self, event: tk.Event) -> None:
        current = self.find_withtag("current")
        if not current:
            return
        item_id = current[0]
        tags = self.gettags(item_id)
        vertex_id = None
        for tag in tags:
            if tag.startswith("vertex_"):
                try:
                    vertex_id = int(tag.split("_", 1)[1])
                except ValueError:
                    vertex_id = None
                break
        if vertex_id is not None and self.on_vertex_click is not None:
            tiles = sorted(self.vertex_adjacent_tiles.get(vertex_id, []))
            self.on_vertex_click(vertex_id, tiles)
