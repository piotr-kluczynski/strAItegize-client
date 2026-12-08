from __future__ import annotations

import math
import tkinter as tk

class MapViewMixin:
    def _screen_to_cube(self, screen_x: float, screen_y: float) -> tuple[int, int, int]:
        w = self.canvas.winfo_width()
        h = self.canvas.winfo_height()
        origin_x = w / 2.0 + self.pan_offset_x
        origin_y = h / 2.0 + self.pan_offset_y

        px = screen_x - origin_x
        py = screen_y - origin_y

        r = self.hex_radius
        dr_frac = py / (1.5 * r)
        dq_frac = (px / (math.sqrt(3) * r)) - (dr_frac / 2.0)
        ds_frac = -dq_frac - dr_frac

        rq = round(dq_frac)
        rr = round(dr_frac)
        rs = round(ds_frac)

        q_diff = abs(rq - dq_frac)
        r_diff = abs(rr - dr_frac)
        s_diff = abs(rs - ds_frac)

        if q_diff > r_diff and q_diff > s_diff:
            rq = -rr - rs
        elif r_diff > s_diff:
            rr = -rq - rs
        else:
            rs = -rq - rr

        cq, cr, cs = self.center_tile
        return (cq + rq, cr + rr, cs + rs)

    def _get_hex_corners(self, center_x: float, center_y: float, radius: float) -> list[tuple[float, float]]:
        corners = []
        for i in range(6):
            angle_rad = math.radians(30 + 60 * i)
            corners.append((center_x + radius * math.cos(angle_rad), center_y + radius * math.sin(angle_rad)))
        return corners

    def toggle_fullscreen_map(self) -> None:
        self._is_fullscreen_map = not self._is_fullscreen_map
        if self._is_fullscreen_map:
            self.main_paned.forget(self.right_frame)
            self.fullscreen_btn.config(text="Dock Panels ⇲")
        else:
            self.main_paned.add(self.right_frame, minsize=360, stretch="always")
            self.fullscreen_btn.config(text="Fullscreen Map ⛶")
        self.render()

    def _zoom_in(self) -> None:
        self.hex_radius = min(65.0, self.hex_radius * 1.15)
        self._render_hex_board()

    def _zoom_out(self) -> None:
        self.hex_radius = max(20.0, self.hex_radius / 1.15)
        self._render_hex_board()

    def center_map_on(self, coord: tuple[int, int, int]) -> None:
        self.center_tile = coord
        self.cursor_coord = coord
        self.pan_offset_x = 0.0
        self.pan_offset_y = 0.0
        self.render()

    def _render_hex_board(self) -> None:
        self.canvas.delete("all")

        w = self.canvas.winfo_width()
        h = self.canvas.winfo_height()
        if w < 50 or h < 50:
            w, h = 700, 450

        origin_x = w / 2.0 + self.pan_offset_x
        origin_y = h / 2.0 + self.pan_offset_y

        cq, cr, cs = self.center_tile
        your_id = self.ui_context.your_id

        r = self.hex_radius
        w_step = math.sqrt(3) * r
        h_step = 1.5 * r

        # Compute visible axial bounds covering the canvas viewport.
        dr_min = math.floor((-origin_y - r) / h_step) - 1
        dr_max = math.ceil((h - origin_y + r) / h_step) + 1

        viewport_map = {}
        for dr in range(dr_min, dr_max + 1):
            dq_min = math.floor((-origin_x - r) / w_step - dr / 2.0) - 1
            dq_max = math.ceil((w - origin_x + r) / w_step - dr / 2.0) + 1
            for dq in range(dq_min, dq_max + 1):
                ds = -dq - dr
                world_coord = (cq + dq, cr + dr, cs + ds)
                tile = self.ui_context.tiles.get(world_coord)
                is_exist = (tile is not None)
                region_id = tile.region if (tile and hasattr(tile, "region")) else "__empty__"
                viewport_map[(dq, dr)] = {
                    "world_coord": world_coord,
                    "tile": tile,
                    "is_exist": is_exist,
                    "region_id": region_id,
                }

        neighbor_dirs = [(+1, 0), (0, +1), (-1, +1), (-1, 0), (0, -1), (+1, -1)]
        rendered_centers = {}
        reachable_tiles = self._get_reachable_tiles(self.drag_unit) if self.drag_unit is not None else set()

        for (dq, dr), info in viewport_map.items():
            world_coord = info["world_coord"]
            tile = info["tile"]
            is_exist = info["is_exist"]
            region_id = info["region_id"]

            hx = origin_x + (dq + dr / 2.0) * w_step
            hy = origin_y + dr * h_step
            rendered_centers[world_coord] = (hx, hy)

            corners = self._get_hex_corners(hx, hy, r - 1)
            flat_corners = [coord for pt in corners for coord in pt]

            is_cursor = (world_coord == self.cursor_coord)

            is_cmd_center = False
            if is_exist and region_id in self.ui_context.regions:
                reg = self.ui_context.regions.get(region_id)
                if reg and getattr(reg, "command_center", None) == world_coord:
                    is_cmd_center = True

            unit_id = tile.unit if (tile and hasattr(tile, "unit")) else None
            unit = self.ui_context.units.get(unit_id) if unit_id else None

            # Highlight valid movement and adjacent attack/support targets while dragging.
            is_reachable = False
            is_attack_target = False
            if self.drag_unit is not None and is_exist:
                sq, sr, ss = self.drag_unit.tile
                wq, wr, ws = world_coord
                dist = (abs(wq - sq) + abs(wr - sr) + abs(ws - ss)) // 2
                target_tile_has_unit = (tile and tile.unit)
                if target_tile_has_unit and dist <= 1:
                    is_attack_target = True
                elif not target_tile_has_unit and world_coord in reachable_tiles:
                    is_reachable = True

            if not is_exist:
                fill_color = "#0e1520"
                outline_color = "#1f2c3f"
                outline_width = 1
                coord_color = "#475569"
            elif is_attack_target:
                fill_color = "#1a0a0a"
                outline_color = self.COLOR_RED
                outline_width = 2
                coord_color = "#fca5a5"
            elif is_reachable:
                fill_color = "#0a1a26"
                outline_color = self.COLOR_CYAN
                outline_width = 2
                coord_color = self.COLOR_CYAN
            elif is_cmd_center:
                fill_color = "#232820"
                outline_color = self.COLOR_GOLD
                outline_width = 2
                coord_color = "#cbd5e1"
            else:
                fill_color = "#162232"
                outline_color = "#2c3d53"
                outline_width = 1
                coord_color = "#94a3b8"

            if is_cursor:
                outline_color = self.COLOR_GOLD
                outline_width = 3.5

            self.canvas.create_polygon(
                flat_corners,
                fill=fill_color,
                outline=outline_color,
                width=outline_width,
            )

            # Draw regional boundaries along edges shared with different regions.
            if is_exist:
                for edge_idx, (ndq, ndr) in enumerate(neighbor_dirs):
                    neighbor_info = viewport_map.get((dq + ndq, dr + ndr))
                    if neighbor_info is not None:
                        n_reg = neighbor_info["region_id"]
                        if n_reg != region_id:
                            pt1 = corners[(edge_idx + 5) % 6]
                            pt2 = corners[edge_idx]
                            self.canvas.create_line(
                                pt1[0], pt1[1], pt2[0], pt2[1],
                                fill=self.COLOR_VIOLET,
                                width=3,
                                capstyle=tk.ROUND,
                            )

            coord_str = f"{world_coord[0]},{world_coord[1]},{world_coord[2]}"
            font_size = 8 if r >= 28 else 7
            coord_y = hy - (r * 0.42) if (is_exist and (is_cmd_center or unit)) else hy

            self.canvas.create_text(
                hx, coord_y,
                text=coord_str,
                fill=coord_color,
                font=("Consolas", font_size, "bold" if is_cursor else "normal"),
            )

            if is_cmd_center:
                self.canvas.create_text(
                    hx, hy + 2,
                    text="★ HQ",
                    fill=self.COLOR_GOLD,
                    font=("Segoe UI", 9, "bold"),
                )

            if unit:
                u_owner = getattr(unit, "owner", "")
                is_friendly = (u_owner == your_id)
                u_color = self.COLOR_CYAN if is_friendly else self.COLOR_RED
                bg_badge = "#083344" if is_friendly else "#450a0a"

                badge_y = hy + (r * 0.3)
                self.canvas.create_oval(
                    hx - 12, badge_y - 8, hx + 12, badge_y + 10,
                    fill=bg_badge,
                    outline=u_color,
                    width=2,
                )
                self.canvas.create_text(
                    hx, badge_y + 1,
                    text="U",
                    fill=u_color,
                    font=("Segoe UI", 9, "bold"),
                )

        # Render assigned orders on the map.
        for unit_id, order in self.ui_context.orders.items():
            u = self.ui_context.units.get(unit_id)
            if not u or u.tile not in rendered_centers:
                continue

            ux, uy = rendered_centers[u.tile]

            if order.order_type == "move" and order.move_q is not None:
                dest_coord = (u.tile[0] + order.move_q, u.tile[1] + order.move_r, u.tile[2] + order.move_s)
                if dest_coord in rendered_centers:
                    dx, dy = rendered_centers[dest_coord]
                    self.canvas.create_line(
                        ux, uy, dx, dy,
                        fill=self.COLOR_CYAN,
                        width=2.5,
                        arrow=tk.LAST,
                        dash=(5, 3),
                    )
                    self.canvas.create_oval(
                        dx - 5, dy - 5, dx + 5, dy + 5,
                        fill="#083344",
                        outline=self.COLOR_CYAN,
                        width=2,
                    )
            elif order.order_type == "attack" and order.target_id:
                tgt = self.ui_context.units.get(order.target_id)
                if tgt and tgt.tile in rendered_centers:
                    tx, ty = rendered_centers[tgt.tile]
                    self.canvas.create_line(
                        ux, uy, tx, ty,
                        fill=self.COLOR_RED,
                        width=2.5,
                        arrow=tk.LAST,
                    )
            elif order.order_type == "support" and order.target_id:
                tgt = self.ui_context.units.get(order.target_id)
                if tgt and tgt.tile in rendered_centers:
                    tx, ty = rendered_centers[tgt.tile]
                    self.canvas.create_line(
                        ux, uy, tx, ty,
                        fill=self.COLOR_VIOLET,
                        width=2.5,
                        arrow=tk.LAST,
                    )
            elif order.order_type == "hold":
                self.canvas.create_text(
                    ux, uy + (r * 0.7),
                    text="[HOLD]",
                    fill=self.COLOR_GOLD,
                    font=("Segoe UI", 7, "bold"),
                )

        # Render active drag indicator.
        if self.drag_unit is not None and self.drag_current_px:
            mx, my = self.drag_current_px
            if self.drag_unit.tile in rendered_centers:
                ux, uy = rendered_centers[self.drag_unit.tile]
                self.canvas.create_line(
                    ux, uy, mx, my,
                    fill=self.COLOR_CYAN,
                    width=2.5,
                    dash=(4, 2),
                    arrow=tk.LAST,
                )

            self.canvas.create_oval(
                mx - 14, my - 14, mx + 14, my + 14,
                fill="#083344",
                outline=self.COLOR_CYAN,
                width=2.5,
            )
            self.canvas.create_text(
                mx, my,
                text="U",
                fill=self.COLOR_CYAN,
                font=("Segoe UI", 10, "bold"),
            )

    def _render_tile_details(self) -> None:
        q, r, s = self.cursor_coord
        tile = self.ui_context.tiles.get(self.cursor_coord)

        self.tile_status_badge.config(text=f"COORDINATES: ({q}, {r}, {s})")

        if tile is None:
            self.tile_status_badge.config(bg="#1f2c3f", fg="#94a3b8")
            self.tile_region_label.config(text="Region: None (Empty Hexagon)", fg=self.FG_MUTED)
            self.tile_owner_label.config(text="Status: Unclaimed / Outside Map Data")
            self.tile_cc_label.config(text="Command Center: No")
            self.tile_unit_label.config(text="Unit: None", fg=self.FG_MUTED)
            self.tile_unit_stats_label.config(text="Stats: -")
            self.tile_unit_order_label.config(text="Order: None")
        else:
            self.tile_status_badge.config(bg="#173e68", fg=self.COLOR_CYAN)
            region_id = getattr(tile, "region", "-")
            reg_obj = self.ui_context.regions.get(region_id)
            reg_owner = getattr(reg_obj, "owner", "-") if reg_obj else "-"
            is_cc = (reg_obj and getattr(reg_obj, "command_center", None) == self.cursor_coord)

            owner_color = self.COLOR_GREEN if reg_owner == self.ui_context.your_id else (self.COLOR_RED if reg_owner != "-" else self.FG_MUTED)
            self.tile_region_label.config(text=f"Region: {region_id}", fg=self.FG_PRIMARY)
            self.tile_owner_label.config(text=f"Owner: {reg_owner}", fg=owner_color)
            self.tile_cc_label.config(text=f"Command Center: {'YES (★ HQ)' if is_cc else 'No'}", fg=self.COLOR_GOLD if is_cc else self.FG_MUTED)

            unit_id = getattr(tile, "unit", None)
            unit = self.ui_context.units.get(unit_id) if unit_id else None
            if unit:
                u_owner = getattr(unit, "owner", "-")
                is_friendly = (u_owner == self.ui_context.your_id)
                u_color = self.COLOR_CYAN if is_friendly else self.COLOR_RED
                self.tile_unit_label.config(text=f"Unit: {unit.unit_id} ({'Friendly' if is_friendly else 'Enemy'})", fg=u_color)
                self.tile_unit_stats_label.config(text=f"Mov: {unit.movement} | Str: {unit.strength} | Upkeep: {unit.upkeep}")

                order = self.ui_context.orders.get(unit.unit_id)
                if order:
                    order_text = f"Order: {order.order_type}"
                    if order.order_type == "move":
                        dest_q = unit.tile[0] + (order.move_q or 0)
                        dest_r = unit.tile[1] + (order.move_r or 0)
                        dest_s = unit.tile[2] + (order.move_s or 0)
                        order_text += f" -> ({dest_q},{dest_r},{dest_s})"
                    elif order.target_id:
                        order_text += f" -> {order.target_id}"
                    self.tile_unit_order_label.config(text=order_text)
                else:
                    self.tile_unit_order_label.config(text="Order: None")
            else:
                self.tile_unit_label.config(text="Unit: None", fg=self.FG_MUTED)
                self.tile_unit_stats_label.config(text="Stats: -")
                self.tile_unit_order_label.config(text="Order: None")
