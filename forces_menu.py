"""The Forces window: put designs together into fleets, armies and air forces."""
import re
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import forces
from chooser import pick, saved, show_sent, table
from common import facts, price, read_design
from kinds import NATIONS, calculate

PANEL, INK, SOFT, GOOD, WARN, BAD, CELL = "#F8F4E9", "#1B1B1B", "#5A5344", "#3E6B2F", "#8A5A00", "#A32D2D", "#ECE4D0"


class ForcesMenu(tk.Toplevel):
    def __init__(self, app, bring=None):
        super().__init__(app)
        self.app = app
        self.title("Fleets and armies")
        self.configure(bg=PANEL)
        self.geometry("1080x740")
        self.minsize(940, 620)
        self.transient(app)
        self.all = forces.load_all()
        self.path, self.f, self.busy = None, None, False
        side = ttk.Frame(self, padding=(12, 12, 0, 12), width=250)
        side.pack(side="left", fill="y")
        side.pack_propagate(False)
        row = ttk.Frame(side)
        row.pack(side="bottom", fill="x", pady=(6, 0))
        ttk.Button(row, text="New", command=self.new, style="Bar.TButton").pack(side="left", fill="x", expand=True)
        ttk.Button(row, text="Delete", command=self.delete, style="Bar.TButton").pack(side="left", fill="x", expand=True, padx=(6, 0))
        frame, self.pile = table(side, [("name", "Your forces", 210, True)])
        frame.pack(fill="both", expand=True)
        self.pile.bind("<<TreeviewSelect>>", self.chosen)
        main = ttk.Frame(self, padding=12)
        main.pack(side="left", fill="both", expand=True)
        head = ttk.Frame(main)
        head.pack(fill="x")
        self.name, self.nation, self.n = tk.StringVar(), tk.StringVar(), tk.StringVar()
        ttk.Label(head, text="Name").pack(side="left")
        ttk.Entry(head, textvariable=self.name, width=28).pack(side="left", padx=(6, 14))
        ttk.Label(head, text="Nation").pack(side="left")
        self.nation_box = ttk.Combobox(head, textvariable=self.nation, values=list(NATIONS), state="readonly", width=18)
        self.nation_box.pack(side="left", padx=6)
        self.sort = ttk.Label(head, foreground=SOFT)
        self.sort.pack(side="left", padx=8)
        self.name.trace_add("write", lambda *_: self.typed())
        self.nation.trace_add("write", lambda *_: self.typed())
        end = ttk.Frame(main)
        end.pack(side="bottom", fill="x", pady=(8, 0))
        for text, cmd in (("Copy the card for Discord", self.copy), ("Save the card as...", self.save_card), ("Send to battle", self.battle)):
            ttk.Button(end, text=text, command=cmd, width=len(text)).pack(side="left", padx=(0, 6))
        self.said = tk.Label(end, bg=PANEL, fg=GOOD, anchor="w")
        self.said.pack(side="left", fill="x", expand=True, padx=6)
        self.notes = tk.Label(main, bg=PANEL, fg=WARN, anchor="nw", justify="left", height=3, wraplength=760)
        self.notes.pack(side="bottom", fill="x", pady=(8, 0))
        self.grid_ = ttk.Frame(main)
        self.grid_.pack(side="bottom", fill="x", pady=(10, 0))
        self.cells = []
        for i in range(12):
            f = tk.Frame(self.grid_, bg=CELL, padx=10, pady=4)
            f.grid(row=i // 4, column=i % 4, sticky="nsew", padx=3, pady=3)
            a, b = tk.Label(f, bg=CELL, fg=SOFT, anchor="w", font=(app.base[0], 10)), tk.Label(f, bg=CELL, fg=INK, anchor="w", font=(app.base[0], 12, "bold"))
            a.pack(fill="x")
            b.pack(fill="x")
            self.cells.append((a, b))
        for c in range(4):
            self.grid_.columnconfigure(c, weight=1, uniform="x")
        row = ttk.Frame(main)
        row.pack(side="bottom", fill="x", pady=(6, 0))
        ttk.Button(row, text="Add design", command=self.add).pack(side="left")
        ttk.Button(row, text="Remove", command=self.remove).pack(side="left", padx=6)
        ttk.Button(row, text="Edit it", command=self.edit).pack(side="left")
        ttk.Button(row, text="Use my newest versions", width=23, command=self.newest).pack(side="left", padx=6)
        e = ttk.Entry(row, textvariable=self.n, width=7, justify="right")
        e.pack(side="right")
        ttk.Label(row, text="How many").pack(side="right", padx=5)
        for event in ("<Return>", "<FocusOut>"):
            e.bind(event, lambda _: self.count())
        frame, self.list = table(main, [("name", "Design", 230, True), ("n", "How many", 90, False), ("kind", "Kind", 140, False), ("nation", "Nation", 120, False), ("cost", "Worker-weeks", 130, False)], 6)
        frame.pack(fill="both", expand=True, pady=(10, 0))
        self.list.bind("<<TreeviewSelect>>", self.picked)
        have = next((i for i, (_, f) in enumerate(self.all) if f == bring), None)
        if have is not None:
            self.show(have)
            return
        if bring:
            self.all.append((None, bring))
            self.keep(len(self.all) - 1)
            self.say(f"{bring['name']} is now one of your forces.")
        if not self.all:
            self.all.append((None, forces.new(app.nation.get(), "My first force")))
        self.show(len(self.all) - 1 if bring else 0)

    def say(self, text, colour=GOOD):
        self.said.config(text=text, fg=colour)

    # the pile of forces ------------------------------------------------------
    def show(self, i):
        t = self.pile
        t.delete(*t.get_children())
        for k, (_, f) in enumerate(self.all):
            t.insert("", "end", iid=str(k), text=f["name"])
        self.i = i
        t.selection_set(str(i))
        self.open(i)

    def open(self, i):
        self.i, self.busy = i, True
        self.f = self.all[i][1]
        self.name.set(self.f["name"])
        self.nation.set(self.f["nation"])
        self.busy = False
        self.refresh()

    def chosen(self, _=None):
        s = self.pile.selection()
        if s and int(s[0]) != self.i:
            self.open(int(s[0]))
            self.say("")

    def new(self):
        self.all.append((None, forces.new(self.app.nation.get())))
        self.show(len(self.all) - 1)

    def delete(self):
        path, f = self.all[self.i]
        if f["units"] and not messagebox.askyesno("Delete it?", f"Delete {f['name']}? The designs in it stay in your designs folder.", parent=self):
            return
        if path:
            try:
                path.unlink(missing_ok=True)
            except OSError as e:
                return messagebox.showerror("Can't delete that", str(e), parent=self)
        del self.all[self.i]
        if not self.all:
            self.all.append((None, forces.new(self.app.nation.get())))
        self.show(min(self.i, len(self.all) - 1))

    def keep(self, i=None):
        """Every change is saved straight away."""
        i = self.i if i is None else i
        path, f = self.all[i]
        try:
            self.all[i] = (forces.save(f, path), f)
        except OSError as e:
            self.say(f"Can't save that: {e}", BAD)

    # the one that's open -------------------------------------------------------
    def typed(self):
        if self.busy or not self.f:
            return
        self.f["name"], self.f["nation"] = self.name.get().strip()[:60] or "New force", self.nation.get()
        self.pile.item(str(self.i), text=self.f["name"])
        self.keep()
        self.refresh(self.at() or 0)

    def refresh(self, at=0):
        t, f = self.list, self.f
        t.delete(*t.get_children())
        for k, (d, n) in enumerate(f["units"]):
            t.insert("", "end", iid=str(k), text=d["name"], values=(f"{n:,}", d["kind"], d["nation"], price(facts(d, calculate(d)).cost * n).replace(" worker-weeks", "")))
        if f["units"]:
            t.selection_set(str(min(at, len(f["units"]) - 1)))
        else:
            self.n.set("")
        self.sort.config(text=forces.sort(f))
        for (a, b), (x, y) in zip(self.cells, forces.totals(f)):
            a.config(text=x)
            b.config(text=y)
        notes = forces.notes(f) if f["units"] else [("Press Add design to put the first one in.", False)]
        self.notes.config(text="\n".join("• " + n for n, _ in notes[:3]), fg=BAD if any(b for _, b in notes[:3]) else SOFT)

    def at(self):
        s = self.list.selection()
        return int(s[0]) if s else None

    def picked(self, _=None):
        k = self.at()
        if k is not None:
            self.n.set(self.f["units"][k][1])

    def changed(self, at=0):
        self.keep()
        self.refresh(at)

    def add(self):
        if len(self.f["units"]) >= forces.MOST:
            return self.say(f"A force can hold {forces.MOST} different designs.", BAD)
        d = pick(self.app, self, f"Add to {self.f['name']}")
        if d and self.winfo_exists():
            same = next((k for k, u in enumerate(self.f["units"]) if u[0] == d), None)
            if same is None:
                self.f["units"].append([d, 1])
                same = len(self.f["units"]) - 1
            else:
                self.f["units"][same][1] += 1
            self.changed(same)

    def remove(self):
        k = self.at()
        if k is not None:
            del self.f["units"][k]
            self.changed(k)

    def count(self):
        k = self.at()
        try:
            n = min(forces.MANY, max(1, int(float(self.n.get().replace(",", "")))))
        except (ValueError, OverflowError):
            return self.picked()
        self.n.set(n)
        if k is not None and n != self.f["units"][k][1]:
            self.f["units"][k][1] = n
            self.changed(k)

    def edit(self):
        k = self.at()
        if k is not None:
            self.app.load(self.f["units"][k][0])
            self.say("It's open in the main window. Save it there, then press Use my newest versions.")

    def newest(self):
        designs = []
        for p, _, _ in saved():
            try:
                designs.append(read_design(p))
            except (ValueError, OSError):
                continue
        n = forces.newest(self.f, designs)
        if n:
            self.changed(self.at() or 0)
        self.say(f"Updated {n} design{'s' * (n > 1)}." if n else "They're all up to date already, or not in your designs folder.")

    # sending -------------------------------------------------------------------
    def png(self):
        if not self.f["units"]:
            self.say("Add something to it first.", BAD)
            return None
        try:
            return forces.card(self.f)
        except ValueError as e:
            self.say(str(e), BAD)

    def copy(self):
        png = self.png()
        if png:
            self.said.config(fg=GOOD)
            show_sent(self.said, png, f"{forces.sort(self.f)} - {self.f['name']}")

    def save_card(self):
        png = self.png()
        p = png and filedialog.asksaveasfilename(parent=self, initialfile=re.sub(r"[^\w \-]", "", f"{forces.sort(self.f)} - {self.f['name']}") + ".png", defaultextension=".png", filetypes=[("Picture card", "*.png")])
        if p:
            try:
                with open(p, "wb") as f:
                    f.write(png)
                self.say("Saved.")
            except OSError as e:
                messagebox.showerror("Can't save the card", str(e), parent=self)

    def battle(self):
        if self.f["units"]:
            self.app.battle([self.f, None])
        else:
            self.say("Add something to it first.", BAD)
