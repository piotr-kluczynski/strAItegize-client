from __future__ import annotations

import tkinter as tk
from tkinter import ttk

class WindowLayoutMixin:
    def _init_window(self) -> None:
        self.root = tk.Tk()
        self.root.title("StrAItegize - Tactical Command Client")
        self.root.geometry("1280x860")
        self.root.minsize(850, 600)
        self.root.configure(bg=self.BG_BASE)

        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
        self._setup_styles()
        self._build_layout()

    def _setup_styles(self) -> None:
        style = ttk.Style(self.root)
        style.theme_use("clam")

        # Base Widgets
        style.configure(".", background=self.BG_BASE, foreground=self.FG_PRIMARY, font=("Segoe UI", 10))
        style.configure("TFrame", background=self.BG_BASE)
        style.configure("Panel.TFrame", background=self.BG_PANEL)
        style.configure("Card.TFrame", background=self.BG_CARD)

        # Labels
        style.configure("TLabel", background=self.BG_PANEL, foreground=self.FG_PRIMARY, font=("Segoe UI", 10))
        style.configure("Header.TLabel", font=("Segoe UI", 11, "bold"), foreground=self.COLOR_CYAN)
        style.configure("Muted.TLabel", foreground=self.FG_MUTED, font=("Segoe UI", 9))
        style.configure("CardHeader.TLabel", background=self.BG_CARD, font=("Segoe UI", 10, "bold"), foreground=self.COLOR_GOLD)
        style.configure("CardValue.TLabel", background=self.BG_CARD, font=("Segoe UI", 11, "bold"), foreground=self.FG_PRIMARY)

        # Tab Notebook
        style.configure("TNotebook", background=self.BG_PANEL, borderwidth=0)
        style.configure(
            "TNotebook.Tab",
            background=self.BG_CARD,
            foreground=self.FG_MUTED,
            padding=[12, 5],
            font=("Segoe UI", 9, "bold"),
            borderwidth=0,
        )
        style.map(
            "TNotebook.Tab",
            background=[("selected", self.BG_PANEL)],
            foreground=[("selected", self.COLOR_CYAN)],
        )

        # Treeviews
        style.configure(
            "Treeview",
            background=self.BG_CARD,
            fieldbackground=self.BG_CARD,
            foreground=self.FG_PRIMARY,
            rowheight=24,
            borderwidth=0,
            font=("Segoe UI", 9),
        )
        style.configure(
            "Treeview.Heading",
            background="#222f42",
            foreground=self.COLOR_CYAN,
            font=("Segoe UI", 9, "bold"),
            relief="flat",
        )
        style.map(
            "Treeview",
            background=[("selected", "#2a3b53")],
            foreground=[("selected", self.COLOR_GOLD)],
        )

        # Buttons
        style.configure(
            "Tool.TButton",
            font=("Segoe UI", 9, "bold"),
            padding=[8, 4],
            background=self.BG_CARD,
            foreground=self.FG_PRIMARY,
            relief="flat",
        )
        style.map("Tool.TButton", background=[("active", "#28374d"), ("pressed", "#334560")])

        style.configure(
            "Action.TButton",
            font=("Segoe UI", 10, "bold"),
            padding=[10, 5],
            background="#1e3a5f",
            foreground=self.COLOR_CYAN,
            relief="flat",
        )
        style.map("Action.TButton", background=[("active", "#254a79")])

        style.configure(
            "EndTurn.TButton",
            font=("Segoe UI", 12, "bold"),
            padding=[16, 8],
            background="#059669",
            foreground="#ffffff",
            relief="flat",
        )
        style.map("EndTurn.TButton", background=[("active", "#10b981")])

    def _build_layout(self) -> None:
        self.main_paned = tk.PanedWindow(self.root, orient=tk.HORIZONTAL, bg=self.BG_BASE, sashwidth=5, bd=0)
        self.main_paned.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)

        self.left_frame = ttk.Frame(self.main_paned, style="TFrame")
        self.main_paned.add(self.left_frame, minsize=450, stretch="always")

        self.map_container = tk.Frame(self.left_frame, bg=self.BG_PANEL, highlightthickness=1, highlightbackground=self.BORDER_SUBTLE)
        self.map_container.pack(fill=tk.BOTH, expand=True, pady=(0, 6))

        map_header = tk.Frame(self.map_container, bg=self.BG_PANEL)
        map_header.pack(fill=tk.X, padx=10, pady=6)

        self.map_title_label = tk.Label(
            map_header,
            text="▌ TACTICAL SIMULATION MAP",
            bg=self.BG_PANEL,
            fg=self.COLOR_CYAN,
            font=("Segoe UI", 11, "bold"),
        )
        self.map_title_label.pack(side=tk.LEFT)

        self.map_coords_label = tk.Label(
            map_header,
            text="[Center: 0, 0, 0]  |  Drag Unit: Move / Target  |  Drag Map: Pan  |  Wheel: Zoom",
            bg=self.BG_PANEL,
            fg=self.FG_MUTED,
            font=("Segoe UI", 9),
        )
        self.map_coords_label.pack(side=tk.LEFT, padx=12)

        btn_box = tk.Frame(map_header, bg=self.BG_PANEL)
        btn_box.pack(side=tk.RIGHT)

        ttk.Button(btn_box, text="Zoom In (+)", style="Tool.TButton", command=self._zoom_in).pack(side=tk.LEFT, padx=2)
        ttk.Button(btn_box, text="Zoom Out (-)", style="Tool.TButton", command=self._zoom_out).pack(side=tk.LEFT, padx=2)
        ttk.Button(btn_box, text="Center Selected", style="Tool.TButton", command=lambda: self.center_map_on(self.cursor_coord)).pack(side=tk.LEFT, padx=2)
        self.fullscreen_btn = ttk.Button(btn_box, text="Fullscreen Map ⛶", style="Tool.TButton", command=self.toggle_fullscreen_map)
        self.fullscreen_btn.pack(side=tk.LEFT, padx=4)

        self.canvas = tk.Canvas(
            self.map_container,
            bg=self.BG_BASE,
            highlightthickness=0,
            cursor="crosshair",
        )
        self.canvas.pack(fill=tk.BOTH, expand=True, padx=6, pady=4)

        self.canvas.bind("<ButtonPress-1>", self._on_mouse_press)
        self.canvas.bind("<B1-Motion>", self._on_mouse_drag)
        self.canvas.bind("<ButtonRelease-1>", self._on_mouse_release)
        self.canvas.bind("<ButtonPress-3>", self._on_right_mouse_press)
        self.canvas.bind("<B3-Motion>", self._on_right_mouse_drag)
        self.canvas.bind("<ButtonRelease-3>", self._on_right_mouse_release)
        self.canvas.bind("<Double-Button-1>", self._on_mouse_double_click)
        self.canvas.bind("<MouseWheel>", self._on_mouse_wheel)
        self.canvas.bind("<Configure>", lambda e: self._render_hex_board())

        self.tile_panel = tk.Frame(self.left_frame, bg=self.BG_PANEL, highlightthickness=1, highlightbackground=self.BORDER_SUBTLE)
        self.tile_panel.pack(fill=tk.X, pady=(0, 2))
        self._build_tile_details_card()

        self.right_frame = ttk.Frame(self.main_paned, style="TFrame")
        self.main_paned.add(self.right_frame, minsize=360, stretch="always")

        # Pack bottom controls first so they stay anchored when the window shrinks.
        bottom_controls = tk.Frame(self.right_frame, bg=self.BG_PANEL, highlightthickness=1, highlightbackground=self.BORDER_SUBTLE)
        bottom_controls.pack(side=tk.BOTTOM, fill=tk.X, pady=(0, 2))

        phase_info_frame = tk.Frame(bottom_controls, bg=self.BG_PANEL)
        phase_info_frame.pack(fill=tk.X, padx=12, pady=(8, 4))

        self.phase_badge = tk.Label(
            phase_info_frame,
            text="PLANNING PHASE  |  ROUND 1/10",
            bg="#172e48",
            fg=self.COLOR_CYAN,
            font=("Segoe UI", 10, "bold"),
            padx=10,
            pady=4,
        )
        self.phase_badge.pack(side=tk.LEFT, fill=tk.X, expand=True)

        self.supply_badge = tk.Label(
            phase_info_frame,
            text="SUPPLY SURPLUS: +0",
            bg="#0d3326",
            fg=self.COLOR_GREEN,
            font=("Segoe UI", 10, "bold"),
            padx=10,
            pady=4,
        )
        self.supply_badge.pack(side=tk.RIGHT, fill=tk.X, expand=True)
        phase_info_frame.bind("<Configure>", self._resize_phase_badges)

        btn_row = tk.Frame(bottom_controls, bg=self.BG_PANEL)
        btn_row.pack(fill=tk.X, padx=12, pady=(6, 10))
        self.end_turn_btn = ttk.Button(btn_row, text="Submit & End Turn  ▶", style="EndTurn.TButton", command=self.on_end_turn)
        self.end_turn_btn.pack(fill=tk.X)

        self.info_panel = tk.Frame(self.right_frame, bg=self.BG_PANEL, highlightthickness=1, highlightbackground=self.BORDER_SUBTLE)
        self.info_panel.pack(side=tk.TOP, fill=tk.X, pady=(0, 6))

        self.notebook = ttk.Notebook(self.info_panel)
        self.notebook.pack(fill=tk.X, padx=6, pady=6)

        self.tab_status = ttk.Frame(self.notebook, style="Card.TFrame")
        self.tab_events = ttk.Frame(self.notebook, style="Card.TFrame")
        self.tab_units = ttk.Frame(self.notebook, style="Card.TFrame")
        self.tab_regions = ttk.Frame(self.notebook, style="Card.TFrame")

        self.notebook.add(self.tab_status, text="Status")
        self.notebook.add(self.tab_events, text="Events")
        self.notebook.add(self.tab_units, text="Units")
        self.notebook.add(self.tab_regions, text="Regions")

        self._build_status_tab()
        self._build_events_tab()
        self._build_units_tab()
        self._build_regions_tab()

        self.action_screen_frame = tk.Frame(self.right_frame, bg=self.BG_PANEL, highlightthickness=1, highlightbackground=self.BORDER_SUBTLE)
        self.action_screen_frame.pack(side=tk.TOP, fill=tk.BOTH, expand=True, pady=(0, 6))
        self._build_action_screen()

    def _build_tile_details_card(self) -> None:
        header_bar = tk.Frame(self.tile_panel, bg=self.BG_PANEL)
        header_bar.pack(fill=tk.X, padx=10, pady=(6, 2))

        tk.Label(
            header_bar,
            text="SELECTED TILE READOUT",
            bg=self.BG_PANEL,
            fg=self.COLOR_GOLD,
            font=("Segoe UI", 10, "bold"),
        ).pack(side=tk.LEFT)

        self.tile_status_badge = tk.Label(
            header_bar,
            text="COORDINATES: (0, 0, 0)",
            bg="#243042",
            fg=self.FG_PRIMARY,
            font=("Segoe UI", 9, "bold"),
            padx=8,
            pady=2,
        )
        self.tile_status_badge.pack(side=tk.RIGHT)

        card_content = tk.Frame(self.tile_panel, bg=self.BG_CARD, highlightthickness=1, highlightbackground=self.BORDER_SUBTLE)
        card_content.pack(fill=tk.X, padx=10, pady=(2, 8))

        c_left = tk.Frame(card_content, bg=self.BG_CARD)
        c_left.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=10, pady=6)
        c_right = tk.Frame(card_content, bg=self.BG_CARD)
        c_right.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=10, pady=6)

        self.tile_region_label = tk.Label(c_left, text="Region: -", bg=self.BG_CARD, fg=self.FG_PRIMARY, font=("Segoe UI", 9), anchor="w")
        self.tile_region_label.pack(fill=tk.X)
        self.tile_owner_label = tk.Label(c_left, text="Owner: -", bg=self.BG_CARD, fg=self.FG_MUTED, font=("Segoe UI", 9), anchor="w")
        self.tile_owner_label.pack(fill=tk.X)
        self.tile_cc_label = tk.Label(c_left, text="Command Center: No", bg=self.BG_CARD, fg=self.FG_MUTED, font=("Segoe UI", 9), anchor="w")
        self.tile_cc_label.pack(fill=tk.X)

        self.tile_unit_label = tk.Label(c_right, text="Unit: None", bg=self.BG_CARD, fg=self.COLOR_CYAN, font=("Segoe UI", 9, "bold"), anchor="w")
        self.tile_unit_label.pack(fill=tk.X)
        self.tile_unit_stats_label = tk.Label(c_right, text="Stats: -", bg=self.BG_CARD, fg=self.FG_MUTED, font=("Segoe UI", 9), anchor="w")
        self.tile_unit_stats_label.pack(fill=tk.X)
        self.tile_unit_order_label = tk.Label(c_right, text="Order: None", bg=self.BG_CARD, fg=self.COLOR_GOLD, font=("Segoe UI", 9), anchor="w")
        self.tile_unit_order_label.pack(fill=tk.X)

    def _build_status_tab(self) -> None:
        container = tk.Frame(self.tab_status, bg=self.BG_CARD)
        container.pack(fill=tk.BOTH, expand=True, padx=6, pady=4)

        badges_grid = tk.Frame(container, bg=self.BG_CARD)
        badges_grid.pack(fill=tk.X, pady=(0, 4))

        self.badge_player = self._create_stat_badge(badges_grid, "COMMANDER", "You", self.COLOR_CYAN, 0, 0)
        self.badge_units = self._create_stat_badge(badges_grid, "UNITS", "0", self.COLOR_GOLD, 0, 1)
        self.badge_regions = self._create_stat_badge(badges_grid, "REGIONS", "0", self.COLOR_VIOLET, 0, 2)
        self.badge_supply = self._create_stat_badge(badges_grid, "SUPPLY", "+0", self.COLOR_GREEN, 0, 3)

        tk.Label(container, text="LEADERBOARD STANDINGS", bg=self.BG_CARD, fg=self.COLOR_GOLD, font=("Segoe UI", 8, "bold"), anchor="w").pack(fill=tk.X, pady=(2, 1))

        cols = ("rank", "player", "score")
        self.leaderboard_tree = ttk.Treeview(container, columns=cols, show="headings", height=3)
        self.leaderboard_tree.heading("rank", text="Rank")
        self.leaderboard_tree.heading("player", text="Player Name")
        self.leaderboard_tree.heading("score", text="Score")
        self.leaderboard_tree.column("rank", width=50, anchor="center")
        self.leaderboard_tree.column("player", width=200, anchor="w")
        self.leaderboard_tree.column("score", width=80, anchor="e")
        self._bind_responsive_columns(self.leaderboard_tree, (0.15, 0.60, 0.25))
        self.leaderboard_tree.pack(fill=tk.X, expand=True)

    def _create_stat_badge(self, parent, title: str, val: str, color: str, r: int, c: int) -> tk.Label:
        box = tk.Frame(parent, bg="#131b26", highlightthickness=1, highlightbackground=self.BORDER_SUBTLE)
        box.grid(row=r, column=c, padx=2, pady=2, sticky="nsew")
        parent.grid_columnconfigure(c, weight=1)

        tk.Label(box, text=title, bg="#131b26", fg=self.FG_MUTED, font=("Segoe UI", 7, "bold")).pack(anchor="w", padx=4, pady=(2, 0))
        val_lbl = tk.Label(box, text=val, bg="#131b26", fg=color, font=("Segoe UI", 10, "bold"))
        val_lbl.pack(anchor="w", padx=4, pady=(0, 2))
        return val_lbl

    def _bind_responsive_columns(self, tree: ttk.Treeview, ratios: tuple[float, ...]) -> None:
        tree.bind(
            "<Configure>",
            lambda event, widget=tree, weights=ratios: self._resize_tree_columns(widget, weights),
        )

    @staticmethod
    def _resize_tree_columns(tree: ttk.Treeview, ratios: tuple[float, ...]) -> None:
        columns = tree["columns"]
        available_width = max(len(columns) * 24, tree.winfo_width() - 24)
        for column, ratio in zip(columns, ratios):
            tree.column(
                column,
                width=max(24, int(available_width * ratio)),
                minwidth=20,
                stretch=True,
            )

    def _resize_phase_badges(self, event) -> None:
        available_width = max(160, event.width - 24)
        self.phase_badge.configure(wraplength=int(available_width * 0.58))
        self.supply_badge.configure(wraplength=int(available_width * 0.38))

    def _build_events_tab(self) -> None:
        frame = tk.Frame(self.tab_events, bg=self.BG_CARD)
        frame.pack(fill=tk.BOTH, expand=True, padx=4, pady=4)

        self.events_listbox = tk.Listbox(
            frame,
            height=4,
            bg="#131b26",
            fg=self.FG_PRIMARY,
            selectbackground="#2a3b53",
            selectforeground=self.COLOR_GOLD,
            relief="flat",
            font=("Segoe UI", 9),
            highlightthickness=1,
            highlightbackground=self.BORDER_SUBTLE,
        )
        scroll = ttk.Scrollbar(frame, orient=tk.VERTICAL, command=self.events_listbox.yview)
        self.events_listbox.configure(yscrollcommand=scroll.set)
        scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.events_listbox.pack(fill=tk.BOTH, expand=True)

    def _build_units_tab(self) -> None:
        frame = tk.Frame(self.tab_units, bg=self.BG_CARD)
        frame.pack(fill=tk.BOTH, expand=True, padx=4, pady=4)

        cols = ("id", "owner", "coord", "mov", "str", "upkeep", "order")
        self.units_tree = ttk.Treeview(frame, columns=cols, show="headings", height=4)
        self.units_tree.heading("id", text="Unit ID")
        self.units_tree.heading("owner", text="Owner")
        self.units_tree.heading("coord", text="Coord")
        self.units_tree.heading("mov", text="Mov")
        self.units_tree.heading("str", text="Str")
        self.units_tree.heading("upkeep", text="Upkeep")
        self.units_tree.heading("order", text="Order")

        self.units_tree.column("id", width=110, anchor="w")
        self.units_tree.column("owner", width=80, anchor="w")
        self.units_tree.column("coord", width=80, anchor="center")
        self.units_tree.column("mov", width=35, anchor="center")
        self.units_tree.column("str", width=35, anchor="center")
        self.units_tree.column("upkeep", width=45, anchor="center")
        self.units_tree.column("order", width=130, anchor="w")
        self._bind_responsive_columns(self.units_tree, (0.22, 0.14, 0.18, 0.08, 0.08, 0.10, 0.20))

        scroll = ttk.Scrollbar(frame, orient=tk.VERTICAL, command=self.units_tree.yview)
        self.units_tree.configure(yscrollcommand=scroll.set)
        scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.units_tree.pack(fill=tk.BOTH, expand=True)
        self.units_tree.bind("<Double-1>", self._on_unit_tree_double_click)

    def _build_regions_tab(self) -> None:
        frame = tk.Frame(self.tab_regions, bg=self.BG_CARD)
        frame.pack(fill=tk.BOTH, expand=True, padx=4, pady=4)

        cols = ("id", "owner", "cc", "upkeep", "recruit")
        self.regions_tree = ttk.Treeview(frame, columns=cols, show="headings", height=4)
        self.regions_tree.heading("id", text="Region ID")
        self.regions_tree.heading("owner", text="Owner")
        self.regions_tree.heading("cc", text="Command Center")
        self.regions_tree.heading("upkeep", text="Upkeep")
        self.regions_tree.heading("recruit", text="Recruitment")

        self.regions_tree.column("id", width=120, anchor="w")
        self.regions_tree.column("owner", width=90, anchor="w")
        self.regions_tree.column("cc", width=95, anchor="center")
        self.regions_tree.column("upkeep", width=55, anchor="center")
        self.regions_tree.column("recruit", width=120, anchor="w")
        self._bind_responsive_columns(self.regions_tree, (0.22, 0.16, 0.22, 0.12, 0.28))

        scroll = ttk.Scrollbar(frame, orient=tk.VERTICAL, command=self.regions_tree.yview)
        self.regions_tree.configure(yscrollcommand=scroll.set)
        scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.regions_tree.pack(fill=tk.BOTH, expand=True)
        self.regions_tree.bind("<Double-1>", self._on_region_tree_double_click)

    def _build_action_screen(self) -> None:
        header_bar = tk.Frame(self.action_screen_frame, bg=self.BG_PANEL)
        header_bar.pack(fill=tk.X, padx=10, pady=(6, 4))

        self.action_title_label = tk.Label(
            header_bar,
            text="TACTICAL ORDERS LIST",
            bg=self.BG_PANEL,
            fg=self.COLOR_CYAN,
            font=("Segoe UI", 11, "bold"),
        )
        self.action_title_label.pack(side=tk.LEFT)

        self.form_container = tk.Frame(self.action_screen_frame, bg=self.BG_PANEL)
        self.form_container.pack(fill=tk.BOTH, expand=True, padx=10, pady=2)

        self.planning_container = tk.Frame(self.form_container, bg=self.BG_PANEL)
        self._init_planning_controls()

        self.upkeep_container = tk.Frame(self.form_container, bg=self.BG_PANEL)
        self._init_upkeep_controls()

    def _init_planning_controls(self) -> None:
        self.instruction_banner = tk.Label(
            self.planning_container,
            text="💡 DRAG unit to an empty tile to MOVE  |  DRAG onto ANY unit to ATTACK / SUPPORT",
            bg="#162c46",
            fg=self.COLOR_CYAN,
            font=("Segoe UI", 9, "bold"),
            padx=8,
            pady=5,
            anchor="w",
        )
        self.instruction_banner.pack(fill=tk.X, pady=(2, 6))

        table_frame = tk.Frame(self.planning_container, bg=self.BG_CARD)
        table_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 4))

        cols = ("unit", "pos", "stats", "order")
        self.orders_tree = ttk.Treeview(table_frame, columns=cols, show="headings", height=7)
        self.orders_tree.heading("unit", text="Unit ID")
        self.orders_tree.heading("pos", text="Position")
        self.orders_tree.heading("stats", text="Mov/Str")
        self.orders_tree.heading("order", text="Assigned Order")

        self.orders_tree.column("unit", width=110, anchor="w")
        self.orders_tree.column("pos", width=85, anchor="center")
        self.orders_tree.column("stats", width=70, anchor="center")
        self.orders_tree.column("order", width=180, anchor="w")
        self._bind_responsive_columns(self.orders_tree, (0.23, 0.18, 0.13, 0.46))

        scroll = ttk.Scrollbar(table_frame, orient=tk.VERTICAL, command=self.orders_tree.yview)
        self.orders_tree.configure(yscrollcommand=scroll.set)
        scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.orders_tree.pack(fill=tk.BOTH, expand=True)
        self.orders_tree.bind("<Double-1>", self._on_order_tree_double_click)

        self.orders_tree.tag_configure("move",    foreground="#38bdf8")
        self.orders_tree.tag_configure("attack",  foreground="#f43f5e")
        self.orders_tree.tag_configure("support", foreground="#c084fc")
        self.orders_tree.tag_configure("hold",    foreground="#f59e0b")
        self.orders_tree.tag_configure("idle",    foreground="#f97316")

        btn_bar = tk.Frame(self.planning_container, bg=self.BG_PANEL)
        btn_bar.pack(fill=tk.X, pady=(2, 4))

        buttons = (
            ("✋ Hold Unit", self._hold_selected_unit_from_tree),
            ("✖ Clear Unit", self._clear_selected_unit_from_tree),
            ("✋ Hold All Idle", self._hold_all_idle_units),
            ("↺ Reset All", self.on_reset_orders),
        )
        for index, (text, command) in enumerate(buttons):
            ttk.Button(btn_bar, text=text, style="Tool.TButton", command=command).grid(
                row=index // 2,
                column=index % 2,
                padx=2,
                pady=2,
                sticky="ew",
            )
        btn_bar.grid_columnconfigure(0, weight=1)
        btn_bar.grid_columnconfigure(1, weight=1)

    def _init_upkeep_controls(self) -> None:
        self.upkeep_banner = tk.Label(
            self.upkeep_container,
            text="RECRUIT PHASE: Select your region below or click it on map, then choose a unit to recruit.",
            bg="#2d2212",
            fg=self.COLOR_GOLD,
            font=("Segoe UI", 9, "bold"),
            padx=8,
            pady=5,
            anchor="w",
        )
        self.upkeep_banner.pack(fill=tk.X, pady=(2, 6))

        reg_ctrl_frame = tk.Frame(self.upkeep_container, bg=self.BG_CARD, highlightthickness=1, highlightbackground=self.BORDER_SUBTLE)
        reg_ctrl_frame.pack(fill=tk.X, pady=(0, 6), padx=2)

        r1 = tk.Frame(reg_ctrl_frame, bg=self.BG_CARD)
        r1.pack(fill=tk.X, padx=8, pady=4)

        tk.Label(r1, text="Selected Region:", bg=self.BG_CARD, fg=self.FG_MUTED, font=("Segoe UI", 9)).pack(side=tk.LEFT)
        self.upkeep_region_combo = ttk.Combobox(r1, width=18, state="readonly")
        self.upkeep_region_combo.pack(side=tk.LEFT, padx=6)
        self.upkeep_region_combo.bind("<<ComboboxSelected>>", self._on_upkeep_region_combo_changed)

        btn_row = tk.Frame(reg_ctrl_frame, bg=self.BG_CARD)
        btn_row.pack(fill=tk.X, padx=8, pady=(4, 8))

        recruitment_buttons = (
            ("+ Light Infantry", lambda: self._submit_recruit_type("light_infantry")),
            ("+ Heavy Infantry", lambda: self._submit_recruit_type("heavy_infantry")),
            ("+ Cavalry", lambda: self._submit_recruit_type("cavalry")),
            ("✖ Clear", self.on_clear_selected_recruit),
        )
        for index, (text, command) in enumerate(recruitment_buttons):
            ttk.Button(
                btn_row,
                text=text,
                style="Action.TButton" if index < 3 else "Tool.TButton",
                command=command,
            ).grid(row=index // 2, column=index % 2, padx=2, pady=2, sticky="ew")
        btn_row.grid_columnconfigure(0, weight=1)
        btn_row.grid_columnconfigure(1, weight=1)

        tk.Label(self.upkeep_container, text="QUEUED RECRUITMENT CHOICES:", bg=self.BG_PANEL, fg=self.FG_MUTED, font=("Segoe UI", 8, "bold")).pack(anchor="w", pady=(4, 2))
        self.upkeep_queued_listbox = tk.Listbox(
            self.upkeep_container,
            height=4,
            bg=self.BG_CARD,
            fg=self.COLOR_GOLD,
            relief="flat",
            font=("Consolas", 9),
            highlightthickness=1,
            highlightbackground=self.BORDER_SUBTLE,
        )
        self.upkeep_queued_listbox.pack(fill=tk.BOTH, expand=True)
