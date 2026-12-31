"""The window of the app: the main screen and the settings."""

import gc
import os
import queue
import subprocess
import sys
import threading
import tkinter as tk
import tkinter.font as tkfont
import webbrowser
from datetime import datetime
from tkinter import filedialog, messagebox

import customtkinter as ctk

from .files import (APP_DIR, CONFIG_PATH, CONTACTED_EXT, DEFAULT_CONFIG, DIR_CONTACTED, DIR_PHRASES,
                    DIR_RESULTS, PHRASE_EXT, list_files, load_contacted, load_json, load_phrases,
                    make_folders, parse_countries, same_path, save_json)
from .finder import Finder
from .languages import CHANNEL_LANGS
from .table import Table
from .texts import LANGS, language, set_language, system_language, t
from .youtube import SEARCH_LIMIT, State, YouTubeAPI

TITLE = "Channel Finder"
HELP_URL = {"ru": "https://github.com/whoismoonchek/design-channel-finder/blob/main/README.ru.md#как-получить-ключ"}
HELP_URL_EN = "https://github.com/whoismoonchek/design-channel-finder#how-to-get-a-key"

C = {
    "bg": "#211f18", "card": "#2b2a23", "card_hi": "#34332a", "border": "#3b392e",
    "input": "#1b1a14", "text": "#f1eee4", "muted": "#a09c8b", "dim": "#7d7969",
    "gold": "#c8b97e", "gold_hi": "#d9cc93", "gold_text": "#1c1a12", "gold_soft": "#3a3627",
    "green": "#7cc48a", "purple": "#b29cf5", "red": "#e57373", "blue": "#6aaae8", "blue_soft": "#232b33",
}


def open_path(path):
    """Opens a file or a folder the way a double click does."""
    if sys.platform == "win32":
        os.startfile(path)
    else:
        subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", path])


def open_folder(path):
    os.makedirs(path, exist_ok=True)
    open_path(path)


def read_config():
    saved = load_json(CONFIG_PATH, {})
    cfg = {**DEFAULT_CONFIG, **{k: v for k, v in saved.items() if k in DEFAULT_CONFIG}}
    set_language(cfg["ui_lang"] or system_language())
    if not cfg["langs"]:
        cfg["langs"] = sorted({"en", language()})
    cfg["exclude_countries"] = parse_countries(cfg["exclude_countries"])
    if not cfg["output_file"]:
        cfg["output_file"] = os.path.join(DIR_RESULTS, "channels.xlsx")
    if not cfg["phrases_file"] or not os.path.exists(cfg["phrases_file"]):
        files = list_files(DIR_PHRASES, PHRASE_EXT)
        own = [f for f in files if f != "example.csv"] or files
        cfg["phrases_file"] = os.path.join(DIR_PHRASES, own[-1]) if own else ""
    return cfg


class RoundButton(ctk.CTkFrame):
    """A round icon button (CTkButton stretches a circle into an oval)."""

    def __init__(self, parent, icon, command, size=46, fg=None, hover=None, color=None, border=True):
        super().__init__(parent, width=size, height=size, corner_radius=size // 2, fg_color=fg or C["card"],
                         border_width=1 if border else 0, border_color=C["border"])
        self.pack_propagate(False)
        self._fg, self._hover, self.command = fg or C["card"], hover or C["card_hi"], command
        inner = int(size * 0.62)
        self.label = ctk.CTkLabel(self, text_color=color or C["text"], fg_color=self._fg,
                                  width=inner, height=inner, **icon)
        self.label.place(relx=0.5, rely=0.5, anchor="center")
        for w in (self, self.label):
            w.bind("<Button-1>", lambda e: self.command())
            w.bind("<Enter>", lambda e: self._paint(self._hover))
            w.bind("<Leave>", lambda e: self._paint(self._fg))
            w.configure(cursor="hand2")

    def _paint(self, color):
        self.configure(fg_color=color)
        self.label.configure(fg_color=color)

    def restyle(self, icon, fg, hover, color, border, command):
        self._fg, self._hover, self.command = fg, hover, command
        self._paint(fg)
        self.configure(border_width=1 if border else 0)
        self.label.configure(text_color=color, **icon)


class App:
    def __init__(self):
        ctk.set_appearance_mode("dark")
        make_folders()
        self.cfg = read_config()
        self.root = ctk.CTk(fg_color=C["bg"])
        self.root.title(TITLE)
        self.root.geometry("1000x780")
        self.root.minsize(900, 680)
        icon = os.path.join(APP_DIR, "assets", "icon.ico")
        if sys.platform == "win32" and os.path.exists(icon):
            self.root.iconbitmap(icon)

        fonts = set(tkfont.families(self.root))
        pick = lambda names, default: next((f for f in names if f in fonts), default)
        self.ui_font = pick(("Segoe UI Variable Display", "Segoe UI", "Inter", "Helvetica Neue"), "TkDefaultFont")
        self.icon_font = pick(("Segoe Fluent Icons", "Segoe MDL2 Assets"), None)
        self.mono_font = pick(("Cascadia Mono", "Consolas", "Menlo", "DejaVu Sans Mono"), "TkFixedFont")

        self.messages = queue.Queue()
        self.stop_event = threading.Event()
        self.worker = None
        self.fix_keyboard()
        self.box = None
        self.build()
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        self.log(t("log_hello"), "dim")
        self.pump()

    # ---------- building blocks ----------
    def font(self, size, weight="normal"):
        return ctk.CTkFont(family=self.ui_font, size=size, weight=weight)

    def icon(self, code, fallback, size=17):
        if self.icon_font:
            return {"text": code, "font": ctk.CTkFont(family=self.icon_font, size=size)}
        return {"text": fallback, "font": self.font(size, "bold")}

    def card(self, parent, **kw):
        return ctk.CTkFrame(parent, fg_color=C["card"], corner_radius=16, border_width=1,
                            border_color=C["border"], **kw)

    def label(self, parent, text="", size=13, weight="normal", color="text", **kw):
        return ctk.CTkLabel(parent, text=text, font=self.font(size, weight), text_color=C[color], **kw)

    def button(self, parent, text, command, height=36, **kw):
        opts = {"fg_color": C["card_hi"], "hover_color": C["border"], "text_color": C["text"], "width": 10, **kw}
        return ctk.CTkButton(parent, text=text, command=command, height=height, corner_radius=height // 2,
                             font=self.font(13, "bold"), **opts)

    def entry(self, parent, var, **kw):
        return ctk.CTkEntry(parent, textvariable=var, height=38, corner_radius=10, fg_color=C["input"],
                            border_color=C["border"], border_width=1, text_color=C["text"],
                            font=self.font(13), **kw)

    def switch(self, parent, text, var):
        return ctk.CTkSwitch(parent, text=text, variable=var, font=self.font(13, "bold"), text_color=C["text"],
                             progress_color=C["gold"], button_color=C["text"], fg_color=C["border"])

    @staticmethod
    def set_bar(bar, value):
        value = max(0.0, min(1.0, value))
        bar.configure(progress_color=C["gold"] if value > 0.004 else bar.cget("fg_color"))
        bar.set(value)

    def fix_keyboard(self):
        """Ctrl+V, C, X, A with a Cyrillic layout: Tk sees a Cyrillic letter there, so the physical
        key decides. Also adds a right-click menu to the fields."""
        keys = {86: ("v", "<<Paste>>"), 67: ("c", "<<Copy>>"), 88: ("x", "<<Cut>>"), 65: ("a", "<<SelectAll>>")}

        def any_layout(e):
            hit = keys.get(e.keycode)
            if hit and sys.platform == "win32" and e.keysym.lower() != hit[0]:
                e.widget.event_generate(hit[1])
                return "break"

        def menu(e):
            m = tk.Menu(self.root, tearoff=0, bg=C["card"], fg=C["text"], activebackground=C["card_hi"],
                        activeforeground=C["text"], bd=0, relief="flat")
            for name, event in (("paste", "<<Paste>>"), ("copy", "<<Copy>>"), ("cut", "<<Cut>>"),
                                ("select_all", "<<SelectAll>>")):
                m.add_command(label=t(name), command=lambda ev=event: e.widget.event_generate(ev))
            e.widget.focus_set()
            m.tk_popup(e.x_root, e.y_root)
            return "break"

        for cls in ("Entry", "Text"):
            self.root.bind_class(cls, "<Control-KeyPress>", any_layout, add="+")
            self.root.bind_class(cls, "<Button-3>", menu)

    def build(self, screen="main"):
        """Draws both screens. Called again when the language changes."""
        old, self.box = self.box, ctk.CTkFrame(self.root, fg_color=C["bg"])
        if old:
            old.destroy()
        self.box.pack(fill="both", expand=True, padx=26, pady=(22, 20))
        self.main = ctk.CTkFrame(self.box, fg_color=C["bg"])
        self.settings = ctk.CTkFrame(self.box, fg_color=C["bg"])
        self.build_main()
        self.build_settings()
        self.show(self.main if screen == "main" else self.settings)
        self.idle_stats()
        if old:
            gc.collect()   # old fields must go away here: Tk doesn't like it in the working thread

    def show(self, screen):
        for s in (self.main, self.settings):
            s.pack_forget()
        screen.pack(fill="both", expand=True)
        if screen is self.settings:
            self.refresh_phrases()
            self.refresh_contacted()

    # ---------- main screen ----------
    def build_main(self):
        head = ctk.CTkFrame(self.main, fg_color=C["bg"])
        head.pack(fill="x")
        self.label(head, TITLE, 26, "bold").pack(side="left")
        self.label(head, "  " + t("tagline"), 14, color="muted").pack(side="left", pady=(8, 0))
        self.status = ctk.CTkLabel(head, text=t("ready"), font=self.font(13, "bold"), text_color=C["text"],
                                   fg_color=C["card"], corner_radius=14, height=34, padx=16)
        self.status.pack(side="right")

        row = ctk.CTkFrame(self.main, fg_color=C["bg"])
        row.pack(fill="x", pady=(18, 0))
        self.stats = {}
        for i, (name, dot) in enumerate((("found", "green"), ("agency", "purple"), ("search", "gold"),
                                         ("chain", "blue"))):
            row.columnconfigure(i, weight=1, uniform="s")
            f = self.card(row, height=150)
            f.pack_propagate(False)
            f.grid(row=0, column=i, sticky="ew", padx=(0 if i == 0 else 7, 0 if i == 3 else 7))
            value = self.label(f, "0", 34, "bold")
            value.pack(pady=(20, 0))
            line = ctk.CTkFrame(f, fg_color="transparent")
            line.pack(pady=(4, 0))
            ctk.CTkLabel(line, text="●", font=self.font(11), text_color=C[dot]).pack(side="left", padx=(0, 6))
            self.label(line, t("stat_" + name), 14, "bold").pack(side="left")
            sub = self.label(f, t(f"stat_{name}_sub"), 12, color="muted")
            sub.pack()
            bar = ctk.CTkProgressBar(f, height=3, corner_radius=2, fg_color=C["card"])
            self.set_bar(bar, 0)
            bar.pack(side="bottom", fill="x", padx=16, pady=(0, 12))
            self.stats[name] = (value, sub, bar)

        now = self.card(self.main)
        now.pack(fill="x", pady=(14, 0))
        top = ctk.CTkFrame(now, fg_color="transparent")
        top.pack(fill="x", padx=20, pady=(14, 0))
        self.now_caption = self.label(top, t("now_phrase"), 12, "bold", "muted")
        self.now_caption.pack(side="left")
        self.chip = ctk.CTkLabel(top, text=t("chip_idle"), font=self.font(12, "bold"), text_color=C["muted"],
                                 fg_color=C["input"], corner_radius=11, height=24, padx=12)
        self.chip.pack(side="right")
        self.now_phrase = self.label(now, t("now_press"), 17, "bold", anchor="w")
        self.now_phrase.pack(fill="x", padx=20, pady=(2, 0))
        self.now_sub = self.label(now, "", 12, color="muted", anchor="w")
        self.now_sub.pack(fill="x", padx=20)
        self.now_bar = ctk.CTkProgressBar(now, height=4, corner_radius=2, fg_color=C["input"])
        self.set_bar(self.now_bar, 0)
        self.now_bar.pack(fill="x", padx=20, pady=(10, 16))

        bottom = ctk.CTkFrame(self.main, fg_color=C["bg"])
        bottom.pack(side="bottom", fill="x", pady=(16, 0))
        log_card = self.card(self.main)
        log_card.pack(fill="both", expand=True, pady=(14, 0))
        self.logbox = ctk.CTkTextbox(log_card, fg_color=C["card"], text_color=C["text"], corner_radius=12,
                                     font=ctk.CTkFont(family=self.mono_font, size=12), wrap="word", border_width=0,
                                     scrollbar_button_color=C["border"], scrollbar_button_hover_color=C["dim"])
        self.logbox.pack(fill="both", expand=True, padx=8, pady=8)
        for tag, color in (("time", "dim"), ("dim", "muted"), ("ok", "green"), ("agency", "purple"),
                           ("warn", "gold"), ("err", "red"), ("phrase", "text"), ("info", "blue")):
            self.logbox.tag_config(tag, foreground=C[color])
        self.logbox.configure(state="disabled")

        RoundButton(bottom, self.icon("\uE713", "⚙", 18), lambda: self.show(self.settings)).pack(side="left")
        self.button(bottom, t("open_table"), self.open_table, height=46, width=170, fg_color=C["card"],
                    hover_color=C["card_hi"], border_width=1, border_color=C["border"]
                    ).pack(side="left", padx=(10, 0))
        RoundButton(bottom, self.icon("\uE8B7", "▤", 18), lambda: open_folder(APP_DIR)
                    ).pack(side="left", padx=(10, 0))
        self.hint = self.label(bottom, "", 12, color="muted")
        self.hint.pack(side="left", padx=(16, 0))
        self.fab = RoundButton(bottom, self.icon("\uE768", "▶", 20), self.start, size=58, fg=C["gold"],
                               hover=C["gold_hi"], color=C["gold_text"], border=False)
        self.fab.pack(side="right")

    # ---------- settings ----------
    def section(self, title, hint=None):
        f = self.card(self.scroll)
        f.pack(fill="x", pady=(0, 12), padx=(0, 6))
        self.label(f, title, 15, "bold", anchor="w").pack(fill="x", padx=20, pady=(16, 0))
        if hint:
            self.label(f, hint, 12, color="muted", anchor="w", justify="left", wraplength=820
                       ).pack(fill="x", padx=20, pady=(2, 0))
        body = ctk.CTkFrame(f, fg_color="transparent")
        body.pack(fill="x", padx=20, pady=(10, 18))
        return body

    def chips(self, parent, names, texts, is_on, click, columns=5):
        """A set of rounded on/off buttons."""
        buttons = {}

        def paint():
            for n, b in buttons.items():
                on = is_on(n)
                b.configure(fg_color=C["gold_soft"] if on else C["input"], text_color=C["text"] if on else C["muted"],
                            border_color=C["gold"] if on else C["border"])

        for i, n in enumerate(names):
            parent.columnconfigure(i % columns, weight=1, uniform="chips")
            b = ctk.CTkButton(parent, text=texts[n], height=34, corner_radius=17, border_width=1, width=10,
                              hover_color=C["card_hi"], font=self.font(13, "bold"),
                              command=lambda n=n: (click(n), paint()))
            b.grid(row=i // columns, column=i % columns, sticky="ew", padx=(0, 8), pady=4)
            buttons[n] = b
        paint()

    def build_settings(self):
        cfg = self.cfg
        head = ctk.CTkFrame(self.settings, fg_color=C["bg"])
        head.pack(fill="x")
        RoundButton(head, self.icon("\uE72B", "‹", 15), self.leave_settings, 40).pack(side="left")
        self.label(head, "  " + t("settings"), 24, "bold").pack(side="left")
        self.running_note = self.label(head, "", 12, color="gold")
        self.running_note.pack(side="right")
        self.scroll = ctk.CTkScrollableFrame(self.settings, fg_color=C["bg"], scrollbar_button_color=C["border"],
                                             scrollbar_button_hover_color=C["dim"])
        self.scroll.pack(fill="both", expand=True, pady=(16, 0))

        b = self.section(t("s_ui_lang"))
        self.chips(b, LANGS, LANGS, lambda n: n == language(), self.change_language, columns=4)

        b = self.section(t("s_key"), t("s_key_hint"))
        b.columnconfigure(0, weight=1)
        self.v_key = tk.StringVar(value=cfg["key"])
        field = self.entry(b, self.v_key, show="•")
        field.grid(row=0, column=0, sticky="ew")

        def toggle():
            hidden = field.cget("show") == ""
            field.configure(show="•" if hidden else "")
            eye.configure(text=t("s_key_show" if hidden else "s_key_hide"))

        eye = self.button(b, t("s_key_show"), toggle)
        eye.grid(row=0, column=1, padx=(10, 0))
        self.button(b, t("s_key_get"), lambda: webbrowser.open(HELP_URL.get(language(), HELP_URL_EN))
                    ).grid(row=0, column=2, padx=(8, 0))

        b = self.section(t("s_files"), t("s_files_hint"))
        b.columnconfigure(1, weight=1)
        self.v_phrases = tk.StringVar(value=cfg["phrases_file"])
        self.v_output = tk.StringVar(value=cfg["output_file"])
        self.label(b, t("s_phrases"), color="muted").grid(row=0, column=0, sticky="w", padx=(0, 14), pady=4)
        self.phrases_menu = ctk.CTkOptionMenu(
            b, values=[""], command=self.pick_phrases, height=38, corner_radius=10, fg_color=C["input"],
            button_color=C["card_hi"], button_hover_color=C["border"], text_color=C["text"], font=self.font(13),
            dropdown_fg_color=C["card"], dropdown_hover_color=C["card_hi"], dropdown_text_color=C["text"],
            dropdown_font=self.font(13), dynamic_resizing=False)
        self.phrases_menu.grid(row=0, column=1, sticky="ew", pady=4)
        self.button(b, t("browse"), self.browse_phrases).grid(row=0, column=2, padx=(10, 0), pady=4, sticky="ew")
        self.label(b, t("s_table"), color="muted").grid(row=1, column=0, sticky="w", padx=(0, 14), pady=4)
        self.entry(b, self.v_output).grid(row=1, column=1, sticky="ew", pady=4)
        self.button(b, t("browse"), self.browse_output).grid(row=1, column=2, padx=(10, 0), pady=4, sticky="ew")

        b = self.section(t("s_filters"), t("s_filters_hint"))
        self.v_numbers = {}
        for i, (name, text) in enumerate((("min_subs", "f_min"), ("max_subs", "f_max"),
                                          ("min_videos_month", "f_videos"), ("lookback_days", "f_days"))):
            cell = ctk.CTkFrame(b, fg_color="transparent")
            cell.grid(row=0, column=i, sticky="ew", padx=(0 if i == 0 else 6, 0 if i == 3 else 6))
            b.columnconfigure(i, weight=1, uniform="f")
            self.label(cell, t(text), 12, color="muted", anchor="w").pack(fill="x")
            self.v_numbers[name] = tk.StringVar(value=str(cfg[name]))
            self.entry(cell, self.v_numbers[name]).pack(fill="x", pady=(4, 0))

        b = self.section(t("s_langs"))
        self.langs = set(cfg["langs"])
        self.chips(b, CHANNEL_LANGS, {n: t("lang_" + n) for n in CHANNEL_LANGS}, lambda n: n in self.langs,
                   lambda n: self.langs.symmetric_difference_update({n}))

        b = self.section(t("s_countries"), t("s_countries_hint"))
        self.v_countries = tk.StringVar(value=", ".join(cfg["exclude_countries"]))
        self.entry(b, self.v_countries, width=300).pack(side="left")

        b = self.section(t("s_chain"), t("s_chain_hint"))
        self.v_chain = tk.BooleanVar(value=bool(cfg["chain"]))
        self.switch(b, t("s_chain_on"), self.v_chain).pack(anchor="w")

        b = self.section(t("s_contacted"), t("s_contacted_hint"))
        self.contacted = self.label(b, "", anchor="w", justify="left")
        self.contacted.pack(side="left", fill="x", expand=True)
        self.button(b, t("refresh"), self.refresh_contacted).pack(side="right")
        self.button(b, t("open_folder"), lambda: open_folder(DIR_CONTACTED)).pack(side="right", padx=(0, 8))

        b = self.section(t("s_done"), t("s_done_hint"))
        self.v_skip = tk.BooleanVar(value=bool(cfg["skip_done_phrases"]))
        self.switch(b, t("s_done_skip"), self.v_skip).pack(side="left")
        self.reset_btn = self.button(b, t("s_done_reset"), self.reset_done, fg_color=C["input"],
                                     hover_color="#3a2524", text_color=C["red"], border_width=1,
                                     border_color="#5a3330")
        self.reset_btn.pack(side="right")

    def leave_settings(self):
        """Everything typed here is saved on the way back. A wrong number keeps the screen open."""
        try:
            self.cfg = self.collect()
        except ValueError as e:
            messagebox.showerror(TITLE, str(e))
            return
        save_json(CONFIG_PATH, self.cfg)
        self.show(self.main)
        if not self.running():
            self.idle_stats()

    def change_language(self, code):
        if self.running() or code == language():
            return
        try:
            self.cfg = self.collect()
        except ValueError as e:
            messagebox.showerror(TITLE, str(e))
            return
        self.cfg["ui_lang"] = code
        save_json(CONFIG_PATH, self.cfg)
        set_language(code)
        self.root.after(20, lambda: (self.build("settings"), self.log(t("log_hello"), "dim")))

    def refresh_phrases(self):
        names = list_files(DIR_PHRASES, PHRASE_EXT)
        cur = self.v_phrases.get()
        if cur and os.path.exists(cur) and not same_path(os.path.dirname(cur), DIR_PHRASES):
            names.append(cur)
        elif names and not (cur and os.path.exists(cur)):
            self.v_phrases.set(os.path.join(DIR_PHRASES, names[-1]))
        cur = self.v_phrases.get()
        inside = cur and same_path(os.path.dirname(cur), DIR_PHRASES)
        self.phrases_menu.configure(values=names or [t("no_phrases")])
        self.phrases_menu.set((os.path.basename(cur) if inside else cur) if names else t("no_phrases"))

    def pick_phrases(self, choice):
        if choice != t("no_phrases"):
            self.v_phrases.set(choice if os.path.isabs(choice) else os.path.join(DIR_PHRASES, choice))

    def browse_phrases(self):
        p = filedialog.askopenfilename(title=t("s_phrases"), initialdir=DIR_PHRASES,
                                       filetypes=[("CSV, TXT", "*.csv *.txt")])
        if p:
            self.v_phrases.set(p)
            self.refresh_phrases()

    def browse_output(self):
        p = filedialog.asksaveasfilename(title=t("s_table"), initialdir=DIR_RESULTS, defaultextension=".xlsx",
                                         confirmoverwrite=False, filetypes=[("Excel", "*.xlsx"), ("CSV", "*.csv")])
        if p:
            self.v_output.set(p)

    def refresh_contacted(self):
        names = list_files(DIR_CONTACTED, CONTACTED_EXT)
        self.contacted.configure(text="\n".join("•  " + n for n in names) or t("folder_empty"))

    def reset_done(self):
        if not self.running() and messagebox.askyesno(TITLE, t("ask_reset")):
            state = State()
            state.done_phrases = set()
            state.save()
            self.log(t("log_reset"), "warn")

    def collect(self):
        c = dict(self.cfg)
        try:
            for name, var in self.v_numbers.items():
                c[name] = max(0, int(var.get().replace(" ", "")))
        except ValueError:
            raise ValueError(t("need_numbers"))
        c["lookback_days"] = max(1, c["lookback_days"])
        c.update(key=self.v_key.get().strip(), phrases_file=self.v_phrases.get().strip(),
                 output_file=self.v_output.get().strip() or os.path.join(DIR_RESULTS, "channels.xlsx"),
                 langs=sorted(self.langs), exclude_countries=parse_countries(self.v_countries.get()),
                 chain=bool(self.v_chain.get()), skip_done_phrases=bool(self.v_skip.get()))
        return c

    # ---------- work ----------
    def running(self):
        return bool(self.worker and self.worker.is_alive())

    def log(self, text, kind="info"):
        self.messages.put(("log", f"{datetime.now():%H:%M:%S}  ", text, kind))

    def open_table(self):
        path = self.cfg["output_file"]
        if os.path.exists(path):
            open_path(path)
        else:
            messagebox.showinfo(TITLE, t("no_table_yet"))

    def start(self):
        if self.running():
            return
        try:
            c = self.collect()
        except ValueError as e:
            messagebox.showerror(TITLE, str(e))
            return
        problem = ("need_key" if not c["key"] else "need_phrases" if not os.path.isfile(c["phrases_file"])
                   else "need_langs" if not c["langs"] else None)
        if problem:
            messagebox.showinfo(TITLE, t(problem))
            return
        save_json(CONFIG_PATH, c)
        self.cfg = c
        self.stop_event.clear()
        self.set_running(True)
        self.worker = threading.Thread(target=self.work, args=(c,), daemon=True)
        self.worker.start()

    def stop(self):
        self.stop_event.set()
        self.status.configure(text=t("status_stopping"))

    def work(self, c):
        log = self.log
        try:
            state = State()
            try:
                phrases = load_phrases(c["phrases_file"])
            except (OSError, ValueError):
                raise ValueError(t("err_phrases"))
            log(t("log_phrases", n=len(phrases)), "dim")
            os.makedirs(os.path.dirname(os.path.abspath(c["output_file"])), exist_ok=True)
            table = Table(c["output_file"])
            if table.channel_ids:
                log(t("log_in_table", n=len(table.channel_ids)), "dim")
            for name in list_files(DIR_CONTACTED, CONTACTED_EXT):
                path = os.path.join(DIR_CONTACTED, name)
                if same_path(path, c["output_file"]):
                    continue
                try:
                    emails, ids = load_contacted(path)
                except Exception:
                    log(t("log_file_failed", file=name), "warn")
                    continue
                table.emails |= emails
                table.channel_ids |= ids
                log(t("log_contacted", file=name, emails=len(emails), ids=len(ids)), "dim")
            api = YouTubeAPI(c["key"], state, log)
            finder = Finder(c, api, table, state, log, self.snapshot, self.stop_event)
            self.snapshot(finder)
            finder.run(phrases)
            log(t("log_done", found=finder.found, chain=finder.chain_found, agency=finder.agency,
                  used=api.searches(), cap=SEARCH_LIMIT))
        except Exception as e:  # show any error in the log instead of closing silently
            log(t("err", e=e), "err")
        finally:
            self.messages.put(("done",))

    def snapshot(self, f):
        self.messages.put(("stats", {
            "found": f.found, "agency": f.agency, "checked": f.checked, "chain_found": f.chain_found,
            "chain_seen": f.chain_seen, "chain_with": f.chain_with, "searches": f.api.searches(),
            "phase": f.phase, "i": f.phrase_i, "total": f.phrase_total, "current": f.current,
            "chain": bool(f.cfg["chain"])}))

    # ---------- updating the screen ----------
    def set_running(self, on):
        if on:
            self.fab.restyle(self.icon("\uE71A", "■", 18), C["card_hi"], C["border"], C["red"], True, self.stop)
            self.status.configure(text=t("status_search"), text_color=C["gold"])
            self.running_note.configure(text=t("running_note"))
            self.hint.configure(text="")
        else:
            self.fab.restyle(self.icon("\uE768", "▶", 20), C["gold"], C["gold_hi"], C["gold_text"], False, self.start)
            self.status.configure(text=t("status_stopped" if self.stop_event.is_set() else "status_done"),
                                  text_color=C["text"])
            self.chip.configure(text=t("chip_done"), text_color=C["muted"], fg_color=C["input"])
            self.running_note.configure(text="")
        self.reset_btn.configure(state="disabled" if on else "normal")

    def set_stat(self, name, value, sub, bar=0.0):
        v, s, b = self.stats[name]
        v.configure(text=value)
        s.configure(text=sub)
        self.set_bar(b, bar)

    def idle_stats(self):
        used = State().today(self.cfg["key"])["searches"] if self.cfg["key"] else 0
        self.set_stat("search", f"{used}/{SEARCH_LIMIT}", t("stat_search_sub"), used / SEARCH_LIMIT)
        if not self.cfg["chain"]:
            self.set_stat("chain", "—", t("stat_off"))
        self.hint.configure(text="" if self.cfg["key"] and self.cfg["phrases_file"] else t("hint_setup"))

    def apply_stats(self, s):
        self.set_stat("found", str(s["found"]), t("stat_checked", n=s["checked"]))
        self.set_stat("agency", str(s["agency"]), t("stat_agency_sub"), s["agency"] / s["found"] if s["found"] else 0)
        self.set_stat("search", f"{s['searches']}/{SEARCH_LIMIT}", t("stat_search_sub"), s["searches"] / SEARCH_LIMIT)
        if s["chain"]:
            self.set_stat("chain", str(s["chain_found"]),
                          t("stat_chain_seen", a=s["chain_with"], b=s["chain_seen"]) if s["chain_seen"]
                          else t("stat_chain_sub"))
        else:
            self.set_stat("chain", "—", t("stat_off"))
        if s["phase"] == "search" and s["current"]:
            self.now_caption.configure(text=t("now_phrase_n", i=min(s["i"] + 1, s["total"]), n=s["total"]))
            self.now_phrase.configure(text=s["current"])
            self.chip.configure(text=t("chip_search"), text_color=C["gold"], fg_color=C["gold_soft"])
        elif s["phase"] == "chain":
            self.now_caption.configure(text=t("now_now"))
            self.now_phrase.configure(text=t("now_chain"))
            self.chip.configure(text=t("chip_chain"), text_color=C["blue"], fg_color=C["blue_soft"])
        if s["phase"] != "done" and not self.stop_event.is_set():
            self.status.configure(text=t("status_chain" if s["phase"] == "chain" else "status_search"))
        self.now_sub.configure(text=t("now_done_phrases", i=s["i"], n=s["total"]) if s["total"] else "")
        self.set_bar(self.now_bar, s["i"] / s["total"] if s["total"] else 0)

    def pump(self):
        """Moves messages from the working thread to the screen."""
        try:
            for _ in range(300):
                m = self.messages.get_nowait()
                if m[0] == "log":
                    box = self.logbox
                    box.configure(state="normal")
                    box.insert("end", m[1], "time")
                    box.insert("end", m[2] + "\n", m[3])
                    if int(box.index("end-1c").split(".")[0]) > 3000:
                        box.delete("1.0", "500.0")
                    box.see("end")
                    box.configure(state="disabled")
                elif m[0] == "stats":
                    self.apply_stats(m[1])
                else:
                    self.set_running(False)
        except queue.Empty:
            pass
        self.root.after(120, self.pump)

    def close(self):
        if self.running():
            if not messagebox.askyesno(TITLE, t("ask_exit")):
                return
            self.stop_event.set()
            self.worker.join(timeout=8)
        self.root.destroy()


def run():
    App().root.mainloop()
