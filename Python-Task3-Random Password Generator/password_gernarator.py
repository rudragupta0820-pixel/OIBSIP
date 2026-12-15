import tkinter as tk
from tkinter import ttk, messagebox
import secrets
import string
import math
import pyperclip

WORD_LIST = [
    "amber", "anchor", "arctic", "arrow", "atlas", "aurora", "basalt", "beacon",
    "breeze", "bronze", "canyon", "cedar", "cipher", "cobalt", "comet", "coral",
    "crest", "crimson", "crystal", "delta", "drift", "eclipse", "ember", "falcon",
    "fjord", "flame", "frost", "galaxy", "garnet", "glacier", "harbor", "horizon",
    "ivory", "jade", "kestrel", "lantern", "lotus", "magnet", "maple", "meadow",
    "meteor", "monsoon", "nebula", "nova", "oasis", "obsidian", "orbit", "osprey",
    "pebble", "phoenix", "prism", "pulse", "quartz", "raven", "reef", "ridge",
    "river", "saffron", "summit", "tempest", "timber", "topaz", "velvet", "vortex",
    "zephyr"
]


class PasswordGeneratorApp:
    def __init__(self, root):
        self.root = root
        self.root.title("SecurePass Studio — Cryptographic Password & Passphrase Generator")
        self.root.geometry("840x670")
        self.root.minsize(780, 620)

        # High-Contrast Modern Slate & Indigo Palette
        self.c_bg = "#0b1120"          # Deepest navy-slate background
        self.c_surface = "#111827"     # Card surface
        self.c_elevated = "#1e293b"    # Elevated input / pill surface
        self.c_border = "#283548"      # Subtle crisp border
        self.c_text = "#f8fafc"        # Primary text
        self.c_muted = "#94a3b8"       # Secondary text
        self.c_primary = "#3b82f6"     # Electric blue
        self.c_primary_h = "#2563eb"
        self.c_success = "#10b981"     # Emerald green
        self.c_success_h = "#059669"
        self.c_warn = "#f59e0b"        # Amber
        self.c_danger = "#ef4444"      # Red
        self.c_purple = "#8b5cf6"      # Accent purple

        self.root.configure(bg=self.c_bg)

        # Application State
        self.length_var = tk.IntVar(value=18)
        self.word_count_var = tk.IntVar(value=4)
        self.upper_var = tk.BooleanVar(value=True)
        self.lower_var = tk.BooleanVar(value=True)
        self.digits_var = tk.BooleanVar(value=True)
        self.symbols_var = tk.BooleanVar(value=True)
        self.exclude_ambiguous_var = tk.BooleanVar(value=False)
        self.passphrase_mode_var = tk.BooleanVar(value=False)
        self.capitalize_words_var = tk.BooleanVar(value=True)
        self.include_num_word_var = tk.BooleanVar(value=True)
        self.show_secret_var = tk.BooleanVar(value=True)
        self.mask_history_var = tk.BooleanVar(value=False)

        self.current_secret = ""
        self.history = []  # Session-only (max 5, never saved to disk)
        self._status_timer = None

        self._setup_styles()
        self._build_layout()
        self._sync_mode_ui()
        self.generate_secret(auto_copy=False)

    def _setup_styles(self):
        style = ttk.Style()
        style.theme_use("clam")

        style.configure("App.TFrame", background=self.c_bg)

        style.configure(
            "Dark.Horizontal.TScale",
            background=self.c_surface,
            troughcolor=self.c_elevated,
            bordercolor=self.c_border,
            lightcolor=self.c_primary,
            darkcolor=self.c_primary,
            sliderthickness=20
        )
        style.map(
            "Dark.Horizontal.TScale",
            background=[("active", self.c_surface)]
        )

    def _make_card(self, parent, padx=20, pady=18):
        return tk.Frame(
            parent,
            bg=self.c_surface,
            padx=padx,
            pady=pady,
            highlightthickness=1,
            highlightbackground=self.c_border
        )

    def _make_button(self, parent, text, command, bg, hover_bg, fg="#ffffff", font=("Segoe UI", 10, "bold"), padx=14, pady=8):
        btn = tk.Button(
            parent,
            text=text,
            font=font,
            bg=bg,
            fg=fg,
            activebackground=hover_bg,
            activeforeground=fg,
            bd=0,
            relief="flat",
            cursor="hand2",
            padx=padx,
            pady=pady,
            command=command
        )
        btn.bind("<Enter>", lambda e: btn.config(bg=hover_bg))
        btn.bind("<Leave>", lambda e: btn.config(bg=bg))
        return btn

    def _build_layout(self):
        # Outer padding container
        outer = tk.Frame(self.root, bg=self.c_bg, padx=24, pady=20)
        outer.pack(fill="both", expand=True)

        # --- Top Header Bar ---
        top_bar = tk.Frame(outer, bg=self.c_bg)
        top_bar.pack(fill="x", pady=(0, 18))

        title_col = tk.Frame(top_bar, bg=self.c_bg)
        title_col.pack(side="left")

        tk.Label(
            title_col,
            text="🔐 SecurePass Studio",
            font=("Segoe UI", 21, "bold"),
            bg=self.c_bg,
            fg=self.c_text
        ).pack(anchor="w")

        tk.Label(
            title_col,
            text="Cryptographically secure generator using Python secrets • Zero disk storage",
            font=("Segoe UI", 10),
            bg=self.c_bg,
            fg=self.c_muted
        ).pack(anchor="w", pady=(2, 0))

        # Mode Switcher Pills on Top Right
        mode_box = tk.Frame(top_bar, bg=self.c_elevated, padx=4, pady=4, highlightthickness=1, highlightbackground=self.c_border)
        mode_box.pack(side="right", anchor="center")

        self.btn_mode_pw = tk.Button(
            mode_box,
            text="Random Password",
            font=("Segoe UI", 9, "bold"),
            bd=0,
            padx=14,
            pady=6,
            cursor="hand2",
            command=lambda: self._set_mode(False)
        )
        self.btn_mode_pw.pack(side="left")

        self.btn_mode_pp = tk.Button(
            mode_box,
            text="Passphrase",
            font=("Segoe UI", 9, "bold"),
            bd=0,
            padx=14,
            pady=6,
            cursor="hand2",
            command=lambda: self._set_mode(True)
        )
        self.btn_mode_pp.pack(side="left", padx=(4, 0))

        # --- Main Two-Column Body ---
        body = tk.Frame(outer, bg=self.c_bg)
        body.pack(fill="both", expand=True)
        body.columnconfigure(0, weight=11, uniform="cols")
        body.columnconfigure(1, weight=10, uniform="cols")
        body.rowconfigure(0, weight=1)

        left_col = tk.Frame(body, bg=self.c_bg)
        left_col.grid(row=0, column=0, sticky="nsew", padx=(0, 10))

        right_col = tk.Frame(body, bg=self.c_bg)
        right_col.grid(row=0, column=1, sticky="nsew", padx=(10, 0))

        self._build_left_column(left_col)
        self._build_right_column(right_col)

    def _build_left_column(self, parent):
        # 1. Output & Strength Card
        out_card = self._make_card(parent, padx=20, pady=18)
        out_card.pack(fill="x", pady=(0, 14))

        top_out = tk.Frame(out_card, bg=self.c_surface)
        top_out.pack(fill="x", pady=(0, 10))

        tk.Label(
            top_out,
            text="GENERATED CREDENTIAL",
            font=("Segoe UI", 9, "bold"),
            bg=self.c_surface,
            fg=self.c_muted
        ).pack(side="left")

        self.status_badge = tk.Label(
            top_out,
            text="",
            font=("Segoe UI", 9, "bold"),
            bg=self.c_surface,
            fg=self.c_success
        )
        self.status_badge.pack(side="right")

        # Secret Readout Box
        display_wrap = tk.Frame(
            out_card,
            bg=self.c_elevated,
            padx=12,
            pady=6,
            highlightthickness=1,
            highlightbackground=self.c_border
        )
        display_wrap.pack(fill="x")

        self.secret_entry = tk.Entry(
            display_wrap,
            font=("Consolas", 14, "bold"),
            bg=self.c_elevated,
            fg=self.c_text,
            readonlybackground=self.c_elevated,
            bd=0,
            relief="flat",
            state="readonly"
        )
        self.secret_entry.pack(side="left", fill="x", expand=True, ipady=6)

        self.eye_btn = tk.Button(
            display_wrap,
            text="👁",
            font=("Segoe UI", 12),
            bg=self.c_elevated,
            fg=self.c_text,
            activebackground=self.c_border,
            activeforeground=self.c_text,
            bd=0,
            padx=8,
            cursor="hand2",
            command=self._toggle_visibility
        )
        self.eye_btn.pack(side="right")

        # Action Row under Secret Box
        act_row = tk.Frame(out_card, bg=self.c_surface)
        act_row.pack(fill="x", pady=(12, 14))

        self.copy_main_btn = self._make_button(
            act_row,
            text="📋 Copy Credential",
            command=lambda: self.copy_secret(self.current_secret, auto=False),
            bg=self.c_primary,
            hover_bg=self.c_primary_h,
            font=("Segoe UI", 10, "bold"),
            padx=14,
            pady=8
        )
        self.copy_main_btn.pack(side="left", fill="x", expand=True, padx=(0, 8))

        self.clear_clip_btn = self._make_button(
            act_row,
            text="🧹 Clear Clipboard",
            command=self.clear_clipboard,
            bg=self.c_elevated,
            hover_bg=self.c_border,
            fg=self.c_muted,
            font=("Segoe UI", 9, "bold"),
            padx=12,
            pady=8
        )
        self.clear_clip_btn.pack(side="right")

        # Strength Meter
        meter_top = tk.Frame(out_card, bg=self.c_surface)
        meter_top.pack(fill="x", pady=(0, 6))

        self.strength_lbl = tk.Label(
            meter_top,
            text="Strength: Strong",
            font=("Segoe UI", 10, "bold"),
            bg=self.c_surface,
            fg=self.c_success
        )
        self.strength_lbl.pack(side="left")

        self.entropy_lbl = tk.Label(
            meter_top,
            text="Entropy: 0 bits",
            font=("Segoe UI", 9, "bold"),
            bg=self.c_surface,
            fg=self.c_muted
        )
        self.entropy_lbl.pack(side="right")

        self.meter_canvas = tk.Canvas(
            out_card,
            height=10,
            bg=self.c_elevated,
            highlightthickness=0
        )
        self.meter_canvas.pack(fill="x")
        self.meter_fill = self.meter_canvas.create_rectangle(0, 0, 0, 10, fill=self.c_success, width=0)
        self.meter_canvas.bind("<Configure>", lambda e: self._redraw_meter())

        # 2. Session History Card (Last 5)
        hist_card = self._make_card(parent, padx=20, pady=16)
        hist_card.pack(fill="both", expand=True)

        hist_top = tk.Frame(hist_card, bg=self.c_surface)
        hist_top.pack(fill="x", pady=(0, 10))

        tk.Label(
            hist_top,
            text="SESSION HISTORY (LAST 5)",
            font=("Segoe UI", 9, "bold"),
            bg=self.c_surface,
            fg=self.c_muted
        ).pack(side="left")

        hist_controls = tk.Frame(hist_top, bg=self.c_surface)
        hist_controls.pack(side="right")

        tk.Checkbutton(
            hist_controls,
            text="Mask",
            variable=self.mask_history_var,
            command=self._refresh_history_ui,
            font=("Segoe UI", 9),
            bg=self.c_surface,
            fg=self.c_muted,
            selectcolor=self.c_elevated,
            activebackground=self.c_surface,
            activeforeground=self.c_text,
            bd=0,
            highlightthickness=0
        ).pack(side="left", padx=(0, 8))

        tk.Button(
            hist_controls,
            text="Clear",
            font=("Segoe UI", 8, "bold"),
            bg=self.c_elevated,
            fg=self.c_muted,
            activebackground=self.c_border,
            activeforeground=self.c_text,
            bd=0,
            padx=8,
            pady=3,
            cursor="hand2",
            command=self._clear_history
        ).pack(side="left")

        self.history_container = tk.Frame(hist_card, bg=self.c_surface)
        self.history_container.pack(fill="both", expand=True)

    def _build_right_column(self, parent):
        cfg_card = self._make_card(parent, padx=20, pady=18)
        cfg_card.pack(fill="both", expand=True)

        # --- Password Length Section ---
        self.pw_options_frame = tk.Frame(cfg_card, bg=self.c_surface)
        self.pw_options_frame.pack(fill="x")

        len_hdr = tk.Frame(self.pw_options_frame, bg=self.c_surface)
        len_hdr.pack(fill="x", pady=(0, 8))

        tk.Label(
            len_hdr,
            text="PASSWORD LENGTH",
            font=("Segoe UI", 9, "bold"),
            bg=self.c_surface,
            fg=self.c_muted
        ).pack(side="left")

        tk.Label(
            len_hdr,
            text="(Min 8 • Max 64)",
            font=("Segoe UI", 8),
            bg=self.c_surface,
            fg=self.c_muted
        ).pack(side="left", padx=(6, 0))

        self.len_spin = tk.Spinbox(
            len_hdr,
            from_=8,
            to=64,
            textvariable=self.length_var,
            width=4,
            font=("Segoe UI", 11, "bold"),
            bg=self.c_elevated,
            fg=self.c_text,
            buttonbackground=self.c_elevated,
            bd=0,
            justify="center",
            command=self._on_spin_change
        )
        self.len_spin.pack(side="right", ipady=3)
        self.len_spin.bind("<Return>", lambda e: self._validate_length())
        self.len_spin.bind("<FocusOut>", lambda e: self._validate_length())

        self.len_slider = ttk.Scale(
            self.pw_options_frame,
            from_=8,
            to=64,
            orient="horizontal",
            variable=self.length_var,
            style="Dark.Horizontal.TScale",
            command=self._on_slider_change
        )
        self.len_slider.pack(fill="x", pady=(0, 10))

        # Quick Length Presets
        preset_row = tk.Frame(self.pw_options_frame, bg=self.c_surface)
        preset_row.pack(fill="x", pady=(0, 16))

        tk.Label(
            preset_row,
            text="Presets:",
            font=("Segoe UI", 9),
            bg=self.c_surface,
            fg=self.c_muted
        ).pack(side="left", padx=(0, 8))

        for preset in (12, 16, 24, 32):
            tk.Button(
                preset_row,
                text=str(preset),
                font=("Segoe UI", 9, "bold"),
                bg=self.c_elevated,
                fg=self.c_text,
                activebackground=self.c_primary,
                activeforeground="#ffffff",
                bd=0,
                padx=10,
                pady=3,
                cursor="hand2",
                command=lambda p=preset: self._apply_length_preset(p)
            ).pack(side="left", padx=(0, 6))

        # --- Character Types Grid ---
        tk.Label(
            self.pw_options_frame,
            text="CHARACTER TYPES (AT LEAST 2 REQUIRED)",
            font=("Segoe UI", 9, "bold"),
            bg=self.c_surface,
            fg=self.c_muted
        ).pack(anchor="w", pady=(0, 8))

        char_grid = tk.Frame(self.pw_options_frame, bg=self.c_surface)
        char_grid.pack(fill="x", pady=(0, 12))
        char_grid.columnconfigure(0, weight=1)
        char_grid.columnconfigure(1, weight=1)

        self._make_toggle_tile(char_grid, 0, 0, "Uppercase", "A–Z", self.upper_var)
        self._make_toggle_tile(char_grid, 0, 1, "Lowercase", "a–z", self.lower_var)
        self._make_toggle_tile(char_grid, 1, 0, "Numbers", "0–9", self.digits_var)
        self._make_toggle_tile(char_grid, 1, 1, "Symbols", "!@#$%^&*", self.symbols_var)

        # Ambiguous Characters Option
        amb_box = tk.Frame(
            self.pw_options_frame,
            bg=self.c_elevated,
            padx=12,
            pady=10,
            highlightthickness=1,
            highlightbackground=self.c_border
        )
        amb_box.pack(fill="x")

        tk.Checkbutton(
            amb_box,
            text="Exclude ambiguous characters (0, O, o, 1, l, I, |)",
            variable=self.exclude_ambiguous_var,
            font=("Segoe UI", 9, "bold"),
            bg=self.c_elevated,
            fg=self.c_text,
            selectcolor=self.c_surface,
            activebackground=self.c_elevated,
            activeforeground=self.c_text,
            bd=0,
            highlightthickness=0,
            cursor="hand2"
        ).pack(anchor="w")

        # --- Passphrase Options Section (Shown when Passphrase Mode is active) ---
        self.pp_options_frame = tk.Frame(cfg_card, bg=self.c_surface)

        tk.Label(
            self.pp_options_frame,
            text="PASSPHRASE WORD COUNT (3 – 8 WORDS)",
            font=("Segoe UI", 9, "bold"),
            bg=self.c_surface,
            fg=self.c_muted
        ).pack(anchor="w", pady=(0, 8))

        wc_row = tk.Frame(self.pp_options_frame, bg=self.c_surface)
        wc_row.pack(fill="x", pady=(0, 14))

        self.wc_slider = ttk.Scale(
            wc_row,
            from_=3,
            to=8,
            orient="horizontal",
            variable=self.word_count_var,
            style="Dark.Horizontal.TScale",
            command=lambda v: self.word_count_var.set(int(float(v)))
        )
        self.wc_slider.pack(side="left", fill="x", expand=True, padx=(0, 12))

        tk.Label(
            wc_row,
            textvariable=self.word_count_var,
            font=("Segoe UI", 12, "bold"),
            bg=self.c_elevated,
            fg=self.c_purple,
            padx=10,
            pady=4
        ).pack(side="right")

        tk.Checkbutton(
            self.pp_options_frame,
            text="Capitalize each word (e.g., Amber-Falcon-Orbit)",
            variable=self.capitalize_words_var,
            font=("Segoe UI", 9, "bold"),
            bg=self.c_surface,
            fg=self.c_text,
            selectcolor=self.c_elevated,
            activebackground=self.c_surface,
            activeforeground=self.c_text,
            bd=0,
            highlightthickness=0,
            cursor="hand2"
        ).pack(anchor="w", pady=(0, 8))

        tk.Checkbutton(
            self.pp_options_frame,
            text="Append a random two-digit number (00–99)",
            variable=self.include_num_word_var,
            font=("Segoe UI", 9, "bold"),
            bg=self.c_surface,
            fg=self.c_text,
            selectcolor=self.c_elevated,
            activebackground=self.c_surface,
            activeforeground=self.c_text,
            bd=0,
            highlightthickness=0,
            cursor="hand2"
        ).pack(anchor="w")

        # Spacer + Primary Generate CTA
        tk.Frame(cfg_card, bg=self.c_surface).pack(fill="both", expand=True)

        self.generate_cta = self._make_button(
            cfg_card,
            text="⚡ Generate & Copy",
            command=lambda: self.generate_secret(auto_copy=True),
            bg=self.c_success,
            hover_bg=self.c_success_h,
            font=("Segoe UI", 12, "bold"),
            padx=16,
            pady=13
        )
        self.generate_cta.pack(fill="x", pady=(16, 0))

    def _make_toggle_tile(self, parent, row, col, title, sample, var):
        tile = tk.Frame(
            parent,
            bg=self.c_elevated,
            padx=12,
            pady=10,
            highlightthickness=1,
            highlightbackground=self.c_border
        )
        tile.grid(row=row, column=col, sticky="nsew", padx=(0, 6) if col == 0 else (6, 0), pady=(0, 8) if row == 0 else 0)

        cb = tk.Checkbutton(
            tile,
            text=title,
            variable=var,
            font=("Segoe UI", 10, "bold"),
            bg=self.c_elevated,
            fg=self.c_text,
            selectcolor=self.c_surface,
            activebackground=self.c_elevated,
            activeforeground=self.c_text,
            bd=0,
            highlightthickness=0,
            cursor="hand2"
        )
        cb.pack(anchor="w")

        tk.Label(
            tile,
            text=sample,
            font=("Consolas", 9),
            bg=self.c_elevated,
            fg=self.c_muted
        ).pack(anchor="w", padx=(22, 0), pady=(2, 0))

    # --- Mode & Input Handlers ---

    def _set_mode(self, passphrase_mode: bool):
        self.passphrase_mode_var.set(passphrase_mode)
        self._sync_mode_ui()
        self.generate_secret(auto_copy=False)

    def _sync_mode_ui(self):
        is_pp = self.passphrase_mode_var.get()
        if is_pp:
            self.btn_mode_pp.config(bg=self.c_purple, fg="#ffffff")
            self.btn_mode_pw.config(bg=self.c_elevated, fg=self.c_muted)
            self.pw_options_frame.pack_forget()
            self.pp_options_frame.pack(fill="x")
        else:
            self.btn_mode_pw.config(bg=self.c_primary, fg="#ffffff")
            self.btn_mode_pp.config(bg=self.c_elevated, fg=self.c_muted)
            self.pp_options_frame.pack_forget()
            self.pw_options_frame.pack(fill="x")

    def _on_slider_change(self, value):
        self.length_var.set(int(float(value)))

    def _on_spin_change(self):
        self._validate_length()

    def _apply_length_preset(self, preset: int):
        self.length_var.set(preset)
        self.generate_secret(auto_copy=True)

    def _validate_length(self) -> int:
        try:
            val = int(self.len_spin.get())
            if val < 8:
                messagebox.showwarning("Minimum Length", "Password length must be at least 8 characters.")
                val = 8
            elif val > 64:
                messagebox.showwarning("Maximum Length", "Password length cannot exceed 64 characters.")
                val = 64
            self.length_var.set(val)
            return val
        except ValueError:
            messagebox.showerror("Invalid Number", "Please enter a valid integer between 8 and 64.")
            self.length_var.set(18)
            return 18

    def _toggle_visibility(self):
        visible = not self.show_secret_var.get()
        self.show_secret_var.set(visible)
        self.secret_entry.config(show="" if visible else "•")
        self.eye_btn.config(text="👁" if visible else "🙈")

    # --- Cryptographic Generation ---

    def generate_secret(self, auto_copy=True):
        if self.passphrase_mode_var.get():
            count = int(self.word_count_var.get())
            words = [secrets.choice(WORD_LIST) for _ in range(count)]
            if self.capitalize_words_var.get():
                words = [w.capitalize() for w in words]
            secret = "-".join(words)
            if self.include_num_word_var.get():
                secret += f"-{secrets.randbelow(100):02d}"
            entropy = count * math.log2(len(WORD_LIST)) + (math.log2(100) if self.include_num_word_var.get() else 0)
            pool_count = 3 if self.include_num_word_var.get() else 2
        else:
            length = self._validate_length()
            ambiguous = set("0O1lIo|")

            raw_pools = []
            if self.upper_var.get():
                raw_pools.append(string.ascii_uppercase)
            if self.lower_var.get():
                raw_pools.append(string.ascii_lowercase)
            if self.digits_var.get():
                raw_pools.append(string.digits)
            if self.symbols_var.get():
                raw_pools.append("!@#$%^&*()-_=+[]{}|;:,.<>?/")

            if len(raw_pools) < 2:
                messagebox.showwarning(
                    "Select At Least 2 Character Types",
                    "Please select at least 2 character types (Uppercase, Lowercase, Numbers, or Symbols)."
                )
                return

            pools = []
            for p in raw_pools:
                filtered = "".join(ch for ch in p if ch not in ambiguous) if self.exclude_ambiguous_var.get() else p
                if not filtered:
                    messagebox.showwarning("Empty Pool", "Too many characters excluded for a selected type.")
                    return
                pools.append(filtered)

            # Guarantee at least one character from each selected character type
            chars = [secrets.choice(pool) for pool in pools]
            combined = "".join(pools)
            chars.extend(secrets.choice(combined) for _ in range(length - len(chars)))

            # Cryptographically secure shuffle
            secrets.SystemRandom().shuffle(chars)
            secret = "".join(chars)
            entropy = length * math.log2(len(combined))
            pool_count = len(pools)

        self.current_secret = secret
        self._render_secret()
        self._update_strength(len(secret), pool_count, entropy)
        self._push_history(secret)

        if auto_copy:
            self.copy_secret(secret, auto=True)

    def _render_secret(self):
        self.secret_entry.config(state="normal")
        self.secret_entry.delete(0, tk.END)
        self.secret_entry.insert(0, self.current_secret)
        self.secret_entry.config(show="" if self.show_secret_var.get() else "•")
        self.secret_entry.config(state="readonly")

    def _update_strength(self, length: int, pool_count: int, entropy: float):
        if length < 10 or pool_count < 2 or entropy < 50:
            label = "Weak"
            color = self.c_danger
            self._fill_ratio = 0.33
        elif length < 14 or pool_count < 3 or entropy < 75:
            label = "Medium"
            color = self.c_warn
            self._fill_ratio = 0.66
        else:
            label = "Strong"
            color = self.c_success
            self._fill_ratio = 1.0

        self._meter_color = color
        self.strength_lbl.config(text=f"Strength: {label}", fg=color)
        self.entropy_lbl.config(text=f"Entropy: {int(entropy)} bits")
        self._redraw_meter()

    def _redraw_meter(self):
        w = self.meter_canvas.winfo_width()
        ratio = getattr(self, "_fill_ratio", 1.0)
        color = getattr(self, "_meter_color", self.c_success)
        self.meter_canvas.coords(self.meter_fill, 0, 0, int(w * ratio), 10)
        self.meter_canvas.itemconfig(self.meter_fill, fill=color)

    # --- Session History & Clipboard ---

    def _push_history(self, secret: str):
        self.history.insert(0, secret)
        self.history = self.history[:5]
        self._refresh_history_ui()

    def _clear_history(self):
        self.history.clear()
        self._refresh_history_ui()

    def _refresh_history_ui(self):
        for child in self.history_container.winfo_children():
            child.destroy()

        if not self.history:
            tk.Label(
                self.history_container,
                text="No generated secrets in this session yet.",
                font=("Segoe UI", 9, "italic"),
                bg=self.c_surface,
                fg=self.c_muted
            ).pack(pady=24)
            return

        masked = self.mask_history_var.get()
        for idx, item in enumerate(self.history, start=1):
            row = tk.Frame(
                self.history_container,
                bg=self.c_elevated,
                padx=10,
                pady=6,
                highlightthickness=1,
                highlightbackground=self.c_border
            )
            row.pack(fill="x", pady=(0, 6))

            tk.Label(
                row,
                text=f"#{idx}",
                font=("Segoe UI", 8, "bold"),
                bg=self.c_elevated,
                fg=self.c_muted,
                width=3,
                anchor="w"
            ).pack(side="left")

            shown_text = "•" * min(len(item), 16) if masked else item
            tk.Label(
                row,
                text=shown_text,
                font=("Consolas", 10),
                bg=self.c_elevated,
                fg=self.c_text,
                anchor="w"
            ).pack(side="left", fill="x", expand=True)

            tk.Button(
                row,
                text="Copy",
                font=("Segoe UI", 8, "bold"),
                bg=self.c_surface,
                fg=self.c_primary,
                activebackground=self.c_primary,
                activeforeground="#ffffff",
                bd=0,
                padx=8,
                pady=2,
                cursor="hand2",
                command=lambda val=item, n=idx: self.copy_secret(val, auto=False, label=f"✓ #{n} copied!")
            ).pack(side="right")

    def copy_secret(self, value: str, auto=False, label=None):
        if not value:
            return
        try:
            pyperclip.copy(value)
            msg = label or ("✓ Auto-copied!" if auto else "✓ Copied!")
            self._flash_status(msg, self.c_success)
        except pyperclip.PyperclipException:
            self.root.clipboard_clear()
            self.root.clipboard_append(value)
            self._flash_status("✓ Copied (Tk clipboard)", self.c_success)

    def clear_clipboard(self):
        try:
            pyperclip.copy("")
        except pyperclip.PyperclipException:
            self.root.clipboard_clear()
        self._flash_status("✓ Clipboard cleared", self.c_warn)

    def _flash_status(self, text: str, color: str):
        if self._status_timer:
            self.root.after_cancel(self._status_timer)
        self.status_badge.config(text=text, fg=color)
        self._status_timer = self.root.after(2400, lambda: self.status_badge.config(text=""))


if __name__ == "__main__":
    root = tk.Tk()
    app = PasswordGeneratorApp(root)
    root.mainloop()