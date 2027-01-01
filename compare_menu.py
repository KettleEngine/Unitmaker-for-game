"""The Compare window: two designs next to each other."""
import tkinter as tk
from tkinter import ttk

import compare
import pane
from chooser import pick, show_sent
from kinds import KINDS, calculate

PAPER, PANEL, INK, SOFT, GOOD, CELL = "#EFE7D3", "#F8F4E9", "#1B1B1B", "#5A5344", "#3E6B2F", "#ECE4D0"


class CompareMenu(pane.Pane):
    def __init__(self, app):
        super().__init__(app)
        self.app = app
        self.title("Compare two designs")
        self.configure(bg=PANEL)
        self.geometry("1040x780")
        self.minsize(820, 640)
        self.transient(app)
        first = dict(app.d)
        other = next((n for n in KINDS[first["kind"]].PRESETS if n != app.preset.get()), None)
        self.two = [first, dict(KINDS[first["kind"]].PRESETS[other], name=other, nation=first["nation"])]
        top = ttk.Frame(self, padding=(12, 10, 12, 6))
        top.pack(fill="x")
        self.buttons = []
        for i in (0, 1):
            top.columnconfigure(i, weight=1, uniform="x")
            b = ttk.Button(top, command=lambda i=i: self.change(i))
            b.grid(row=0, column=i, sticky="ew", padx=3)
            self.buttons.append(b)
        self.sheet = tk.Canvas(self, bg=PAPER, height=250, highlightthickness=1, highlightbackground="#C9BFA6")
        self.sheet.pack(fill="both", expand=True, padx=15)
        self.sheet.bind("<Configure>", lambda e: self.draw())
        end = ttk.Frame(self, padding=12)
        end.pack(side="bottom", fill="x")
        ttk.Button(end, text="Copy a picture for Discord", width=26, command=self.copy).pack(side="left")
        ttk.Button(end, text="Swap sides", command=self.swap).pack(side="left", padx=8)
        self.said = tk.Label(end, bg=PANEL, fg=GOOD, anchor="w")
        self.said.pack(side="left", fill="x", expand=True)
        self.grid_ = tk.Frame(self, bg=PANEL)
        self.grid_.pack(fill="x", padx=15, pady=(8, 0))
        for c, w in enumerate((3, 4, 4)):
            self.grid_.columnconfigure(c, weight=w, uniform="c")
        self.show()

    def change(self, i):
        d = pick(self.app, self, "Compare with which design?" if i else "Choose the first design")
        if d and self.winfo_exists():
            self.two[i] = d
            self.show()

    def swap(self):
        self.two.reverse()
        self.show()

    def show(self):
        for b, d in zip(self.buttons, self.two):
            b.config(text=f"{d['name'][:40]} (change)")
        for w in self.grid_.winfo_children():
            w.destroy()
        small = (self.app.base[0], 10)
        for n, (label, a, b, win) in enumerate(compare.rows(*self.two)):
            bg = CELL if n % 2 == 0 else PANEL
            tk.Label(self.grid_, text=label, bg=bg, fg=SOFT, anchor="w", padx=8, pady=2, font=small).grid(row=n, column=0, sticky="ew")
            for i, t in enumerate((a, b)):
                tk.Label(self.grid_, text=t, bg=bg, fg=GOOD if win == i else INK, anchor="w", padx=8, pady=2, font=(*small, "bold") if win == i else small).grid(row=n, column=i + 1, sticky="ew")
        self.said.config(text="Both drawings are at the same scale. Green is the better number.", fg=SOFT)
        self.draw()

    def draw(self):
        c = self.sheet
        c.delete("all")
        w, h = c.winfo_width(), c.winfo_height()
        if w < 50:
            return
        half = w / 2
        for i, sheet in enumerate(compare.drawings(*self.two, half - 8, h - 34)):
            d = self.two[i]
            c.create_text(i * half + 14, 10, anchor="nw", text=f"{d['name'][:34]}, {calculate(d)['type'].lower()}", fill=INK, font=("Georgia", 12))
            for tx, ty, k, shapes, water in sheet:
                if water:
                    c.create_line(i * half + 6, ty + 34, (i + 1) * half - 6, ty + 34, fill="#4F86A6", width=2)
                self.app.shapes(shapes, tx + i * half + 4, ty + 34, k, c)
        c.create_line(half, 0, half, h, fill="#C9BFA6")

    def copy(self):
        self.said.config(fg=GOOD)
        show_sent(self.said, compare.picture(*self.two), f"Compare - {self.two[0]['name']} and {self.two[1]['name']}")
