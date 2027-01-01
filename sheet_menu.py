"""The worker sheet as a window: what any number of workers can make in a week, and orders for things you don't design."""
import tkinter as tk
from tkinter import ttk

import economy as eco
import industry
import pane
from chooser import table
from common import time_text

PANEL, SOFT, BAD = "#F8F4E9", "#5A5344", "#A32D2D"


class SheetMenu(pane.Pane):
    def __init__(self, menu):
        super().__init__(menu)
        self.menu = menu
        self.title("The worker sheet")
        self.configure(bg=PANEL)
        self.geometry("900x720")
        self.minsize(720, 480)
        self.transient(menu)
        top = ttk.Frame(self, padding=(12, 10, 12, 4))
        top.pack(fill="x")
        ttk.Label(top, text="Show what this many workers make").pack(side="left")
        self.hands, self.find = tk.StringVar(value="1,000"), tk.StringVar()
        ttk.Entry(top, textvariable=self.hands, width=14, justify="right").pack(side="left", padx=(8, 6))
        ttk.Button(top, text="Everyone", style="Bar.TButton", command=lambda: self.hands.set(f"{eco.workers(menu.nation.get()):,.0f}")).pack(side="left")
        ttk.Entry(top, textvariable=self.find, width=20).pack(side="right")
        ttk.Label(top, text="Search").pack(side="right", padx=(0, 8))
        end = ttk.Frame(self, padding=(12, 6, 12, 12))
        end.pack(side="bottom", fill="x")
        ttk.Button(end, text="Order it...", command=self.order, width=12).pack(side="left")
        ttk.Button(end, text="Add some I already have...", command=self.have, width=26).pack(side="left", padx=6)
        self.note = tk.Label(end, bg=PANEL, fg=SOFT, anchor="w", justify="left", wraplength=480)
        self.note.pack(side="left", fill="x", expand=True, padx=8)
        frame, self.list = table(self, [("name", "What", 350, True), ("work", "Worker-weeks for one", 170, False), ("made", "They make", 190, False), ("own", "It owns", 120, False)])
        frame.pack(fill="both", expand=True, padx=12)
        self.list.bind("<<TreeviewSelect>>", lambda e: self.picked())
        self.list.bind("<Double-1>", lambda e: self.order())
        self.hands.trace_add("write", lambda *_: self.refresh())
        self.find.trace_add("write", lambda *_: self.refresh())
        self.bind("<Escape>", lambda e: self.destroy())
        self.refresh()

    def crew(self):
        from budget_menu import amount  # which needs this file first
        try:
            return amount(self.hands.get())
        except (ValueError, OverflowError):
            return 0

    def refresh(self):
        t, crew, word = self.list, self.crew(), self.find.get().strip().casefold()
        shut = {g for g in t.get_children() if not t.item(g, "open")} if t.get_children() else set()
        at, top = t.selection(), t.yview()[0]
        t.delete(*t.get_children())
        have = {}
        for o in eco.of(self.menu.nation.get())["owned"]:
            if o.get("item"):
                have[o["item"]] = have.get(o["item"], 0) + o["n"]
        for x in industry.SHEET.values():
            if word and word not in x.name.casefold() and word not in x.group.casefold():
                continue
            g = "g:" + x.group
            if not t.exists(g):
                t.insert("", "end", iid=g, text=x.group, open=bool(word) or g not in shut)
            t.insert(g, "end", iid="x:" + x.name, text=x.name, values=(industry.few(x.work), industry.pace(x.work, crew) if crew >= 1 else "", f"{have[x.name]:,}" if x.name in have else ""))
        if at and t.exists(at[0]):
            t.selection_set(at[0])
        t.yview_moveto(top)
        self.picked()

    def line(self):
        s = self.list.selection()
        return industry.SHEET.get(s[0][2:]) if s and s[0].startswith("x:") else None

    def picked(self):
        x = self.line()
        if not x:
            return self.note.config(text="Pick a line to order it. The numbers live in industry.txt, which you can edit.", fg=SOFT)
        everyone = eco.workers(self.menu.nation.get())
        self.note.config(text=f"{x.note} All {everyone:,.0f} workers of {self.menu.nation.get()} make one in {time_text(x.work / max(1, everyone))}.".strip() if x.work > everyone / 100 else x.note, fg=SOFT)

    def order(self):
        x = self.line()
        if x:
            self.menu.order_item(x)

    def have(self):
        x = self.line()
        if x:
            self.menu.has_item(x)
