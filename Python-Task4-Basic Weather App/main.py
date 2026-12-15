import tkinter as tk
from tkinter import ttk
import threading
import json
import os
import requests
from PIL import Image, ImageTk
from io import BytesIO
from datetime import datetime, timezone, timedelta
from collections import defaultdict
from config import API_KEY

# -------------------- THEME & PALETTE --------------------
BG = "#090E17"
PANEL = "#111827"
CARD = "#162032"
CARD_ALT = "#1E293B"
CARD_HOVER = "#263449"
BORDER = "#2D3B52"
ACCENT = "#38BDF8"
ACCENT_HOVER = "#7DD3FC"
TEXT = "#F8FAFC"
MUTED = "#94A3B8"
DIM = "#64748B"

GREEN = "#4ADE80"
YELLOW = "#FACC15"
ORANGE = "#FB923C"
RED = "#FB7185"
PURPLE = "#C084FC"

FONT = "Segoe UI"
PREFS_FILE = "weatherwise_prefs.json"

BASE_URL = "https://api.openweathermap.org/data/2.5/"
ICON_URL = "https://openweathermap.org/img/wn/"


class WeatherWise:
    def __init__(self, root):
        self.root = root
        self.root.title("WeatherWise Pro | Live Weather & Air Quality")
        self.root.geometry("1220x920")
        self.root.minsize(960, 720)
        self.root.configure(bg=BG)

        self.prefs = self._load_prefs()
        self.unit = self.prefs.get("unit", "metric")
        self.favorites = self.prefs.get("favorites", ["Mumbai", "Delhi", "London", "Tokyo"])
        self.last_city = self.prefs.get("last_city", "")

        self.current_data = None
        self.forecast_data = None
        self.aqi_data = None
        self.icon_images = {}
        self.photo_refs = []
        self.loading = False

        self._style_ttk()
        self._build_shell()

        self.root.bind("<Return>", lambda _e: self.search_weather())
        self.root.after(200, self._startup_load)

    # -------------------- PERSISTENCE --------------------
    def _load_prefs(self):
        if os.path.exists(PREFS_FILE):
            try:
                with open(PREFS_FILE, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
        return {}

    def _save_prefs(self):
        data = {
            "unit": self.unit,
            "favorites": self.favorites[:8],
            "last_city": self.last_city,
        }
        try:
            with open(PREFS_FILE, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
        except Exception:
            pass

    def _startup_load(self):
        if self.last_city:
            self.city_entry.delete(0, tk.END)
            self.city_entry.insert(0, self.last_city)
            self.city_entry.config(fg=TEXT)
            self.search_weather()
        else:
            self.detect_location()

    # -------------------- UI SHELL --------------------
    def _style_ttk(self):
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure(
            "Weather.Horizontal.TProgressbar",
            troughcolor=PANEL,
            background=ACCENT,
            bordercolor=PANEL,
            lightcolor=ACCENT,
            darkcolor=ACCENT,
        )
        style.configure(
            "Vertical.TScrollbar",
            background=CARD_ALT,
            troughcolor=BG,
            bordercolor=BG,
            arrowcolor=MUTED,
        )

    def _build_shell(self):
        # Top Header
        header = tk.Frame(self.root, bg=BG)
        header.pack(fill="x", padx=30, pady=(20, 10))

        brand = tk.Frame(header, bg=BG)
        brand.pack(side="left")
        tk.Label(brand, text="WEATHER", bg=BG, fg=TEXT, font=(FONT, 24, "bold")).pack(side="left")
        tk.Label(brand, text="WISE", bg=BG, fg=ACCENT, font=(FONT, 24, "bold")).pack(side="left", padx=(4, 0))
        tk.Label(brand, text="PRO", bg=CARD_ALT, fg=ACCENT, font=(FONT, 8, "bold"), padx=6, pady=2).pack(side="left", padx=(8, 0), pady=6)

        tk.Label(
            header,
            text="LIVE TELEMETRY  •  AIR QUALITY  •  5-DAY OUTLOOK",
            bg=BG,
            fg=MUTED,
            font=(FONT, 9, "bold"),
        ).pack(side="right", pady=10)

        # Search & Controls Bar
        search_panel = tk.Frame(self.root, bg=PANEL, highlightthickness=1, highlightbackground=BORDER)
        search_panel.pack(fill="x", padx=30, pady=(0, 8))

        tk.Label(search_panel, text="🔍", bg=PANEL, fg=MUTED, font=(FONT, 12)).pack(side="left", padx=(15, 4))

        self.city_entry = tk.Entry(
            search_panel,
            bg=PANEL,
            fg=DIM,
            insertbackground=TEXT,
            relief="flat",
            font=(FONT, 13),
            width=28,
        )
        self.city_entry.pack(side="left", padx=(4, 10), pady=12, ipady=6)
        self.city_entry.insert(0, "Search city (e.g. Mumbai)")
        self.city_entry.bind("<FocusIn>", self._on_entry_focus_in)
        self.city_entry.bind("<FocusOut>", self._on_entry_focus_out)

        self.search_btn = self._button(search_panel, "Search", self.search_weather, primary=True)
        self.search_btn.pack(side="left", padx=4, pady=8)

        self.location_btn = self._button(search_panel, "⌖  Locate Me", self.detect_location)
        self.location_btn.pack(side="left", padx=4, pady=8)

        self.fav_btn = self._button(search_panel, "☆  Save City", self.toggle_favorite)
        self.fav_btn.pack(side="left", padx=4, pady=8)

        unit_label = "°F  |  °C" if self.unit == "imperial" else "°C  |  °F"
        self.unit_btn = self._button(search_panel, unit_label, self.toggle_unit)
        self.unit_btn.pack(side="right", padx=12, pady=8)

        # Saved Favorites Quick Bar
        self.fav_bar = tk.Frame(self.root, bg=BG)
        self.fav_bar.pack(fill="x", padx=30, pady=(0, 8))
        self._render_favorites_bar()

        # Status Bar
        status_row = tk.Frame(self.root, bg=BG)
        status_row.pack(fill="x", padx=32, pady=(0, 6))
        self.status = tk.Label(status_row, text="Initializing WeatherWise...", bg=BG, fg=MUTED, font=(FONT, 9))
        self.status.pack(side="left")
        self.progress = ttk.Progressbar(
            status_row, mode="indeterminate", length=130, style="Weather.Horizontal.TProgressbar"
        )

        # Scrollable Dashboard
        shell = tk.Frame(self.root, bg=BG)
        shell.pack(fill="both", expand=True, padx=30, pady=(0, 8))

        self.canvas = tk.Canvas(shell, bg=BG, highlightthickness=0, bd=0)
        self.scrollbar = ttk.Scrollbar(shell, orient="vertical", command=self.canvas.yview)
        self.dashboard = tk.Frame(self.canvas, bg=BG)

        self.dashboard_window = self.canvas.create_window((0, 0), window=self.dashboard, anchor="nw")
        self.dashboard.bind("<Configure>", lambda _e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(self.dashboard_window, width=e.width))
        self.canvas.configure(yscrollcommand=self.scrollbar.set)

        self.canvas.pack(side="left", fill="both", expand=True)
        self.scrollbar.pack(side="right", fill="y")

        self.canvas.bind_all("<MouseWheel>", self._mousewheel)
        self.canvas.bind_all("<Button-4>", lambda _e: self.canvas.yview_scroll(-3, "units"))
        self.canvas.bind_all("<Button-5>", lambda _e: self.canvas.yview_scroll(3, "units"))

        self._build_dashboard()

        footer = tk.Label(
            self.root,
            text="POWERED BY OPENWEATHERMAP API  •  WEATHERWISE PRO",
            bg=BG,
            fg=DIM,
            font=(FONT, 8, "bold"),
        )
        footer.pack(pady=(0, 8))

    def _build_dashboard(self):
        # 1. HERO CARD (Split into Left Weather Summary, Center Sun/Stats, Right Icon)
        self.hero = tk.Frame(self.dashboard, bg=CARD, padx=26, pady=20, highlightthickness=1, highlightbackground=BORDER)
        self.hero.pack(fill="x", pady=(4, 12))

        hero_left = tk.Frame(self.hero, bg=CARD)
        hero_left.pack(side="left", fill="both", expand=True)

        title_row = tk.Frame(hero_left, bg=CARD)
        title_row.pack(anchor="w")
        self.city_label = tk.Label(title_row, text="Welcome to WeatherWise", bg=CARD, fg=TEXT, font=(FONT, 22, "bold"))
        self.city_label.pack(side="left")

        self.coords_label = tk.Label(title_row, text="", bg=CARD, fg=DIM, font=(FONT, 9))
        self.coords_label.pack(side="left", padx=(10, 0), pady=(6, 0))

        self.date_label = tk.Label(hero_left, text=datetime.now().strftime("%A, %d %B %Y"), bg=CARD, fg=MUTED, font=(FONT, 10))
        self.date_label.pack(anchor="w", pady=(3, 12))

        temp_row = tk.Frame(hero_left, bg=CARD)
        temp_row.pack(anchor="w")

        self.temp_label = tk.Label(temp_row, text="--°", bg=CARD, fg=TEXT, font=(FONT, 50, "bold"))
        self.temp_label.pack(side="left")

        cond_stack = tk.Frame(temp_row, bg=CARD)
        cond_stack.pack(side="left", padx=(18, 0), pady=(8, 0))

        self.condition_label = tk.Label(cond_stack, text="Ready to Search", bg=CARD, fg=ACCENT, font=(FONT, 15, "bold"))
        self.condition_label.pack(anchor="w")

        self.feels_label = tk.Label(cond_stack, text="Feels like --  •  H: --  L: --", bg=CARD, fg=MUTED, font=(FONT, 10))
        self.feels_label.pack(anchor="w", pady=(2, 0))

        # Center Sun & Atmosphere Strip inside Hero
        hero_mid = tk.Frame(self.hero, bg=CARD_ALT, padx=18, pady=14, highlightthickness=1, highlightbackground=BORDER)
        hero_mid.pack(side="left", padx=20, fill="y")

        self.sunrise_label = self._kv_row(hero_mid, "🌅  SUNRISE", "--:--")
        self.sunset_label = self._kv_row(hero_mid, "🌇  SUNSET", "--:--")
        self.clouds_label = self._kv_row(hero_mid, "☁  CLOUD COVER", "--%")
        self.pop_label = self._kv_row(hero_mid, "🌧  RAIN CHANCE", "--%")

        # Right Weather Artwork
        hero_right = tk.Frame(self.hero, bg=CARD)
        hero_right.pack(side="right", padx=(10, 15))
        self.hero_icon = tk.Label(hero_right, text="☀", bg=CARD, fg=ACCENT, font=(FONT, 64))
        self.hero_icon.pack()
        self.hero_badge = tk.Label(hero_right, text="LIVE TELEMETRY", bg=CARD, fg=MUTED, font=(FONT, 8, "bold"))
        self.hero_badge.pack()

        # 2. FIVE METRIC TILES (Including Live Air Quality Index!)
        self.metrics = tk.Frame(self.dashboard, bg=BG)
        self.metrics.pack(fill="x", pady=(0, 14))
        self.metric_values = {}
        self.metric_hints = {}

        metric_specs = [
            ("AIR QUALITY", "🍃", "--", "PM2.5: -- µg/m³"),
            ("HUMIDITY", "💧", "--", "Relative moisture"),
            ("WIND", "🧭", "--", "Direction: --"),
            ("PRESSURE", "◉", "--", "Sea level hPa"),
            ("VISIBILITY", "👁", "--", "Viewing distance"),
        ]
        for idx, (title, symbol, initial, hint) in enumerate(metric_specs):
            tile = tk.Frame(
                self.metrics, bg=CARD_ALT, padx=14, pady=12, highlightthickness=1, highlightbackground=BORDER
            )
            padx = (0, 5) if idx == 0 else ((5, 0) if idx == len(metric_specs) - 1 else 5)
            tile.pack(side="left", fill="both", expand=True, padx=padx)

            top = tk.Frame(tile, bg=CARD_ALT)
            top.pack(fill="x")
            tk.Label(top, text=symbol, bg=CARD_ALT, fg=ACCENT, font=(FONT, 15)).pack(side="left")
            tk.Label(top, text=title, bg=CARD_ALT, fg=MUTED, font=(FONT, 8, "bold")).pack(side="left", padx=(6, 0))

            val = tk.Label(tile, text=initial, bg=CARD_ALT, fg=TEXT, font=(FONT, 16, "bold"))
            val.pack(anchor="w", pady=(6, 2))

            sub = tk.Label(tile, text=hint, bg=CARD_ALT, fg=DIM, font=(FONT, 8))
            sub.pack(anchor="w")

            self.metric_values[title] = val
            self.metric_hints[title] = sub

        # 3. HOURLY / 3-HOUR OUTLOOK (6 Intervals = 18 Hours)
        self._section_heading("UPCOMING 18-HOUR OUTLOOK", "3-hour intervals with precipitation probability")
        self.hourly_frame = tk.Frame(self.dashboard, bg=BG)
        self.hourly_frame.pack(fill="x", pady=(0, 14))

        # 4. 5-DAY FORECAST
        self._section_heading("5-DAY EXTENDED FORECAST", "Daily highs, lows, and peak precipitation risk")
        self.daily_frame = tk.Frame(self.dashboard, bg=BG)
        self.daily_frame.pack(fill="x", pady=(0, 15))

    def _kv_row(self, parent, key, val):
        row = tk.Frame(parent, bg=CARD_ALT)
        row.pack(fill="x", pady=3)
        tk.Label(row, text=key, bg=CARD_ALT, fg=MUTED, font=(FONT, 8, "bold"), width=15, anchor="w").pack(side="left")
        lbl = tk.Label(row, text=val, bg=CARD_ALT, fg=TEXT, font=(FONT, 9, "bold"), anchor="e")
        lbl.pack(side="right", padx=(12, 0))
        return lbl

    def _section_heading(self, title, subtitle):
        row = tk.Frame(self.dashboard, bg=BG)
        row.pack(fill="x", pady=(4, 8))
        tk.Label(row, text=title, bg=BG, fg=TEXT, font=(FONT, 12, "bold")).pack(side="left")
        tk.Label(row, text=subtitle, bg=BG, fg=DIM, font=(FONT, 8)).pack(side="right", pady=2)

    def _button(self, parent, text, command, primary=False):
        bg = ACCENT if primary else CARD_ALT
        hover_bg = ACCENT_HOVER if primary else CARD_HOVER
        fg = "#071321" if primary else TEXT

        btn = tk.Button(
            parent,
            text=text,
            command=command,
            bg=bg,
            fg=fg,
            activebackground=hover_bg,
            activeforeground=fg,
            relief="flat",
            bd=0,
            cursor="hand2",
            padx=14,
            pady=8,
            font=(FONT, 9, "bold"),
        )
        btn.bind("<Enter>", lambda _e: btn.config(bg=hover_bg) if btn["state"] == "normal" else None)
        btn.bind("<Leave>", lambda _e: btn.config(bg=bg) if btn["state"] == "normal" else None)
        return btn

    # -------------------- FAVORITES BAR --------------------
    def _render_favorites_bar(self):
        for w in self.fav_bar.winfo_children():
            w.destroy()

        tk.Label(self.fav_bar, text="PINNED CITIES:", bg=BG, fg=DIM, font=(FONT, 8, "bold")).pack(side="left", padx=(2, 8))

        for city in self.favorites:
            pill = tk.Button(
                self.fav_bar,
                text=city,
                bg=CARD,
                fg=MUTED,
                activebackground=CARD_HOVER,
                activeforeground=TEXT,
                relief="flat",
                bd=0,
                cursor="hand2",
                padx=10,
                pady=3,
                font=(FONT, 8, "bold"),
                command=lambda c=city: self._quick_search(c),
            )
            pill.pack(side="left", padx=3)
            pill.bind("<Enter>", lambda _e, b=pill: b.config(bg=CARD_HOVER, fg=TEXT))
            pill.bind("<Leave>", lambda _e, b=pill: b.config(bg=CARD, fg=MUTED))

    def _quick_search(self, city):
        self.city_entry.delete(0, tk.END)
        self.city_entry.insert(0, city)
        self.city_entry.config(fg=TEXT)
        self.search_weather()

    def toggle_favorite(self):
        if not self.current_data:
            return
        city = self.current_data["name"]
        if city in self.favorites:
            self.favorites.remove(city)
            self._set_status(f"Removed {city} from pinned cities.", MUTED)
        else:
            self.favorites.insert(0, city)
            self._set_status(f"Pinned {city} to quick-access bar.", GREEN)
        self._save_prefs()
        self._update_fav_button()
        self._render_favorites_bar()

    def _update_fav_button(self):
        if self.current_data and self.current_data["name"] in self.favorites:
            self.fav_btn.config(text="★  Pinned", fg=YELLOW)
        else:
            self.fav_btn.config(text="☆  Save City", fg=TEXT)

    # -------------------- INPUT / STATUS --------------------
    def _on_entry_focus_in(self, _e=None):
        if self.city_entry.get() == "Search city (e.g. Mumbai)":
            self.city_entry.delete(0, tk.END)
            self.city_entry.config(fg=TEXT)

    def _on_entry_focus_out(self, _e=None):
        if not self.city_entry.get().strip():
            self.city_entry.insert(0, "Search city (e.g. Mumbai)")
            self.city_entry.config(fg=DIM)

    def _mousewheel(self, event):
        if event.delta:
            self.canvas.yview_scroll(int(-event.delta / 120), "units")

    def _set_status(self, message, color=MUTED):
        self.status.config(text=message, fg=color)

    def _start_loading(self, message):
        self.loading = True
        self.search_btn.config(state="disabled", text="Loading...")
        self.location_btn.config(state="disabled")
        self.progress.pack(side="right")
        self.progress.start(10)
        self._set_status(message, ACCENT)

    def _stop_loading(self):
        self.loading = False
        self.progress.stop()
        self.progress.pack_forget()
        self.search_btn.config(state="normal", text="Search")
        self.location_btn.config(state="normal")

    # -------------------- DATA FETCHING --------------------
    def search_weather(self):
        city = self.city_entry.get().strip()
        if not city or city == "Search city (e.g. Mumbai)":
            self._set_status("Please enter a city name before searching.", RED)
            self.city_entry.focus_set()
            return
        if self.loading:
            return
        self._start_loading(f"Fetching weather, forecast & air quality for {city}...")
        threading.Thread(target=self._fetch_weather, args=(city,), daemon=True).start()

    def _fetch_weather(self, city):
        try:
            params = {"q": city, "appid": API_KEY, "units": "metric"}
            curr_res = requests.get(BASE_URL + "weather", params=params, timeout=15)
            self._check_api_response(curr_res)

            fore_res = requests.get(BASE_URL + "forecast", params=params, timeout=15)
            self._check_api_response(fore_res)

            current = curr_res.json()
            forecast = fore_res.json()

            # Fetch Air Quality using coordinates from current weather
            aqi = None
            try:
                lat, lon = current["coord"]["lat"], current["coord"]["lon"]
                aqi_res = requests.get(
                    BASE_URL + "air_pollution",
                    params={"lat": lat, "lon": lon, "appid": API_KEY},
                    timeout=10,
                )
                if aqi_res.ok:
                    aqi = aqi_res.json()
            except Exception:
                pass

            # Download weather icons
            icon_codes = {current["weather"][0]["icon"]}
            for item in forecast["list"]:
                icon_codes.add(item["weather"][0]["icon"])

            icon_images = {}
            for code in icon_codes:
                try:
                    r = requests.get(f"{ICON_URL}{code}@2x.png", timeout=8)
                    r.raise_for_status()
                    icon_images[code] = Image.open(BytesIO(r.content)).convert("RGBA")
                except Exception:
                    pass

            self.root.after(0, lambda: self._render_weather(current, forecast, aqi, icon_images))
        except requests.exceptions.Timeout:
            self.root.after(0, lambda: self._show_error("Request timed out. Please retry."))
        except requests.exceptions.ConnectionError:
            self.root.after(0, lambda: self._show_error("No internet connection detected."))
        except Exception as exc:
            msg = str(exc)
            self.root.after(0, lambda m=msg: self._show_error(m))

    @staticmethod
    def _check_api_response(response):
        if response.status_code == 401:
            raise RuntimeError("Invalid OpenWeatherMap API key. Check config.py.")
        if response.status_code == 404:
            raise RuntimeError("City not found. Verify spelling and try again.")
        if response.status_code == 429:
            raise RuntimeError("API rate limit exceeded. Wait a moment and retry.")
        response.raise_for_status()

    def _show_error(self, message):
        self._stop_loading()
        self._set_status(message, RED)

    # -------------------- RENDERING --------------------
    def _render_weather(self, current, forecast, aqi, icon_images):
        self.current_data = current
        self.forecast_data = forecast
        self.aqi_data = aqi
        self.icon_images = icon_images

        self.last_city = current["name"]
        self._save_prefs()
        self._update_fav_button()
        self._render_saved_data()

        self._stop_loading()
        self._set_status(
            f"Updated {current['name']}, {current['sys'].get('country', '')} at {datetime.now().strftime('%I:%M %p')}.",
            GREEN,
        )

    def _to_display_temp(self, celsius):
        return celsius if self.unit == "metric" else (celsius * 9 / 5) + 32

    def _temp_text(self, celsius, digits=1):
        symbol = "°C" if self.unit == "metric" else "°F"
        return f"{self._to_display_temp(celsius):.{digits}f}{symbol}"

    @staticmethod
    def _wind_direction(deg):
        dirs = ["N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE", "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"]
        return dirs[int((deg + 11.25) / 22.5) % 16]

    @staticmethod
    def _format_city_time(unix_ts, tz_offset):
        tz = timezone(timedelta(seconds=tz_offset))
        return datetime.fromtimestamp(unix_ts, tz=tz).strftime("%I:%M %p")

    def _render_saved_data(self):
        if not self.current_data or not self.forecast_data:
            return

        # Clear old image references to prevent memory bloat
        self.photo_refs.clear()

        current = self.current_data
        main = current["main"]
        weather = current["weather"][0]
        tz_offset = current.get("timezone", 0)

        # Header & Hero
        self.city_label.config(text=f"{current['name']}, {current['sys'].get('country', '')}")
        coord = current.get("coord", {})
        self.coords_label.config(text=f"({coord.get('lat', 0):.2f}°, {coord.get('lon', 0):.2f}°)")

        city_now = datetime.now(timezone(timedelta(seconds=tz_offset)))
        self.date_label.config(text=city_now.strftime("%A, %d %B %Y  •  Local Time %I:%M %p"))

        self.temp_label.config(text=self._temp_text(main["temp"]))
        self.condition_label.config(text=weather["description"].title())

        high_t = self._temp_text(main.get("temp_max", main["temp"]), 0)
        low_t = self._temp_text(main.get("temp_min", main["temp"]), 0)
        self.feels_label.config(text=f"Feels like {self._temp_text(main['feels_like'])}   •   H: {high_t}  L: {low_t}")

        # Sun & Atmosphere Card
        sys_info = current.get("sys", {})
        if "sunrise" in sys_info and "sunset" in sys_info:
            self.sunrise_label.config(text=self._format_city_time(sys_info["sunrise"], tz_offset))
            self.sunset_label.config(text=self._format_city_time(sys_info["sunset"], tz_offset))

        self.clouds_label.config(text=f"{current.get('clouds', {}).get('all', 0)}%")
        next_pop = int(round(self.forecast_data["list"][0].get("pop", 0) * 100))
        self.pop_label.config(text=f"{next_pop}%")

        # AQI Metric
        if self.aqi_data and self.aqi_data.get("list"):
            aqi_item = self.aqi_data["list"][0]
            aqi_idx = aqi_item["main"]["aqi"]
            pm25 = aqi_item["components"].get("pm2_5", 0)
            aqi_map = {
                1: ("1 • Good", GREEN),
                2: ("2 • Fair", ACCENT),
                3: ("3 • Moderate", YELLOW),
                4: ("4 • Poor", ORANGE),
                5: ("5 • Very Poor", RED),
            }
            label_txt, color = aqi_map.get(aqi_idx, ("N/A", TEXT))
            self.metric_values["AIR QUALITY"].config(text=label_txt, fg=color)
            self.metric_hints["AIR QUALITY"].config(text=f"PM2.5: {pm25:.1f} µg/m³")
        else:
            self.metric_values["AIR QUALITY"].config(text="N/A", fg=TEXT)
            self.metric_hints["AIR QUALITY"].config(text="Unavailable")

        # Other Metric Tiles
        self.metric_values["HUMIDITY"].config(text=f"{main.get('humidity', '--')}%")

        wind_spd = current.get("wind", {}).get("speed", 0)
        wind_deg = current.get("wind", {}).get("deg", 0)
        wind_disp = wind_spd if self.unit == "metric" else wind_spd * 2.23694
        wind_unit = "m/s" if self.unit == "metric" else "mph"
        self.metric_values["WIND"].config(text=f"{wind_disp:.1f} {wind_unit}")
        self.metric_hints["WIND"].config(text=f"Direction: {self._wind_direction(wind_deg)} ({wind_deg}°)")

        self.metric_values["PRESSURE"].config(text=f"{main.get('pressure', '--')} hPa")

        vis = current.get("visibility")
        self.metric_values["VISIBILITY"].config(text=f"{vis / 1000:.1f} km" if vis is not None else "N/A")

        self._set_icon(self.hero_icon, weather["icon"], 110)
        self._render_hourly()
        self._render_daily()

    def _set_icon(self, label, code, size):
        source = self.icon_images.get(code)
        if source is None:
            label.config(image="", text="☁", fg=ACCENT, font=(FONT, 38))
            label.image = None
            return
        image = source.copy()
        image.thumbnail((size, size), Image.Resampling.LANCZOS)
        photo = ImageTk.PhotoImage(image)
        label.config(image=photo, text="")
        label.image = photo
        self.photo_refs.append(photo)

    # -------------------- FORECAST GRIDS --------------------
    def _clear_frame(self, frame):
        for child in frame.winfo_children():
            child.destroy()

    def _render_hourly(self):
        self._clear_frame(self.hourly_frame)
        items = self.forecast_data["list"][:6]  # Next 18 hours (6 x 3hr)
        for idx, item in enumerate(items):
            card = tk.Frame(
                self.hourly_frame, bg=CARD_ALT, padx=10, pady=12, highlightthickness=1, highlightbackground=BORDER
            )
            padx = (0, 5) if idx == 0 else ((5, 0) if idx == len(items) - 1 else 5)
            card.pack(side="left", fill="both", expand=True, padx=padx)

            forecast_time = datetime.fromisoformat(item["dt_txt"])
            tk.Label(card, text=forecast_time.strftime("%a %I %p"), bg=CARD_ALT, fg=MUTED, font=(FONT, 8, "bold")).pack()

            icon = tk.Label(card, bg=CARD_ALT)
            icon.pack(pady=3)
            self._set_icon(icon, item["weather"][0]["icon"], 50)

            tk.Label(
                card, text=self._temp_text(item["main"]["temp"]), bg=CARD_ALT, fg=TEXT, font=(FONT, 14, "bold")
            ).pack()

            pop = int(round(item.get("pop", 0) * 100))
            pop_color = ACCENT if pop >= 30 else DIM
            tk.Label(card, text=f"💧 {pop}%", bg=CARD_ALT, fg=pop_color, font=(FONT, 8, "bold")).pack(pady=(3, 0))

    def _render_daily(self):
        self._clear_frame(self.daily_frame)
        grouped = defaultdict(list)
        for item in self.forecast_data["list"]:
            grouped[item["dt_txt"][:10]].append(item)

        today_str = datetime.now().strftime("%Y-%m-%d")
        future_dates = sorted(d for d in grouped if d > today_str)[:5]

        for idx, day in enumerate(future_dates):
            entries = grouped[day]
            temps = [x["main"]["temp"] for x in entries]
            max_pop = int(round(max(x.get("pop", 0) for x in entries) * 100))
            chosen = min(entries, key=lambda x: abs(datetime.fromisoformat(x["dt_txt"]).hour - 12))

            card = tk.Frame(
                self.daily_frame, bg=CARD_ALT, padx=12, pady=12, highlightthickness=1, highlightbackground=BORDER
            )
            padx = (0, 5) if idx == 0 else ((5, 0) if idx == len(future_dates) - 1 else 5)
            card.pack(side="left", fill="both", expand=True, padx=padx)

            dt_obj = datetime.strptime(day, "%Y-%m-%d")
            tk.Label(card, text=dt_obj.strftime("%A").upper(), bg=CARD_ALT, fg=ACCENT, font=(FONT, 9, "bold")).pack()
            tk.Label(card, text=dt_obj.strftime("%d %b"), bg=CARD_ALT, fg=DIM, font=(FONT, 8)).pack()

            icon = tk.Label(card, bg=CARD_ALT)
            icon.pack(pady=4)
            self._set_icon(icon, chosen["weather"][0]["icon"], 54)

            temp_row = tk.Frame(card, bg=CARD_ALT)
            temp_row.pack()
            tk.Label(
                temp_row, text=f"{self._temp_text(max(temps), 0)}", bg=CARD_ALT, fg=TEXT, font=(FONT, 13, "bold")
            ).pack(side="left")
            tk.Label(
                temp_row, text=f" / {self._temp_text(min(temps), 0)}", bg=CARD_ALT, fg=MUTED, font=(FONT, 10)
            ).pack(side="left")

            tk.Label(
                card, text=chosen["weather"][0]["description"].title(), bg=CARD_ALT, fg=MUTED, font=(FONT, 8)
            ).pack(pady=(4, 2))
            tk.Label(
                card,
                text=f"Rain: {max_pop}%",
                bg=CARD_ALT,
                fg=ACCENT if max_pop >= 30 else DIM,
                font=(FONT, 8, "bold"),
            ).pack()

    # -------------------- UNIT SWITCH --------------------
    def toggle_unit(self):
        self.unit = "imperial" if self.unit == "metric" else "metric"
        self.unit_btn.config(text="°F  |  °C" if self.unit == "imperial" else "°C  |  °F")
        self._save_prefs()
        if self.current_data and self.forecast_data:
            self._render_saved_data()

    # -------------------- IP LOCATION --------------------
    def detect_location(self):
        if self.loading:
            return
        self._start_loading("Detecting your city via IP geolocation...")
        threading.Thread(target=self._fetch_location, daemon=True).start()

    def _fetch_location(self):
        providers = [
            ("https://ipapi.co/json/", "city"),
            ("https://ipinfo.io/json", "city"),
        ]
        for url, city_field in providers:
            try:
                response = requests.get(url, headers={"User-Agent": "WeatherWisePro/2.0"}, timeout=10)
                response.raise_for_status()
                city = response.json().get(city_field)
                if city:
                    self.root.after(0, lambda value=city: self._location_found(value))
                    return
            except Exception:
                pass

        self.root.after(0, lambda: self._show_error("Could not auto-detect city. Please search manually."))

    def _location_found(self, city):
        self.city_entry.delete(0, tk.END)
        self.city_entry.insert(0, city)
        self.city_entry.config(fg=TEXT)
        self._stop_loading()
        self.search_weather()


if __name__ == "__main__":
    root = tk.Tk()
    app = WeatherWise(root)
    root.mainloop()