from __future__ import annotations

from typing import Any, Optional

from rich.console import Group
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from .focus_area import FocusArea

UPPERSCORE = "\u203e"


class BoardRenderingMixin:
    def get_board(self, center_tile: Optional[tuple[int, int, int]] = None) -> Panel:
        """
        Renders the hexagonal simulation map.
        Always displays a fixed screen of tiles filling the viewport,
        centered at `center_tile` (q, r, s).
        Tiles not existing in data are visualized as 'blocked tiles'.
        """
        if center_tile is None:
            center_tile = self.cursor_coord or (0, 0, 0)

        is_focused = (self.current_focus == FocusArea.BOARD)
        is_next = self.next_focus == FocusArea.BOARD
        border_style = "bright_yellow" if is_focused else ("bright_cyan" if is_next else "dim white")
        title = f"[bold yellow]● Map [{center_tile[0]},{center_tile[1]},{center_tile[2]}][/bold yellow]" if is_focused else f"Map [{center_tile[0]},{center_tile[1]},{center_tile[2]}]"
        if is_next and not is_focused:
            title = f"[bold bright_cyan]Next: {title}[/bold bright_cyan]"

        tiles_data = getattr(self.ui_context, "tiles", {}) or {}

        # Render the hex grid onto a character canvas
        board_renderable = self._render_hex_grid(
            tiles=tiles_data,
            center_coord=center_tile,
            cursor_coord=self.cursor_coord,
            is_focused=is_focused
        )

        return Panel(
            board_renderable,
            title=title,
            border_style=border_style,
            padding=(0, 0),
            width=55,
        )

    def _render_hex_grid(
        self,
        tiles: dict[Any, Any],
        center_coord: tuple[int, int, int],
        cursor_coord: tuple[int, int, int],
        is_focused: bool
    ) -> Group:
        """
        Renders a fixed-size hexagonal viewport (radius 2) centered at `center_coord`.
        - All hexagons in the fixed viewport are always rendered.
        - Tiles not present in `tiles` data are showcased as 'blocked tiles' (dim red with ' · ').
        - Left-right neighbors share a single vertical bar ('|').
        - Step_y = 3 prevents vertical collision, eliminating the squeezed appearance of middle rows.
        - Regional borders are highlighted in bold magenta across horizontal roofs/floors, slants, and vertical walls.
        - Units do not color the whole hexagon; only the letter 'U' is highlighted in bright cyan (friendly) or bright red (enemy).
        """
        cq, cr, cs = center_coord
        your_id = getattr(self.ui_context, "your_id", "")

        # Keep the board viewport fixed so the surrounding frame does not resize.
        MAX_R = 2
        MAX_COL = 7
        offsets = []
        for dr in range(-MAX_R, MAX_R + 1):
            for dq in range(-MAX_COL, MAX_COL + 1):
                col_idx = 2 * dq + dr
                if -MAX_COL <= col_idx <= MAX_COL:
                    ds = -dq - dr
                    offsets.append((dq, dr, ds))

        offsets.sort(key=lambda item: (item[1], item[0]))

        # Center the origin in the rendered canvas, independently of the visible tile count.
        span_x = MAX_COL * 3 + 3
        span_y = MAX_R * 3 + 1
        padding_x = 2
        padding_y = 1

        canvas_width = 2 * (span_x + padding_x) + 1
        canvas_height = 2 * (span_y + padding_y) + 1
        origin_x = (canvas_width - 1) // 2
        origin_y = (canvas_height - 1) // 2

        char_buf = [[" " for _ in range(canvas_width)] for _ in range(canvas_height)]
        style_buf = [[None for _ in range(canvas_width)] for _ in range(canvas_height)]

        viewport_map = {}
        for dq, dr, ds in offsets:
            wq = cq + dq
            wr = cr + dr
            ws = cs + ds
            world_coord = (wq, wr, ws)

            tile = tiles.get(world_coord) or tiles.get((wq, wr))
            # Non-existent tiles render as blocked cells in the fixed viewport.
            is_blocked = (tile is None)
            region_id = self._get_tile_region_id(tile) if not is_blocked else "__blocked__"

            viewport_map[(dq, dr)] = {
                "world_coord": world_coord,
                "tile": tile,
                "is_blocked": is_blocked,
                "region_id": region_id,
                "dq": dq,
                "dr": dr
            }

        for (dq, dr), hex_info in viewport_map.items():
            world_coord = hex_info["world_coord"]
            tile = hex_info["tile"]
            is_blocked = hex_info["is_blocked"]
            region_id = hex_info["region_id"]

            cx = origin_x + (2 * dq + dr) * 3
            cy = origin_y + dr * 3

            is_cmd_center = False if is_blocked else self._is_command_center(tile, world_coord)
            unit = None if is_blocked else self._get_unit_on_tile(tile, world_coord)
            has_unit = (unit is not None)
            is_cursor = (world_coord == cursor_coord) or ((world_coord[0], world_coord[1]) == (cursor_coord[0], cursor_coord[1]))

            is_friendly = True
            if unit:
                u_owner = getattr(unit, "owner", "")
                is_friendly = (u_owner == your_id)

            if is_blocked:
                hex_border_style = "dim red"
            elif is_cmd_center:
                hex_border_style = "bold gold1"
            else:
                hex_border_style = "dim white"

            # Highlight edges bordering a different region.
            east_info = viewport_map.get((dq + 1, dr))
            east_reg = east_info["region_id"] if east_info else "__outside__"
            is_east_reg_border = (not is_blocked) and (region_id != east_reg)

            west_info = viewport_map.get((dq - 1, dr))
            west_reg = west_info["region_id"] if west_info else "__outside__"
            is_west_reg_border = (not is_blocked) and (region_id != west_reg)

            nw_info = viewport_map.get((dq, dr - 1))
            ne_info = viewport_map.get((dq + 1, dr - 1))
            nw_reg = nw_info["region_id"] if nw_info else "__outside__"
            ne_reg = ne_info["region_id"] if ne_info else "__outside__"
            is_north_reg_border = (not is_blocked) and ((region_id != nw_reg) or (region_id != ne_reg))

            sw_info = viewport_map.get((dq - 1, dr + 1))
            se_info = viewport_map.get((dq, dr + 1))
            sw_reg = sw_info["region_id"] if sw_info else "__outside__"
            se_reg = se_info["region_id"] if se_info else "__outside__"
            is_south_reg_border = (not is_blocked) and ((region_id != sw_reg) or (region_id != se_reg))

            inner_str, inner_style = self._get_hex_content(
                is_cmd_center=is_cmd_center,
                has_unit=has_unit,
                is_friendly=is_friendly,
                is_blocked=is_blocked,
                is_cursor=(is_cursor and is_focused)
            )

            # Top edge: /‾‾‾\
            if 0 <= cx - 2 < canvas_width and 0 <= cy - 1 < canvas_height:
                char_buf[cy - 1][cx - 2] = "/"
                style_buf[cy - 1][cx - 2] = "bold magenta" if (not is_blocked and region_id != nw_reg) else hex_border_style

            roof_style = "bold magenta" if is_north_reg_border else hex_border_style
            for x in (cx - 1, cx, cx + 1):
                if 0 <= x < canvas_width and 0 <= cy - 1 < canvas_height:
                    char_buf[cy - 1][x] = UPPERSCORE
                    style_buf[cy - 1][x] = roof_style

            if 0 <= cx + 2 < canvas_width and 0 <= cy - 1 < canvas_height:
                char_buf[cy - 1][cx + 2] = "\\"
                style_buf[cy - 1][cx + 2] = "bold magenta" if (not is_blocked and region_id != ne_reg) else hex_border_style

            # Middle row: | ... | (right wall shared with East neighbor)
            if 0 <= cx - 3 < canvas_width and 0 <= cy < canvas_height:
                char_buf[cy][cx - 3] = "|"
                if is_west_reg_border:
                    style_buf[cy][cx - 3] = "bold magenta"
                elif style_buf[cy][cx - 3] != "bold magenta":
                    style_buf[cy][cx - 3] = hex_border_style

            for i, ch in enumerate(inner_str[:5]):
                x = cx - 2 + i
                if 0 <= x < canvas_width and 0 <= cy < canvas_height:
                    char_buf[cy][x] = ch
                    style_buf[cy][x] = inner_style

            if 0 <= cx + 3 < canvas_width and 0 <= cy < canvas_height:
                char_buf[cy][cx + 3] = "|"
                if is_east_reg_border:
                    style_buf[cy][cx + 3] = "bold magenta"
                elif style_buf[cy][cx + 3] != "bold magenta":
                    style_buf[cy][cx + 3] = hex_border_style

            # Bottom edge: \___/
            if 0 <= cx - 2 < canvas_width and 0 <= cy + 1 < canvas_height:
                char_buf[cy + 1][cx - 2] = "\\"
                style_buf[cy + 1][cx - 2] = "bold magenta" if (not is_blocked and region_id != sw_reg) else hex_border_style

            floor_style = "bold magenta" if is_south_reg_border else hex_border_style
            for x in (cx - 1, cx, cx + 1):
                if 0 <= x < canvas_width and 0 <= cy + 1 < canvas_height:
                    char_buf[cy + 1][x] = "_"
                    style_buf[cy + 1][x] = floor_style

            if 0 <= cx + 2 < canvas_width and 0 <= cy + 1 < canvas_height:
                char_buf[cy + 1][cx + 2] = "/"
                style_buf[cy + 1][cx + 2] = "bold magenta" if (not is_blocked and region_id != se_reg) else hex_border_style

        map_text = Text()
        for y in range(canvas_height):
            line_text = Text()
            for x in range(canvas_width):
                char = char_buf[y][x]
                style = style_buf[y][x]
                line_text.append(char, style=style)
            map_text.append(line_text)
            map_text.append("\n")

        legend = Text.from_markup(
            "\n[bold gold1]★[/bold gold1] HQ  "
            "[bold bright_cyan]U[/bold bright_cyan] Friendly  "
            "[bold bright_red]U[/bold bright_red] Enemy  "
            "[dim red]·[/dim red] Blocked  "
            "[bold magenta]│[/bold magenta] Border\n"
            f"[dim]Center: [white]{center_coord}[/white] | Cursor: [white]{cursor_coord}[/white][/dim]"
        )

        return Group(map_text, legend)

    def _get_hex_content(
        self,
        is_cmd_center: bool,
        has_unit: bool,
        is_friendly: bool,
        is_blocked: bool,
        is_cursor: bool
    ) -> tuple[str, str]:
        """Returns the 5-character string and Rich style for the center of a hexagon."""
        if is_blocked:
            content = "  ·  "
            style = "dim red"
        elif is_cmd_center and not has_unit:
            content = "  ★  "
            style = "bold gold1"
        elif is_cmd_center and has_unit:
            content = " ★ U "
            style = "bold bright_cyan" if is_friendly else "bold bright_red"
        elif has_unit:
            content = "  U  "
            style = "bold bright_cyan" if is_friendly else "bold bright_red"
        else:
            # Empty steppable hex
            content = "  ·  "
            style = "dim white"

        # Active Cursor Highlight
        if is_cursor:
            content = f">{content[1:4]}<"
            style = "bold black on bright_yellow"

        return content, style

    def _get_tile_region_id(self, tile: Any) -> Optional[str]:
        """Extracts the string ID of the region a tile belongs to."""
        if not tile:
            return None
        region_ref = getattr(tile, "region", None)
        if isinstance(region_ref, str):
            return region_ref
        elif region_ref is not None:
            return getattr(region_ref, "region_id", None)
        return None

    def _is_command_center(self, tile: Any, coord: tuple[int, int, int]) -> bool:
        """Checks whether the tile is a command center."""
        if getattr(tile, "is_command_center", False):
            return True
        region_obj = self._get_region_for_tile(tile)
        if region_obj:
            cc = getattr(region_obj, "command_center", None)
            if cc == coord or (hasattr(cc, "q") and (cc.q, cc.r) == (coord[0], coord[1])):
                return True
        return False

    def _get_region_for_tile(self, tile: Any) -> Optional[Any]:
        """Resolves RegionData whether tile.region is a region_id string or a RegionData object."""
        region_ref = getattr(tile, "region", None)
        if isinstance(region_ref, str):
            regions = getattr(self.ui_context, "regions", {}) or {}
            return regions.get(region_ref)
        return region_ref

    def _get_unit_on_tile(self, tile: Any, coord: tuple[int, int, int]) -> Optional[Any]:
        """Resolves UnitData whether tile has a unit_id string, an object, or via ui_context.units."""
        unit_ref = getattr(tile, "unit", None)
        units_dict = getattr(self.ui_context, "units", {}) or {}
        if isinstance(unit_ref, str):
            return units_dict.get(unit_ref)
        elif unit_ref is not None:
            return unit_ref

        # Check by coordinate in ui_context.units
        for unit in units_dict.values():
            unit_tile = getattr(unit, "tile", None)
            if unit_tile == coord or (hasattr(unit_tile, "q") and (unit_tile.q, unit_tile.r) == (coord[0], coord[1])):
                return unit
        return None

    def get_tile_details_panel(self) -> Panel:
        """
        Displays detailed information about the currently selected / cursor tile.
        Pulls comprehensive data from TileData, RegionData, and UnitData.
        """
        q, r, s = self.cursor_coord
        tiles = getattr(self.ui_context, "tiles", {}) or {}
        tile = tiles.get((q, r, s)) or tiles.get((q, r))

        table = Table.grid(padding=(0, 2))
        table.add_column(style="bold white", justify="left")
        table.add_column(style="cyan", justify="left")

        if tile:
            tile_coord = (tile.q, tile.r, getattr(tile, "s", -tile.q - tile.r))
            is_cc = self._is_command_center(tile, tile_coord)
            unit = self._get_unit_on_tile(tile, tile_coord)
            region = self._get_region_for_tile(tile)

            tile_type_str = "[bold gold1]Command Center ★[/bold gold1]" if is_cc else "Standard Hexagon"
            table.add_row("Tile:", f"[white]({tile.q}, {tile.r}, {tile_coord[2]})[/white]  [dim]Type:[/] {tile_type_str}")

            if region:
                reg_id = getattr(region, "region_id", "Unknown")
                reg_owner = getattr(region, "owner", "Neutral")
                owner_label = reg_owner if reg_owner is not None else "Neutral"
                owner_style = "green" if reg_owner is not None else "dim"
                reg_upkeep = getattr(region, "upkeep", 0)
                table.add_row("Region:", f"[bold white]{reg_id}[/]  [dim](Owner:[/] [{owner_style}]{owner_label}[/{owner_style}], [dim]Upkeep:[/] [white]{reg_upkeep}g[/white][dim])[/dim]")
            else:
                table.add_row("Region:", "[dim]None (Unclaimed Territory)[/dim]")

            if unit:
                u_id = getattr(unit, "unit_id", "U-?")
                u_owner = getattr(unit, "owner", "Unknown")
                is_friendly = (u_owner == getattr(self.ui_context, "your_id", ""))
                u_color = "bright_cyan" if is_friendly else "bright_red"
                u_mov = getattr(unit, "movement", "-")
                u_str = getattr(unit, "strength", "-")
                u_upk = getattr(unit, "upkeep", "-")
                table.add_row(
                    "Unit:",
                    f"[bold {u_color}]{u_id}[/bold {u_color}] [dim](Owner:[/] [{ 'green' if is_friendly else 'red' }]{u_owner}[/][dim])[/dim]  "
                    f"Move: [bold]{u_mov}[/] │ Str: [bold]{u_str}[/] │ Upkeep: [white]{u_upk}g[/white]"
                )
            else:
                table.add_row("Unit:", "[dim italic]No unit present on this tile[/dim italic]")
        else:
            table.add_row("Tile:", f"[dim]({q}, {r}, {s})[/dim]  [dim]Type:[/] [dim red]Blocked (No Tile Data)[/dim red]")
            table.add_row("Region:", "[dim]None (Off-map Territory)[/dim]")
            table.add_row("Unit:", "[dim italic]No unit present[/dim italic]")

        is_focused = (self.current_focus == FocusArea.BOARD)
        return Panel(
            table,
            title=f"Selected Tile ({q}, {r}, {s})",
            border_style="yellow" if is_focused else "dim white",
            padding=(0, 1),
            width=55,
            height=7,
        )
