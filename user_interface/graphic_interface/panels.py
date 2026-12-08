from __future__ import annotations

import tkinter as tk

class PanelRenderingMixin:
    def _render_info_panel(self) -> None:
        ctx = self.ui_context
        your_id = ctx.your_id or "You"

        self.badge_player.config(text=your_id)
        ctrl_units = sum(1 for u in ctx.units.values() if u and u.owner == your_id)
        ctrl_regions = sum(1 for r in ctx.regions.values() if r and r.owner == your_id)
        self.badge_units.config(text=str(ctrl_units))
        self.badge_regions.config(text=str(ctrl_regions))
        self.badge_supply.config(text=f"{ctx.supply_balance:+d}")

        for item in self.leaderboard_tree.get_children():
            self.leaderboard_tree.delete(item)
        sorted_leaders = sorted(ctx.leaderboard.items(), key=lambda x: x[1], reverse=True)
        for rank, (player, score) in enumerate(sorted_leaders, 1):
            self.leaderboard_tree.insert("", tk.END, values=(f"#{rank}", player, score))

        self.events_listbox.delete(0, tk.END)
        if ctx.events:
            for ev in ctx.events:
                self.events_listbox.insert(tk.END, f" • {ev}")
        else:
            self.events_listbox.insert(tk.END, " No recent events recorded.")

        for item in self.units_tree.get_children():
            self.units_tree.delete(item)
        for u_id, u in ctx.units.items():
            if not u:
                continue
            order = ctx.orders.get(u_id)
            order_desc = "-"
            if order:
                order_desc = f"{order.order_type}"
                if order.order_type == "move":
                    dest_q = u.tile[0] + (order.move_q or 0)
                    dest_r = u.tile[1] + (order.move_r or 0)
                    dest_s = u.tile[2] + (order.move_s or 0)
                    order_desc += f" -> ({dest_q},{dest_r},{dest_s})"
                elif order.target_id:
                    order_desc += f" -> {order.target_id}"

            c = getattr(u, "tile", (0, 0, 0))
            self.units_tree.insert("", tk.END, values=(u.unit_id, u.owner, f"({c[0]},{c[1]},{c[2]})", u.movement, u.strength, u.upkeep, order_desc))

        for item in self.regions_tree.get_children():
            self.regions_tree.delete(item)
        for r_id, r in ctx.regions.items():
            if not r:
                continue
            rec = ctx.recruitment.get(r_id)
            rec_desc = rec.unit_type if rec else "-"
            cc = getattr(r, "command_center", (0, 0, 0))
            self.regions_tree.insert("", tk.END, values=(r.region_id, r.owner, f"({cc[0]},{cc[1]},{cc[2]})", r.upkeep, rec_desc))

    def _on_unit_tree_double_click(self, event) -> None:
        selected_item = self.units_tree.focus()
        if selected_item:
            values = self.units_tree.item(selected_item, "values")
            unit = self.ui_context.units.get(values[0])
            if unit:
                self.center_map_on(unit.tile)

    def _on_region_tree_double_click(self, event) -> None:
        selected_item = self.regions_tree.focus()
        if selected_item:
            values = self.regions_tree.item(selected_item, "values")
            region = self.ui_context.regions.get(values[0])
            if region and region.command_center:
                self.center_map_on(region.command_center)

    def _render_action_screen(self) -> None:
        ctx = self.ui_context
        your_id = ctx.your_id

        if ctx.sim_phase == "Upkeep":
            self.action_title_label.config(text="RECRUITMENT CONSOLE: UPKEEP PHASE", fg=self.COLOR_GOLD)
            self.planning_container.pack_forget()
            self.upkeep_container.pack(fill=tk.BOTH, expand=True)

            my_regions = [r_id for r_id, r in ctx.regions.items() if r and r.owner == your_id]
            self.upkeep_region_combo["values"] = my_regions
            if my_regions and not self.upkeep_region_combo.get():
                self.upkeep_region_combo.set(my_regions[0])
                self.selected_region_id = my_regions[0]

            self.upkeep_queued_listbox.delete(0, tk.END)
            for reg, choice in ctx.recruitment.items():
                self.upkeep_queued_listbox.insert(tk.END, f"  + Recruit [{choice.unit_type}] in Region [{reg}]")

        else:
            self.action_title_label.config(text="TACTICAL ORDERS LIST: PLANNING PHASE", fg=self.COLOR_CYAN)
            self.upkeep_container.pack_forget()
            self.planning_container.pack(fill=tk.BOTH, expand=True)

            for item in self.orders_tree.get_children():
                self.orders_tree.delete(item)

            my_units = [u for u in ctx.units.values() if u and u.owner == your_id]
            for u in my_units:
                c = getattr(u, "tile", (0, 0, 0))
                pos_str = f"({c[0]},{c[1]},{c[2]})"
                stats_str = f"{u.movement} / {u.strength}"

                ord_obj = ctx.orders.get(u.unit_id)
                if ord_obj:
                    if ord_obj.order_type == "move":
                        dest_q = u.tile[0] + (ord_obj.move_q or 0)
                        dest_r = u.tile[1] + (ord_obj.move_r or 0)
                        dest_s = u.tile[2] + (ord_obj.move_s or 0)
                        order_str = f"➔ Move -> ({dest_q},{dest_r},{dest_s})"
                    elif ord_obj.order_type == "attack":
                        order_str = f"⚔ Attack -> {ord_obj.target_id}"
                    elif ord_obj.order_type == "support":
                        order_str = f"🛡 Support -> {ord_obj.target_id}"
                    elif ord_obj.order_type == "hold":
                        order_str = "✋ Hold Position"
                    else:
                        order_str = str(ord_obj.order_type)
                else:
                    order_str = "⚠️ Idle - No Order"

                item_id = self.orders_tree.insert("", tk.END, values=(u.unit_id, pos_str, stats_str, order_str))
                tag = ord_obj.order_type if ord_obj else "idle"
                self.orders_tree.item(item_id, tags=(tag,))
