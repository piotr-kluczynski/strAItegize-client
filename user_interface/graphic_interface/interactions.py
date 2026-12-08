from __future__ import annotations

from collections import deque
import tkinter as tk
from tkinter import messagebox

try:
    from strAItegize_common.others.order import Order
    from strAItegize_common.others.recruitment_choice import RecruitmentChoice
except ImportError:
    Order = None
    RecruitmentChoice = None

class MapInteractionMixin:
    def _on_mouse_press(self, event) -> None:
        self._drag_start_x = event.x
        self._drag_start_y = event.y
        self._initial_pan_x = self.pan_offset_x
        self._initial_pan_y = self.pan_offset_y
        self._is_dragging = False

        clicked_coord = self._screen_to_cube(event.x, event.y)
        tile = self.ui_context.tiles.get(clicked_coord)

        # Start unit drag when clicking a friendly unit outside Upkeep.
        if self.ui_context.sim_phase != "Upkeep" and tile and tile.unit:
            unit = self.ui_context.units.get(tile.unit)
            if unit and unit.owner == self.ui_context.your_id:
                self.drag_unit = unit
                self.drag_current_px = (event.x, event.y)
                return

        self.drag_unit = None
        self.drag_current_px = None

    def _on_mouse_drag(self, event) -> None:
        dx = event.x - self._drag_start_x
        dy = event.y - self._drag_start_y

        if abs(dx) > 4 or abs(dy) > 4:
            self._is_dragging = True

        if self.drag_unit is not None:
            self.drag_current_px = (event.x, event.y)
            self._render_hex_board()
        elif self._is_dragging:
            self.pan_offset_x = self._initial_pan_x + dx
            self.pan_offset_y = self._initial_pan_y + dy
            self._render_hex_board()

    def _on_mouse_release(self, event) -> None:
        if self.drag_unit is not None:
            unit = self.drag_unit
            self.drag_unit = None
            self.drag_current_px = None

            dx = event.x - self._drag_start_x
            dy = event.y - self._drag_start_y

            # Treat minimal drag distance as a tile selection click.
            if abs(dx) <= 4 and abs(dy) <= 4:
                self.cursor_coord = unit.tile
                self.render()
                return

            target_coord = self._screen_to_cube(event.x, event.y)
            self._handle_unit_drop_order(unit, target_coord)
            self.render()
            return

        if not self._is_dragging:
            clicked_coord = self._screen_to_cube(event.x, event.y)
            self.cursor_coord = clicked_coord

            if self.ui_context.sim_phase == "Upkeep":
                tile = self.ui_context.tiles.get(clicked_coord)
                if tile and tile.region:
                    self.selected_region_id = tile.region
                    self.upkeep_region_combo.set(tile.region)

            self.render()

    def _on_right_mouse_press(self, event) -> None:
        self._drag_start_x = event.x
        self._drag_start_y = event.y
        self._initial_pan_x = self.pan_offset_x
        self._initial_pan_y = self.pan_offset_y
        self._is_dragging = False

    def _on_right_mouse_drag(self, event) -> None:
        dx = event.x - self._drag_start_x
        dy = event.y - self._drag_start_y
        if abs(dx) > 3 or abs(dy) > 3:
            self._is_dragging = True
            self.pan_offset_x = self._initial_pan_x + dx
            self.pan_offset_y = self._initial_pan_y + dy
            self._render_hex_board()

    def _on_right_mouse_release(self, event) -> None:
        self._is_dragging = False

    def _on_mouse_double_click(self, event) -> None:
        target_coord = self._screen_to_cube(event.x, event.y)
        self.center_map_on(target_coord)

    def _on_mouse_wheel(self, event) -> None:
        if event.delta > 0:
            self.hex_radius = min(65.0, self.hex_radius * 1.12)
        elif event.delta < 0:
            self.hex_radius = max(20.0, self.hex_radius / 1.12)
        self._render_hex_board()

    def _handle_unit_drop_order(self, unit, target_coord: tuple[int, int, int]) -> None:
        uq, ur, us = unit.tile
        tq, tr, ts = target_coord

        if target_coord == unit.tile:
            self._assign_hold(unit)
            return

        target_tile = self.ui_context.tiles.get(target_coord)
        if target_tile is None:
            messagebox.showwarning("Order Error", "Target destination is outside the strategic board.")
            return

        dist = (abs(tq - uq) + abs(tr - ur) + abs(ts - us)) // 2

        target_unit = None
        if target_tile.unit:
            target_unit = self.ui_context.units.get(target_tile.unit)
        if not target_unit:
            for u in self.ui_context.units.values():
                if u and u.tile == target_coord:
                    target_unit = u
                    break

        if target_unit is None:
            if target_tile.unit:
                messagebox.showwarning(
                    "Order Error",
                    "The destination is occupied by a unit you cannot currently identify.",
                )
                return

            if target_coord not in self._get_reachable_tiles(unit):
                messagebox.showwarning(
                    "Movement Out of Range",
                    f"Tile ({tq},{tr},{ts}) is not reachable by {unit.unit_id} within movement {unit.movement}.\nPath distance is greater than its movement or blocked.",
                )
                return

            vq = tq - uq
            vr = tr - ur
            vs = ts - us

            order_data = {
                "order_type": "move",
                "unit_id": unit.unit_id,
                "target_id": None,
                "move_q": vq,
                "move_r": vr,
                "move_s": vs,
            }
            order = Order(**order_data) if Order is not None else type("OrderDummy", (), order_data)()
            self.ui_context.orders[unit.unit_id] = order
            self.instruction_banner.config(text=f"✔ Assigned Move: {unit.unit_id} -> ({tq},{tr},{ts}) [Vector: {vq},{vr},{vs}]")

        else:
            if dist > 1:
                messagebox.showwarning(
                    "Target Out of Range",
                    f"Target {target_unit.unit_id} is out of reach for attack/support!\nAttack & Support require an adjacent tile (distance 1, currently {dist}).",
                )
                return

            self._show_attack_support_dialog(unit, target_unit)

    def _get_reachable_tiles(self, unit) -> set[tuple[int, int, int]]:
        reachable = {unit.tile}
        frontier = deque([(unit.tile, 0)])
        directions = ((1, -1, 0), (1, 0, -1), (0, 1, -1), (-1, 1, 0), (-1, 0, 1), (0, -1, 1))

        while frontier:
            coord, distance = frontier.popleft()
            if distance >= unit.movement:
                continue

            for direction in directions:
                neighbor = tuple(coord[index] + direction[index] for index in range(3))
                tile = self.ui_context.tiles.get(neighbor)
                if tile is None or neighbor in reachable:
                    continue
                if tile.unit and tile.unit != unit.unit_id:
                    continue
                reachable.add(neighbor)
                frontier.append((neighbor, distance + 1))

        reachable.discard(unit.tile)
        return reachable

    def _show_attack_support_dialog(self, unit, target_unit) -> None:
        """Modal dialog for choosing an attack or support order."""
        dialog = tk.Toplevel(self.root)
        dialog.title("Assign Order")
        dialog.geometry("400x220")
        dialog.configure(bg=self.BG_PANEL)
        dialog.resizable(False, False)
        dialog.transient(self.root)
        dialog.grab_set()

        rx = self.root.winfo_x()
        ry = self.root.winfo_y()
        rw = self.root.winfo_width()
        rh = self.root.winfo_height()
        dialog.geometry(f"+{rx + max(0, (rw - 400) // 2)}+{ry + max(0, (rh - 220) // 2)}")

        header = tk.Frame(dialog, bg=self.BG_PANEL)
        header.pack(fill=tk.X, padx=16, pady=(14, 6))

        tk.Label(
            header,
            text="CHOOSE TARGET ACTION",
            bg=self.BG_PANEL,
            fg=self.COLOR_CYAN,
            font=("Segoe UI", 11, "bold"),
        ).pack(anchor="w")

        content = tk.Frame(dialog, bg=self.BG_CARD, highlightthickness=1, highlightbackground=self.BORDER_SUBTLE)
        content.pack(fill=tk.X, padx=16, pady=4)

        tk.Label(
            content,
            text=f"Acting Unit  : {unit.unit_id} (Owner: {unit.owner})",
            bg=self.BG_CARD,
            fg=self.FG_PRIMARY,
            font=("Segoe UI", 9, "bold"),
        ).pack(anchor="w", padx=10, pady=(6, 2))

        tk.Label(
            content,
            text=f"Target Unit  : {target_unit.unit_id} (Owner: {target_unit.owner})",
            bg=self.BG_CARD,
            fg=self.COLOR_GOLD,
            font=("Segoe UI", 9, "bold"),
        ).pack(anchor="w", padx=10, pady=(2, 6))

        btn_row = tk.Frame(dialog, bg=self.BG_PANEL)
        btn_row.pack(fill=tk.X, padx=16, pady=(12, 14))

        def on_attack():
            order_data = {"order_type": "attack", "unit_id": unit.unit_id, "target_id": target_unit.unit_id, "move_q": None, "move_r": None, "move_s": None}
            order = Order(**order_data) if Order is not None else type("OrderDummy", (), order_data)()
            self.ui_context.orders[unit.unit_id] = order
            self.instruction_banner.config(text=f"✔ Assigned Attack: {unit.unit_id} ⚔ {target_unit.unit_id}")
            dialog.destroy()
            self.render()

        def on_support():
            order_data = {"order_type": "support", "unit_id": unit.unit_id, "target_id": target_unit.unit_id, "move_q": None, "move_r": None, "move_s": None}
            order = Order(**order_data) if Order is not None else type("OrderDummy", (), order_data)()
            self.ui_context.orders[unit.unit_id] = order
            self.instruction_banner.config(text=f"✔ Assigned Support: {unit.unit_id} 🛡 {target_unit.unit_id}")
            dialog.destroy()
            self.render()

        def on_cancel():
            dialog.destroy()

        btn_attack = tk.Button(
            btn_row,
            text="⚔ Attack",
            bg="#450a0a",
            fg=self.COLOR_RED,
            activebackground="#7f1d1d",
            activeforeground="#ffffff",
            font=("Segoe UI", 10, "bold"),
            relief="flat",
            padx=12,
            pady=6,
            command=on_attack,
        )
        btn_attack.pack(side=tk.LEFT, padx=(0, 6), expand=True, fill=tk.X)

        btn_support = tk.Button(
            btn_row,
            text="🛡 Support",
            bg="#2e1065",
            fg=self.COLOR_VIOLET,
            activebackground="#581c87",
            activeforeground="#ffffff",
            font=("Segoe UI", 10, "bold"),
            relief="flat",
            padx=12,
            pady=6,
            command=on_support,
        )
        btn_support.pack(side=tk.LEFT, padx=6, expand=True, fill=tk.X)

        btn_cancel = tk.Button(
            btn_row,
            text="Cancel",
            bg="#1e293b",
            fg=self.FG_MUTED,
            activebackground="#334155",
            activeforeground=self.FG_PRIMARY,
            font=("Segoe UI", 9),
            relief="flat",
            padx=8,
            pady=6,
            command=on_cancel,
        )
        btn_cancel.pack(side=tk.LEFT, padx=(6, 0))

    def _assign_hold(self, unit) -> None:
        order_data = {"order_type": "hold", "unit_id": unit.unit_id, "target_id": None, "move_q": None, "move_r": None, "move_s": None}
        order = Order(**order_data) if Order is not None else type("OrderDummy", (), order_data)()
        self.ui_context.orders[unit.unit_id] = order
        self.instruction_banner.config(text=f"✔ Assigned Hold: {unit.unit_id} will hold position.")
        self.render()

    def _hold_selected_unit_from_tree(self) -> None:
        item = self.orders_tree.focus()
        if item:
            unit_id = self.orders_tree.item(item, "values")[0]
            unit = self.ui_context.units.get(unit_id)
            if unit:
                self._assign_hold(unit)

    def _clear_selected_unit_from_tree(self) -> None:
        item = self.orders_tree.focus()
        if item:
            unit_id = self.orders_tree.item(item, "values")[0]
            if unit_id in self.ui_context.orders:
                del self.ui_context.orders[unit_id]
                self.instruction_banner.config(text=f"Cleared order for {unit_id}.")
                self.render()

    def _hold_all_idle_units(self) -> None:
        for u in self.ui_context.units.values():
            if u and u.owner == self.ui_context.your_id and u.unit_id not in self.ui_context.orders:
                order_data = {"order_type": "hold", "unit_id": u.unit_id, "target_id": None, "move_q": None, "move_r": None, "move_s": None}
                order = Order(**order_data) if Order is not None else type("OrderDummy", (), order_data)()
                self.ui_context.orders[u.unit_id] = order
        self.instruction_banner.config(text="Assigned Hold orders to all idle units.")
        self.render()

    def on_reset_orders(self) -> None:
        self.ui_context.orders.clear()
        self.instruction_banner.config(text="All orders have been reset.")
        self.render()

    def _submit_recruit_type(self, unit_type: str) -> None:
        region = self.selected_region_id or self.upkeep_region_combo.get()
        if not region or region not in self.ui_context.regions:
            messagebox.showwarning("Recruitment", "Please select a valid controlled region first.")
            return

        recruit_data = {"unit_type": unit_type, "region": region}
        choice = RecruitmentChoice(**recruit_data) if RecruitmentChoice is not None else type("RecruitDummy", (), recruit_data)()
        self.ui_context.recruitment[region] = choice
        self.upkeep_banner.config(text=f"✔ Recruited {unit_type} in {region}!")
        self.render()

    def on_clear_selected_recruit(self) -> None:
        reg = self.selected_region_id or self.upkeep_region_combo.get()
        if reg in self.ui_context.recruitment:
            del self.ui_context.recruitment[reg]
            self.upkeep_banner.config(text=f"Cleared recruitment for {reg}.")
            self.render()

    def _on_upkeep_region_combo_changed(self, event=None) -> None:
        reg_id = self.upkeep_region_combo.get()
        if reg_id:
            self.selected_region_id = reg_id
            reg = self.ui_context.regions.get(reg_id)
            if reg and reg.command_center:
                self.center_map_on(reg.command_center)
            self.render()

    def _on_order_tree_double_click(self, event) -> None:
        item = self.orders_tree.focus()
        if item:
            unit_id = self.orders_tree.item(item, "values")[0]
            unit = self.ui_context.units.get(unit_id)
            if unit:
                self.center_map_on(unit.tile)
