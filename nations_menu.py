"""The Nations window: add, change or remove nations, their flags, colours and naming style."""
import copy
import re
import tkinter as tk
from tkinter import colorchooser, filedialog, messagebox, ttk
from xml.etree.ElementTree import ParseError

import nations
from nations import NATIONS, PLAIN, SERVICES

PANEL, INK, SOFT, PAPER = "#F8F4E9", "#1B1B1B", "#5A5344", "#EFE7D3"
FLAGS = [("main", "Main flag"), ("navy", "Navy flag (optional)"), ("air", "Air flag (optional)"), ("army", "Army flag (optional)")]
SWATCHES = [("hull", "Ship hulls"), ("upper", "Ship upperworks"), ("dark", "Dark details"), ("deck", "Ship decks"), ("skin", "Planes, airships"), ("army", "Tanks, walkers"),
            (0, "Badge outside"), (1, "Badge middle"), (2, "Badge centre")]


def picture_to_flag(master, path, wide=132):
    """Turns a PNG or GIF into flag shapes by reading it in rows of coloured blocks."""
    img = tk.PhotoImage(master=master, file=path)
    W, H = img.width(), img.height()
    if W < 2 or H < 2:
        raise ValueError("That picture is too small.")
    cols = min(wide, W)
    rows = max(2, min(200, round(cols * H / W)))
    grid, seen = [], {}
    for j in range(rows):
        line = []
        for i in range(cols):
            c = img.get(min(W - 1, int((i + 0.5) * W / cols)), min(H - 1, int((j + 0.5) * H / rows)))
            c = tuple(int(v) for v in (c.split() if isinstance(c, str) else c))[:3]
            seen[c] = seen.get(c, 0) + 1
            line.append(c)
        grid.append(line)
    # keep the main colours and fold blurry edge colours into the nearest one
    keep = []
    for c, _ in sorted(seen.items(), key=lambda kv: -kv[1]):
        if all(sum((a - b) ** 2 for a, b in zip(c, k)) > 1800 for k in keep):
            keep.append(c)
        if len(keep) == 14:
            break
    near = {c: min(keep, key=lambda k: sum((a - b) ** 2 for a, b in zip(c, k))) for c in seen}
    top = H / W
    shapes, open_ = [], {}
    base = max(keep, key=lambda k: sum(n for c, n in seen.items() if near[c] == k))
    hexed = lambda c: "#%02X%02X%02X" % c
    shapes.append(("fill", [(0, 0), (1, 0), (1, top), (0, top)], hexed(base)))
    for j in range(rows + 1):
        runs = {}
        if j < rows:
            i = 0
            while i < cols:
                c, a = near[grid[j][i]], i
                while i < cols and near[grid[j][i]] == c:
                    i += 1
                if c != base:
                    runs[(a, i, c)] = open_.get((a, i, c), j)
        for (a, b, c), start in open_.items():
            if (a, b, c) not in runs:
                y0, y1 = top * (1 - j / rows), top * (1 - start / rows)
                shapes.append(("fill", [(a / cols, y0), (b / cols, y0), (b / cols, y1), (a / cols, y1)], hexed(c)))
        open_ = runs
    return top, shapes


def flag_svg(art):
    """Shapes back into a clean SVG that this program (and any browser) can read."""
    top, shapes = art
    k = 1000
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {k} {top * k:.2f}" width="{k}" height="{top * k:.2f}">']
    for s in shapes:
        pts = " ".join(f"{x * k:.2f},{(top - y) * k:.2f}" for x, y in s[1])
        out.append(f'<polygon points="{pts}" fill="{s[2]}" fill-rule="evenodd"/>' if s[0] == "fill" else f'<polyline points="{pts}" fill="none" stroke="{s[2]}" stroke-width="{s[3] * k:.2f}"/>')
    return "\n".join(out + ["</svg>"])


class NationsMenu(tk.Toplevel):
    def __init__(self, app, changed):
        super().__init__(app)
        self.app, self.changed = app, changed
        self.title("Nations")
        self.configure(bg=PANEL)
        self.transient(app)
        self.resizable(False, False)
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.old = None  # name of the nation being edited, or None for a new one
        self.build()
        self.show(app.d["nation"])

    def build(self):
        left = ttk.Frame(self, padding=12)
        left.pack(side="left", fill="y")
        ttk.Label(left, text="Your nations").pack(anchor="w")
        self.list = tk.Listbox(left, width=22, height=22, exportselection=False, bg="white", fg=INK, selectbackground="#1F4E79", activestyle="none", highlightthickness=1)
        self.list.pack(fill="y", expand=True, pady=6)
        self.list.bind("<<ListboxSelect>>", self.picked)
        ttk.Button(left, text="Add a new nation", command=self.new).pack(fill="x", pady=2)
        ttk.Button(left, text="Remove", command=self.remove).pack(fill="x", pady=2)

        form = ttk.Frame(self, padding=(4, 12, 14, 12))
        form.pack(side="left", fill="both", expand=True)
        form.columnconfigure(1, weight=1)
        self.name, self.prefix, self.first, self.second = (tk.StringVar() for _ in range(4))
        ttk.Label(form, text="Name").grid(row=0, column=0, sticky="w")
        ttk.Entry(form, textvariable=self.name, width=34).grid(row=0, column=1, columnspan=2, sticky="ew", pady=3)
        ttk.Label(form, text="Ship prefix (like UNS)").grid(row=1, column=0, sticky="w")
        ttk.Entry(form, textvariable=self.prefix, width=10).grid(row=1, column=1, sticky="w", pady=3)

        self.preview = tk.Canvas(form, width=500, height=128, bg=PAPER, highlightthickness=1, highlightbackground="#C9BFA6")
        self.preview.grid(row=2, column=0, columnspan=3, pady=(8, 4))
        self.flag_labels = {}
        for i, (key, label) in enumerate(FLAGS):
            ttk.Label(form, text=label).grid(row=3 + i, column=0, sticky="w")
            info = ttk.Label(form, text="", foreground=SOFT)
            info.grid(row=3 + i, column=1, sticky="w", padx=8)
            self.flag_labels[key] = info
            box = ttk.Frame(form)
            box.grid(row=3 + i, column=2, sticky="e", pady=2)
            ttk.Button(box, text="Choose", width=8, command=lambda k=key: self.choose(k)).pack(side="left")
            if key != "main":
                ttk.Button(box, text="Clear", width=6, command=lambda k=key: self.clear(k)).pack(side="left", padx=(4, 0))

        head = ttk.Frame(form)
        head.grid(row=7, column=0, columnspan=3, sticky="ew", pady=(12, 2))
        ttk.Label(head, text="Colours (click one to change it)").pack(side="left")
        ttk.Button(head, text="Match to flag", command=self.match).pack(side="right")
        grid = ttk.Frame(form)
        grid.grid(row=8, column=0, columnspan=3, sticky="ew")
        self.swatches = {}
        for i, (key, label) in enumerate(SWATCHES):
            cell = ttk.Frame(grid)
            cell.grid(row=i // 3, column=i % 3, sticky="w", padx=(0, 14), pady=3)
            b = tk.Button(cell, width=3, relief="solid", bd=1, command=lambda k=key: self.pick(k))
            b.pack(side="left")
            ttk.Label(cell, text=label).pack(side="left", padx=6)
            self.swatches[key] = b

        ttk.Label(form, text="Words for random names, separated by commas").grid(row=9, column=0, columnspan=3, sticky="w", pady=(12, 0))
        ttk.Label(form, text="First words").grid(row=10, column=0, sticky="w")
        ttk.Entry(form, textvariable=self.first).grid(row=10, column=1, columnspan=2, sticky="ew", pady=3)
        ttk.Label(form, text="Second words").grid(row=11, column=0, sticky="w")
        ttk.Entry(form, textvariable=self.second).grid(row=11, column=1, columnspan=2, sticky="ew", pady=3)
        end = ttk.Frame(form)
        end.grid(row=12, column=0, columnspan=3, sticky="e", pady=(14, 0))
        self.note = ttk.Label(end, text="", foreground="#3E6B2F")
        self.note.pack(side="left", padx=10)
        ttk.Button(end, text="Save", command=self.save).pack(side="left", padx=4)
        ttk.Button(end, text="Close", command=self.close).pack(side="left")

    # the form --------------------------------------------------------------
    def fill_list(self):
        self.list.delete(0, "end")
        for n in NATIONS:
            self.list.insert("end", n)
        self.list.selection_clear(0, "end")
        if self.old in NATIONS:
            i = list(NATIONS).index(self.old)
            self.list.selection_set(i)
            self.list.see(i)

    def show(self, name):
        """Loads a nation into the form, or a blank one if name is None."""
        self.old = name
        n = copy.deepcopy(NATIONS[name]) if name else copy.deepcopy(PLAIN)
        self.colours = {k: n[k] for k, _ in SWATCHES if isinstance(k, str)}
        self.colours.update(enumerate((list(n["roundel"]) + PLAIN["roundel"])[:3]))
        self.art, self.files = {}, {}
        given = n["flags"]
        main = given.get("main") or next(iter(given.values()), None)
        for key, f in ({"main": main} | {s: given.get(s) for s in SERVICES}).items():
            if f and (key == "main" or f != main):
                self.files[key] = f
                self.art[key] = nations.read_flag(f)
        self.fresh = set()  # flags chosen now and not yet saved
        self.name.set(name or "")
        self.prefix.set(n["prefix"])
        self.first.set(", ".join(n["first"]) if name else "")
        self.second.set(", ".join(n["second"]) if name else "")
        self.note.config(text="")
        self.fill_list()
        self.paint()
        self.before = self.state_now()

    def state_now(self):
        return (self.name.get(), self.prefix.get(), self.first.get(), self.second.get(), dict(self.colours), dict(self.files), set(self.fresh))

    def safe_to_leave(self):
        return self.state_now() == self.before or messagebox.askyesno("Not saved", "You haven't saved your changes. Leave anyway?", parent=self)

    def picked(self, _=None):
        at = self.list.curselection()
        if at:
            name = self.list.get(at[0])
            if name != self.old:
                if self.safe_to_leave():
                    self.show(name)
                else:
                    self.fill_list()

    def new(self):
        if self.safe_to_leave():
            self.show(None)

    def close(self):
        if self.safe_to_leave():
            self.destroy()

    def paint(self):
        c = self.preview
        c.delete("all")
        x = 14
        for key, label in FLAGS:
            art = self.art.get(key)
            self.flag_labels[key].config(text=("New, not saved yet" if key in self.fresh else self.files[key]) if art else ("None yet" if key == "main" else "Same as main"))
            if art:
                w = min(108, 84 / art[0])
                self.app.shapes(nations.place_flag(art, x, -14, w), 0, 0, 1, c)
                c.create_text(x + w / 2, 14 + w * art[0] + 12, text=label.split(" (")[0], fill=SOFT, font=(self.app.base[0], 9))
                x += w + 14
        if not self.art:
            c.create_text(250, 64, text="Choose a flag: SVG is sharpest, PNG and GIF work too", fill=SOFT)
        for k, b in self.swatches.items():
            b.config(bg=self.colours[k], activebackground=self.colours[k])

    def choose(self, key):
        p = filedialog.askopenfilename(parent=self, title="Choose a flag", filetypes=[("Flags", "*.svg *.png *.gif"), ("All files", "*.*")])
        if p:
            self.use_flag(key, p)

    def use_flag(self, key, p):
        try:
            art = nations.parse_flag(p) if p.lower().endswith(".svg") else picture_to_flag(self, p)
            if not 0.2 <= art[0] <= 2.5:
                raise ValueError("That picture is far too long and thin for a flag.")
        except (OSError, ValueError, KeyError, IndexError, TypeError, ZeroDivisionError, ParseError, tk.TclError) as e:
            why = str(e) if type(e) is ValueError else "I couldn't read that file. Try an SVG, PNG or GIF. For a JPG, open it in Paint and save it as a PNG."
            messagebox.showerror("Can't use that flag", why, parent=self)
            return
        first = not self.art
        self.art[key] = art
        self.fresh.add(key)
        self.files[key] = p
        if first and self.old is None:
            self.match()
        self.paint()

    def clear(self, key):
        self.art.pop(key, None)
        self.files.pop(key, None)
        self.fresh.discard(key)
        self.paint()

    def match(self):
        """Badge colours from the flag's three biggest colours."""
        if self.art:
            cols = nations.flag_colours((self.art.get("main") or next(iter(self.art.values())))[1])
            cols = (cols + ["#FFFFFF" if cols[0] != "#FFFFFF" else "#1B1B1B", "#1B1B1B" if cols[0] != "#1B1B1B" else "#FFFFFF"])[:3]
            self.colours.update(enumerate(cols))
            self.paint()

    def pick(self, key):
        got = colorchooser.askcolor(color=self.colours[key], parent=self, title="Choose a colour")[1]
        if got:
            self.colours[key] = got.upper()
            self.paint()

    # saving ------------------------------------------------------------------
    def save(self):
        name = " ".join(self.name.get().split())
        if not name:
            return self.stop("Give the nation a name first.")
        if len(name) > 40:
            return self.stop("That name is too long. Keep it under 40 letters.")
        if name != self.old and name.casefold() in (n.casefold() for n in NATIONS if n != self.old):
            return self.stop(f"There's already a nation called {name}.")
        if "main" not in self.art:
            return self.stop("Choose a main flag first.")
        words = lambda v, spare: [w for w in (" ".join(x.split()) for x in v.get().split(",")) if w] or spare
        entry = {"prefix": "".join(self.prefix.get().split())[:8], **{k: v for k, v in self.colours.items() if isinstance(k, str)}, "roundel": [self.colours[i] for i in range(3)], "flags": {},
                 "first": words(self.first, ["New"]), "second": words(self.second, [name])}
        for spare in set(NATIONS.get(self.old, {})) - set(entry):
            entry[spare] = NATIONS[self.old][spare]
        try:
            folder = nations.HERE / "flags"
            folder.mkdir(exist_ok=True)
            slug = re.sub(r"[^a-z0-9]+", "_", name.casefold().replace("ß", "ss")).strip("_") or "nation"
            taken = {f for n, v in NATIONS.items() if n != self.old for f in v["flags"].values()}
            for key, art in self.art.items():
                if key in self.fresh:
                    base, i = slug if key == "main" else f"{slug}_{key}", 1
                    f = f"{base}.svg"
                    while f in taken or (folder / f).exists():  # never overwrite a flag that's already there
                        i += 1
                        f = f"{base}_{i}.svg"
                    (folder / f).write_text(flag_svg(art), encoding="utf-8")
                    self.files[key] = f
                    taken.add(f)
                entry["flags"][key] = self.files[key]
            keep = dict(NATIONS)
            made = {}
            for n, v in keep.items():
                made[name if n == self.old else n] = entry if n == self.old else v
            made[name] = entry
            NATIONS.clear()
            NATIONS.update(made)
            try:
                nations.save_nations()
            except OSError:
                NATIONS.clear()
                NATIONS.update(keep)
                raise
        except OSError as e:
            return self.stop(f"I couldn't save it: {e}")
        nations.read_flag.cache_clear()
        old = self.old
        self.show(name)
        self.note.config(text="Saved")
        self.changed(old, name)

    def stop(self, why):
        messagebox.showinfo("Almost there", why, parent=self)

    def remove(self):
        if self.old is None:
            return
        if len(NATIONS) < 2:
            return self.stop("You need at least one nation.")
        name = self.old
        if not messagebox.askyesno("Remove nation", f"Remove {name}? Its flag files stay in the flags folder, and saved designs switch to another nation when you open them.", parent=self):
            return
        entry = NATIONS.pop(name)
        try:
            nations.save_nations()
        except OSError as e:
            NATIONS[name] = entry
            return self.stop(f"I couldn't save it: {e}")
        self.show(next(iter(NATIONS)))
        self.changed(name, next(iter(NATIONS)))
