"""The window that lets you pick any design: the open one, a built-in one, one you saved, or a card from a friend."""
import json
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

import share
from common import read_design
from kinds import KINDS

SAVES = Path(__file__).resolve().parent / "designs"
PANEL, SOFT = "#F8F4E9", "#5A5344"
NOW, MINE = "The one you're designing", "Your saved designs"


def saved():
    """[(path, name, kind)] for every design in the designs folder."""
    out = []
    for p in sorted(SAVES.glob("*.json")) if SAVES.is_dir() else []:
        try:
            raw = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(raw, dict) and raw.get("kind") in KINDS:
                out.append((p, str(raw.get("name") or p.stem)[:60], raw["kind"]))
        except (OSError, ValueError):
            continue
    return sorted(out, key=lambda x: (list(KINDS).index(x[2]), x[1].casefold()))


def table(parent, columns, height=10, **more):
    """A list with headings and a scrollbar: columns are (key, heading, width, stretch), the first one being the tree column."""
    frame = ttk.Frame(parent)
    slide = ttk.Scrollbar(frame, orient="vertical")
    slide.pack(side="right", fill="y")
    t = ttk.Treeview(frame, columns=[c[0] for c in columns[1:]], style="Research.Treeview", selectmode="browse", height=height, yscrollcommand=slide.set, **more)
    slide.config(command=t.yview)
    t.pack(side="left", fill="both", expand=True)
    for i, (key, text, wide, stretch) in enumerate(columns):
        t.heading("#0" if not i else key, text=text, anchor="w")
        t.column("#0" if not i else key, width=wide, minwidth=30, stretch=stretch, anchor="w")
    return frame, t


class Chooser(tk.Toplevel):
    """Use pick() rather than this."""
    def __init__(self, app, parent, title, kinds):
        super().__init__(parent)
        self.app, self.kinds, self.got = app, kinds, None
        self.title(title)
        self.configure(bg=PANEL)
        self.geometry("520x620")
        self.minsize(420, 400)
        self.transient(parent)
        top = ttk.Frame(self, padding=(12, 10, 12, 4))
        top.pack(fill="x")
        ttk.Label(top, text="Search").pack(side="left")
        self.find = tk.StringVar()
        box = ttk.Entry(top, textvariable=self.find)
        box.pack(side="left", fill="x", expand=True, padx=(8, 0))
        self.find.trace_add("write", lambda *_: self.fill())
        end = ttk.Frame(self, padding=(12, 6, 12, 12))
        end.pack(side="bottom", fill="x")
        ttk.Button(end, text="Open a card or file...", width=22, command=self.browse).pack(side="left")
        ttk.Button(end, text="Choose", command=self.choose).pack(side="right")
        ttk.Button(end, text="Cancel", command=self.destroy).pack(side="right", padx=6)
        frame, self.tree = table(self, [("name", "Design", 300, True), ("kind", "Kind", 150, False)])
        frame.pack(fill="both", expand=True, padx=12)
        self.tree.bind("<Double-1>", lambda e: self.choose())
        self.tree.bind("<Return>", lambda e: self.choose())
        box.bind("<Return>", lambda e: self.choose())
        self.bind("<Escape>", lambda e: self.destroy())
        self.mine = saved()
        self.fill()
        box.focus_set()

    def fill(self):
        t, word = self.tree, self.find.get().strip().casefold()
        t.delete(*t.get_children())
        self.items = {}
        def add(group, name, kind, get):
            if kind not in self.kinds or word and word not in f"{name} {kind}".casefold():
                return
            if group and not t.exists("g:" + group):
                t.insert("", "end", iid="g:" + group, text=group, open=bool(word) or group == MINE)
            i = t.insert("g:" + group if group else "", "end", text=name, values=(kind,))
            self.items[i] = get
        d = self.app.d
        add("", f"{NOW}: {d['name']}", d["kind"], lambda: dict(self.app.d))
        for p, name, kind in self.mine:
            add(MINE, name, kind, lambda p=p: read_design(p))
        for kind in self.kinds:
            for name, preset in KINDS[kind].PRESETS.items():
                add(kind, name, kind, lambda n=name, p=preset: dict(p, name=n, nation=self.app.nation.get()))
        if self.items:
            first = next(iter(self.items))
            t.selection_set(first)
            t.focus(first)

    def choose(self):
        at = self.tree.selection()
        if at and at[0] in self.items:
            self.take(self.items[at[0]])

    def take(self, get):
        try:
            d = get()
        except (ValueError, OSError) as e:
            return messagebox.showerror("Can't open that", str(e), parent=self)
        if d["kind"] not in self.kinds:
            return messagebox.showinfo("Not that one", f"{d['name']} is a {d['kind'].lower()}, which can't be used here.", parent=self)
        self.got = d
        self.destroy()

    def browse(self):
        p = filedialog.askopenfilename(parent=self, initialdir=SAVES if SAVES.is_dir() else SAVES.parent, filetypes=[("Cards and designs", "*.png *.json"), ("Any file", "*")])
        if p:
            self.take(lambda: read_design(p))


def pick(app, parent, title="Choose a design", kinds=None):
    """Waits for a choice. Returns the design, or None if the window was closed."""
    w = Chooser(app, parent, title, list(kinds or KINDS))
    w.grab_set()
    parent.wait_window(w)
    return w.got


def ready(app):
    """The look every list in these windows shares."""
    small = (app.base[0], 10)
    ttk.Style(app).configure("Research.Treeview", rowheight=24, font=small, background="white", fieldbackground="white")
    ttk.Style(app).configure("Research.Treeview.Heading", font=small)


def show_sent(label, png, name):
    """Copies a picture for Discord and says how it went."""
    label.config(text="Copying...")
    label.update_idletasks()
    label.config(text=share.deliver(png, name))
