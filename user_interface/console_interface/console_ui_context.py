from __future__ import annotations

from typing import TYPE_CHECKING

from ..ui_context import UIContext

if TYPE_CHECKING:
    from .navigation_node import NavigationNode


class ConsoleUIContext(UIContext):
    """Console UI Context containing navigation stack and console-specific methods."""

    def add_focus(self, node: NavigationNode) -> None:
        if hasattr(self.user_interface, "focus_stack"):
            self.user_interface.focus_stack.append(node)

    def pop_focus(self) -> None:
        if hasattr(self.user_interface, "focus_stack") and len(self.user_interface.focus_stack) > 1:
            self.user_interface.focus_stack.pop()
