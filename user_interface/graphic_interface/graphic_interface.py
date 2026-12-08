from __future__ import annotations

import sys
import tkinter as tk
from typing import Any, Optional

from ..user_interface import UserInterface
from .graphic_ui_context import GraphicUIContext
from .interactions import MapInteractionMixin
from .map_view import MapViewMixin
from .panels import PanelRenderingMixin
from .window_layout import WindowLayoutMixin

class GraphicInterface(
    UserInterface,
    WindowLayoutMixin,
    MapInteractionMixin,
    MapViewMixin,
    PanelRenderingMixin,
):
    BG_BASE = "#0b1017"
    BG_PANEL = "#131b26"
    BG_CARD = "#1a2433"
    BG_INPUT = "#0f1622"
    BORDER_SUBTLE = "#273548"
    BORDER_FOCUS = "#38bdf8"
    FG_PRIMARY = "#f1f5f9"
    FG_MUTED = "#7e8ea6"
    FG_ACCENT = "#38bdf8"
    COLOR_GOLD = "#f59e0b"     # Command center, hold order, selection
    COLOR_CYAN = "#38bdf8"     # Friendly units, planning, move order
    COLOR_GREEN = "#10b981"    # Supply surplus, end turn
    COLOR_RED = "#f43f5e"      # Enemy units, attack order
    COLOR_VIOLET = "#c084fc"   # Region borders, support order

    def __init__(self):
        super().__init__()
        self.ui_context = GraphicUIContext(user_interface=self)

        self.center_tile: tuple[int, int, int] = (0, 0, 0)
        self.cursor_coord: tuple[int, int, int] = (0, 0, 0)
        self.running: bool = False
        self.closed: bool = False

        # Hex grid viewport state
        self.hex_radius: float = 34.0
        self.pan_offset_x: float = 0.0
        self.pan_offset_y: float = 0.0

        # Drag and pan state
        self._drag_start_x: float = 0.0
        self._drag_start_y: float = 0.0
        self._initial_pan_x: float = 0.0
        self._initial_pan_y: float = 0.0
        self._is_dragging: bool = False

        self.drag_unit: Optional[Any] = None
        self.drag_current_px: Optional[tuple[float, float]] = None

        self._is_fullscreen_map: bool = False

        self.selected_region_id: Optional[str] = None

        self.root: Optional[tk.Tk] = None
        self._init_window()

    def on_end_turn(self) -> None:
        """
        Called when user clicks 'Submit & End Turn' button.
        """
        if not self.running:
            return

        self.running = False
        try:
            self.end_turn_btn.config(state="disabled", text="Submitting Turn...")
            if self.root:
                self.root.update_idletasks()
        except Exception:
            pass

        if self.root:
            try:
                self.root.quit()
            except Exception as e:
                print(f"[GUI] on_end_turn quit error: {e}")

    def on_close(self) -> None:
        self.running = False
        self.closed = True
        if self.root:
            try:
                self.root.quit()
                self.root.destroy()
            except Exception:
                pass
            self.root = None
        sys.exit(0)

    def stop(self) -> None:
        self.running = False
        if self.root:
            try:
                self.root.quit()
            except Exception:
                pass

    def handle_input(self, key: str) -> None:
        pass

    def render(self) -> None:
        if not self.root or self.closed:
            return

        # Center on the first friendly unit when the origin tile is absent.
        if self.center_tile == (0, 0, 0) and (0, 0, 0) not in self.ui_context.tiles:
            for u in self.ui_context.units.values():
                if u and u.owner == self.ui_context.your_id:
                    self.center_tile = u.tile
                    self.cursor_coord = u.tile
                    break

        phase_str = (self.ui_context.sim_phase or "PLANNING").upper()
        self.phase_badge.config(
            text=f"{phase_str} PHASE  |  ROUND {self.ui_context.current_round}/{self.ui_context.final_round}",
            bg="#172e48" if phase_str == "PLANNING" else "#332612",
            fg=self.COLOR_CYAN if phase_str == "PLANNING" else self.COLOR_GOLD,
        )
        self.supply_badge.config(text=f"SUPPLY SURPLUS: {self.ui_context.supply_balance:+d}")

        self.map_coords_label.config(
            text=f"[Center: {self.center_tile[0]},{self.center_tile[1]},{self.center_tile[2]}]  |  Selected: {self.cursor_coord[0]},{self.cursor_coord[1]},{self.cursor_coord[2]}"
        )

        try:
            self.end_turn_btn.config(state="normal", text="Submit & End Turn  ▶")
        except Exception:
            pass

        self._render_hex_board()
        self._render_tile_details()
        self._render_info_panel()
        self._render_action_screen()

        try:
            self.root.update_idletasks()
        except Exception:
            pass

    def run(self) -> None:
        if self.closed or not self.root:
            return

        self.running = True
        self.render()
        try:
            self.root.deiconify()
            self.root.mainloop()
        except Exception:
            self.running = False
