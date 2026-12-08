from __future__ import annotations

from typing import TYPE_CHECKING

from ..ui_context import UIContext

if TYPE_CHECKING:
    from .graphic_interface import GraphicInterface


class GraphicUIContext(UIContext):
    """UI Context for the Tkinter Graphical User Interface."""

    def __init__(self, user_interface: GraphicInterface):
        super().__init__(user_interface=user_interface)

    def change_center_tile(self, q: int, r: int, s: int) -> None:
        super().change_center_tile(q, r, s)
        self.reload_view()

    def exit_simulation(self) -> None:
        super().exit_simulation()
        if hasattr(self.user_interface, "stop"):
            self.user_interface.stop()

    def notify_server_error(self, message: str) -> None:
        """Show server rejection error in the GUI and allow re-submission."""
        print(f"[GraphicUIContext] Server error: {message}")
        ui = self.user_interface
        if hasattr(ui, "instruction_banner") and ui.instruction_banner:
            ui.instruction_banner.config(
                text=f"⚠ SERVER REJECTED ORDERS: {message}",
                bg="#450a0a",
                fg="#fca5a5",
                wraplength=max(200, ui.instruction_banner.winfo_width() - 24),
            )
