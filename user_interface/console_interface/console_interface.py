import os
import sys
from typing import Literal, Optional

from rich.columns import Columns
from rich.console import Console, Group
from rich.panel import Panel
from rich.table import Table

# Ensure Windows terminal handles UTF-8 output.
if sys.platform == "win32":
    try:
        os.system("")
        if sys.stdout and hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

try:
    from ..user_interface import UserInterface
    from .board_view import BoardRenderingMixin, UPPERSCORE
    from .console_ui_context import ConsoleUIContext
    from .focus_area import FocusArea
    from .menu_node import MenuNode
    from .navigation_node import NavigationNode
    from .panel_view import PanelRenderingMixin
except (ImportError, ValueError):
    from user_interface.user_interface import UserInterface
    from user_interface.console_interface.board_view import BoardRenderingMixin, UPPERSCORE
    from user_interface.console_interface.console_ui_context import ConsoleUIContext
    from user_interface.console_interface.focus_area import FocusArea
    from user_interface.console_interface.menu_node import MenuNode
    from user_interface.console_interface.navigation_node import NavigationNode
    from user_interface.console_interface.panel_view import PanelRenderingMixin

try:
    from strAItegize_common.others.order import Order
    from strAItegize_common.others.recruitment_choice import RecruitmentChoice
except ImportError:
    Order = None
    RecruitmentChoice = None


__all__ = ["ConsoleInterface", "UPPERSCORE"]


class ConsoleInterface(UserInterface, BoardRenderingMixin, PanelRenderingMixin):
    def __init__(self):
        super().__init__()
        self.ui_context = ConsoleUIContext(user_interface=self)
        self.focus_stack: list[NavigationNode] = [MenuNode(context=self.ui_context)]
        self.info_panel_page: Literal["Status", "Events", "Units", "Regions"] = "Status"
        self.console = Console()
        self.running = False
        self.cursor_coord: tuple[int, int, int] = (0, 0, 0)
        self.events_cursor: int = 0
        self.units_cursor: int = 0
        self.regions_cursor: int = 0
        self.center_tile: tuple[int, int, int] = (0, 0, 0)

        # Active contextual form: None, 'order', or 'recruit'.
        self.active_extra_screen: Optional[Literal["order", "recruit"]] = None
        self.extra_form_error: Optional[str] = None

        self.order_fields = ["order_type", "unit_id", "target_id", "move_q", "move_r", "move_s"]
        self.order_field_idx: int = 0
        self.order_form = {
            "order_type": "move",
            "unit_id": "light_infantry_2",
            "target_id": None,
            "move_q": 1,
            "move_r": 0,
            "move_s": -1,
        }

        self.recruit_fields = ["unit_type", "region"]
        self.recruit_field_idx: int = 0
        self.recruit_form = {
            "unit_type": "light_infantry",
            "region": "SampleLand",
        }

    @property
    def current_focus(self) -> Optional[FocusArea]:
        if self.focus_stack:
            return self.focus_stack[-1].focus_area
        return None

    @property
    def next_focus(self) -> Optional[FocusArea]:
        if not self.focus_stack:
            return None

        current_node = self.focus_stack[-1]
        options = getattr(current_node, "options", None)
        if not options:
            return None

        selected_index = current_node.selected_index % len(options)
        selected_node = options[selected_index](context=self.ui_context)
        return selected_node.focus_area

    @property
    def extra_field_idx(self) -> int:
        return self.order_field_idx if self.active_extra_screen == "order" else self.recruit_field_idx

    @extra_field_idx.setter
    def extra_field_idx(self, value: int) -> None:
        if self.active_extra_screen == "order":
            self.order_field_idx = value
        else:
            self.recruit_field_idx = value

    def handle_input(self, key: str):
        if key == "ctrl+c":
            self.running = False
            return
        if self.current_focus == FocusArea.PANEL_ORDER:
            self.active_extra_screen = "order"
            self._handle_extra_screen_input(key)
            return
        if self.current_focus == FocusArea.PANEL_RECRUIT:
            self.active_extra_screen = "recruit"
            self._handle_extra_screen_input(key)
            return
        self.active_extra_screen = None
        if self.focus_stack:
            self.focus_stack[-1].handle_input(key)

    def run(self) -> None:
        self.running = True
        try:
            while self.running:
                self.render()
                self.handle_input(self._read_key())
        except KeyboardInterrupt:
            self.running = False

    def _read_key(self) -> str:
        if os.name == "nt":
            import msvcrt

            key = msvcrt.getwch()
            if key in ("\x00", "\xe0"):
                extended_key = msvcrt.getwch()
                return {"H": "up", "P": "down", "K": "left", "M": "right"}.get(extended_key, "")
            return {"\r": "enter", "\x1b": "esc", "\x08": "backspace", "\x03": "ctrl+c"}.get(key, key)

        if not sys.stdin.isatty():
            raise RuntimeError("The console interface requires an interactive terminal.")

        import select
        import termios
        import tty

        input_fd = sys.stdin.fileno()
        previous_settings = termios.tcgetattr(input_fd)
        try:
            tty.setraw(input_fd)
            key = sys.stdin.read(1)
            if key == "\x1b":
                sequence = key
                while len(sequence) < 6 and select.select([sys.stdin], [], [], 0.05)[0]:
                    sequence += sys.stdin.read(1)
                return {"\x1b[A": "up", "\x1b[B": "down", "\x1b[D": "left", "\x1b[C": "right"}.get(sequence, "esc")
            return {"\r": "enter", "\n": "enter", "\x7f": "backspace", "\x03": "ctrl+c"}.get(key, key)
        finally:
            termios.tcsetattr(input_fd, termios.TCSADRAIN, previous_settings)

    def render(self):
        self.console.clear()

        frame_border_color = "white"
        if self.current_focus == FocusArea.MENU:
            frame_border_color = "yellow1"

        board_panel = self.get_board(center_tile=self.center_tile)
        tile_details_panel = self.get_tile_details_panel()
        left_column = Group(
            board_panel,
            tile_details_panel
        )

        info_panel = self.get_info_panel()
        extra_panel = self.get_extra_panel()
        btm_right_panel = Columns([
            self.get_sim_phase(),
            self.get_action()
        ])

        right_items = [info_panel]
        if extra_panel is not None:
            right_items.append(extra_panel)
        right_items.append(btm_right_panel)

        right_column = Group(*right_items)

        sim_screen = Table.grid(padding=(0, 1))
        sim_screen.add_column(justify="left")
        sim_screen.add_column(justify="left")
        sim_screen.add_row(left_column, right_column)
        sim_screen.width = 108

        sim_panel = Panel(
            sim_screen,
            title="[bold cyan]StrAItegize Simulation[/bold cyan]",
            border_style=frame_border_color,
            expand=False,
        )
        self.console.print(sim_panel)

    def _handle_extra_screen_input(self, key: str) -> None:
        normalized = key.lower()
        is_order = self.active_extra_screen == "order"
        fields = self._visible_order_fields() if is_order else self.recruit_fields
        self.extra_field_idx = min(self.extra_field_idx, len(fields) - 1)

        if normalized in ("escape", "esc"):
            self.active_extra_screen = None
            self.ui_context.pop_focus()
        elif normalized in ("up", "arrowup"):
            self.extra_field_idx = (self.extra_field_idx - 1) % len(fields)
        elif normalized in ("down", "arrowdown"):
            self.extra_field_idx = (self.extra_field_idx + 1) % len(fields)
        elif normalized in ("left", "arrowleft", "right", "arrowright"):
            self._change_extra_field(-1 if normalized in ("left", "arrowleft") else 1)
        elif normalized in ("enter", "return"):
            self._save_extra_form()

    def _visible_order_fields(self) -> list[str]:
        fields = ["order_type", "unit_id"]
        if self.order_form["order_type"] in ("attack", "support"):
            fields.append("target_id")
        elif self.order_form["order_type"] == "move":
            fields.extend(("move_q", "move_r", "move_s"))
        return fields

    def _change_extra_field(self, direction: int) -> None:
        is_order = self.active_extra_screen == "order"
        fields = self._visible_order_fields() if is_order else self.recruit_fields
        form = self.order_form if is_order else self.recruit_form
        field = fields[self.extra_field_idx]

        options = {
            "order_type": ("move", "hold", "attack", "support"),
            "unit_type": ("light_infantry", "heavy_infantry", "cavalry"),
        }.get(field)
        if options:
            current_index = options.index(form[field]) if form[field] in options else 0
            form[field] = options[(current_index + direction) % len(options)]
            if field == "order_type":
                if form[field] == "move":
                    form["move_q"], form["move_r"], form["move_s"] = 1, 0, -1
                    self._center_on_move_destination()
                else:
                    form["move_q"] = form["move_r"] = form["move_s"] = None
                form["target_id"] = None
                if form[field] != "move":
                    unit = self.ui_context.units.get(self.order_form["unit_id"])
                    if unit is not None:
                        self.center_map_on(unit.tile)
                self.order_field_idx = min(self.order_field_idx, len(self._visible_order_fields()) - 1)
        elif field == "target_id":
            target_units = sorted(
                unit_id for unit_id in self.ui_context.units
                if unit_id != self.order_form["unit_id"]
            )
            target_options = [None, *target_units]
            current_index = target_options.index(form[field]) if form[field] in target_options else 0
            form[field] = target_options[(current_index + direction) % len(target_options)]
            if form[field] is not None:
                self.center_map_on(self.ui_context.units[form[field]].tile)
            else:
                unit = self.ui_context.units.get(self.order_form["unit_id"])
                if unit is not None:
                    self.center_map_on(unit.tile)
        elif field in ("move_q", "move_r", "move_s"):
            form[field] = (form[field] or 0) + direction
            self._center_on_move_destination()
        self.extra_form_error = None

    def center_map_on(self, coord: tuple[int, int, int]) -> bool:
        if len(coord) != 3 or sum(coord) != 0:
            return False
        if coord not in self.ui_context.tiles and coord[:2] not in self.ui_context.tiles:
            return False
        self.center_tile = coord
        self.cursor_coord = coord
        return True

    def _center_on_move_destination(self) -> None:
        unit = self.ui_context.units.get(self.order_form["unit_id"])
        movement = (self.order_form["move_q"], self.order_form["move_r"], self.order_form["move_s"])
        if unit is None or any(value is None for value in movement) or sum(movement) != 0:
            return
        destination = tuple(origin + offset for origin, offset in zip(unit.tile, movement))
        self.center_map_on(destination)

    def _validate_extra_form(self) -> Optional[str]:
        if self.active_extra_screen == "order":
            if self.ui_context.sim_phase != "Planning":
                return "Orders can only be staged during Planning."
            order_type = self.order_form["order_type"]
            unit_id = self.order_form["unit_id"]
            if not unit_id or unit_id not in self.ui_context.units:
                return "Select a valid unit before staging the order."

            if order_type == "move":
                movement = tuple(self.order_form[field] for field in ("move_q", "move_r", "move_s"))
                if any(value is None for value in movement):
                    return "Move orders require q, r, and s values."
                if any(not isinstance(value, int) or isinstance(value, bool) for value in movement):
                    return "Move coordinates must be integers."
                if sum(movement) != 0:
                    return "Move coordinates must satisfy q + r + s = 0."
            elif order_type in ("attack", "support"):
                target_id = self.order_form["target_id"]
                if not target_id:
                    return f"{order_type.title()} orders require a target unit."
                if target_id not in self.ui_context.units or target_id == unit_id:
                    return "Choose a different unit as the target."
            return None

        if self.ui_context.sim_phase != "Upkeep":
            return "Recruitment can only be staged during Upkeep."
        unit_type = self.recruit_form["unit_type"]
        region_id = self.recruit_form["region"]
        if not unit_type:
            return "Choose a unit type before staging recruitment."
        if not region_id or region_id not in self.ui_context.regions:
            return "Choose a valid region before staging recruitment."
        return None

    def _save_extra_form(self) -> None:
        self.extra_form_error = self._validate_extra_form()
        if self.extra_form_error:
            return

        if self.active_extra_screen == "order" and Order is not None:
            if self.order_form["order_type"] != "move":
                self.order_form["move_q"] = self.order_form["move_r"] = self.order_form["move_s"] = None
            if self.order_form["order_type"] not in ("attack", "support"):
                self.order_form["target_id"] = None
            order = Order(**self.order_form)
            self.ui_context.orders[order.unit_id] = order
        elif self.active_extra_screen == "recruit" and RecruitmentChoice is not None:
            choice = RecruitmentChoice(**self.recruit_form)
            self.ui_context.recruitment[choice.region] = choice
        self.active_extra_screen = None
        self.ui_context.pop_focus()
