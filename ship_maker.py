"""Ship Maker for the NOD setting.  Run:  python ship_maker.py

Build warships, U-boats, airships, aircraft, tanks, walkers, striders, artillery, infantry weapons, shells, bombs and
torpedoes. Use the Nations button to add your own nations and flags, and the Research button to track the tech tree. Shells, bombs and torpedoes saved in the "designs"
folder show up in the Ammo tab of your ships, planes and tanks. Planes saved there show up in the Aircraft menu of your ships.
The Share button makes a picture card for Discord with the design hidden inside it. Open reads those cards back.
Compare puts two designs side by side. Battle tests who wins and why. Forces groups designs into fleets and armies. Refit keeps the
versions of a design and prices the upgrades. Industry runs a nation's workers on the same calendar as Research: the work
everything takes comes from the worker sheet in industry.txt, which you can edit.

It looks for a newer version on GitHub each time it starts (see updater.py).

Needs only Python itself (3.9 or newer). On Linux you may also need the tkinter package.
"""
if __name__ == "__main__":  # first of all, so that a version with a fault in it can still be mended by the next one
    import updater
    updater.run()

import json
import random
import re
import sys
import time
from pathlib import Path

try:
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk
except ImportError:
    sys.exit("Ship Maker needs tkinter. On Fedora/Bazzite install python3-tkinter, on Ubuntu python3-tk.")

try:
    import industry
except (ValueError, OSError) as e:  # someone edited the worker sheet and a line went wrong
    tk.Tk().withdraw()
    messagebox.showerror("The worker sheet", str(e))
    sys.exit(str(e))
import air_group
import air_menu
import doctrine
import economy
import forces
import munitions
import pane
import parts
import research
import saved_tabs
import share
from chooser import ready
from common import a_an, imbue_text, money, read_design, read_raw, stats, type_name
from budget_menu import BudgetMenu
from builder_menu import TITLE as BUILD, Builder
from compare_menu import CompareMenu
from fight_menu import FightMenu
from forces_menu import ForcesMenu
from kinds import CONTROLS, KINDS, PREFIXED, WEAPONS, bounds, calculate, corner_flag, layout, make_name, to_svg
from munitions import tidy
from nations import NATIONS
from nations_menu import NationsMenu
from refit_menu import RefitMenu
from doctrine_menu import DoctrineMenu
from research_menu import ResearchMenu
from share_menu import ShareMenu

SAVES = Path(__file__).resolve().parent / "designs"
PAPER, PANEL, INK, SOFT = "#EFE7D3", "#F8F4E9", "#1B1B1B", "#5A5344"
GOOD, WARN, BAD = "#3E6B2F", "#8A5A00", "#A32D2D"
COLOURS = {"Guns": "#7C838B", "Small guns": "#5FA8A0", "Quarters": "#4E6B3A", "Shells": "#D9A441", "Stores": "#8B5E34", "Power": "#B5472F", "Command": "#1F4E79", "Hull and fittings": "#7C838B", "Frame and skin": "#7C838B", "Engines": "#B5472F", "Fuel": "#2A2D31", "Armour": "#1F4E79",
           "Guns and ammo": "#D9A441", "Bombs and guns": "#D9A441", "Aircraft": "#4E6B3A", "Torpedoes and mines": "#8C4B3A", "Crew and cargo": "#6E8B5A", "Crew and fighters": "#4E6B3A",
           "Batteries": "#5FA8A0", "Weapons": "#D9A441", "Tech": "#8B5E83", "Mines and tech": "#8B5E83", "Crew and armour": "#1F4E79", "Frame and wings": "#7C838B",
           "Barrel": "#7C838B", "Carriage": "#4E6B3A", "Shield": "#1F4E79", "Ammunition": "#D9A441", "Action": "#B5472F", "Stock": "#8B5E34", "Stand": "#1F4E79", "Casing": "#7C838B", "Filling": "#B5472F",
           "Tanks": "#7C838B", "Warhead": "#B5472F", "Cargo": "#8B5E34", "Hose and nozzle": "#1F4E79", "Body": "#7C838B", "Legs": "#4E6B3A", "Breech": "#D9A441", "Cradle": "#4E6B3A", "Plate": "#1F4E79", "Lining": "#8B5E34", "Springs": "#A9683B", "Wheels": "#4E6B3A", "Tracks": "#2A2D31", "Gears": "#D9A441", "Set": "#4E6B3A", "Aerial": "#D9A441", "Loading gear": "#B5472F", "Motor and fittings": "#4E6B3A",
           "Block and cylinders": "#7C838B", "Crankshaft": "#2A2D31", "Cooling and pumps": "#5FA8A0", "Boiler": "#2A2D31", "Cylinders": "#7C838B", "Turbine": "#B5472F", "Condenser and pumps": "#5FA8A0", "Compressor": "#4F86A6", "Burners": "#D9A441", "Shield": "#1F4E79", "Reactor": "#5FA8A0", "Hull and tracks": "#7C838B", "Crew and tech": "#8B5E83"}


def nice(v):
    return f"{v:g}"


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Ship Maker")
        self.geometry("1360x820")
        self.minsize(1180, 740)
        self.configure(bg=PANEL)
        style = ttk.Style(self)
        style.theme_use("clam")
        base = ("Segoe UI" if sys.platform == "win32" else "DejaVu Sans", 11)
        self.base = base
        self.option_add("*Font", base)
        style.configure(".", background=PANEL, foreground=INK, font=base)
        style.configure("TNotebook.Tab", padding=(4, 5), font=(base[0], 10))
        style.map("TNotebook.Tab", background=[("selected", PANEL), ("!selected", "#DDD5C1")])
        style.configure("TButton", padding=(8, 5), width=-9)
        style.configure("Bar.TButton", padding=(7, 5), width=-6)
        style.configure("Small.TButton", padding=(3, 1), width=-6, font=(self.base[0], 9))
        ready(self)
        pane.install(self)
        nation = list(NATIONS)[-1]
        self.d = dict(KINDS["Warship"].PRESETS["Heavy cruiser"], name=make_name("Warship", nation), nation=nation)
        self.vars, self.job, self.walking, self.hints, self.back = {}, None, None, {}, None
        self.air = False  # True while a ship's Aircraft menu is open
        self.scale = self.scale_for = None  # how far the drawing is zoomed in, and for which sheet
        self.known = set(NATIONS)
        trouble = research.load_state()
        broke = economy.load_state()
        lost = doctrine.load_state()
        self.build()
        self.load(self.d)
        if trouble:
            pane.showwarning("Research", trouble)
        if broke:
            pane.showwarning("Industry", broke)
        if lost:
            pane.showwarning("Doctrines", lost)

    # window ---------------------------------------------------------------
    def build(self):
        bar = ttk.Frame(self, padding=(10, 8))
        bar.pack(fill="x")
        for group in ((("Surprise me", self.surprise), ("Open", self.open), ("Save", self.save), ("Share", self.share)),
                      (("Compare", self.compare), ("Battle", self.battle), ("Forces", self.forces), ("Refit", self.refit)),
                      (("Nations", self.nations), ("Research", self.research), ("Industry", self.budget), ("Doctrines", self.doctrines))):
            for text, cmd in group:
                ttk.Button(bar, text=text, command=cmd, style="Bar.TButton").pack(side="left", padx=1)
            ttk.Separator(bar, orient="vertical").pack(side="left", fill="y", padx=4, pady=3)
        self.walk_button = ttk.Button(bar, text="Walk", command=self.toggle_walk, style="Bar.TButton")

        body = ttk.Frame(self)
        body.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        self.left = ttk.Frame(body, width=510)
        self.left.pack(side="left", fill="y")
        self.left.pack_propagate(False)
        right = ttk.Frame(body)
        right.pack(side="left", fill="both", expand=True, padx=(12, 0))

        head = ttk.Frame(self.left)
        head.pack(fill="x", pady=(0, 8))
        self.name, self.nation = tk.StringVar(), tk.StringVar()
        ttk.Label(head, text="Build a").grid(row=0, column=0, sticky="w")
        self.kind = ttk.Combobox(head, values=[k for kind in KINDS for k in ((kind, CARRIER) if kind == "Warship" else (kind,))], state="readonly", height=29)
        self.kind.grid(row=0, column=1, columnspan=2, padx=(6, 0), pady=2, sticky="ew")
        self.kind.bind("<<ComboboxSelected>>", self.use_kind)
        ttk.Label(head, text="Start from").grid(row=1, column=0, sticky="w")
        self.preset = ttk.Combobox(head, state="readonly", height=20)
        self.preset.grid(row=1, column=1, columnspan=2, padx=(6, 0), pady=2, sticky="ew")
        self.preset.bind("<<ComboboxSelected>>", self.use_preset)
        head.columnconfigure(1, weight=1)
        ttk.Label(head, text="Name").grid(row=2, column=0, sticky="w")
        ttk.Entry(head, textvariable=self.name, width=23).grid(row=2, column=1, padx=6, pady=2, sticky="ew")
        ttk.Button(head, text="Random", command=self.rename, width=8).grid(row=2, column=2)
        ttk.Label(head, text="Nation").grid(row=3, column=0, sticky="w")
        nat = self.nation_box = ttk.Combobox(head, textvariable=self.nation, values=list(NATIONS), state="readonly", width=21)
        nat.grid(row=3, column=1, columnspan=2, padx=(6, 0), pady=2, sticky="ew")
        self.name.trace_add("write", lambda *_: self.changed("name", self.name.get()))
        self.nation.trace_add("write", lambda *_: self.changed("nation", self.nation.get()))
        self.return_bar = ttk.Frame(self.left)  # only shown while designing ammunition for something
        self.use_button = ttk.Button(self.return_bar, command=self.use_ammo)
        self.use_button.pack(side="left", fill="x", expand=True, padx=(0, 6))
        ttk.Button(self.return_bar, text="Cancel", command=self.cancel_ammo).pack(side="left")
        self.sides = tk.Frame(self.left, bg=PANEL)  # only shown for warships: the ship herself, or her planes
        self.ship_button, self.air_button = (tk.Button(self.sides, relief="flat", borderwidth=0, pady=6, font=(self.base[0], 11, "bold"), cursor="hand2", command=lambda on=on: self.show_air(on)) for on in (False, True))
        for b in (self.air_button, self.ship_button):
            b.pack(side="left", fill="x", expand=True, padx=(0, 3))
        self.air_page = air_menu.AirPage(self)
        self.tabs = ttk.Notebook(self.left)
        self.tabs.pack(fill="both", expand=True)

        self.canvas = tk.Canvas(right, height=200, bg=PAPER, highlightthickness=1, highlightbackground="#C9BFA6")
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Configure>", lambda e: self.later())
        self.builder = Builder(self, right)
        self.verdict = tk.Label(right, anchor="w", bg=PANEL, font=(self.base[0], 13, "bold"))
        self.verdict.pack(fill="x", pady=(8, 2))
        self.notes = tk.Label(right, anchor="nw", justify="left", bg=PANEL, fg=SOFT, height=3)
        self.notes.pack(fill="x")
        self.tech = tk.Label(right, anchor="nw", justify="left", bg=PANEL, fg=SOFT, height=2, cursor="hand2")
        self.tech.pack(fill="x")
        self.tech.bind("<Button-1>", lambda e: self.research((self.r["missing"] or self.r["needs"] or [None])[0]))
        self.work = tk.Label(right, anchor="w", justify="left", bg=PANEL, fg=SOFT, cursor="hand2")
        self.work.pack(fill="x")
        self.work.bind("<Button-1>", lambda e: self.budget())
        self.weights = tk.Canvas(right, height=62, bg=PANEL, highlightthickness=0)
        self.weights.pack(fill="x", pady=(4, 6))
        grid = ttk.Frame(right)
        grid.pack(fill="x")
        self.cells = []
        for i in range(12):
            f = tk.Frame(grid, bg="#ECE4D0", padx=10, pady=5)
            f.grid(row=i // 4, column=i % 4, sticky="nsew", padx=3, pady=3)
            a = tk.Label(f, bg="#ECE4D0", fg=SOFT, anchor="w", font=(self.base[0], 10))
            b = tk.Label(f, bg="#ECE4D0", fg=INK, anchor="w", font=(self.base[0], 13, "bold"))
            a.pack(fill="x")
            b.pack(fill="x")
            self.cells.append((a, b))
        for c in range(4):
            grid.columnconfigure(c, weight=1, uniform="x")

    def build_tabs(self):
        for t in self.tabs.tabs():
            self.nametowidget(t).destroy()
        self.vars, self.hints = {}, {}
        self.gone = parts.hidden(self.d)  # what a fitted part has taken over
        spec = CONTROLS[self.d["kind"]]
        if self.d["kind"] == "Warship":  # the planes have a menu of their own
            spec = {t: rows for t, rows in spec.items() if (t in air_group.TABS) == self.air and (self.d["flightdeck"] or t not in ("Hangar", "Bombs", "Fuel and stores"))}
        spec = {t: rows for t, rows in spec.items() if any(row[0] not in self.gone for row in rows)}
        own = self.builder.kind
        self.builder.show()
        if own:  # its sections take the place of these tabs
            self.builder.fill(self.page(BUILD))
            spec = {t: rows for t, rows in spec.items() if t not in own.tabs}
        many = len(spec) > 8  # squeeze the tabs so every name fits
        ttk.Style(self).configure("TNotebook.Tab", padding=(2 if many else 5, 5), font=(self.base[0], 9 if many else 10))
        for title, rows in spec.items():
            page = self.page(title)
            if title == air_menu.TITLE:
                self.air_page.fill(page)
                continue
            if title in self.r.get("hints", {}):
                self.hints[title] = ttk.Label(page, wraplength=450, foreground=SOFT)
                self.hints[title].pack(fill="x", pady=(0, 6))
            for row in rows:
                if row[0] not in self.gone:
                    self.control(page, *row)
            if title != "Magic":
                self.tab_saver(page, title, [row for row in rows if row[0] not in self.gone])
            if title == "Magic":
                ttk.Label(page, wraplength=400, foreground=SOFT, text="Enchanting is 1 for 1: enchanting all of something takes as much work again as building it. "
                          "Anything that takes more than 1,000 worker-weeks needs educated mages to do it. Ordinary workers can manage the rest. "
                          "A fully enchanted machine can take on three of its size.").pack(fill="x", pady=(14, 0))
            self.wheel(page)

    def page(self, title):
        """A tab that scrolls when its controls are taller than the window."""
        outer = ttk.Frame(self.tabs)
        self.tabs.add(outer, text=title)
        view = tk.Canvas(outer, bg=PANEL, highlightthickness=0, width=100, height=100)
        slide = ttk.Scrollbar(outer, orient="vertical", command=view.yview)
        view.pack(side="left", fill="both", expand=True)
        page = ttk.Frame(view, padding=(12, 8))
        item = view.create_window(0, 0, anchor="nw", window=page)
        view.configure(yscrollcommand=slide.set)

        def fit(_=None):
            tall = page.winfo_reqheight() > view.winfo_height() + 1
            view.itemconfigure(item, width=view.winfo_width())
            view.configure(scrollregion=(0, 0, 1, max(page.winfo_reqheight(), view.winfo_height())))
            if tall and not slide.winfo_ismapped():
                slide.pack(side="right", fill="y", before=view)
            elif not tall and slide.winfo_ismapped():
                slide.pack_forget()
                view.yview_moveto(0)

        page.bind("<Configure>", fit)
        view.bind("<Configure>", fit)
        page.wheel = lambda e: view.yview_scroll(-1 if e.num == 4 or e.delta > 0 else 1, "units") or "break" if slide.winfo_ismapped() else None
        return page

    def wheel(self, page):
        """The mouse wheel scrolls the tab, wherever the pointer is on it."""
        def bind(w):
            for event in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
                w.bind(event, page.wheel)
            for c in w.winfo_children():
                bind(c)
        bind(page)
        page.master.bind("<MouseWheel>", page.wheel)

    def control(self, page, key, label, *spec):
        if not spec:
            v = tk.BooleanVar(value=self.d[key])
            ttk.Checkbutton(page, text=label, variable=v, command=lambda: self.changed(key, v.get())).pack(anchor="w", pady=4)
        elif isinstance(spec[0], list):
            ttk.Label(page, text=label).pack(anchor="w", pady=(2, 1))
            v = tk.StringVar(value=self.d[key])
            box = ttk.Combobox(page, textvariable=v, values=spec[0], state="readonly")
            box.pack(fill="x", pady=(0, 5))
            box.bind("<<ComboboxSelected>>", lambda e: self.changed(key, v.get()))
            if key in munitions.KEYS:
                ttk.Button(page, text=f"Design {a_an(munitions.KEYS[key])} for this", width=26, command=lambda: self.design_ammo(key)).pack(anchor="e", pady=(0, 6))
        else:
            lo, hi, step, unit = spec
            top = ttk.Frame(page)
            top.pack(fill="x", pady=(5, 0))
            ttk.Label(top, text=label).pack(side="left")
            ttk.Label(top, text=unit, width=5).pack(side="right")
            v = tk.StringVar(value=nice(self.d[key]))
            entry = ttk.Entry(top, textvariable=v, width=7, justify="right")
            entry.pack(side="right", padx=4)
            scale = ttk.Scale(page, from_=lo, to=hi, value=self.d[key])
            scale.pack(fill="x", pady=(2, 5))

            def put(x):
                x = tidy(x, lo, hi, step)
                v.set(nice(x))
                self.changed(key, x)
                return x

            def typed(_=None):
                try:
                    scale.set(put(float(v.get().replace(",", "."))))
                except ValueError:
                    v.set(nice(self.d[key]))

            scale.configure(command=lambda s: put(float(s)))
            entry.bind("<Return>", typed)
            entry.bind("<FocusOut>", typed)
        self.vars[key] = v

    def tab_saver(self, page, title, rows, older=()):
        """The line at the bottom of a tab that saves its settings, or puts saved ones on."""
        ttk.Separator(page).pack(fill="x", pady=(12, 6))
        ttk.Label(page, foreground=SOFT, text=f"Saved “{title}” settings").pack(anchor="w")
        line = ttk.Frame(page)
        line.pack(fill="x", pady=(3, 2))
        have = {n: x for t in older for n, x in saved_tabs.fitting(t, [row for row in rows if row in CONTROLS[self.d["kind"]].get(t, [])]).items()}  # from before there were sections
        have.update(saved_tabs.fitting(title, rows))
        box = ttk.Combobox(line, values=list(have), state="readonly" if have else "disabled", width=14)
        box.pack(side="left", fill="x", expand=True)
        box.set("Choose one to use it" if have else "None saved yet")
        box.bind("<<ComboboxSelected>>", lambda e: self.use_tab(have[box.get()][1], box.get()))
        ttk.Button(line, text="Save these", width=10, command=lambda: self.save_tab(title, rows)).pack(side="left", padx=(6, 0))
        if have:
            ttk.Button(line, text="Delete", width=7, command=lambda: self.forget_tab(title, have)).pack(side="left", padx=(4, 0))

    def save_tab(self, title, rows):
        name = pane.askstring("Save these settings", f"What should these “{title}” settings be called?", parent=self)
        if not name or not name.strip():
            return
        name = " ".join(name.split())[:50]
        if name in saved_tabs.fitting(title, rows) and not pane.askyesno("Replace it?", f"You already have “{title}” settings called {name}. Replace them?"):
            return
        try:
            saved_tabs.save(name, title, rows, self.d)
        except OSError as e:
            pane.showerror("Can't save that", str(e))
            return
        self.rebuild()

    def use_tab(self, values, name):
        """Puts a saved tab onto this design."""
        self.d.update(values)
        self.r = calculate(self.d)
        self.rebuild()
        self.later()

    def forget_tab(self, title, have):
        name = pane.askstring("Delete saved settings", f"Type the name of the “{title}” settings to delete:\n" + ", ".join(have), parent=self)
        name = " ".join((name or "").split())
        if not name:
            return
        if name not in have:
            pane.showinfo("Not found", f"There are no “{title}” settings called {name}.")
            return
        try:
            saved_tabs.forget(have[name][0])
        except OSError as e:
            pane.showerror("Can't delete that", str(e))
        self.rebuild()

    def rebuild(self):
        """Draws the controls again, and stays on the same tab at the same place."""
        here = self.tabs.tab(self.tabs.select(), "text") if self.tabs.tabs() else None
        self.build_tabs()
        self.go_to_tab(here)

    def go_to_tab(self, title):
        for t in self.tabs.tabs():
            if self.tabs.tab(t, "text") == title:
                self.tabs.select(t)

    # changes --------------------------------------------------------------
    def load(self, d, air=None):
        """air: whether to show a ship's planes. Carriers open on them."""
        munitions.refresh()
        self.d = dict(d)
        self.scale_for = None
        for key, kind in munitions.KEYS.items():  # the file it used may have been deleted
            if key in self.d and self.d[key] not in munitions.LIBRARY[kind] and self.d[key] not in munitions.TAKEN:
                self.d[key] = KINDS[d["kind"]].DEFAULT[key]
        if self.back and d["kind"] != self.back["kind"]:
            self.back = None
        if self.back:
            self.use_button.config(text=f"Use it in {self.back['design']['name']}")
            self.return_bar.pack(fill="x", pady=(0, 8), before=self.tabs)
        else:
            self.return_bar.pack_forget()
        self.r = calculate(self.d)
        self.kind.set(kind_name(d))
        self.preset.config(values=presets_for(kind_name(d)))
        if self.preset.get() not in presets_for(kind_name(d)):
            self.preset.set("")
        if d["kind"] in ("Walker", "Strider"):
            self.walk_button.pack(side="left", padx=3)
        else:
            self.stop_walk()
            self.walk_button.pack_forget()
        self.air = d["kind"] == "Warship" and (d["flightdeck"] if air is None else air)
        if d["kind"] == "Warship":
            self.sides.pack(fill="x", pady=(0, 6), before=self.tabs)
        else:
            self.sides.pack_forget()
        self.build_tabs()
        self.name.set(d["name"])
        self.nation.set(d["nation"])
        self.later()

    def changed(self, key, value):
        if self.d.get(key) != value:
            self.d[key] = value
            parts.chosen(self.d, key, self.r)
            if parts.hidden(self.d) != self.gone or (key == "type" and self.d["kind"] == "Engine"):  # another engine type, or a part of your own, needs other controls
                self.r = calculate(self.d)
                self.after_idle(self.rebuild)
            if key == "flightdeck" and self.d["kind"] == "Warship":  # she turned into a carrier, or stopped being one
                self.kind.set(kind_name(self.d))
                self.preset.config(values=presets_for(kind_name(self.d)))
                self.preset.set("")
                self.after_idle(self.rebuild)
            self.later()

    def later(self):
        if self.job:
            self.after_cancel(self.job)
        self.job = self.after(25, self.refresh)

    def use_kind(self, _=None):
        first = presets_for(self.kind.get())[0]
        self.preset.set(first)
        self.start(KINDS["Warship" if self.kind.get() == CARRIER else self.kind.get()].PRESETS[first])

    def use_preset(self, _=None):
        self.start(KINDS[self.d["kind"]].PRESETS[self.preset.get()])

    def start(self, preset):
        d = dict(preset, name=make_name(preset["kind"], self.nation.get()), nation=self.nation.get())
        if d.get("flightdeck"):  # the nation may have its own idea of what a carrier takes to sea
            usual = saved_tabs.usual(d["nation"], CONTROLS["Warship"][air_menu.TITLE])
            if air_group.listed(usual):
                munitions.refresh()
                d.update({f"{k}{i}": v for i in air_group.SLOTS for k, v in (("n", 0), ("w", 1))})
                d.update(usual)
                d.update(air_group.fitted(d, lambda e: True, grow=False))
        self.load(d)

    def toggle_air(self):
        self.show_air(not self.air)

    def show_air(self, on):
        """Swaps between the ship and the planes she carries."""
        if on != self.air:
            self.air = on
            self.build_tabs()
            self.later()

    def mark_sides(self):
        n = self.r["air"].n
        for b, text, on in ((self.ship_button, "The ship", not self.air), (self.air_button, f"Aircraft ({n})", self.air)):
            b.config(text=text, bg="#1F4E79" if on else "#DDD2B6", fg="white" if on else INK, activebackground="#1F4E79" if on else "#CFC2A0", activeforeground="white" if on else INK)

    # designing ammunition for a vehicle ------------------------------------
    def design_ammo(self, key):
        """Leaves the vehicle for a moment to design what it fires or drops."""
        kind, ship = munitions.KEYS[key], dict(self.d)
        old = munitions.LIBRARY[kind].get(ship[key])
        first = next(iter(KINDS[kind].PRESETS))
        if kind == "Aircraft":  # start from something that can fly from this ship
            first = "Carrier fighter" if ship["flightdeck"] else "Torpedo seaplane"
        new = dict(old or (parts.start(ship, key, self.r) if kind in parts.PARTS else KINDS[kind].PRESETS[first]), nation=ship["nation"])
        mine = bool(old) and old["name"] not in KINDS[kind].PRESETS
        if not mine:
            new["name"] = make_name(kind, ship["nation"])
        if kind == "Shell":
            cal = ship.get("seccal") if key == "secshell" else ship.get("gun", ship.get("cal"))
            if cal:
                new["cal"] = tidy(cal, 2, 60, 0.1)
        self.back = {"kind": kind, "key": key, "design": ship, "preset": self.preset.get(), "editing": new["name"] if mine else None,
                     "outer": self.back, "air": self.air, "tab": self.tabs.tab(self.tabs.select(), "text")}  # a plane can have its own bomb designed, so this can nest
        self.preset.set("")
        self.load(new)

    def use_ammo(self):
        """Saves the ammunition and goes back to the vehicle with it loaded."""
        d, back = dict(self.d, name=self.d["name"].strip()), self.back
        if not calculate(d)["ok"]:
            pane.showerror("Not ready", "This design doesn't work yet. Fix the problems in red first.")
            return
        if not self.name_free(d):
            return
        if d["name"] in munitions.LIBRARY[d["kind"]] and d["name"] != back["editing"] and not pane.askyesno("Replace it?", f"You already have {a_an(d['kind'])} called {d['name']}. Replace it?"):
            return
        try:
            SAVES.mkdir(exist_ok=True)
            munitions.store(d)
        except OSError as e:
            pane.showerror("Can't save that", str(e))
            return
        self.go_back(d["name"])

    def cancel_ammo(self):
        self.go_back(None)

    def go_back(self, name):
        back = self.back
        self.back = back["outer"]
        ship = back["design"]
        munitions.refresh()
        if name:
            ship[back["key"]] = name
            parts.chosen(ship, back["key"])
        self.load(ship, back["air"])
        self.preset.set(back["preset"])
        self.go_to_tab(back["tab"])

    def name_free(self, d):
        """Built-in planes, shells, engines and so on keep their names."""
        if d["kind"] in munitions.BUILDERS and (not d["name"].strip() or d["name"] in KINDS[d["kind"]].PRESETS or d["name"] in munitions.TAKEN):
            pane.showerror("Pick another name", "Give it a name of its own first. That one is empty or belongs to a built-in design.")
            return False
        return True

    def rename(self):
        self.name.set(make_name(self.d["kind"], self.nation.get()))

    def surprise(self):
        self.preset.set("")
        self.load(random_design(self.d["kind"], presets_for(self.kind.get())))

    def nations(self):
        if getattr(self, "menu", None) and self.menu.winfo_exists():
            self.menu.lift()
        else:
            self.menu = NationsMenu(self, self.nations_changed)

    def research(self, tech=None):
        if getattr(self, "lab", None) and self.lab.winfo_exists():
            self.lab.lift()
            self.lab.go_to(self.nation.get(), tech)
        else:
            self.lab = ResearchMenu(self, tech)

    def budget(self):
        if self.showing("paying"):
            self.paying.lift()
            self.paying.show(self.nation.get())
        else:
            self.paying = BudgetMenu(self)

    def doctrines(self, bring=None):
        self.window("teaching", lambda app: DoctrineMenu(app, bring))

    def showing(self, key):
        """Is this window open?"""
        w = getattr(self, key, None)
        return bool(w and w.winfo_exists())

    def advance(self, weeks, parent=None):
        """Game time goes by: every nation gets its RP, and its workers build. Returns what was finished."""
        research.advance(weeks)
        news = economy.advance(weeks)
        self.keep_research(parent)
        self.keep_budget(parent)
        if self.showing("lab") and parent is not self.lab:
            self.lab.refresh()
        if self.showing("paying") and parent is not self.paying:
            self.paying.told(news)
        return news

    def keep_budget(self, parent=None):
        try:
            economy.save_state()
        except OSError as e:
            pane.showerror("Can't save the industry", str(e), parent=parent or self)

    def nations_changed(self, old, new):
        """Called when a nation is added, edited, renamed or removed."""
        if old in economy.STATE and old not in NATIONS and new not in self.known:
            economy.STATE[new] = economy.STATE.pop(old)
            for j in economy.STATE[new]["queue"] + economy.STATE[new]["owned"]:
                for d in (j.get("design"), j.get("old")):
                    if d:
                        d["nation"] = new
            self.keep_budget()
        saved = research.STATE["nations"]
        if old in saved and old not in NATIONS and new not in self.known:  # renamed, so its research moves with it
            saved[new] = saved.pop(old)
            self.keep_research()
        uses = doctrine.STATE["nations"]
        if old in uses and old not in NATIONS and new not in self.known:
            uses[new] = uses.pop(old)
            try:
                doctrine.save_state()
            except OSError as e:
                pane.showerror("Can't save the doctrines", str(e), parent=self)
        self.known = set(NATIONS)
        if self.showing("teaching"):
            self.teaching.nations_changed()
        if getattr(self, "lab", None) and self.lab.winfo_exists():
            self.lab.nations_changed()
        if self.showing("paying"):
            self.paying.nations_changed()
        self.nation_box.config(values=list(NATIONS))
        if self.nation.get() == old or old is None:
            self.nation.set(new)
        self.later()

    def keep_research(self, parent=None):
        try:
            research.save_state()
        except OSError as e:
            pane.showerror("Can't save the research", str(e), parent=parent or self)

    # walking animation ----------------------------------------------------
    def toggle_walk(self):
        if self.walking:
            self.stop_walk()
        else:
            self.walk_button.config(text="Stop")
            self.phase, self.last = self.d["pose"] / 100, time.monotonic()
            self.walking = self.after(1, self.walk)

    def stop_walk(self):
        if self.walking:
            self.after_cancel(self.walking)
            self.walking = None
            self.walk_button.config(text="Walk")
            self.later()

    def walk(self):
        now = time.monotonic()
        self.phase = (self.phase + min(0.2, now - self.last) / self.r["cycle"]) % 1
        self.last = now
        self.draw(self.r)
        self.walking = self.after(30, self.walk)

    # results --------------------------------------------------------------
    def refresh(self):
        self.job = None
        r = self.r = calculate(self.d)
        self.draw(r)
        if r["ok"]:
            self.verdict.config(text=f"{KINDS[self.d['kind']].good}: a working {type_name(r['type'])}", fg=GOOD)
        else:
            self.verdict.config(text="This design doesn't work yet", fg=BAD)
        notes = r["bad"] + r["warn"]
        if self.air:  # the planes' problems first
            notes = sorted(r["bad"], key=lambda n: n not in r["air"].bad) + sorted(r["warn"], key=lambda n: n not in r["air"].warn)
        self.notes.config(text="\n".join("• " + n for n in notes[:3]) or "No problems found.", fg=BAD if r["bad"] else (WARN if notes else SOFT))
        self.tech.config(text=tech_text(self.d, r), fg=WARN if r["missing"] else SOFT, wraplength=max(300, self.canvas.winfo_width() - 10))
        self.work.config(text="Work: " + industry.sentence(self.d, r), wraplength=max(300, self.canvas.winfo_width() - 10))
        self.bar(r)
        self.builder.refresh()
        if self.d["kind"] == "Warship":
            self.mark_sides()
            if self.air:
                self.air_page.refresh()
        for title, label in self.hints.items():
            label.config(text=r["hints"][title])
        if self.showing("refitting"):
            self.refitting.refresh()
        for (a, b), (x, y) in zip(self.cells, air_group.stats(self.d, r, money) if self.air else stats(self.d, r)):
            a.config(text=x)
            b.config(text=y)

    def zoom(self, fit, sheet):
        """Keeps the scale still while you drag a slider, so a wider design looks wider and not shorter.
        It only changes when the drawing runs out of room or gets very small."""
        if self.scale_for != sheet or self.scale < 0.5 * fit:
            self.scale, self.scale_for = fit * 0.85, sheet
        self.scale = min(self.scale, fit)
        return self.scale

    def draw(self, r):
        c = self.canvas
        c.delete("all")
        w, h = c.winfo_width(), c.winfo_height()
        if w < 50:
            return
        c.create_text(16, 12, anchor="nw", text=self.d["name"], font=("Georgia", 18), fill=INK)
        c.create_text(16, 42, anchor="nw", text=f"{r['type']}, {self.d['nation']}", fill=SOFT)
        if self.builder.kind:  # the strip of sections takes most of the room, so the picture goes beside the name
            left = c.bbox("all")[2] + 16
            for tx, ty, k, shapes, _ in layout(self.d, r, max(120, w - left - 130), h - 12, None, lambda fit: self.zoom(fit, (w, h, False)), 5):
                self.shapes(shapes, tx + left, ty + 6, k)
            self.shapes(corner_flag(self.d, w, 104), 0, 0, 1)
            return
        views = air_group.views(self.d, r) if self.air else None
        placed = layout(dict(self.d, pose=self.phase * 100) if self.walking else self.d, r, w, h - (100 if views else 66), views, lambda fit: self.zoom(fit, (w, h, self.air)))
        x = 16
        key = air_group.legend(self.d, r) if views else []
        if sum(len(text) * 8 + 38 for _, text in key) > w - 20:  # too many for one line, so only the numbers
            key = [(colour, text.split(" ")[0]) for colour, text in key]
        for colour, text in key:
            c.create_rectangle(x, h - 24, x + 14, h - 10, fill=colour, outline=INK)
            x = c.bbox(c.create_text(x + 20, h - 17, anchor="w", text=text, fill=INK, font=(self.base[0], 10)))[2] + 18
        for (title, _, _), (_, ty, k, shapes, _) in zip(views or [], placed):
            c.create_text(16, ty + 66 - k * bounds(shapes)[3] - 3, anchor="sw", text=title, fill=SOFT, font=(self.base[0], 10))
        for tx, ty, k, shapes, water in placed:
            ty += 66
            if water:
                c.create_line(0, ty, w, ty, fill="#4F86A6", width=2)
            self.shapes(shapes, tx, ty, k)
        self.shapes(corner_flag(self.d, w, 104), 0, 0, 1)

    def shapes(self, shapes, tx, ty, k, canvas=None):
        c = canvas or self.canvas
        for kind, p, *st in shapes:
            if kind == "frame":
                continue
            if kind == "oval":
                c.create_oval(tx + k * p[0], ty - k * p[3], tx + k * p[2], ty - k * p[1], fill=st[0], outline=st[1] if st[2] else "", width=st[2])
                continue
            pts = [q for x, y in p for q in (tx + k * x, ty - k * y)]
            if kind == "poly":
                c.create_polygon(pts, fill=st[0], outline=st[1] if st[2] else "", width=st[2])
            else:
                c.create_line(pts, fill=st[0], width=max(1, k * st[1]) if kind == "thick" else st[1])

    def bar(self, r):
        c = self.weights
        c.delete("all")
        w = max(200, c.winfo_width())
        full = max(r["capacity"], r["total"])
        x = 0
        for name, v in r["parts"].items():
            x2 = x + w * v / full
            c.create_rectangle(x, 0, x2, 24, fill=COLOURS.get(name, "#8B5E83"), outline=PANEL)
            x = x2
        c.create_rectangle(x, 0, w - 1, 24, outline="#B9AF97")
        lim = w * r["capacity"] / full
        if r["spare"] < 0:
            c.create_rectangle(lim - 3, 0, lim + 1, 30, fill=BAD, outline="")
        x = 0
        items = [(n, v) for n, v in r["parts"].items() if v >= 0.005 * full] + ([("Unused", r["spare"])] if r["spare"] > 0 else [])
        for i, (name, v) in enumerate(items):
            c.create_rectangle(x, 38, x + 12, 50, fill=COLOURS.get(name, PANEL), outline="#8A8270")
            t = c.create_text(x + 17, 44, anchor="w", fill=INK, text=f"{name} {100*v/full:.0f}%", font=(self.base[0], 9))
            x = c.bbox(t)[2] + 12

    # files ----------------------------------------------------------------
    def filename(self):
        return re.sub(r"[^\w \-]", "", self.d["name"]).strip() or "ship"

    def save(self):
        if not self.name_free(self.d):
            return
        SAVES.mkdir(exist_ok=True)
        p = filedialog.asksaveasfilename(initialdir=SAVES, initialfile=self.filename(), defaultextension=".json", filetypes=[("Ship design", "*.json")])
        if p:
            Path(p).write_text(json.dumps(munitions.pack(self.d), indent=2, ensure_ascii=False), encoding="utf-8")
            munitions.refresh()

    def open(self):
        SAVES.mkdir(exist_ok=True)
        p = filedialog.askopenfilename(initialdir=SAVES, filetypes=[("Cards and designs", "*.png *.json *.webp *.jpg"), ("Any file", "*")])
        if p:
            self.bring_in(lambda: share.read_file(p))

    def paste_code(self, parent=None):
        """Loads a design from a code copied out of a chat."""
        try:
            text = self.clipboard_get()
        except tk.TclError:  # empty, or a picture
            text = ""
        return self.bring_in(lambda: share.read_code(text), parent)

    def bring_in(self, read, parent=None):
        """Opens a design from anywhere. If it's from a nation you don't have, offers to add that too."""
        try:
            raw = read()
            name, wanted = share.stranger(raw), raw.get("nation")
            if name and pane.askyesno("New nation", f"This {raw['kind'].lower() if raw['kind'] in ('Force', 'Doctrine') else 'design'} belongs to {name}, which you don't have yet. Add {name} to your nations, with its flag and colours?", parent=parent or self):
                share.settle(raw)
                self.nations_changed(name, name)
                name = None
            if raw["kind"] == "Doctrine":
                d = doctrine.read(raw)
                if parent:
                    parent.after(1, parent.destroy)
                self.doctrines(d)
                return True
            if raw["kind"] == "Force":
                f = forces.read(raw)
                if parent:
                    parent.after(1, parent.destroy)
                self.forces(f)
                return True
            d = read_raw(raw)
            self.load(d)
            if isinstance(wanted, str) and wanted != d["nation"] and wanted.casefold() != d["nation"].casefold():
                more = "" if name else " Codes don't carry nations. Ask for the picture card to get the nation too." if "home" not in raw else ""
                pane.showinfo("Different nation", f"You don't have {wanted[:40]}, so this design now belongs to {d['nation']}.{more}", parent=parent or self)
            return True
        except (ValueError, OSError) as e:
            pane.showerror("Can't open that", str(e), parent=parent or self)
            return False

    def numbers(self, d, r):
        return stats(d, r)

    def window(self, key, make):
        """Opens one of the extra windows, or a fresh copy of it if it's already open."""
        old = getattr(self, key, None)
        if old and old.winfo_exists():
            old.destroy()
        setattr(self, key, make(self))

    def compare(self):
        self.window("comparing", CompareMenu)

    def battle(self, sides=None):
        self.window("fighting", lambda app: FightMenu(app, sides))

    def forces(self, bring=None):
        self.window("grouping", lambda app: ForcesMenu(app, bring))

    def refit(self):
        self.window("refitting", RefitMenu)

    def share(self):
        if getattr(self, "sharing", None) and self.sharing.winfo_exists():
            self.sharing.destroy()
        self.sharing = ShareMenu(self)

    def export(self, parent=None):
        SAVES.mkdir(exist_ok=True)
        p = filedialog.asksaveasfilename(parent=parent or self, initialdir=SAVES, initialfile=self.filename(), defaultextension=".svg", filetypes=[("Picture", "*.svg")])
        if p:
            r = calculate(self.d)
            Path(p).write_text(to_svg(self.d, r), encoding="utf-8")
            card = Path(p).with_suffix(".md")
            card.write_text(lore_card(self.d, r), encoding="utf-8")
            files = [Path(p).name, card.name]
            if self.d.get("flightdeck"):  # the hangar gets a picture of its own
                hangar = Path(p).with_name(Path(p).stem + " hangar.svg")
                hangar.write_text(to_svg(self.d, r, vs=air_group.views(self.d, r), key=air_group.legend(self.d, r)), encoding="utf-8")
                files.insert(1, hangar.name)
            pane.showinfo("Exported", f"Saved {', '.join(files[:-1])} and {files[-1]}", parent=parent or self)


def tech_text(d, r):
    if not r["needs"]:
        return "Research: nothing beyond what every nation starts with."
    year = research.earliest(r["needs"])
    if not r["missing"]:
        return f"Research: {d['nation']} has everything this needs."
    names = r["missing"]
    more = f" and {len(names) - 3} more" if len(names) > 3 else ""
    return f"{d['nation']} still needs to research: {', '.join(names[:3])}{more}. Earliest year: {year}."


CARRIER = "Aircraft carrier"  # in the list on its own, though it's a warship underneath


def kind_name(d):
    return CARRIER if d["kind"] == "Warship" and d["flightdeck"] else d["kind"]


def presets_for(name):
    """The names to start from, for a line in the "Build a" list."""
    if name not in ("Warship", CARRIER):
        return list(KINDS[name].PRESETS)
    return [n for n, p in KINDS["Warship"].PRESETS.items() if p["flightdeck"] == (name == CARRIER)]


def random_design(kind, names=None):
    """A random working design, made by nudging every number on a preset."""
    presets = [p for n, p in KINDS[kind].PRESETS.items() if not names or n in names]
    nation = random.choice(list(NATIONS))
    lack = lambda d: set(research.missing(nation, research.needs(d, KINDS[kind].calc(d))))
    known = [p for p in presets if not lack(dict(p, nation=nation))]  # stick to what the nation can build, if there is anything
    presets = known or presets
    for _ in range(400):
        d = dict(random.choice(presets))
        d["nation"] = nation
        d["name"] = make_name(kind, d["nation"])
        allowed = lack(d)
        for title, tab in CONTROLS[kind].items():
            for key, _, *spec in tab:
                if not spec:
                    if title in ("Tech", "Magic") and random.random() < 0.25:
                        d[key] = not d[key]
                        if not lack(d) <= allowed:
                            d[key] = not d[key]
                elif not isinstance(spec[0], list):
                    d[key] = tidy(d[key] * random.uniform(0.86, 1.16), *spec[:3])
        r = calculate(d)
        if r["ok"] and set(r["missing"]) <= allowed:
            return d
    return dict(presets[0], name=make_name(kind, d["nation"]), nation=d["nation"])


def lore_card(d, r):
    prefix = NATIONS[d["nation"]]["prefix"] if d["kind"] in PREFIXED else ""
    out = [f"# {prefix} {d['name']}".replace("#  ", "# "), "", f"**Type:** {r['type']}  ", f"**Nation:** {d['nation']}  "]
    wide = d.get("beam", d.get("width", d.get("span")))
    if wide:
        out.append(f"**Size:** {d['length']:g} m long, {wide:g} m wide  ")
    out += [f"**{a}:** {b}  " for a, b in stats(d, r)] + [line.replace(" 1,000,000 km", " unlimited") for line in KINDS[d["kind"]].card(d, r)]
    out.append(f"**Worker sheet:** {industry.sentence(d, r)}  ")
    gear = [label.split(" (")[0].lower() for key, label, *spec in CONTROLS[d["kind"]].get("Tech", []) if d[key] and not spec]
    if d.get("missiles"):
        gear.append(f"{d['missiles']} guided missiles")
    if r["needs"]:
        out.append(f"**Needs research:** {', '.join(r['needs'])}  ")
        out.append(f"**Earliest year:** {research.earliest(r['needs'])}  ")
    if gear:
        out.append(f"**Special gear:** {', '.join(gear)}  ")
    magic = [n for k, n in (("m_engine", "engines"), ("m_guns", "weapon" if d["kind"] in WEAPONS else "guns"), ("m_armour", "armour")) if d[k]]
    if magic:
        out += [f"**Enchanted:** {', '.join(magic)}  "]
    if r["bad"] or r["warn"]:
        out += ["", "**Known faults**"] + [f"- {n}" for n in r["bad"] + r["warn"]]
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    app = App()
    if updater.status:
        app.title(f"Ship Maker ({updater.status})")
    app.mainloop()
