import os
import tkinter as tk
from queue import Queue
from threading import Thread
from tkinter import filedialog, messagebox, ttk

from loguru import logger

from ads_power import AdsPower
from db import Database


CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
DB_FILE_PATH = os.path.join(CURRENT_DIR, "db", "db.db")

BG = "#1e1e2e"
SURFACE = "#2a2b3d"
SURFACE_HOVER = "#34354a"
BORDER = "#3a3b52"
TEXT = "#e8e8f0"
MUTED = "#9a9ab0"
ACCENT = "#7c5cff"
ACCENT_HOVER = "#9277ff"
DANGER = "#e5484d"
DANGER_HOVER = "#f2555a"

FONT_SMALL = ("Segoe UI", 9)
FONT_NORMAL = ("Segoe UI", 10)
FONT_HEADING = ("Segoe UI", 13, "bold")

db = Database(db_file_path=DB_FILE_PATH)
ads = AdsPower()


class App(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Depop Sender")
        self.geometry("1080x720")
        self.minsize(900, 620)
        self.configure(bg=BG)

        self.profiles: dict[str, int] = {}
        self.accounts_queue: Queue = Queue()
        self.ads_queue: Queue = Queue()
        self.send_button: ttk.Button | None = None
        self.stop_button: ttk.Button | None = None
        self.accounts_btn: ttk.Button | None = None
        self.ads_btn: ttk.Button | None = None

        self._init_style()
        self._build_layout()

    def _init_style(self) -> None:
        style = ttk.Style(self)
        style.theme_use("clam")

        style.configure("TFrame", background=BG)
        style.configure("Surface.TFrame", background=SURFACE)

        style.configure("TLabel", background=BG, foreground=TEXT, font=FONT_NORMAL)
        style.configure("Surface.TLabel", background=SURFACE, foreground=TEXT, font=FONT_NORMAL)
        style.configure("Muted.TLabel", background=BG, foreground=MUTED, font=FONT_SMALL)
        style.configure("SurfaceMuted.TLabel", background=SURFACE, foreground=MUTED, font=FONT_SMALL)
        style.configure("Heading.TLabel", background=SURFACE, foreground=TEXT, font=FONT_HEADING)

        style.configure(
            "TButton",
            background=SURFACE_HOVER, foreground=TEXT, font=FONT_NORMAL,
            borderwidth=0, focusthickness=0, padding=(14, 6),
        )
        style.map("TButton",
                  background=[("active", BORDER), ("disabled", SURFACE)],
                  foreground=[("disabled", MUTED)])

        style.configure(
            "Accent.TButton",
            background=ACCENT, foreground="#ffffff", font=(FONT_NORMAL[0], FONT_NORMAL[1], "bold"),
            borderwidth=0, focusthickness=0, padding=(18, 8),
        )
        style.map("Accent.TButton",
                  background=[("active", ACCENT_HOVER), ("disabled", BORDER)],
                  foreground=[("disabled", MUTED)])

        style.configure(
            "Danger.TButton",
            background=DANGER, foreground="#ffffff", font=(FONT_NORMAL[0], FONT_NORMAL[1], "bold"),
            borderwidth=0, focusthickness=0, padding=(18, 8),
        )
        style.map("Danger.TButton",
                  background=[("active", DANGER_HOVER), ("disabled", BORDER)],
                  foreground=[("disabled", MUTED)])

        style.configure(
            "TEntry",
            fieldbackground=SURFACE, foreground=TEXT, insertcolor=TEXT,
            bordercolor=BORDER, lightcolor=BORDER, darkcolor=BORDER,
            borderwidth=1, padding=6,
        )
        style.map("TEntry", bordercolor=[("focus", ACCENT)], lightcolor=[("focus", ACCENT)])

        style.configure(
            "TCheckbutton",
            background=SURFACE_HOVER, foreground=TEXT, font=FONT_NORMAL,
            focuscolor=SURFACE_HOVER, indicatorbackground=BG, indicatorforeground=ACCENT,
        )
        style.map("TCheckbutton",
                  background=[("active", SURFACE_HOVER)],
                  indicatorbackground=[("selected", ACCENT)])

        style.configure("Vertical.TScrollbar",
                        background=SURFACE, troughcolor=BG, bordercolor=BG,
                        arrowcolor=MUTED, lightcolor=SURFACE, darkcolor=SURFACE)

    def _build_layout(self) -> None:
        topbar = ttk.Frame(self, style="Surface.TFrame", padding=(16, 12))
        topbar.pack(side="top", fill="x")

        ttk.Label(topbar, text="AdsPower token", style="Heading.TLabel").pack(side="left", padx=(0, 12))
        self.entry_api_key = ttk.Entry(topbar, width=44, show="•")
        self.entry_api_key.pack(side="left", padx=(0, 8))
        ttk.Button(topbar, text="Save", command=self.enter_api_key).pack(side="left", padx=(0, 6))
        ttk.Button(topbar, text="Refresh", command=self.update_page).pack(side="left")

        body = ttk.Frame(self, padding=(16, 12))
        body.pack(fill="both", expand=True)
        body.columnconfigure(0, weight=1)
        body.columnconfigure(1, weight=0)
        body.rowconfigure(0, weight=1)

        self._build_profiles_column(body)
        self._build_composer_column(body)

    def _build_profiles_column(self, parent: ttk.Frame) -> None:
        profiles_wrap = ttk.Frame(parent, style="Surface.TFrame", padding=12)
        profiles_wrap.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        ttk.Label(profiles_wrap, text="Profiles", style="Heading.TLabel").pack(anchor="w", pady=(0, 8))

        self.canvas_holder = tk.Frame(profiles_wrap, bg=SURFACE, highlightthickness=0)
        self.canvas_holder.pack(fill="both", expand=True)

        self.canvas = tk.Canvas(self.canvas_holder, bg=SURFACE, highlightthickness=0, borderwidth=0)
        self.scrollbar = ttk.Scrollbar(self.canvas_holder, orient="vertical", command=self.canvas.yview)
        self.scrollable_frame = tk.Frame(self.canvas, bg=SURFACE)

        self.scrollable_frame.bind("<Configure>", self._on_scrollable_configure)
        self._canvas_window = self.canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        self.canvas.configure(yscrollcommand=self.scrollbar.set)
        self.canvas.bind("<Configure>", self._on_canvas_configure)

        self.canvas.pack(side="left", fill="both", expand=True)

        self.profiles_placeholder = ttk.Label(
            self.scrollable_frame,
            text="Save a token to load profiles",
            style="SurfaceMuted.TLabel",
        )
        self.profiles_placeholder.pack(pady=24)

    def _on_canvas_configure(self, event: tk.Event) -> None:
        self.canvas.itemconfig(self._canvas_window, width=event.width)
        self._update_scrollbar()

    def _on_scrollable_configure(self, _event: tk.Event) -> None:
        bbox = self.canvas.bbox("all")
        if bbox:
            self.canvas.configure(scrollregion=bbox)
        self._update_scrollbar()

    def _update_scrollbar(self) -> None:
        content_h = self.scrollable_frame.winfo_reqheight()
        canvas_h = self.canvas.winfo_height()
        if content_h > canvas_h:
            if not self.scrollbar.winfo_ismapped():
                self.scrollbar.pack(side="right", fill="y")
        else:
            if self.scrollbar.winfo_ismapped():
                self.scrollbar.pack_forget()
            self.canvas.yview_moveto(0)

    def _build_composer_column(self, parent: ttk.Frame) -> None:
        composer = ttk.Frame(parent, style="Surface.TFrame", padding=16)
        composer.grid(row=0, column=1, sticky="nsew")
        ttk.Label(composer, text="Messages", style="Heading.TLabel").pack(anchor="w", pady=(0, 8))

        self.textareas: list[tk.Text] = []
        for i in range(3):
            ttk.Label(composer, text=f"Message {i + 1}", style="Surface.TLabel").pack(anchor="w")
            textarea = tk.Text(
                composer, wrap="word", height=4, width=58, padx=10, pady=6,
                bg=BG, fg=TEXT, insertbackground=TEXT, relief="flat",
                font=FONT_NORMAL, highlightthickness=1, highlightbackground=BORDER,
                highlightcolor=ACCENT,
            )
            textarea.pack(fill="x", pady=(4, 8))
            self.textareas.append(textarea)

        ttk.Label(
            composer,
            text="Placeholders: {title} {price} {photo}",
            style="SurfaceMuted.TLabel",
        ).pack(anchor="w", pady=(0, 10))

        fields = ttk.Frame(composer, style="Surface.TFrame")
        fields.pack(fill="x", pady=(0, 8))
        fields.columnconfigure(1, weight=1)

        ttk.Label(fields, text="Username", style="Surface.TLabel").grid(row=0, column=0, sticky="w", pady=4)
        self.entry_username = ttk.Entry(fields)
        self.entry_username.grid(row=0, column=1, sticky="ew", padx=(10, 0), pady=4)

        ttk.Label(fields, text="Accounts per browser", style="Surface.TLabel").grid(row=1, column=0, sticky="w", pady=4)
        self.entry_accounts_num = ttk.Entry(fields, width=10)
        self.entry_accounts_num.grid(row=1, column=1, sticky="w", padx=(10, 0), pady=4)

        ttk.Label(fields, text="Accounts folder", style="Surface.TLabel").grid(row=2, column=0, sticky="w", pady=4)
        self.accounts_btn = ttk.Button(fields, text="Select folder", command=self.pick_accounts_folder)
        self.accounts_btn.grid(row=2, column=1, sticky="w", padx=(10, 0), pady=4)

        ttk.Label(fields, text="Ads file", style="Surface.TLabel").grid(row=3, column=0, sticky="w", pady=4)
        self.ads_btn = ttk.Button(fields, text="Select file", command=self.pick_ads_file)
        self.ads_btn.grid(row=3, column=1, sticky="w", padx=(10, 0), pady=4)

        actions = ttk.Frame(composer, style="Surface.TFrame")
        actions.pack(fill="x", pady=(8, 0))

        self.stop_button = ttk.Button(actions, text="Stop", style="Danger.TButton",
                                      command=self.request_stop, state="disabled")
        self.stop_button.pack(side="right", padx=(8, 0))

        self.send_button = ttk.Button(actions, text="Send", style="Accent.TButton", command=self.start_sending)
        self.send_button.pack(side="right")

    def enter_api_key(self) -> None:
        api_key = self.entry_api_key.get().strip()
        if not api_key:
            self.show_error("Enter an API token first")
            return

        ads.update_api_key(api_key)
        profiles, error = ads.get_profiles()
        if error:
            self.show_error(error)
            return

        self.show_profiles(profiles)
        self.entry_api_key.delete(0, "end")
        db.update_api_key(api_key=api_key)

        self.accounts_queue.queue.clear()
        self.ads_queue.queue.clear()
        if self.accounts_btn:
            self.accounts_btn.config(text="Select folder")
        if self.ads_btn:
            self.ads_btn.config(text="Select file")

    def update_page(self) -> None:
        api_key = db.get_api_key()
        if not api_key:
            self.show_error("No saved API token")
            return

        ads.update_api_key(api_key)
        profiles, error = ads.get_profiles()
        if error:
            self.show_error(error)
            return

        self.show_profiles(profiles)

    def show_profiles(self, profiles: list[dict]) -> None:
        for child in self.scrollable_frame.winfo_children():
            child.destroy()
        self.profiles.clear()

        if not profiles:
            ttk.Label(
                self.scrollable_frame, text="No profiles found",
                style="SurfaceMuted.TLabel",
            ).pack(pady=24)
            return

        for profile in profiles:
            variable = tk.IntVar(value=1)
            self.profiles[profile["user_id"]] = 1

            card = tk.Frame(self.scrollable_frame, bg=SURFACE_HOVER, highlightthickness=1,
                            highlightbackground=BORDER)
            card.pack(fill="x", expand=True, pady=4, padx=2)

            inner = tk.Frame(card, bg=SURFACE_HOVER)
            inner.pack(fill="x", padx=12, pady=10)

            tk.Label(inner, text=profile["name"], font=FONT_NORMAL,
                     bg=SURFACE_HOVER, fg=TEXT).pack(side="left")
            chk = ttk.Checkbutton(
                inner, variable=variable,
                command=lambda v=variable, p=profile["user_id"]: self.toggle_profile(v, p),
            )
            chk.pack(side="right")

    def toggle_profile(self, variable: tk.IntVar, profile_id: str) -> None:
        self.profiles[profile_id] = variable.get()

    def pick_accounts_folder(self) -> None:
        folder_path = filedialog.askdirectory(title="Select accounts folder")
        if not folder_path:
            return

        self.accounts_queue.queue.clear()
        try:
            for file_name in os.listdir(folder_path):
                with open(os.path.join(folder_path, file_name), "r", encoding="utf-8") as file:
                    text = file.read().strip()
                    if text:
                        self.accounts_queue.put(text)
        except OSError as exc:
            self.show_error(f"Cannot read folder: {exc}")
            return

        if self.accounts_btn:
            self.accounts_btn.config(text=os.path.basename(folder_path))

    def pick_ads_file(self) -> None:
        file_path = filedialog.askopenfilename(
            title="Select ads file",
            filetypes=(("Text files", "*.txt"), ("All files", "*.*")),
        )
        if not file_path:
            return

        self.ads_queue.queue.clear()
        try:
            with open(file_path, "r", encoding="utf-8") as file:
                for line in file:
                    for link in line.split():
                        if link:
                            self.ads_queue.put(link)
        except OSError as exc:
            self.show_error(f"Cannot read file: {exc}")
            return

        if self.ads_btn:
            self.ads_btn.config(text=os.path.basename(file_path))

    def start_sending(self) -> None:
        messages = []
        for i, textarea in enumerate(self.textareas, start=1):
            text = textarea.get(1.0, "end").strip()
            if not text:
                self.show_error(f"Message {i} is empty")
                return
            messages.append(text)

        accounts_num_text = self.entry_accounts_num.get().strip()
        if not accounts_num_text:
            self.show_error("Enter the number of accounts per browser")
            return
        try:
            accounts_num = int(accounts_num_text)
        except ValueError:
            self.show_error("Accounts per browser must be an integer")
            return
        if accounts_num <= 0:
            self.show_error("Accounts per browser must be positive")
            return

        username = self.entry_username.get().strip()
        if len(username.split()) > 2:
            self.show_error("Invalid username format. Expected: FirstName [LastName]")
            return

        if not any(self.profiles.values()):
            self.show_error("Select at least one profile")
            return

        if self.accounts_queue.empty():
            self.show_error("No accounts loaded")
            return
        if self.ads_queue.empty():
            self.show_error("No ads loaded")
            return

        if self.send_button:
            self.send_button.config(state="disabled", text="Sending...")
        if self.stop_button:
            self.stop_button.config(state="normal")

        worker = Thread(
            target=self._run_and_release,
            args=(messages, accounts_num, username),
            daemon=True,
        )
        worker.start()

    def request_stop(self) -> None:
        ads.request_stop()
        if self.stop_button:
            self.stop_button.config(state="disabled", text="Stopping...")

    def _run_and_release(self, messages: list[str], accounts_num: int, username: str) -> None:
        try:
            ads.run_profiles(
                messages=messages,
                accounts_queue=self.accounts_queue,
                ads_queue=self.ads_queue,
                profiles=self.profiles,
                accounts_num=accounts_num,
                username=username,
            )
        except Exception as exc:
            logger.error(f"Sending failed | {exc}")
            self.after(0, lambda: self.show_error(f"Sending failed: {exc}"))
        finally:
            self.after(0, self._on_send_finished)

    def _on_send_finished(self) -> None:
        if self.send_button:
            self.send_button.config(state="normal", text="Send")
        if self.stop_button:
            self.stop_button.config(state="disabled", text="Stop")

    def show_error(self, error: str) -> None:
        messagebox.showerror("Error", error)


def main() -> None:
    os.makedirs(os.path.dirname(DB_FILE_PATH), exist_ok=True)

    app = App()
    try:
        db.connect()
        app.mainloop()
    except Exception as exc:
        app.show_error(str(exc))
        logger.error(f"Application crashed | {exc}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
