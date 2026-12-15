import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import sqlite3
import csv
import math
from datetime import datetime
from contextlib import closing

from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg


# ==========================================================
# 1. APPLICATION CONFIGURATION
# ==========================================================

DB_NAME = "bmi_history.db"

BG = "#101827"
SIDEBAR = "#172438"
CARD = "#1E2D42"
INPUT_BG = "#263950"

ACCENT = "#20C9A6"
TEXT = "#F1F5F9"
MUTED = "#A3B2C5"

GREEN = "#34D399"
ORANGE = "#FBBF24"
RED = "#F87171"
BLUE = "#60A5FA"

FONT = "Segoe UI"


# ==========================================================
# 2. DATABASE FUNCTIONS
# ==========================================================

def connect_db():
    return sqlite3.connect(DB_NAME, timeout=10)


def create_table():
    with closing(connect_db()) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS bmi_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                weight REAL NOT NULL,
                height REAL NOT NULL,
                bmi REAL NOT NULL,
                category TEXT NOT NULL,
                date TEXT NOT NULL
            )
        """)
        conn.commit()


def save_record(name, weight, height, bmi, category):
    with closing(connect_db()) as conn:
        conn.execute("""
            INSERT INTO bmi_records
            (name, weight, height, bmi, category, date)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            name,
            weight,
            height,
            bmi,
            category,
            datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        ))
        conn.commit()


def get_records(name=None):
    with closing(connect_db()) as conn:
        if name:
            return conn.execute("""
                SELECT id, name, weight, height, bmi, category, date
                FROM bmi_records
                WHERE name = ? COLLATE NOCASE
                ORDER BY id DESC
            """, (name,)).fetchall()

        return conn.execute("""
            SELECT id, name, weight, height, bmi, category, date
            FROM bmi_records
            ORDER BY id DESC
        """).fetchall()


# ==========================================================
# 3. BMI CALCULATION
# ==========================================================

def calculate_bmi(weight, height):
    bmi = weight / (height ** 2)

    if bmi < 18.5:
        return bmi, "Underweight", ORANGE
    elif bmi < 25:
        return bmi, "Normal", GREEN
    elif bmi < 30:
        return bmi, "Overweight", ORANGE
    else:
        return bmi, "Obese", RED


# ==========================================================
# 4. MAIN APPLICATION CLASS
# ==========================================================

class VitalTrack:

    def __init__(self, root):
        self.root = root

        self.root.title("VitalTrack | BMI Health Dashboard")
        self.root.geometry("1200x850")
        self.root.minsize(1000, 700)
        self.root.configure(bg=BG)

        self.setup_styles()
        self.build_layout()

        self.refresh_dashboard()
        self.load_history()

    # ======================================================
    # 5. STYLES
    # ======================================================

    def setup_styles(self):
        style = ttk.Style()
        style.theme_use("clam")

        style.configure(
            "Treeview",
            background=CARD,
            foreground=TEXT,
            fieldbackground=CARD,
            rowheight=35,
            font=(FONT, 10),
            borderwidth=0
        )

        style.configure(
            "Treeview.Heading",
            background=SIDEBAR,
            foreground=ACCENT,
            font=(FONT, 10, "bold"),
            relief="flat"
        )

        style.map(
            "Treeview",
            background=[("selected", "#285D68")],
            foreground=[("selected", "white")]
        )

        style.configure(
            "TNotebook",
            background=BG,
            borderwidth=0
        )

        style.configure(
            "TNotebook.Tab",
            background=SIDEBAR,
            foreground=TEXT,
            padding=(18, 10),
            font=(FONT, 10, "bold")
        )

        style.map(
            "TNotebook.Tab",
            background=[("selected", ACCENT)],
            foreground=[("selected", BG)]
        )

    # ======================================================
    # 6. REUSABLE COMPONENTS
    # ======================================================

    def create_card(self, parent, title):
        card = tk.Frame(
            parent,
            bg=CARD,
            highlightbackground="#30435A",
            highlightthickness=1
        )

        tk.Label(
            card,
            text=title,
            font=(FONT, 11, "bold"),
            bg=CARD,
            fg=MUTED
        ).pack(anchor="w", padx=18, pady=(15, 8))

        return card

    def create_button(
        self, parent, text, command,
        color=ACCENT, fg=BG
    ):
        return tk.Button(
            parent,
            text=text,
            command=command,
            bg=color,
            fg=fg,
            activebackground=color,
            activeforeground=fg,
            font=(FONT, 11, "bold"),
            relief="flat",
            cursor="hand2",
            padx=12,
            pady=7,
            borderwidth=0
        )

    def create_entry(self, parent, label, variable):
        frame = tk.Frame(parent, bg=CARD)

        tk.Label(
            frame,
            text=label,
            font=(FONT, 10, "bold"),
            bg=CARD,
            fg=MUTED
        ).pack(anchor="w", pady=(2, 3))

        entry = tk.Entry(
            frame,
            textvariable=variable,
            font=(FONT, 12),
            bg=INPUT_BG,
            fg=TEXT,
            insertbackground=TEXT,
            relief="flat",
            highlightthickness=1,
            highlightbackground="#40546B",
            highlightcolor=ACCENT
        )

        entry.pack(fill="x", ipady=8, expand=True)

        return frame, entry

    # ======================================================
    # 7. MAIN WINDOW LAYOUT
    # ======================================================

    def build_layout(self):
        main = tk.Frame(self.root, bg=BG)
        main.pack(fill="both", expand=True)

        # SIDEBAR

        sidebar = tk.Frame(
            main,
            bg=SIDEBAR,
            width=210
        )

        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        tk.Label(
            sidebar,
            text="✚ VitalTrack",
            font=(FONT, 21, "bold"),
            bg=SIDEBAR,
            fg=ACCENT
        ).pack(anchor="w", padx=20, pady=(30, 8))

        tk.Label(
            sidebar,
            text="YOUR HEALTH COMPANION",
            font=(FONT, 8, "bold"),
            bg=SIDEBAR,
            fg=MUTED
        ).pack(anchor="w", padx=21, pady=(0, 35))

        self.dashboard_btn = self.create_button(
            sidebar,
            "▦  Dashboard",
            lambda: self.navigate("Dashboard")
        )
        self.dashboard_btn.pack(fill="x", padx=14, pady=5)

        self.history_btn = self.create_button(
            sidebar,
            "▤  BMI History",
            lambda: self.navigate("History"),
            INPUT_BG,
            TEXT
        )
        self.history_btn.pack(fill="x", padx=14, pady=5)

        self.analytics_btn = self.create_button(
            sidebar,
            "◉  Analytics",
            lambda: self.navigate("Analytics"),
            INPUT_BG,
            TEXT
        )
        self.analytics_btn.pack(fill="x", padx=14, pady=5)

        tk.Frame(
            sidebar,
            bg="#30435A",
            height=1
        ).pack(fill="x", padx=18, pady=25)

        tk.Label(
            sidebar,
            text="ABOUT",
            font=(FONT, 9, "bold"),
            bg=SIDEBAR,
            fg=MUTED
        ).pack(anchor="w", padx=22)

        tk.Label(
            sidebar,
            text="Track your BMI.\nUnderstand your progress.\nStay informed.",
            justify="left",
            font=(FONT, 10),
            bg=SIDEBAR,
            fg=MUTED
        ).pack(anchor="w", padx=22, pady=12)

        self.create_button(
            sidebar,
            "Exit Application",
            self.confirm_exit,
            "#7F3440",
            "white"
        ).pack(side="bottom", fill="x", padx=14, pady=20)

        # MAIN CONTENT

        content = tk.Frame(main, bg=BG)
        content.pack(side="left", fill="both", expand=True)

        header = tk.Frame(content, bg=BG)
        header.pack(fill="x", padx=25, pady=(20, 12))

        tk.Label(
            header,
            text="Health Overview",
            font=(FONT, 23, "bold"),
            bg=BG,
            fg=TEXT
        ).pack(side="left")

        tk.Label(
            header,
            text=datetime.now().strftime("%d %B %Y"),
            font=(FONT, 10),
            bg=BG,
            fg=MUTED
        ).pack(side="right", pady=10)

        self.tabs = ttk.Notebook(content)
        self.tabs.pack(
            fill="both",
            expand=True,
            padx=22,
            pady=10
        )

        self.dashboard_tab = tk.Frame(self.tabs, bg=BG)
        self.history_tab = tk.Frame(self.tabs, bg=BG)
        self.analytics_tab = tk.Frame(self.tabs, bg=BG)

        self.tabs.add(self.dashboard_tab, text="Dashboard")
        self.tabs.add(self.history_tab, text="History")
        self.tabs.add(self.analytics_tab, text="Analytics")

        self.build_dashboard()
        self.build_history()
        self.build_analytics()

        self.tabs.bind(
            "<<NotebookTabChanged>>",
            self.update_navigation
        )

    def navigate(self, tab_name):
        tab_map = {
            "Dashboard": self.dashboard_tab,
            "History": self.history_tab,
            "Analytics": self.analytics_tab
        }

        self.tabs.select(tab_map[tab_name])
        self.update_navigation()

    def update_navigation(self, event=None):
        selected = self.tabs.tab(
            self.tabs.select(), "text"
        )

        buttons = {
            "Dashboard": self.dashboard_btn,
            "History": self.history_btn,
            "Analytics": self.analytics_btn
        }

        for name, button in buttons.items():
            if name == selected:
                button.config(bg=ACCENT, fg=BG)
            else:
                button.config(bg=INPUT_BG, fg=TEXT)

    # ======================================================
    # 8. DASHBOARD
    # ======================================================

    def build_dashboard(self):
        tab = self.dashboard_tab

        # STATISTICS

        stats = tk.Frame(tab, bg=BG)
        stats.pack(fill="x", padx=12, pady=(6, 4))

        self.total_value = self.create_stat(
            stats, "TOTAL RECORDS", "0"
        )
        self.latest_value = self.create_stat(
            stats, "LATEST BMI", "--"
        )
        self.average_value = self.create_stat(
            stats, "AVERAGE BMI", "--"
        )

        # INPUT AND RESULT PANELS

        body = tk.Frame(tab, bg=BG)
        body.pack(
            fill="both",
            expand=True,
            padx=12,
            pady=5
        )

        body.grid_columnconfigure(0, weight=1)
        body.grid_columnconfigure(1, weight=1)
        body.grid_rowconfigure(0, weight=1)

        left = self.create_card(body, "PERSONAL INFORMATION")
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 7))

        right = self.create_card(body, "BMI RESULT")
        right.grid(row=0, column=1, sticky="nsew", padx=(7, 0))

        # INPUT VARIABLES

        self.name_var = tk.StringVar()
        self.weight_var = tk.StringVar()
        self.height_var = tk.StringVar()

        # ACTION BUTTONS ARE PINNED TO THE BOTTOM
        # OF THE INPUT PANEL TO KEEP THEM VISIBLE.

        self.create_button(
            left,
            "✓  CALCULATE BMI",
            self.calculate,
            ACCENT,
            BG
        ).pack(
            side="bottom",
            fill="x",
            padx=18,
            pady=(5, 12)
        )

        self.create_button(
            left,
            "↻  CLEAR FIELDS",
            self.clear_fields,
            INPUT_BG,
            TEXT
        ).pack(
            side="bottom",
            fill="x",
            padx=18,
            pady=(4, 5)
        )

        # INPUT FIELDS

        for label, variable in [
            ("Full Name", self.name_var),
            ("Weight (kg)", self.weight_var),
            ("Height (m)", self.height_var)
        ]:
            frame, entry = self.create_entry(
                left, label, variable
            )
            frame.pack(fill="x", padx=18, pady=2)

        tk.Label(
            left,
            text="Example: Weight 70 kg | Height 1.70 m",
            font=(FONT, 9),
            bg=CARD,
            fg=MUTED
        ).pack(anchor="w", padx=18, pady=(3, 5))

        # RESULT PANEL

        self.bmi_display = tk.Label(
            right,
            text="--",
            font=(FONT, 42, "bold"),
            bg=CARD,
            fg=ACCENT
        )
        self.bmi_display.pack(pady=(10, 3))

        self.category_display = tk.Label(
            right,
            text="Waiting for calculation",
            font=(FONT, 14, "bold"),
            bg=CARD,
            fg=MUTED
        )
        self.category_display.pack(pady=3)

        self.create_button(
            right,
            "✓  CALCULATE BMI NOW",
            self.calculate,
            ACCENT,
            BG
        ).pack(fill="x", padx=22, pady=8)

        self.progress = tk.Canvas(
            right,
            height=24,
            bg=CARD,
            highlightthickness=0
        )
        self.progress.pack(fill="x", padx=22, pady=6)

        self.advice_display = tk.Label(
            right,
            text="Enter your details to calculate your BMI.",
            font=(FONT, 10),
            bg=CARD,
            fg=MUTED,
            wraplength=300,
            justify="center"
        )
        self.advice_display.pack(padx=18, pady=6)

        tk.Label(
            right,
            text="Adult BMI reference: 18.5 – 24.9",
            font=(FONT, 9),
            bg=CARD,
            fg=MUTED
        ).pack(side="bottom", pady=8)

    # ======================================================
    # 9. DASHBOARD STATISTICS
    # ======================================================

    def create_stat(self, parent, title, value):
        card = self.create_card(parent, title)

        card.pack(
            side="left",
            fill="both",
            expand=True,
            padx=5
        )

        label = tk.Label(
            card,
            text=value,
            font=(FONT, 22, "bold"),
            bg=CARD,
            fg=ACCENT
        )

        label.pack(anchor="w", padx=16, pady=(3, 12))

        return label

    # ======================================================
    # 10. BMI CALCULATION AND VALIDATION
    # ======================================================

    def calculate(self):
        name = self.name_var.get().strip()

        try:
            if not name:
                raise ValueError(
                    "Please enter your name."
                )

            weight_text = self.weight_var.get().strip()
            height_text = self.height_var.get().strip()

            if not weight_text or not height_text:
                raise ValueError(
                    "Please enter both weight and height."
                )

            weight = float(weight_text)
            height = float(height_text)

            if not math.isfinite(weight) or not math.isfinite(height):
                raise ValueError(
                    "Please enter valid numeric values."
                )

            if weight <= 0 or height <= 0:
                raise ValueError(
                    "Weight and height must be positive."
                )

            if weight > 500 or height > 3:
                raise ValueError(
                    "Please check your weight and height.\n"
                    "Enter weight in kg and height in metres."
                )

            # CALCULATE BMI

            bmi, category, color = calculate_bmi(
                weight, height
            )

            # SAVE RECORD

            save_record(
                name,
                weight,
                height,
                bmi,
                category
            )

            # DISPLAY BMI

            self.bmi_display.config(
                text=f"{bmi:.2f}",
                fg=color
            )

            self.category_display.config(
                text=category,
                fg=color
            )

            advice = {
                "Underweight":
                    "Your BMI is below the standard adult reference "
                    "range. Consider discussing your nutritional needs "
                    "with a healthcare professional.",

                "Normal":
                    "Your BMI is within the standard adult reference "
                    "range. Maintain balanced nutrition and regular "
                    "physical activity.",

                "Overweight":
                    "Your BMI is above the standard adult reference "
                    "range. Consider healthy lifestyle habits and "
                    "professional guidance.",

                "Obese":
                    "Your BMI is in the higher adult BMI category. "
                    "A healthcare professional can help assess "
                    "your overall health."
            }

            self.advice_display.config(
                text=advice[category]
            )

            self.draw_progress(bmi)

            # REFRESH OTHER SECTIONS

            self.refresh_dashboard()
            self.load_history()

            messagebox.showinfo(
                "Calculation Successful",
                f"Name: {name}\n"
                f"Weight: {weight:.2f} kg\n"
                f"Height: {height:.2f} m\n"
                f"BMI: {bmi:.2f}\n"
                f"Category: {category}\n\n"
                "Record saved successfully!"
            )

        except ValueError as error:
            messagebox.showerror(
                "Invalid Input",
                str(error)
            )

        except sqlite3.Error as error:
            messagebox.showerror(
                "Database Error",
                f"Unable to save BMI record.\n\n{error}"
            )

    # ======================================================
    # 11. BMI PROGRESS INDICATOR
    # ======================================================

    def draw_progress(self, bmi):
        self.progress.delete("all")

        width = max(
            self.progress.winfo_width(), 250
        )

        total_width = width - 10
        x = 5

        ranges = [
            (0, 18.5, ORANGE),
            (18.5, 25, GREEN),
            (25, 30, ORANGE),
            (30, 40, RED)
        ]

        for start, end, color in ranges:
            segment_width = (
                total_width * (end - start) / 40
            )

            self.progress.create_rectangle(
                x, 8,
                x + segment_width, 21,
                fill=color,
                outline=""
            )

            x += segment_width

        marker_x = (
            5 + min(max(bmi, 0), 40) / 40 * total_width
        )

        self.progress.create_line(
            marker_x, 2,
            marker_x, 27,
            fill="white",
            width=3
        )

    # ======================================================
    # 12. CLEAR INPUT FIELDS
    # ======================================================

    def clear_fields(self):
        self.name_var.set("")
        self.weight_var.set("")
        self.height_var.set("")

        self.bmi_display.config(
            text="--",
            fg=ACCENT
        )

        self.category_display.config(
            text="Waiting for calculation",
            fg=MUTED
        )

        self.advice_display.config(
            text="Enter your details to calculate your BMI."
        )

        self.progress.delete("all")

    # ======================================================
    # 13. REFRESH DASHBOARD
    # ======================================================

    def refresh_dashboard(self):
        try:
            records = get_records()

            self.total_value.config(
                text=str(len(records))
            )

            if records:
                latest = records[0][4]

                average = sum(
                    record[4] for record in records
                ) / len(records)

                self.latest_value.config(
                    text=f"{latest:.2f}"
                )

                self.average_value.config(
                    text=f"{average:.2f}"
                )

            else:
                self.latest_value.config(text="--")
                self.average_value.config(text="--")

        except sqlite3.Error as error:
            messagebox.showerror(
                "Database Error",
                f"Unable to load statistics.\n\n{error}"
            )

    # ======================================================
    # 14. HISTORY PAGE
    # ======================================================

    def build_history(self):
        tab = self.history_tab

        top = tk.Frame(tab, bg=BG)
        top.pack(fill="x", padx=15, pady=15)

        tk.Label(
            top,
            text="Search User:",
            font=(FONT, 10, "bold"),
            bg=BG,
            fg=TEXT
        ).pack(side="left")

        self.search_var = tk.StringVar()

        tk.Entry(
            top,
            textvariable=self.search_var,
            font=(FONT, 11),
            bg=INPUT_BG,
            fg=TEXT,
            insertbackground=TEXT,
            relief="flat"
        ).pack(side="left", padx=10, ipady=7)

        self.create_button(
            top,
            "Search",
            self.search_history
        ).pack(side="left", padx=5)

        self.create_button(
            top,
            "Show All",
            self.load_history,
            INPUT_BG,
            TEXT
        ).pack(side="left", padx=5)

        self.create_button(
            top,
            "Export CSV",
            self.export_csv,
            BLUE,
            BG
        ).pack(side="right")

        # HISTORY TABLE

        table_frame = tk.Frame(tab, bg=BG)
        table_frame.pack(
            fill="both",
            expand=True,
            padx=15,
            pady=10
        )

        columns = (
            "ID", "Name", "Weight",
            "Height", "BMI", "Category", "Date"
        )

        self.table = ttk.Treeview(
            table_frame,
            columns=columns,
            show="headings"
        )

        widths = {
            "ID": 45,
            "Name": 110,
            "Weight": 85,
            "Height": 85,
            "BMI": 75,
            "Category": 105,
            "Date": 155
        }

        for col in columns:
            self.table.heading(col, text=col)

            self.table.column(
                col,
                width=widths[col],
                anchor="center"
            )

        scrollbar = ttk.Scrollbar(
            table_frame,
            orient="vertical",
            command=self.table.yview
        )

        self.table.configure(
            yscrollcommand=scrollbar.set
        )

        self.table.pack(
            side="left",
            fill="both",
            expand=True
        )

        scrollbar.pack(
            side="right",
            fill="y"
        )

    def load_history(self):
        try:
            self.display_records(
                get_records()
            )

        except sqlite3.Error as error:
            messagebox.showerror(
                "Database Error",
                f"Unable to load history.\n\n{error}"
            )

    def search_history(self):
        name = self.search_var.get().strip()

        if not name:
            self.load_history()
            return

        try:
            records = get_records(name)
            self.display_records(records)

            if not records:
                messagebox.showinfo(
                    "Search",
                    "No records found for this user."
                )

        except sqlite3.Error as error:
            messagebox.showerror(
                "Database Error",
                f"Unable to search records.\n\n{error}"
            )

    def display_records(self, records):
        for item in self.table.get_children():
            self.table.delete(item)

        for record in records:
            self.table.insert(
                "",
                "end",
                values=(
                    record[0],
                    record[1],
                    f"{record[2]:.2f} kg",
                    f"{record[3]:.2f} m",
                    f"{record[4]:.2f}",
                    record[5],
                    record[6]
                )
            )

    # ======================================================
    # 15. EXPORT HISTORY TO CSV
    # ======================================================

    def export_csv(self):
        try:
            records = get_records()

            if not records:
                messagebox.showinfo(
                    "Export",
                    "No records available to export."
                )
                return

            path = filedialog.asksaveasfilename(
                defaultextension=".csv",
                filetypes=[("CSV Files", "*.csv")],
                initialfile="VitalTrack_BMI_History.csv"
            )

            if not path:
                return

            with open(
                path,
                "w",
                newline="",
                encoding="utf-8-sig"
            ) as file:

                writer = csv.writer(file)

                writer.writerow([
                    "ID",
                    "Name",
                    "Weight (kg)",
                    "Height (m)",
                    "BMI",
                    "Category",
                    "Date"
                ])

                writer.writerows(records)

            messagebox.showinfo(
                "Export Successful",
                "BMI history exported successfully!"
            )

        except (sqlite3.Error, OSError) as error:
            messagebox.showerror(
                "Export Error",
                str(error)
            )

    # ======================================================
    # 16. ANALYTICS PAGE
    # ======================================================

    def build_analytics(self):
        tab = self.analytics_tab

        top = tk.Frame(tab, bg=BG)
        top.pack(fill="x", padx=15, pady=15)

        tk.Label(
            top,
            text="User Name:",
            font=(FONT, 10, "bold"),
            bg=BG,
            fg=TEXT
        ).pack(side="left")

        self.graph_name = tk.StringVar()

        tk.Entry(
            top,
            textvariable=self.graph_name,
            font=(FONT, 11),
            bg=INPUT_BG,
            fg=TEXT,
            insertbackground=TEXT,
            relief="flat"
        ).pack(side="left", padx=10, ipady=7)

        self.create_button(
            top,
            "Generate Graph",
            self.show_graph
        ).pack(side="left")

        self.graph_area = tk.Frame(
            tab,
            bg=CARD
        )

        self.graph_area.pack(
            fill="both",
            expand=True,
            padx=15,
            pady=10
        )

        tk.Label(
            self.graph_area,
            text="BMI Analytics",
            font=(FONT, 18, "bold"),
            bg=CARD,
            fg=TEXT
        ).pack(pady=25)

        tk.Label(
            self.graph_area,
            text="Enter a username to view BMI progress over time.",
            font=(FONT, 11),
            bg=CARD,
            fg=MUTED
        ).pack()

    # ======================================================
    # 17. MATPLOTLIB TREND GRAPH
    # ======================================================

    def show_graph(self):
        name = self.graph_name.get().strip()

        if not name:
            messagebox.showerror(
                "Input Required",
                "Please enter a username."
            )
            return

        try:
            records = get_records(name)

            if not records:
                messagebox.showinfo(
                    "Analytics",
                    "No BMI records found for this user."
                )
                return

            records.reverse()

            dates = [
                datetime.strptime(
                    record[6],
                    "%Y-%m-%d %H:%M:%S"
                )
                for record in records
            ]

            values = [
                record[4] for record in records
            ]

            # REMOVE PREVIOUS GRAPH

            for widget in self.graph_area.winfo_children():
                widget.destroy()

            # CREATE MATPLOTLIB FIGURE

            figure = Figure(
                figsize=(8, 4.5),
                dpi=100
            )

            figure.patch.set_facecolor(CARD)

            axis = figure.add_subplot(111)
            axis.set_facecolor(CARD)

            axis.plot(
                dates,
                values,
                marker="o",
                linewidth=2.5,
                markersize=7,
                color=ACCENT,
                label="BMI Trend"
            )

            axis.axhspan(
                18.5,
                25,
                alpha=0.12,
                color=GREEN,
                label="Adult reference range"
            )

            axis.set_title(
                f"BMI Progress - {name}",
                color=TEXT,
                fontsize=14,
                pad=15
            )

            axis.set_xlabel(
                "Date",
                color=MUTED
            )

            axis.set_ylabel(
                "BMI",
                color=MUTED
            )

            axis.tick_params(
                colors=MUTED,
                labelrotation=25
            )

            axis.grid(
                True,
                alpha=0.15
            )

            for spine in axis.spines.values():
                spine.set_color("#40546B")

            axis.legend(
                facecolor=SIDEBAR,
                labelcolor=TEXT
            )

            figure.autofmt_xdate()
            figure.tight_layout()

            canvas = FigureCanvasTkAgg(
                figure,
                master=self.graph_area
            )

            canvas.draw()

            canvas.get_tk_widget().pack(
                fill="both",
                expand=True,
                padx=10,
                pady=10
            )

        except (sqlite3.Error, ValueError) as error:
            messagebox.showerror(
                "Analytics Error",
                str(error)
            )

    # ======================================================
    # 18. EXIT APPLICATION
    # ======================================================

    def confirm_exit(self):
        answer = messagebox.askyesno(
            "Exit VitalTrack",
            "Are you sure you want to exit?"
        )

        if answer:
            self.root.destroy()


# ==========================================================
# 19. APPLICATION ENTRY POINT
# ==========================================================

if __name__ == "__main__":
    root = tk.Tk()

    try:
        create_table()

        app = VitalTrack(root)

        root.mainloop()

    except sqlite3.Error as error:
        messagebox.showerror(
            "Database Initialization Error",
            f"Unable to initialize database.\n\n{error}"
        )

        root.destroy()