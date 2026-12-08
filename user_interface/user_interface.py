from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, Optional

if TYPE_CHECKING:
    from .ui_context import UIContext


def _create_console_interface():
    from .console_interface.console_interface import ConsoleInterface

    return ConsoleInterface()


def _create_graphic_interface():
    from .graphic_interface.graphic_interface import GraphicInterface

    return GraphicInterface()


ui_mapping = {
    "console": _create_console_interface,
    "gui": _create_graphic_interface,
    "graphic": _create_graphic_interface,
}


class UserInterface(ABC):
    def __init__(self):
        self.ui_context: Optional[UIContext] = None
        self.running: bool = False

    @abstractmethod
    def handle_input(self, key: str):
        pass

    @abstractmethod
    def render(self):
        pass

    @abstractmethod
    def run(self):
        pass
