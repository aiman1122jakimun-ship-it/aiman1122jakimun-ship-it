import tkinter as tk
from tkinter import ttk, messagebox
from services.traffic_service import TrafficSystem


def format_time(total_sec: int) -> str:
    s = max(0, int(total_sec))
    m = s // 60
    r = s % 60
    return f"{m:02d}:{r:02d}"


def calc_pct(part: int, total: int) -> int:
    if not total or total <= 0:
        return 0
    return round((part / total) * 100)


class SmartTrafficGUI(tk.Tk):
    """
    Smart Traffic Light Control Center — Versi Desktop GUI (Tkinter)
    Menggunakan struktur data & logika simulasi dari services/traffic_service.py:
    - Simpang Jalan Baru (SJB) & Simpang Jambu Dua (SJD)
    - Plat Nomor Indonesia & Auto-Spawn Arus Kendaraan
    - Rotasi Lampu Otomatis dengan Hitung Mundur Digital (MM:SS)
    - Aturan Prioritas Rotator Merah/Biru & Sirene + Ruang Gerak (Give-Way)
    - Animasi Kendaraan Melintasi Perempatan di Canvas
    - Monitor Real-Time Queue, Single Linked List, Stack LIFO & Graph BFS
    """

    VEHICLE_ICONS = {
        "Mobil": "🚗",
        "Motor": "🏍️",
        "Bus": "🚌",
        "Truk": "🚚",
        "Ambulans": "🚑",
        "Pemadam": "🚒",
        "Polisi": "🚓",
    }

    def __init__(self):
        super().__init__()
        self.title("Smart Traffic Light Control Center — Desktop GUI (Kelompok 3)")
        self.geometry("1340x800")
        self.minsize(1160, 700)
        self.configure(bg="#070b14")

        self.system = TrafficSystem()
        self.system.load_sample_data()

        # Simulation state variables
        self.auto_running = True
        self.auto_spawn = True
        self.allow_red_override = True
        self.remaining_sec = 6
        self.current_sub_phase = "HIJAU"
        self.passed_in_current_green = 0
        self.tick_counter = 0
        self.flash_state = False
        self.moving_cars = []  # List of active animated car dicts on canvas

        self._setup_styles()
        self._build_ui()
        self.refresh_all("Sistem GUI aktif: Simpang Jalan Baru & Simpang Jambu Dua siap disimulasikan!")

        # Start 1-second simulation ticker & smooth animation loops
        self.after(1000, self._simulation_tick)
        self.after(450, self._rotator_flash_tick)
        self.after(30, self._animation_tick)

    def _setup_styles(self):
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("TFrame", background="#070b14")
        style.configure("Card.TFrame", background="#111827")
        style.configure("SubCard.TFrame", background="#182234")
        style.configure("TLabel", background="#111827", foreground="#f8fafc", font=("Segoe UI", 9))
        style.configure("Sub.TLabel", background="#182234", foreground="#cbd5e1", font=("Segoe UI", 9))
        style.configure("Title.TLabel", background="#111827", foreground="#ffffff", font=("Segoe UI", 13, "bold"))
        style.configure("Subtitle.TLabel", background="#111827", foreground="#94a3b8", font=("Segoe UI", 8))
        style.configure("SecTitle.TLabel", background="#182234", foreground="#93c5fd", font=("Segoe UI", 9, "bold"))

        style.configure("TNotebook", background="#111827", borderwidth=0)
        style.configure("TNotebook.Tab", background="#182234", foreground="#94a3b8", padding=[10, 6], font=("Segoe UI", 9, "bold"))
        style.map("TNotebook.Tab", background=[("selected", "#2563eb")], foreground=[("selected", "#ffffff")])

    def _build_ui(self):
        # 1. HEADER BAR
        header = tk.Frame(self, bg="#111827", highlightbackground="#283548", highlightthickness=1, padx=14, pady=10)
        header.pack(fill="x", padx=14, pady=(10, 8))

        left_hdr = tk.Frame(header, bg="#111827")
        left_hdr.pack(side="left")
        tk.Label(
            left_hdr, text="🚦 Smart Traffic Light Control Center  [GUI DESKTOP]",
            bg="#111827", fg="#ffffff", font=("Segoe UI", 13, "bold")
        ).pack(anchor="w")
        tk.Label(
            left_hdr,
            text="Praktikum Struktur Data • Kelompok 3 • Simpang Jalan Baru & Simpang Jambu Dua (Plat Nomor Indonesia)",
            bg="#111827", fg="#94a3b8", font=("Segoe UI", 8)
        ).pack(anchor="w")

        right_hdr = tk.Frame(header, bg="#111827")
        right_hdr.pack(side="right")

        self.lbl_auto_badge = tk.Label(
            right_hdr, text="● Lampu: AUTO BERGILIR", bg="#064e3b", fg="#6ee7b7",
            font=("Segoe UI", 8, "bold"), padx=10, pady=4
        )
        self.lbl_auto_badge.pack(side="left", padx=4)

        self.lbl_prio_badge = tk.Label(
            right_hdr, text="🚨 Terobos Darurat: AKTIF", bg="#7f1d1d", fg="#fca5a5",
            font=("Segoe UI", 8, "bold"), padx=10, pady=4
        )
        self.lbl_prio_badge.pack(side="left", padx=4)

        self.lbl_spawn_badge = tk.Label(
            right_hdr, text="🚘 Arus: AUTO ON", bg="#1e3a8a", fg="#93c5fd",
            font=("Segoe UI", 8, "bold"), padx=10, pady=4
        )
        self.lbl_spawn_badge.pack(side="left", padx=4)

        self.lbl_cycle_badge = tk.Label(
            right_hdr, text="Siklus: 0", bg="#1e293b", fg="#f8fafc",
            font=("Segoe UI", 8, "bold"), padx=10, pady=4
        )
        self.lbl_cycle_badge.pack(side="left", padx=4)

        tk.Button(
            right_hdr, text="🔄 Reset Awal", bg="#334155", fg="white",
            font=("Segoe UI", 8, "bold"), relief="flat", padx=9, pady=4, cursor="hand2",
            command=lambda: self.on_reset_system(True)
        ).pack(side="left", padx=3)

        tk.Button(
            right_hdr, text="🗑️ Kosongkan (0)", bg="#991b1b", fg="#fecaca",
            font=("Segoe UI", 8, "bold"), relief="flat", padx=9, pady=4, cursor="hand2",
            command=lambda: self.on_reset_system(False)
        ).pack(side="left", padx=3)

        # 2. KPI SUMMARY STRIP (4 CARDS)
        kpi_frame = tk.Frame(self, bg="#070b14")
        kpi_frame.pack(fill="x", padx=14, pady=(0, 8))
        for i in range(4):
            kpi_frame.columnconfigure(i, weight=1, uniform="kpi")

        self.kpi_waiting_val, self.kpi_waiting_pct, self.kpi_waiting_sub = self._make_kpi_card(
            kpi_frame, 0, "Total Antrean Aktif", "0%", "0 Kendaraan", "0 kendaraan prioritas rotator"
        )
        self.kpi_passed_val, self.kpi_passed_pct, self.kpi_passed_sub = self._make_kpi_card(
            kpi_frame, 1, "Kendaraan Melintas", "0%", "0 Melintas", "Tercatat di Single Linked List"
        )
        self.kpi_stack_val, self.kpi_stack_top, self.kpi_stack_sub = self._make_kpi_card(
            kpi_frame, 2, "Riwayat Stack Lampu", "TOP: -", "0 Perubahan", "Rotasi Teratur LIFO Push/Pop"
        )
        self.kpi_graph_val, self.kpi_graph_tag, self.kpi_graph_sub = self._make_kpi_card(
            kpi_frame, 3, "Jaringan Graph", "BFS Aktif", "2 Simpang", "Simpang Jalan Baru ↔ Simpang Jambu Dua"
        )

        # 3. STATUS & EMERGENCY ALERT BANNERS
        self.emerg_banner = tk.Frame(self, bg="#7f1d1d", highlightbackground="#f87171", highlightthickness=1, padx=12, pady=6)
        self.emerg_text_var = tk.StringVar(value="")
        tk.Label(
            self.emerg_banner, textvariable=self.emerg_text_var, bg="#7f1d1d", fg="#fee2e2",
            font=("Segoe UI", 8, "bold")
        ).pack(side="left")
        tk.Button(
            self.emerg_banner, text="⚡ Terobos Aman Sekarang", bg="#dc2626", fg="white",
            font=("Segoe UI", 8, "bold"), relief="flat", padx=8, pady=2, cursor="hand2",
            command=self.on_trigger_emergency_now
        ).pack(side="right")

        status_bar = tk.Frame(self, bg="#172554", highlightbackground="#2563eb", highlightthickness=1, padx=12, pady=6)
        status_bar.pack(fill="x", padx=14, pady=(0, 8))
        self.status_var = tk.StringVar(value="Siap menjalankan simulasi.")
        tk.Label(
            status_bar, textvariable=self.status_var, bg="#172554", fg="#dbeafe",
            font=("Segoe UI", 8, "bold")
        ).pack(side="left")
        self.formula_var = tk.StringVar(value="")
        tk.Label(
            status_bar, textvariable=self.formula_var, bg="#172554", fg="#93c5fd",
            font=("Segoe UI", 8)
        ).pack(side="right")

        # 4. MAIN WORKSPACE (LEFT: VISUAL CROSSROAD, RIGHT: TABS & LIVE MONITORS)
        workspace = tk.Frame(self, bg="#070b14")
        workspace.pack(fill="both", expand=True, padx=14, pady=(0, 12))

        # LEFT PANEL
        left_card = tk.Frame(workspace, bg="#111827", highlightbackground="#283548", highlightthickness=1, padx=12, pady=10)
        left_card.pack(side="left", fill="both", expand=True, padx=(0, 10))

        toolbar = tk.Frame(left_card, bg="#111827")
        toolbar.pack(fill="x", pady=(0, 6))

        self.view_int_var = tk.StringVar()
        self.view_int_combo = ttk.Combobox(toolbar, textvariable=self.view_int_var, state="readonly", width=30, font=("Segoe UI", 9, "bold"))
        self.view_int_combo.pack(side="left")
        self.view_int_combo.bind("<<ComboboxSelected>>", lambda e: self.on_intersection_change())

        self.timing_var = tk.StringVar(value="Hijau: 00:06 | Kuning: 00:02 | Merah: 00:24")
        tk.Label(
            toolbar, textvariable=self.timing_var, bg="#182234", fg="#cbd5e1",
            font=("Segoe UI", 8, "bold"), padx=10, pady=4
        ).pack(side="right")

        # Rotation order strip
        self.rotation_var = tk.StringVar(value="Giliran Lampu Hijau: Utara ➔ Timur ➔ Selatan ➔ Barat")
        tk.Label(
            left_card, textvariable=self.rotation_var, bg="#182234", fg="#6ee7b7",
            font=("Segoe UI", 8, "bold"), anchor="w", padx=10, pady=5
        ).pack(fill="x", pady=(0, 8))

        # Intersection Canvas
        self.canvas = tk.Canvas(left_card, bg="#082815", highlightthickness=1, highlightbackground="#334155")
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Configure>", lambda e: self.draw_intersection())

        tk.Label(
            left_card,
            text="Visual Ruang Gerak (Give-Way): Kendaraan prioritas (rotator merah/biru) menempati posisi FRONT dan boleh menerobos merah dengan aman sementara kendaraan reguler bergeser memberi ruang.",
            bg="#111827", fg="#94a3b8", font=("Segoe UI", 8), anchor="w", justify="left"
        ).pack(fill="x", pady=(6, 0))

        # RIGHT PANEL
        right_panel = tk.Frame(workspace, bg="#070b14", width=560)
        right_panel.pack(side="right", fill="both", expand=False)
        right_panel.pack_propagate(False)

        # Control Notebook (Top Right)
        ctrl_nb = ttk.Notebook(right_panel)
        ctrl_nb.pack(fill="x", pady=(0, 8))

        self._build_tab_auto(ctrl_nb)
        self._build_tab_vehicle(ctrl_nb)
        self._build_tab_graph(ctrl_nb)

        # Data Structure Monitor Notebook (Bottom Right)
        mon_nb = ttk.Notebook(right_panel)
        mon_nb.pack(fill="both", expand=True)

        self.txt_queues = self._build_monitor_tab(mon_nb, "1. Antrean & Timer (Queue)")
        self.txt_history = self._build_monitor_tab(mon_nb, "2. Riwayat Melintas (Linked List)")
        self.txt_stack_graph = self._build_monitor_tab(mon_nb, "3. Stack & Graph")

    def _make_kpi_card(self, parent, col, title, right_tag, main_val, sub_val):
        card = tk.Frame(parent, bg="#111827", highlightbackground="#283548", highlightthickness=1, padx=12, pady=8)
        card.grid(row=0, column=col, sticky="ew", padx=(0 if col == 0 else 5, 0 if col == 3 else 5))

        top = tk.Frame(card, bg="#111827")
        top.pack(fill="x")
        tk.Label(top, text=title, bg="#111827", fg="#94a3b8", font=("Segoe UI", 8, "bold")).pack(side="left")
        lbl_tag = tk.Label(top, text=right_tag, bg="#111827", fg="#60a5fa", font=("Segoe UI", 8, "bold"))
        lbl_tag.pack(side="right")

        lbl_val = tk.Label(card, text=main_val, bg="#111827", fg="#ffffff", font=("Segoe UI", 13, "bold"))
        lbl_val.pack(anchor="w", pady=(2, 1))

        lbl_sub = tk.Label(card, text=sub_val, bg="#111827", fg="#93c5fd", font=("Segoe UI", 8))
        lbl_sub.pack(anchor="w")
        return lbl_val, lbl_tag, lbl_sub

    def _build_tab_auto(self, nb):
        tab = ttk.Frame(nb, style="Card.TFrame", padding=10)
        nb.add(tab, text="⏱️ Auto & Prioritas")

        # Priority Rule Box
        rule_box = tk.Frame(tab, bg="#2a1622", highlightbackground="#f87171", highlightthickness=1, padx=10, pady=7)
        rule_box.pack(fill="x", pady=(0, 8))
        tk.Label(
            rule_box,
            text="🚨 Aturan Prioritas: Ambulans/Pemadam/Polisi (rotator aktif) boleh menerobos merah dengan aman; kendaraan lain bergeser memberi jalan (FRONT).",
            bg="#2a1622", fg="#fecaca", font=("Segoe UI", 8), wraplength=510, justify="left"
        ).pack(anchor="w")

        btn_prio_row = tk.Frame(rule_box, bg="#2a1622")
        btn_prio_row.pack(fill="x", pady=(5, 0))
        self.btn_prio_toggle = tk.Button(
            btn_prio_row, text="🚨 Terobos Darurat: AKTIF", bg="#dc2626", fg="white",
            font=("Segoe UI", 8, "bold"), relief="flat", padx=10, pady=3, cursor="hand2",
            command=self.toggle_red_override
        )
        self.btn_prio_toggle.pack(side="left", fill="x", expand=True, padx=(0, 4))
        tk.Button(
            btn_prio_row, text="⚡ Proses Terobos Darurat", bg="#d97706", fg="white",
            font=("Segoe UI", 8, "bold"), relief="flat", padx=10, pady=3, cursor="hand2",
            command=self.on_trigger_emergency_now
        ).pack(side="left", fill="x", expand=True, padx=(4, 0))

        # Timer & Auto Controls
        timer_box = ttk.Frame(tab, style="SubCard.TFrame", padding=8)
        timer_box.pack(fill="x", pady=(0, 8))

        r1 = ttk.Frame(timer_box, style="SubCard.TFrame")
        r1.pack(fill="x")
        ttk.Label(r1, text="Hijau (dtk):", style="Sub.TLabel").pack(side="left")
        self.green_dur_var = tk.StringVar(value="6")
        tk.Spinbox(r1, from_=3, to=300, textvariable=self.green_dur_var, width=5, bg="#070b14", fg="white", command=self.update_timing_formula).pack(side="left", padx=(4, 10))

        ttk.Label(r1, text="Kuning (dtk):", style="Sub.TLabel").pack(side="left")
        self.yellow_dur_var = tk.StringVar(value="2")
        tk.Spinbox(r1, from_=2, to=30, textvariable=self.yellow_dur_var, width=5, bg="#070b14", fg="white", command=self.update_timing_formula).pack(side="left", padx=(4, 10))

        ttk.Label(r1, text="Kapasitas/Siklus:", style="Sub.TLabel").pack(side="left")
        self.cap_var = tk.StringVar(value="3")
        tk.Spinbox(r1, from_=1, to=10, textvariable=self.cap_var, width=5, bg="#070b14", fg="white").pack(side="left", padx=(4, 0))

        r2 = ttk.Frame(timer_box, style="SubCard.TFrame")
        r2.pack(fill="x", pady=(6, 0))
        for lbl, g_s, y_s in [("⚡ Cepat (6 dtk)", 6, 2), ("🕒 Sedang (20 dtk)", 20, 3), ("🕐 1 Menit (60 dtk)", 60, 5)]:
            tk.Button(
                r2, text=lbl, bg="#0f172a", fg="#e2e8f0", font=("Segoe UI", 8, "bold"),
                relief="flat", padx=8, pady=3, cursor="hand2",
                command=lambda g=g_s, y=y_s: self.apply_preset(g, y)
            ).pack(side="left", fill="x", expand=True, padx=2)

        r3 = ttk.Frame(timer_box, style="SubCard.TFrame")
        r3.pack(fill="x", pady=(6, 0))
        self.btn_auto_toggle = tk.Button(
            r3, text="⏸ Jeda Auto Lampu", bg="#dc2626", fg="white",
            font=("Segoe UI", 8, "bold"), relief="flat", padx=10, pady=4, cursor="hand2",
            command=self.toggle_auto_mode
        )
        self.btn_auto_toggle.pack(side="left", fill="x", expand=True, padx=(0, 4))

        self.btn_spawn_toggle = tk.Button(
            r3, text="🚘 Arus Otomatis: ON", bg="#16a34a", fg="white",
            font=("Segoe UI", 8, "bold"), relief="flat", padx=10, pady=4, cursor="hand2",
            command=self.toggle_auto_spawn
        )
        self.btn_spawn_toggle.pack(side="left", fill="x", expand=True, padx=(4, 0))

        # Manual Signal Controller + Stack Undo
        man_box = ttk.Frame(tab, style="SubCard.TFrame", padding=8)
        man_box.pack(fill="x")

        rm = ttk.Frame(man_box, style="SubCard.TFrame")
        rm.pack(fill="x")
        self.ctrl_int_var = tk.StringVar()
        self.ctrl_int_combo = ttk.Combobox(rm, textvariable=self.ctrl_int_var, state="readonly", width=18)
        self.ctrl_int_combo.pack(side="left", padx=(0, 4))
        self.ctrl_int_combo.bind("<<ComboboxSelected>>", lambda e: self.sync_lanes(self.ctrl_int_var, self.ctrl_lane_combo))

        self.ctrl_lane_combo = ttk.Combobox(rm, state="readonly", width=10)
        self.ctrl_lane_combo.pack(side="left", padx=4)

        self.ctrl_phase_combo = ttk.Combobox(rm, values=["HIJAU", "KUNING", "MERAH"], state="readonly", width=9)
        self.ctrl_phase_combo.set("HIJAU")
        self.ctrl_phase_combo.pack(side="left", padx=4)

        tk.Button(
            rm, text="💡 Set", bg="#d97706", fg="white", font=("Segoe UI", 8, "bold"),
            relief="flat", padx=8, pady=3, cursor="hand2", command=self.on_set_phase_manual
        ).pack(side="left", padx=2)
        tk.Button(
            rm, text="⏭ Siklus", bg="#2563eb", fg="white", font=("Segoe UI", 8, "bold"),
            relief="flat", padx=8, pady=3, cursor="hand2", command=self.on_run_cycle_manual
        ).pack(side="left", padx=2)
        tk.Button(
            rm, text="↩ Undo", bg="#334155", fg="white", font=("Segoe UI", 8, "bold"),
            relief="flat", padx=8, pady=3, cursor="hand2", command=self.on_undo_phase
        ).pack(side="left", padx=2)

    def _build_tab_vehicle(self, nb):
        tab = ttk.Frame(nb, style="Card.TFrame", padding=10)
        nb.add(tab, text="🚘 Tambah Plat & Cari")

        box = ttk.Frame(tab, style="SubCard.TFrame", padding=10)
        box.pack(fill="x")
        ttk.Label(box, text="Input Kendaraan Manual (Format Plat Nomor Indonesia)", style="SecTitle.TLabel").pack(anchor="w", pady=(0, 6))

        r1 = ttk.Frame(box, style="SubCard.TFrame")
        r1.pack(fill="x", pady=3)
        ttk.Label(r1, text="Plat Nomor:", style="Sub.TLabel").pack(side="left")
        self.veh_id_entry = tk.Entry(r1, bg="#070b14", fg="white", insertbackground="white", width=16)
        self.veh_id_entry.pack(side="left", padx=(6, 12))

        ttk.Label(r1, text="Jenis:", style="Sub.TLabel").pack(side="left")
        self.veh_type_combo = ttk.Combobox(
            r1,
            values=["Mobil", "Motor", "Bus", "Truk", "Ambulans", "Pemadam", "Polisi"],
            state="readonly", width=18
        )
        self.veh_type_combo.set("Mobil")
        self.veh_type_combo.pack(side="left", padx=(6, 0))

        r2 = ttk.Frame(box, style="SubCard.TFrame")
        r2.pack(fill="x", pady=6)
        ttk.Label(r2, text="Simpang:", style="Sub.TLabel").pack(side="left")
        self.veh_int_var = tk.StringVar()
        self.veh_int_combo = ttk.Combobox(r2, textvariable=self.veh_int_var, state="readonly", width=20)
        self.veh_int_combo.pack(side="left", padx=(6, 10))
        self.veh_int_combo.bind("<<ComboboxSelected>>", lambda e: self.sync_lanes(self.veh_int_var, self.veh_lane_combo))

        ttk.Label(r2, text="Jalur:", style="Sub.TLabel").pack(side="left")
        self.veh_lane_combo = ttk.Combobox(r2, state="readonly", width=12)
        self.veh_lane_combo.pack(side="left", padx=(6, 0))

        r3 = ttk.Frame(box, style="SubCard.TFrame")
        r3.pack(fill="x", pady=(4, 0))
        tk.Button(
            r3, text="+ Masukkan ke Antrean (Enqueue)", bg="#2563eb", fg="white",
            font=("Segoe UI", 8, "bold"), relief="flat", padx=10, pady=5, cursor="hand2",
            command=self.on_add_vehicle
        ).pack(side="left", fill="x", expand=True, padx=(0, 4))
        tk.Button(
            r3, text="🎲 Tambah 1 Plat Acak Sekarang", bg="#334155", fg="white",
            font=("Segoe UI", 8, "bold"), relief="flat", padx=10, pady=5, cursor="hand2",
            command=self.on_spawn_now
        ).pack(side="left", fill="x", expand=True, padx=(4, 0))

        # Dictionary Lookup Box
        search_box = ttk.Frame(tab, style="SubCard.TFrame", padding=10)
        search_box.pack(fill="x", pady=(8, 0))
        ttk.Label(search_box, text="Pencarian Cepat Plat Nomor (Dictionary Lookup)", style="SecTitle.TLabel").pack(anchor="w", pady=(0, 4))
        rs = ttk.Frame(search_box, style="SubCard.TFrame")
        rs.pack(fill="x")
        self.search_entry = tk.Entry(rs, bg="#070b14", fg="white", insertbackground="white", width=24)
        self.search_entry.pack(side="left", padx=(0, 8))
        tk.Button(
            rs, text="🔍 Cari Kendaraan di Dictionary", bg="#16a34a", fg="white",
            font=("Segoe UI", 8, "bold"), relief="flat", padx=12, pady=4, cursor="hand2",
            command=self.on_search_vehicle
        ).pack(side="left")

    def _build_tab_graph(self, nb):
        tab = ttk.Frame(nb, style="Card.TFrame", padding=10)
        nb.add(tab, text="🗺️ Graph & BFS")

        # BFS Box
        bfs_box = ttk.Frame(tab, style="SubCard.TFrame", padding=8)
        bfs_box.pack(fill="x", pady=(0, 8))
        ttk.Label(bfs_box, text="Cari Rute Terpendek Antar-Simpang (Graph BFS)", style="SecTitle.TLabel").pack(anchor="w", pady=(0, 4))
        rb = ttk.Frame(bfs_box, style="SubCard.TFrame")
        rb.pack(fill="x")
        ttk.Label(rb, text="Asal:", style="Sub.TLabel").pack(side="left")
        self.bfs_src_combo = ttk.Combobox(rb, state="readonly", width=14)
        self.bfs_src_combo.pack(side="left", padx=(4, 8))
        ttk.Label(rb, text="Tujuan:", style="Sub.TLabel").pack(side="left")
        self.bfs_dst_combo = ttk.Combobox(rb, state="readonly", width=14)
        self.bfs_dst_combo.pack(side="left", padx=(4, 8))
        tk.Button(
            rb, text="🔍 Cari Rute BFS", bg="#16a34a", fg="white",
            font=("Segoe UI", 8, "bold"), relief="flat", padx=10, pady=3, cursor="hand2",
            command=self.on_bfs_route
        ).pack(side="left")

        # Add Vertex & Edge Box
        g_box = ttk.Frame(tab, style="SubCard.TFrame", padding=8)
        g_box.pack(fill="x")
        ttk.Label(g_box, text="Tambah Persimpangan (Vertex) & Jalan Penghubung (Edge)", style="SecTitle.TLabel").pack(anchor="w", pady=(0, 4))

        rg1 = ttk.Frame(g_box, style="SubCard.TFrame")
        rg1.pack(fill="x", pady=2)
        ttk.Label(rg1, text="Kode:", style="Sub.TLabel").pack(side="left")
        self.new_int_id = tk.Entry(rg1, bg="#070b14", fg="white", insertbackground="white", width=7)
        self.new_int_id.pack(side="left", padx=(3, 6))
        ttk.Label(rg1, text="Nama:", style="Sub.TLabel").pack(side="left")
        self.new_int_name = tk.Entry(rg1, bg="#070b14", fg="white", insertbackground="white", width=16)
        self.new_int_name.pack(side="left", padx=(3, 6))
        self.new_int_lanes = tk.Entry(rg1, bg="#070b14", fg="white", insertbackground="white", width=18)
        self.new_int_lanes.insert(0, "Utara, Timur, Selatan, Barat")
        self.new_int_lanes.pack(side="left", padx=(0, 6))
        tk.Button(
            rg1, text="+ Vertex", bg="#2563eb", fg="white", font=("Segoe UI", 8, "bold"),
            relief="flat", padx=8, pady=3, cursor="hand2", command=self.on_add_intersection
        ).pack(side="left")

        rg2 = ttk.Frame(g_box, style="SubCard.TFrame")
        rg2.pack(fill="x", pady=(6, 0))
        ttk.Label(rg2, text="Dari:", style="Sub.TLabel").pack(side="left")
        self.road_src_combo = ttk.Combobox(rg2, state="readonly", width=7)
        self.road_src_combo.pack(side="left", padx=4)
        ttk.Label(rg2, text="Ke:", style="Sub.TLabel").pack(side="left")
        self.road_dst_combo = ttk.Combobox(rg2, state="readonly", width=7)
        self.road_dst_combo.pack(side="left", padx=4)
        self.road_name_entry = tk.Entry(rg2, bg="#070b14", fg="white", insertbackground="white", width=18)
        self.road_name_entry.insert(0, "Jl. Pajajaran")
        self.road_name_entry.pack(side="left", padx=4)
        tk.Button(
            rg2, text="🔗 Edge Jalan", bg="#334155", fg="white", font=("Segoe UI", 8, "bold"),
            relief="flat", padx=8, pady=3, cursor="hand2", command=self.on_add_road
        ).pack(side="left")

    def _build_monitor_tab(self, nb, title):
        frame = ttk.Frame(nb, style="Card.TFrame", padding=8)
        nb.add(frame, text=title)

        txt = tk.Text(
            frame, bg="#090d16", fg="#e2e8f0", font=("Consolas", 9),
            relief="flat", wrap="word", state="disabled", padx=8, pady=8
        )
        sb = ttk.Scrollbar(frame, orient="vertical", command=txt.yview)
        txt.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        txt.pack(side="left", fill="both", expand=True)

        # Configure colored tags for rich formatting
        txt.tag_configure("header", foreground="#93c5fd", font=("Consolas", 9, "bold"))
        txt.tag_configure("green", foreground="#4ade80", font=("Consolas", 9, "bold"))
        txt.tag_configure("yellow", foreground="#facc15", font=("Consolas", 9, "bold"))
        txt.tag_configure("red", foreground="#f87171", font=("Consolas", 9, "bold"))
        txt.tag_configure("emerg", foreground="#fca5a5", background="#450a0a", font=("Consolas", 9, "bold"))
        txt.tag_configure("front", foreground="#60a5fa", font=("Consolas", 9, "bold"))
        txt.tag_configure("muted", foreground="#64748b")
        return txt

    def sync_lanes(self, int_var, lane_combo):
        val = int_var.get()
        iid = val.split(" - ")[0].strip() if " - " in val else val.strip()
        lanes = self.system.lanes.get(iid, [])
        lane_combo["values"] = lanes
        if lanes:
            if lane_combo.get() not in lanes:
                lane_combo.set(lanes[0])
        else:
            lane_combo.set("")

    def on_intersection_change(self):
        val = self.view_int_var.get()
        self.ctrl_int_var.set(val)
        self.veh_int_var.set(val)
        self.sync_lanes(self.ctrl_int_var, self.ctrl_lane_combo)
        self.sync_lanes(self.veh_int_var, self.veh_lane_combo)
        self.update_timing_formula()
        self.refresh_all()

    def apply_preset(self, g_sec: int, y_sec: int):
        self.green_dur_var.set(str(g_sec))
        self.yellow_dur_var.set(str(y_sec))
        self.remaining_sec = g_sec if self.current_sub_phase == "HIJAU" else y_sec
        self.update_timing_formula()
        self.refresh_all()

    def update_timing_formula(self):
        val = self.view_int_var.get()
        iid = val.split(" - ")[0].strip() if " - " in val else (self.system.intersections[0] if self.system.intersections else "")
        lane_count = len(self.system.lanes.get(iid, [])) or 4
        try:
            g = int(self.green_dur_var.get())
        except ValueError:
            g = 6
        try:
            y = int(self.yellow_dur_var.get())
        except ValueError:
            y = 2
        red_dur = max(0, (lane_count - 1) * (g + y))
        self.timing_var.set(f"Hijau: {format_time(g)} | Kuning: {format_time(y)} | Merah: {format_time(red_dur)}")
        self.formula_var.set(f"Putaran Penuh ({lane_count} jalur): {format_time(lane_count * (g + y))}")

    def _get_arm_slot(self, lane_name: str, idx: int) -> str:
        lower = lane_name.lower()
        if "utara" in lower:
            return "north"
        if "selatan" in lower:
            return "south"
        if "timur" in lower:
            return "east"
        if "barat" in lower:
            return "west"
        return ["north", "east", "south", "west"][idx % 4]

    def _compute_lane_countdowns(self, iid: str) -> dict:
        lanes = self.system.lanes.get(iid, [])
        try:
            g = int(self.green_dur_var.get())
        except ValueError:
            g = 6
        try:
            y = int(self.yellow_dur_var.get())
        except ValueError:
            y = 2
        slot_cycle = g + y
        max_red = max(1, (len(lanes) - 1) * slot_cycle)

        active_idx = next(
            (i for i, l in enumerate(lanes) if self.system.phases[iid][l] in ("HIJAU", "KUNING")),
            0
        )

        info = {}
        for idx, lane in enumerate(lanes):
            phase = self.system.phases[iid][lane]
            if phase == "HIJAU":
                rem = self.remaining_sec if self.auto_running else g
                info[lane] = {"sec": rem, "pct": calc_pct(rem, g)}
            elif phase == "KUNING":
                rem = self.remaining_sec if self.auto_running else y
                info[lane] = {"sec": rem, "pct": calc_pct(rem, y)}
            else:
                steps_away = (idx - active_idx + len(lanes)) % len(lanes)
                active_rem = (self.remaining_sec + y if self.current_sub_phase == "HIJAU" else self.remaining_sec) if self.auto_running else slot_cycle
                rem = active_rem + max(0, steps_away - 1) * slot_cycle
                elapsed_red = max(0, max_red - rem)
                info[lane] = {"sec": rem, "pct": calc_pct(elapsed_red, max_red)}
        return info

    def spawn_moving_vehicles(self, passed_records: list):
        val = self.view_int_var.get()
        active_iid = val.split(" - ")[0].strip() if " - " in val else ""
        w = max(self.canvas.winfo_width(), 640)
        h = max(self.canvas.winfo_height(), 480)
        cx, cy = w // 2, h // 2

        for idx, rec in enumerate(passed_records):
            if rec.get("intersection_id") != active_iid:
                continue
            slot = self._get_arm_slot(rec["lane_name"], 0)
            if slot == "north":
                x, y, dx, dy = cx - 42, cy - 110 - idx * 24, 0, 12
            elif slot == "south":
                x, y, dx, dy = cx + 42, cy + 110 + idx * 24, 0, -12
            elif slot == "west":
                x, y, dx, dy = cx - 125 - idx * 35, cy + 38, 13, 0
            else:
                x, y, dx, dy = cx + 125 + idx * 35, cy - 38, -13, 0

            self.moving_cars.append({
                "x": x,
                "y": y,
                "dx": dx,
                "dy": dy,
                "record": rec,
                "steps": 36,
            })

    def _animation_tick(self):
        if self.moving_cars:
            still_moving = []
            for mc in self.moving_cars:
                mc["x"] += mc["dx"]
                mc["y"] += mc["dy"]
                mc["steps"] -= 1
                if mc["steps"] > 0:
                    still_moving.append(mc)
            self.moving_cars = still_moving
            self.draw_intersection()
        self.after(35, self._animation_tick)

    def _rotator_flash_tick(self):
        self.flash_state = not self.flash_state
        self.draw_intersection()
        self.after(450, self._rotator_flash_tick)

    def draw_intersection(self):
        c = self.canvas
        c.delete("all")
        w = max(c.winfo_width(), 640)
        h = max(c.winfo_height(), 480)
        cx, cy = w // 2, h // 2
        road_w = 168

        # Crossroad Asphalt
        c.create_rectangle(cx - road_w // 2, 0, cx + road_w // 2, h, fill="#1e293b", outline="#64748b", width=2)
        c.create_rectangle(0, cy - road_w // 2, w, cy + road_w // 2, fill="#1e293b", outline="#64748b", width=2)
        c.create_rectangle(cx - road_w // 2, cy - road_w // 2, cx + road_w // 2, cy + road_w // 2, fill="#243044", outline="")

        # Dashed yellow center lines
        c.create_line(cx, 0, cx, cy - road_w // 2, fill="#facc15", dash=(12, 12), width=2)
        c.create_line(cx, cy + road_w // 2, cx, h, fill="#facc15", dash=(12, 12), width=2)
        c.create_line(0, cy, cx - road_w // 2, cy, fill="#facc15", dash=(12, 12), width=2)
        c.create_line(cx + road_w // 2, cy, w, cy, fill="#facc15", dash=(12, 12), width=2)

        # Zebra Stop Lines
        c.create_line(cx - road_w // 2 + 4, cy - road_w // 2 - 6, cx + road_w // 2 - 4, cy - road_w // 2 - 6, fill="#f8fafc", width=5)
        c.create_line(cx - road_w // 2 + 4, cy + road_w // 2 + 6, cx + road_w // 2 - 4, cy + road_w // 2 + 6, fill="#f8fafc", width=5)
        c.create_line(cx - road_w // 2 - 6, cy - road_w // 2 + 4, cx - road_w // 2 - 6, cy + road_w // 2 - 4, fill="#f8fafc", width=5)
        c.create_line(cx + road_w // 2 + 6, cy - road_w // 2 + 4, cx + road_w // 2 + 6, cy + road_w // 2 - 4, fill="#f8fafc", width=5)

        val = self.view_int_var.get()
        if not val or " - " not in val:
            c.create_text(cx, cy, text="DATA KOSONG\n(0 SIMPANG)", fill="#94a3b8", font=("Segoe UI", 11, "bold"), justify="center")
            return

        iid = val.split(" - ")[0].strip()
        if iid not in self.system.lanes:
            return

        sim_name = self.system.road_graph.vertex_names.get(iid, iid)
        c.create_text(cx, cy, text=sim_name.upper().replace(" ", "\n"), fill="#cbd5e1", font=("Segoe UI", 9, "bold"), justify="center")

        timers = self._compute_lane_countdowns(iid)
        lanes = self.system.lanes[iid]

        for idx, lane in enumerate(lanes):
            slot = self._get_arm_slot(lane, idx)
            phase = self.system.phases[iid][lane]
            queue = self.system.queues[iid][lane].to_list()
            sec_left = timers.get(lane, {}).get("sec", 0)
            self._draw_arm(c, cx, cy, road_w, slot, lane, phase, queue, sec_left)

        # Draw animated vehicles currently crossing the intersection
        for mc in self.moving_cars:
            rec = mc["record"]
            is_em = rec.get("is_emergency", False)
            if is_em:
                bg = "#dc2626" if self.flash_state else "#2563eb"
                outline = "#fef08a"
            else:
                bg = "#16a34a"
                outline = "#bbf7d0"
            icon = self.VEHICLE_ICONS.get(rec.get("vehicle_type", ""), "🚘")
            tag = " 🚨TEROBOS" if (is_em and rec.get("light_phase") != "HIJAU") else ""
            text = f"{icon} {rec['vehicle_id']}{tag}"
            x, y = mc["x"], mc["y"]
            c.create_rectangle(x - 52, y - 13, x + 52, y + 13, fill=bg, outline=outline, width=2)
            c.create_text(x, y, text=text, fill="white", font=("Consolas", 8, "bold"))

    def _draw_arm(self, c, cx, cy, road_w, slot, lane_name, phase, queue, sec_left):
        w = max(self.canvas.winfo_width(), 640)
        h = max(self.canvas.winfo_height(), 480)

        if slot == "north":
            lx, ly = cx - road_w // 2 - 48, cy - road_w // 2 - 92
            lbl_x, lbl_y = cx + road_w // 2 + 64, 18
        elif slot == "south":
            lx, ly = cx + road_w // 2 + 16, cy + road_w // 2 + 14
            lbl_x, lbl_y = cx - road_w // 2 - 64, h - 18
        elif slot == "west":
            lx, ly = cx - road_w // 2 - 92, cy + road_w // 2 + 14
            lbl_x, lbl_y = 66, cy - road_w // 2 - 18
        else:
            lx, ly = cx + road_w // 2 + 56, cy - road_w // 2 - 92
            lbl_x, lbl_y = w - 66, cy + road_w // 2 + 18

        # Lane Label Box
        c.create_rectangle(lbl_x - 56, lbl_y - 11, lbl_x + 56, lbl_y + 11, fill="#0f172a", outline="#475569")
        c.create_text(lbl_x, lbl_y, text=f"Jalur {lane_name} ({len(queue)})", fill="#e2e8f0", font=("Segoe UI", 8, "bold"))

        # Traffic Light Box (Red, Yellow, Green) + Countdown Timer
        c.create_rectangle(lx, ly, lx + 30, ly + 68, fill="#060912", outline="#64748b", width=2)
        c.create_oval(lx + 7, ly + 6, lx + 23, ly + 22, fill="#ef4444" if phase == "MERAH" else "#2a1215", outline="")
        c.create_oval(lx + 7, ly + 26, lx + 23, ly + 42, fill="#facc15" if phase == "KUNING" else "#2d2510", outline="")
        c.create_oval(lx + 7, ly + 46, lx + 23, ly + 62, fill="#22c55e" if phase == "HIJAU" else "#0f291a", outline="")

        t_color = "#6ee7b7" if phase == "HIJAU" else ("#fcd34d" if phase == "KUNING" else "#fca5a5")
        t_prefix = "⏳" if phase == "MERAH" else ""
        c.create_rectangle(lx - 10, ly + 72, lx + 40, ly + 90, fill="#070b14", outline=t_color)
        c.create_text(lx + 15, ly + 81, text=f"{t_prefix}{format_time(sec_left)}", fill=t_color, font=("Consolas", 8, "bold"))

        # Queued Vehicles with Give-Way (Minggir) offset when emergency vehicle is in lane
        lane_has_emerg = any(v.is_emergency for v in queue)
        for i, v in enumerate(queue[:4]):
            icon = self.VEHICLE_ICONS.get(v.vehicle_type, "🚘")
            prefix = "★ " if i == 0 else ""
            label = f"{prefix}{icon} {v.vehicle_id}"

            if v.is_emergency:
                bg = "#dc2626" if self.flash_state else "#1d4ed8"
                border = "#fef08a"
            else:
                bg = "#0f172a"
                border = "#60a5fa" if lane_has_emerg else "#cbd5e1"

            give_way_shift = 15 if (not v.is_emergency and lane_has_emerg) else 0

            if slot == "north":
                vx = cx - 42 - give_way_shift
                vy = (cy - road_w // 2 - 26) - i * 32
                bw, bh = 42, 12
            elif slot == "south":
                vx = cx + 42 + give_way_shift
                vy = (cy + road_w // 2 + 26) + i * 32
                bw, bh = 42, 12
            elif slot == "west":
                vx = (cx - road_w // 2 - 52) - i * 94
                vy = cy + 38 + give_way_shift
                bw, bh = 44, 13
            else:
                vx = (cx + road_w // 2 + 52) + i * 94
                vy = cy - 38 - give_way_shift
                bw, bh = 44, 13

            c.create_rectangle(vx - bw, vy - bh, vx + bw, vy + bh, fill=bg, outline=border, width=1.5)
            c.create_text(vx, vy, text=label, fill="white", font=("Consolas", 7, "bold"))

        if len(queue) > 4:
            if slot == "north":
                ex, ey = cx - 42, (cy - road_w // 2 - 26) - 4 * 32
            elif slot == "south":
                ex, ey = cx + 42, (cy + road_w // 2 + 26) + 4 * 32
            elif slot == "west":
                ex, ey = (cx - road_w // 2 - 52) - 4 * 94, cy + 38
            else:
                ex, ey = (cx + road_w // 2 + 52) + 4 * 94, cy - 38
            c.create_text(ex, ey, text=f"+{len(queue) - 4} lagi", fill="#93c5fd", font=("Segoe UI", 8, "bold"))

    def refresh_all(self, status_msg: str = None):
        if status_msg:
            self.status_var.set(status_msg)

        self.lbl_cycle_badge.configure(text=f"Siklus: {self.system.cycle_count}")

        opts = [f"{iid} - {self.system.road_graph.vertex_names.get(iid, '')}" for iid in self.system.intersections]
        for combo, var in [
            (self.view_int_combo, self.view_int_var),
            (self.ctrl_int_combo, self.ctrl_int_var),
            (self.veh_int_combo, self.veh_int_var),
        ]:
            combo["values"] = opts
            if opts:
                if var.get() not in opts:
                    var.set(opts[0])
            else:
                var.set("")

        for combo, default_idx in [
            (self.road_src_combo, 0),
            (self.road_dst_combo, -1),
            (self.bfs_src_combo, 0),
            (self.bfs_dst_combo, -1),
        ]:
            combo["values"] = self.system.intersections
            if self.system.intersections:
                if combo.get() not in self.system.intersections:
                    combo.set(self.system.intersections[default_idx])
            else:
                combo.set("")

        self.sync_lanes(self.ctrl_int_var, self.ctrl_lane_combo)
        self.sync_lanes(self.veh_int_var, self.veh_lane_combo)
        self.update_timing_formula()

        # Update Rotation Strip & Emergency Banner
        val = self.view_int_var.get()
        active_iid = val.split(" - ")[0].strip() if " - " in val else ""
        if active_iid and active_iid in self.system.lanes:
            lanes = self.system.lanes[active_iid]
            rot_parts = []
            emerg_alerts = []
            for ln in lanes:
                ph = self.system.phases[active_iid][ln]
                q = self.system.queues[active_iid][ln].to_list()
                has_em = any(v.is_emergency for v in q)
                dot = "🟢" if ph == "HIJAU" else ("🟡" if ph == "KUNING" else "🔴")
                rot_parts.append(f"{dot} {ln}{' 🚨' if has_em else ''}")
                if ph != "HIJAU" and has_em:
                    ev = next(v for v in q if v.is_emergency)
                    emerg_alerts.append(f"{ev.vehicle_id} ({ev.vehicle_type}) di Jalur {ln} [Lampu MERAH • Kendaraan lain memberi ruang]")
            self.rotation_var.set("Giliran Lampu Hijau:  " + "  ➔  ".join(rot_parts))

            if emerg_alerts:
                self.emerg_text_var.set("🚨 ROTATOR & SIRENE AKTIF: " + " | ".join(emerg_alerts))
                if not self.emerg_banner.winfo_ismapped():
                    self.emerg_banner.pack(fill="x", padx=14, pady=(0, 8), before=self.status_var.master if hasattr(self.status_var, "master") else None)
            else:
                self.emerg_banner.pack_forget()
        else:
            self.rotation_var.set("Giliran Lampu Hijau: Belum ada persimpangan")
            self.emerg_banner.pack_forget()

        # KPI Statistics
        total_waiting = 0
        total_emerg_waiting = 0
        for iid in self.system.intersections:
            for ln in self.system.lanes[iid]:
                q = self.system.queues[iid][ln].to_list()
                total_waiting += len(q)
                total_emerg_waiting += sum(1 for v in q if v.is_emergency)

        history_list = self.system.history_list.to_list()
        total_passed = len(history_list)
        grand_total = total_waiting + total_passed

        self.kpi_waiting_val.configure(text=f"{total_waiting} Kendaraan")
        self.kpi_waiting_pct.configure(text=f"{calc_pct(total_waiting, grand_total)}% antre")
        self.kpi_waiting_sub.configure(text=f"{total_emerg_waiting} kendaraan prioritas rotator")

        self.kpi_passed_val.configure(text=f"{total_passed} Melintas")
        self.kpi_passed_pct.configure(text=f"{calc_pct(total_passed, grand_total)}% lancar")

        stack_list = self.system.phase_stack.to_list()
        self.kpi_stack_val.configure(text=f"{len(stack_list)} Perubahan")
        self.kpi_stack_top.configure(text=f"TOP: {stack_list[0]['new_phase']}" if stack_list else "TOP: -")

        self.kpi_graph_val.configure(text=f"{len(self.system.intersections)} Simpang")
        self.kpi_graph_sub.configure(
            text=" • ".join(self.system.road_graph.vertex_names.values()) if self.system.intersections else "Graph kosong (0 vertex)"
        )

        # Render Monitor 1: Queue & Countdown
        self._render_queue_monitor()
        # Render Monitor 2: Linked List History
        self._render_history_monitor(history_list, grand_total)
        # Render Monitor 3: Stack & Graph
        self._render_stack_graph_monitor(stack_list)

        self.draw_intersection()

    def _render_queue_monitor(self):
        w = self.txt_queues
        w.configure(state="normal")
        w.delete("1.0", "end")

        if not self.system.intersections:
            w.insert("end", "Antrean kosong (0 persimpangan).\n", "muted")
            w.configure(state="disabled")
            return

        for iid in self.system.intersections:
            sim_name = self.system.road_graph.vertex_names.get(iid, "")
            timers = self._compute_lane_countdowns(iid)
            sim_total = sum(self.system.queues[iid][ln].size() for ln in self.system.lanes[iid])
            w.insert("end", f"📍 {sim_name} ({iid}) — Total Antrean: {sim_total}\n", "header")

            for ln in self.system.lanes[iid]:
                ph = self.system.phases[iid][ln]
                items = self.system.queues[iid][ln].to_list()
                has_em = any(v.is_emergency for v in items)
                load_pct = calc_pct(len(items), sim_total)
                t_info = timers.get(ln, {"sec": 0, "pct": 0})
                sec_str = format_time(t_info["sec"])
                ph_tag = "green" if ph == "HIJAU" else ("yellow" if ph == "KUNING" else "red")
                t_desc = f"Hijau dlm {sec_str}" if ph == "MERAH" else f"Sisa {sec_str}"

                w.insert("end", f"  • Jalur {ln:<8} ({len(items)} unit | {load_pct:>3}%) | ")
                w.insert("end", f"[{ph} • {t_desc} | {t_info['pct']}%]\n", ph_tag)

                if not items:
                    w.insert("end", "      [Antrean kosong]\n", "muted")
                else:
                    w.insert("end", "      ")
                    for idx, v in enumerate(items):
                        if idx == 0:
                            pos = "[FRONT] "
                        elif not v.is_emergency and has_em:
                            pos = "[MINGGIR] "
                        elif idx == len(items) - 1:
                            pos = "[REAR] "
                        else:
                            pos = ""
                        tag = "emerg" if v.is_emergency else ("front" if idx == 0 else None)
                        w.insert("end", f"{pos}{v.vehicle_id} ({v.vehicle_type})", tag)
                        if idx < len(items) - 1:
                            w.insert("end", " -> ")
                    w.insert("end", "\n")
            w.insert("end", "\n")
        w.configure(state="disabled")

    def _render_history_monitor(self, history_list: list, grand_total: int):
        w = self.txt_history
        w.configure(state="normal")
        w.delete("1.0", "end")

        total = len(history_list)
        emerg_cnt = sum(1 for r in history_list if r.get("is_emergency"))
        reg_cnt = total - emerg_cnt
        reg_pct = calc_pct(reg_cnt, total)
        emerg_pct = (100 - reg_pct) if total > 0 else 0

        w.insert("end", f"=== STATISTIK SINGLE LINKED LIST ({total} NODE | {calc_pct(total, grand_total)}% LANCAR) ===\n", "header")
        w.insert("end", f"Reguler: {reg_cnt} ({reg_pct}%)  |  Prioritas Darurat: {emerg_cnt} ({emerg_pct}%)\n")

        lane_counts = {}
        for r in history_list:
            lane_counts[r["lane_name"]] = lane_counts.get(r["lane_name"], 0) + 1
        if lane_counts:
            dist = " | ".join(f"{ln}: {cnt} ({calc_pct(cnt, total)}%)" for ln, cnt in lane_counts.items())
            w.insert("end", f"Distribusi Jalur: {dist}\n", "front")
        w.insert("end", "-" * 62 + "\n")

        if not history_list:
            w.insert("end", "Linked List kosong (HEAD = None).\n", "muted")
        else:
            rev = list(reversed(history_list))
            for idx, r in enumerate(rev):
                node_num = total - idx
                ptr = "TAIL (Terbaru)" if idx == 0 else ("HEAD (Pertama)" if node_num == 1 else f"NODE #{node_num}")
                mode = r.get("pass_mode", "LAMPU HIJAU")
                is_em = r.get("is_emergency", False)
                w.insert("end", f"[{ptr}] Siklus #{r['cycle']} | ", "front" if idx == 0 else None)
                w.insert("end", f"{r['vehicle_id']} ({r['vehicle_type']})", "emerg" if is_em else "green")
                w.insert("end", f" — {r.get('intersection_name', r['intersection_id'])} Jalur {r['lane_name']} [{mode}]\n")

        w.configure(state="disabled")

    def _render_stack_graph_monitor(self, stack_list: list):
        w = self.txt_stack_graph
        w.configure(state="normal")
        w.delete("1.0", "end")

        # Graph Section
        w.insert("end", "=== JARINGAN PERSIMPANGAN (GRAPH ADJACENCY LIST) ===\n", "header")
        w.insert("end", self.system.road_graph.display_network() + "\n\n")

        # Stack Section
        st_total = len(stack_list)
        cnt_h = sum(1 for s in stack_list if s["new_phase"] == "HIJAU")
        cnt_k = sum(1 for s in stack_list if s["new_phase"] == "KUNING")
        cnt_m = sum(1 for s in stack_list if s["new_phase"] == "MERAH")
        p_h = calc_pct(cnt_h, st_total)
        p_k = calc_pct(cnt_k, st_total)
        p_m = max(0, 100 - p_h - p_k) if st_total > 0 else 0

        w.insert("end", f"=== RIWAYAT PERUBAHAN LAMPU (STACK LIFO • DEPTH: {st_total}) ===\n", "header")
        w.insert("end", f"Distribusi Fase -> Hijau: {p_h}% | Kuning: {p_k}% | Merah: {p_m}%\n")
        w.insert("end", "-" * 62 + "\n")

        if not stack_list:
            w.insert("end", "Stack kosong (TOP = None).\n", "muted")
        else:
            for idx, s in enumerate(stack_list[:15]):
                tag = "[TOP OF STACK] " if idx == 0 else f"[STACK #{st_total - idx}]   "
                reason = f" ({s['reason']})" if s.get("reason") else ""
                w.insert("end", tag, "green" if idx == 0 else None)
                w.insert("end", f"{s['intersection_id']} Jalur {s['lane_name']}: {s['old_phase']} -> {s['new_phase']}{reason}\n")

        w.configure(state="disabled")

    # --- BACKGROUND AUTO SIMULATION LOOP ---
    def _simulation_tick(self):
        try:
            if self.system.intersections:
                self.tick_counter += 1
                val = self.view_int_var.get()
                active_iid = val.split(" - ")[0].strip() if " - " in val else self.system.intersections[0]

                # 1. Auto-spawn Indonesian plate vehicle every 3 seconds
                if self.auto_spawn and self.tick_counter % 3 == 0:
                    _, msg = self.system.spawn_random_vehicle(active_iid)
                    self.refresh_all(msg)

                # 2. Emergency vehicle with active rotator/siren safely crosses red light
                if self.allow_red_override and self.tick_counter % 3 == 2:
                    has_emerg_red = any(
                        self.system.phases[active_iid][ln] != "HIJAU" and self.system.queues[active_iid][ln].has_emergency()
                        for ln in self.system.lanes[active_iid]
                    )
                    if has_emerg_red:
                        ok, msg, passed = self.system.controller.process_emergency_red_light_override(active_iid)
                        if ok:
                            self.spawn_moving_vehicles(passed)
                            self.refresh_all(msg)

                # 3. Normal uninterrupted green light rotation
                if self.auto_running:
                    lanes = self.system.lanes[active_iid]
                    try:
                        g_dur = int(self.green_dur_var.get())
                    except ValueError:
                        g_dur = 6
                    try:
                        y_dur = int(self.yellow_dur_var.get())
                    except ValueError:
                        y_dur = 2
                    try:
                        cap = int(self.cap_var.get())
                    except ValueError:
                        cap = 3

                    active_lane = next(
                        (l for l in lanes if self.system.phases[active_iid][l] in ("HIJAU", "KUNING")),
                        lanes[0]
                    )
                    server_phase = self.system.phases[active_iid][active_lane]
                    if server_phase in ("HIJAU", "KUNING"):
                        self.current_sub_phase = server_phase

                    if self.current_sub_phase == "HIJAU":
                        q_len = self.system.queues[active_iid][active_lane].size()
                        if q_len > 0 and self.passed_in_current_green < cap and self.remaining_sec < g_dur:
                            self.passed_in_current_green += 1
                            ok, msg, passed = self.system.controller.process_cycle(active_iid, capacity_per_lane=1, allow_red_emergency=False)
                            if ok:
                                self.spawn_moving_vehicles(passed)
                                self.refresh_all(msg)

                    self.remaining_sec -= 1

                    if self.remaining_sec <= 0:
                        if self.current_sub_phase == "HIJAU":
                            self.current_sub_phase = "KUNING"
                            self.remaining_sec = y_dur
                            _, msg = self.system.controller.set_phase(active_iid, active_lane, "KUNING", reason="Transisi Kuning")
                            self.refresh_all(msg)
                        else:
                            curr_idx = lanes.index(active_lane)
                            next_lane = lanes[(curr_idx + 1) % len(lanes)]
                            self.current_sub_phase = "HIJAU"
                            self.remaining_sec = g_dur
                            self.passed_in_current_green = 0
                            _, msg = self.system.controller.set_phase(active_iid, next_lane, "HIJAU", reason="Rotasi Giliran Jalur")
                            self.refresh_all(msg)
                    else:
                        self.refresh_all()
        finally:
            self.after(1000, self._simulation_tick)

    # --- USER ACTIONS ---
    def toggle_auto_mode(self):
        self.auto_running = not self.auto_running
        if self.auto_running:
            self.btn_auto_toggle.configure(text="⏸ Jeda Auto Lampu", bg="#dc2626")
            self.lbl_auto_badge.configure(text="● Lampu: AUTO BERGILIR", bg="#064e3b", fg="#6ee7b7")
        else:
            self.btn_auto_toggle.configure(text="▶ Lanjut Auto Lampu", bg="#16a34a")
            self.lbl_auto_badge.configure(text="● Lampu: MANUAL", bg="#1e293b", fg="#94a3b8")
        self.refresh_all()

    def toggle_auto_spawn(self):
        self.auto_spawn = not self.auto_spawn
        if self.auto_spawn:
            self.btn_spawn_toggle.configure(text="🚘 Arus Otomatis: ON", bg="#16a34a")
            self.lbl_spawn_badge.configure(text="🚘 Arus: AUTO ON", bg="#1e3a8a", fg="#93c5fd")
        else:
            self.btn_spawn_toggle.configure(text="🚘 Arus Otomatis: OFF", bg="#334155")
            self.lbl_spawn_badge.configure(text="🚘 Arus: OFF", bg="#1e293b", fg="#94a3b8")

    def toggle_red_override(self):
        self.allow_red_override = not self.allow_red_override
        if self.allow_red_override:
            self.btn_prio_toggle.configure(text="🚨 Terobos Darurat: AKTIF", bg="#dc2626")
            self.lbl_prio_badge.configure(text="🚨 Terobos Darurat: AKTIF", bg="#7f1d1d", fg="#fca5a5")
        else:
            self.btn_prio_toggle.configure(text="🚨 Terobos Darurat: OFF", bg="#334155")
            self.lbl_prio_badge.configure(text="🚨 Terobos Darurat: OFF", bg="#1e293b", fg="#94a3b8")

    def on_trigger_emergency_now(self):
        if not self.system.intersections:
            return
        val = self.view_int_var.get()
        iid = val.split(" - ")[0].strip() if " - " in val else self.system.intersections[0]
        ok, msg, passed = self.system.controller.process_emergency_red_light_override(iid)
        if not ok:
            messagebox.showinfo("Info Prioritas Darurat", msg)
            return
        self.spawn_moving_vehicles(passed)
        self.refresh_all(msg)

    def on_reset_system(self, load_default: bool):
        self.moving_cars.clear()
        self.current_sub_phase = "HIJAU"
        try:
            self.remaining_sec = int(self.green_dur_var.get())
        except ValueError:
            self.remaining_sec = 6
        self.passed_in_current_green = 0
        self.tick_counter = 0
        _, msg = self.system.reset_all(load_default=load_default)
        self.refresh_all(msg)

    def on_add_vehicle(self):
        val = self.veh_int_var.get()
        iid = val.split(" - ")[0].strip() if " - " in val else ""
        ok, msg = self.system.add_vehicle(
            self.veh_id_entry.get(),
            self.veh_type_combo.get(),
            iid,
            self.veh_lane_combo.get()
        )
        if not ok:
            messagebox.showwarning("Validasi Kendaraan", msg)
            return
        self.veh_id_entry.delete(0, "end")
        self.view_int_var.set(val)
        self.refresh_all(msg)

    def on_spawn_now(self):
        val = self.view_int_var.get()
        iid = val.split(" - ")[0].strip() if " - " in val else ""
        ok, msg = self.system.spawn_random_vehicle(iid)
        if not ok:
            messagebox.showinfo("Info Arus Kendaraan", msg)
            return
        self.refresh_all(msg)

    def on_search_vehicle(self):
        vid = self.search_entry.get().strip()
        if not vid:
            messagebox.showinfo("Cari Plat Nomor", "Masukkan plat nomor kendaraan terlebih dahulu.")
            return
        v = self.system.find_vehicle(vid)
        if not v:
            messagebox.showinfo("Tidak Ditemukan", f"Kendaraan dengan plat '{vid.upper()}' tidak ditemukan.")
        else:
            info = (
                f"Plat Nomor   : {v.vehicle_id}\n"
                f"Jenis        : {v.vehicle_type}\n"
                f"Persimpangan : {v.intersection_id}\n"
                f"Jalur Asal   : {v.lane_name}\n"
                f"Prioritas    : {'Ya (Rotator/Sirene)' if v.is_emergency else 'Tidak (Reguler)'}\n"
                f"Status       : {v.status}"
            )
            messagebox.showinfo("Hasil Pencarian Dictionary", info)

    def on_set_phase_manual(self):
        val = self.ctrl_int_var.get()
        iid = val.split(" - ")[0].strip() if " - " in val else ""
        phase = self.ctrl_phase_combo.get()
        ok, msg = self.system.controller.set_phase(iid, self.ctrl_lane_combo.get(), phase, reason="Kontrol Manual Operator")
        if not ok:
            messagebox.showwarning("Validasi Lampu", msg)
            return
        if phase in ("HIJAU", "KUNING"):
            self.current_sub_phase = phase
            try:
                self.remaining_sec = int(self.green_dur_var.get() if phase == "HIJAU" else self.yellow_dur_var.get())
            except ValueError:
                self.remaining_sec = 6
            self.passed_in_current_green = 0
        self.view_int_var.set(val)
        self.refresh_all(msg)

    def on_run_cycle_manual(self):
        val = self.ctrl_int_var.get()
        iid = val.split(" - ")[0].strip() if " - " in val else ""
        try:
            cap = int(self.cap_var.get())
        except ValueError:
            cap = 3
        ok, msg, passed = self.system.controller.process_cycle(iid, cap, allow_red_emergency=self.allow_red_override)
        if not ok:
            messagebox.showwarning("Validasi Siklus", msg)
            return
        self.view_int_var.set(val)
        self.spawn_moving_vehicles(passed)
        self.refresh_all(msg)

    def on_undo_phase(self):
        ok, msg = self.system.controller.undo_last_phase()
        if not ok:
            messagebox.showinfo("Stack Kosong", msg)
            return
        self.refresh_all(msg)

    def on_add_intersection(self):
        lanes = self.new_int_lanes.get().split(",")
        ok, msg = self.system.add_intersection(self.new_int_id.get(), self.new_int_name.get(), lanes)
        if not ok:
            messagebox.showwarning("Validasi Persimpangan", msg)
            return
        self.new_int_id.delete(0, "end")
        self.new_int_name.delete(0, "end")
        self.refresh_all(msg)

    def on_add_road(self):
        ok, msg = self.system.road_graph.add_road(
            self.road_src_combo.get(),
            self.road_dst_combo.get(),
            self.road_name_entry.get() or "Jalan Penghubung"
        )
        if not ok:
            messagebox.showwarning("Validasi Graph", msg)
            return
        self.refresh_all(msg)

    def on_bfs_route(self):
        src = self.bfs_src_combo.get()
        dst = self.bfs_dst_combo.get()
        path = self.system.road_graph.bfs_shortest_path(src, dst)
        if not path:
            messagebox.showinfo("Rute BFS", f"Rute antara {src} dan {dst} belum terhubung.")
        else:
            names = [f"{self.system.road_graph.vertex_names.get(p, p)} ({p})" for p in path]
            messagebox.showinfo("Rute Terpendek (BFS)", "Rute Terpendek BFS:\n" + " ➔ ".join(names))


if __name__ == "__main__":
    app = SmartTrafficGUI()
    app.mainloop()
