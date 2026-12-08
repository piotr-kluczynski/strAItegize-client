from __future__ import annotations

from typing import Literal, Optional

from rich.align import Align
from rich.console import Group, RenderableType
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from .focus_area import FocusArea


class PanelRenderingMixin:
    def get_info_panel(self) -> Panel:
        """Right Side: Information Panel with Tabs and Subpages."""
        is_focused = self.current_focus in (
            FocusArea.PANEL,
            FocusArea.PANEL_STATUS,
            FocusArea.PANEL_EVENTS,
            FocusArea.PANEL_UNITS,
            FocusArea.PANEL_REGIONS,
        )
        is_next = self.next_focus == FocusArea.PANEL
        border_style = "bright_yellow" if is_focused else ("bright_cyan" if is_next else "dim white")

        tabs = ["Status", "Events", "Units", "Regions"]
        tab_headers = []
        for tab in tabs:
            if tab == self.info_panel_page:
                if is_focused:
                    tab_headers.append(f"[bold black on yellow] {tab} [/]")
                else:
                    tab_headers.append(f"[bold white on blue] {tab} [/]")
            else:
                tab_headers.append(f"[dim]{tab}[/]")
        header_text = "│".join(tab_headers)

        # Dispatch to the active subpage
        if self.info_panel_page == "Status":
            content = self.get_status_panel()
        elif self.info_panel_page == "Events":
            content = self.get_events_panel(is_focused=is_focused)
        elif self.info_panel_page == "Units":
            content = self.get_units_panel(is_focused=is_focused)
        elif self.info_panel_page == "Regions":
            content = self.get_regions_panel(is_focused=is_focused)
        else:
            content = self.get_status_panel()

        title = f"Info [{self.info_panel_page}]"
        if is_next and not is_focused:
            title = f"[bold bright_cyan]Next: {title}[/bold bright_cyan]"

        return Panel(
            Group(
                Text.from_markup(header_text),
                Text("─" * 48, style="dim"),
                content
            ),
            title=title,
            border_style=border_style,
            width=52,
            height=14
        )

    def get_sim_phase(self) -> Panel:
        """Bottom Right Left: Simulation Phase Indicator."""
        phase_str = self.ui_context.sim_phase + " Phase"
        round_info = f"Round: {getattr(self.ui_context, 'current_round', 1)}/{getattr(self.ui_context, 'final_round', 10)}"

        content = Text.from_markup(
            f"[dim]{phase_str}[/dim]\n"
            f"[dim]{round_info}[/dim]"
        )
        return Panel(content, title="Phase", border_style="dim white", width=26, height=5)

    def get_action(self) -> Panel:
        """Bottom Right Right: End Turn / Resolution Button."""
        is_focused = self.current_focus == FocusArea.ACTION
        is_next = self.next_focus == FocusArea.ACTION

        border_style = "bright_yellow" if is_focused else ("bright_cyan" if is_next else "dim white")

        title = "Action"
        if is_next and not is_focused:
            title = f"[bold bright_cyan]Next: {title}[/bold bright_cyan]"

        btn_style = "bold black on yellow1" if is_focused else "white"
        text = Text.from_markup(f"\n      [{btn_style}]End round[/{btn_style}]      \n")
        return Panel(text, title=title, border_style=border_style, width=26, height=5)

    def get_extra_panel(self) -> Optional[Panel]:
        if self.ui_context.sim_phase == "Planning":
            screen: Literal["order", "recruit"] = "order"
        elif self.ui_context.sim_phase == "Upkeep":
            screen = "recruit"
        else:
            return None

        is_order = screen == "order"
        form_focus = FocusArea.PANEL_ORDER if is_order else FocusArea.PANEL_RECRUIT
        is_form_focused = self.current_focus == form_focus
        if not is_form_focused:
            message = "No order" if is_order else "No recruitment"
            return Panel(
                Align(Text(message, style="dim"), vertical="middle"),
                title="Form (Assign Order)" if is_order else "Form (Recruit Unit)",
                border_style="dim white",
                width=52,
                height=9,
            )

        fields = self._visible_order_fields() if is_order else self.recruit_fields
        form = self.order_form if is_order else self.recruit_form
        field_idx = self.order_field_idx if is_order else self.recruit_field_idx
        field_idx = min(field_idx, len(fields) - 1)
        if is_order:
            self.order_field_idx = field_idx
        else:
            self.recruit_field_idx = field_idx

        table = Table.grid(padding=(0, 1))
        table.add_column(width=2)
        table.add_column(style="bold white", width=16)
        table.add_column()
        for index, field in enumerate(fields):
            marker = ">" if index == field_idx else " "
            value = form[field]
            if value is None:
                value = "None"
            table.add_row(marker, field, str(value))

        return Panel(
            Group(
                table,
                Text(self.extra_form_error, style="bold red") if self.extra_form_error else Text(""),
            ),
            title="Form (Assign Order)" if is_order else "From (Recruit Unit)",
            border_style="bright_yellow",
            width=52,
            height=9,
        )

    def get_status_panel(self) -> Group:
        """Subpage 1: Status (Player, Players list, Unit/Region counts, Leaderboard)."""
        your_id = getattr(self.ui_context, "your_id", "You") or "You"
        players = getattr(self.ui_context, "players", [])
        units = getattr(self.ui_context, "units", {}) or {}
        regions = getattr(self.ui_context, "regions", {}) or {}
        leaderboard = getattr(self.ui_context, "leaderboard", {}) or {}

        my_units_count = sum(1 for u in units.values() if getattr(u, "owner", None) == your_id)
        my_regions_count = sum(1 for r in regions.values() if getattr(r, "owner", None) == your_id)

        players_styled = []
        for p in players:
            if p == your_id:
                players_styled.append(f"[bold green]{p}[/] [dim](You)[/dim]")
            else:
                players_styled.append(f"[bold red]{p}[/]")
        players_line = ", ".join(players_styled) if players_styled else "[dim]None[/dim]"

        lines = [
            Text.from_markup(f"[bold white]Player:[/] [bold green]{your_id}[/]"),
            Text.from_markup(f"[bold white]Supply Balance:[/] [bold cyan]{self.ui_context.supply_balance}[/]"),
            Text.from_markup(f"[bold white]Players:[/] {players_line}"),
            Text.from_markup(
                f"[bold white]Controlled Units:[/] [bold cyan]{my_units_count}[/]  │  "
                f"[bold white]Regions:[/] [bold cyan]{my_regions_count}[/]"
            ),
            Text("─" * 42, style="dim")
        ]

        if leaderboard:
            lb_header = Text("Leaderboard:", style="bold white")
            lines.append(lb_header)

            lb_table = Table.grid(padding=(0, 2))
            lb_table.add_column(style="dim", justify="right")
            lb_table.add_column(justify="left")
            lb_table.add_column(style="cyan", justify="right")

            sorted_lb = sorted(leaderboard.items(), key=lambda item: item[1], reverse=True)
            for rank, (player, score) in enumerate(sorted_lb, start=1):
                p_text = f"[bold green]{player}[/] (You)" if player == your_id else f"[white]{player}[/]"
                lb_table.add_row(f"#{rank}", p_text, f"{score} pts")

            lines.append(lb_table)
        else:
            lines.append(Text("Leaderboard: [dim]No scores recorded[/dim]"))

        return Group(*lines)

    def get_events_panel(self, is_focused: bool = False) -> Group:
        """Subpage 2: Events (List of events, navigable with cursor)."""
        events = getattr(self.ui_context, "events", []) or []
        if not events:
            return Group(Text("No events recorded.", style="dim italic"))

        self.events_cursor = max(0, min(self.events_cursor, len(events) - 1))

        max_visible = 5
        start_idx = max(0, min(self.events_cursor - 1, max(0, len(events) - max_visible)))
        end_idx = min(len(events), start_idx + max_visible)

        lines = []
        for i in range(start_idx, end_idx):
            event_text = events[i]
            is_active = (i == self.events_cursor)

            if is_active:
                cursor_mark = "[bold yellow]▶[/] " if is_focused else "[bold cyan]▶[/] "
                line_style = "bold white"
            else:
                cursor_mark = "  "
                line_style = "dim white"

            lines.append(
                Text.from_markup(f"{cursor_mark}[dim]{i + 1}.[/] [{line_style}]{event_text}[/{line_style}]")
            )

        if len(events) > max_visible:
            lines.append(Text(f"[dim]({len(events)} total events)[/dim]"))

        return Group(*lines)

    def get_units_panel(self, is_focused: bool = False) -> RenderableType:
        """Subpage 3: Units (List of units with all relevant details: ID, Owner, Tile, Move, Str, Upkeep)."""
        units = getattr(self.ui_context, "units", {}) or {}
        if not units:
            return Group(Text("No units registered.", style="dim italic"))

        your_id = getattr(self.ui_context, "your_id", "")
        unit_items = list(units.values())
        self.units_cursor = max(0, min(self.units_cursor, len(unit_items) - 1))

        lines = []
        for idx, unit in enumerate(unit_items):
            if unit.owner != your_id:
                continue

            is_active = (idx == self.units_cursor)
            cursor_mark = "[bold yellow]▶[/] " if (is_active and is_focused) else ("[cyan]▶[/] " if is_active else "  ")

            u_id = getattr(unit, "unit_id", "U")
            u_owner = getattr(unit, "owner", "-")
            owner_styled = f"[green]{u_owner}[/]" if u_owner == your_id else f"[red]{u_owner}[/]"
            coord = getattr(unit, "tile", (0, 0, 0))
            coord_str = f"({coord[0]},{coord[1]},{coord[2]})" if isinstance(coord, tuple) and len(coord) == 3 else str(coord)
            mov = getattr(unit, "movement", "-")
            strength = getattr(unit, "strength", "-")
            upkeep = getattr(unit, "upkeep", "-")
            order = self.ui_context.orders.get(u_id)
            order_summary = ""
            if order is not None:
                order_details = order.order_type
                if order.order_type == "move":
                    order_details += f" to ({order.move_q}, {order.move_r}, {order.move_s})"
                elif order.target_id:
                    order_details += f" {order.target_id}"
                order_summary = f" [bold yellow]Order: {order_details}[/bold yellow]"

            lines.append(
                Text.from_markup(
                    f"{cursor_mark}[bold cyan]{u_id}[/] [{owner_styled}] "
                    f"[dim]{coord_str}[/] M:{mov} S:{strength} U:{upkeep}{order_summary}"
                )
            )

        return Group(*lines)

    def get_regions_panel(self, is_focused: bool = False) -> RenderableType:
        """Subpage 4: Regions (List of regions with all relevant details: ID, Owner, HQ Tile, Upkeep)."""
        regions = getattr(self.ui_context, "regions", {}) or {}
        if not regions:
            return Group(Text("No regions registered.", style="dim italic"))

        your_id = getattr(self.ui_context, "your_id", "")
        region_items = list(regions.values())
        self.regions_cursor = max(0, min(self.regions_cursor, len(region_items) - 1))

        lines = []
        for idx, region in enumerate(region_items):
            if region.owner != your_id:
                continue

            is_active = (idx == self.regions_cursor)
            cursor_mark = "[bold yellow]▶[/] " if (is_active and is_focused) else ("[cyan]▶[/] " if is_active else "  ")

            reg_id = getattr(region, "region_id", "Region")
            reg_owner = getattr(region, "owner", "-")
            owner_styled = f"[green]{reg_owner}[/]" if reg_owner == your_id else f"[red]{reg_owner}[/]"
            cc = getattr(region, "command_center", (0, 0, 0))
            cc_str = f"({cc[0]},{cc[1]},{cc[2]})" if isinstance(cc, tuple) and len(cc) == 3 else str(cc)
            upkeep = getattr(region, "upkeep", 0)
            recruitment = self.ui_context.recruitment.get(reg_id)
            recruitment_summary = ""
            if recruitment is not None:
                recruitment_summary = (
                    f" [bold yellow]Recruitment: {recruitment.unit_type}[/bold yellow]"
                )

            lines.append(
                Text.from_markup(
                    f"{cursor_mark}[bold white]{reg_id}[/] [{owner_styled}] "
                    f"HQ:[bold gold1]{cc_str}[/] Upkeep:{upkeep}{recruitment_summary}"
                )
            )

        return Group(*lines)
