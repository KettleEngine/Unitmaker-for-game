"""The Refit window: the history of a design, and what it takes to bring older ones up to date."""
import tkinter as tk
from tkinter import messagebox, ttk

import compare
import economy as eco
import refit
from chooser import table
from common import price
from kinds import calculate

PANEL, INK, SOFT, GOOD, WARN, BAD, CELL = "#F8F4E9", "#1B1B1B", "#5A5344", "#3E6B2F", "#8A5A00", "#A32D2D", "#ECE4D0"


class RefitMenu(tk.Toplevel):
    def __init__(self, app):
        super().__init__(app)
        self.app = app
        self.title("Versions and refits")
        self.configure(bg=PANEL)
        self.geometry("980x700")
        self.minsize(860, 560)
        self.transient(app)
        top = tk.Label(self, bg=PANEL, fg=SOFT, anchor="w", justify="left", wraplength=940,
                       text="Keep a version when a design is finished, then change it in the main window as the years go by. This shows what changed and how much work it takes to refit the old ones. The history is saved with the design.")
        top.pack(fill="x", padx=14, pady=(10, 6))
        left = ttk.Frame(self, padding=(14, 0, 8, 12), width=380)
        left.pack(side="left", fill="y")
        left.pack_propagate(False)
        self.head = tk.Label(left, bg=PANEL, fg=INK, anchor="w", font=(app.base[0], 13, "bold"))
        self.head.pack(fill="x")
        self.state = tk.Label(left, bg=PANEL, fg=SOFT, anchor="w", justify="left", wraplength=350)
        self.state.pack(fill="x", pady=(0, 6))
        end = ttk.Frame(left)
        end.pack(side="bottom", fill="x")
        ttk.Label(end, text="Note (what's new in it)").pack(anchor="w")
        self.note = tk.StringVar()
        e = ttk.Entry(end, textvariable=self.note)
        e.pack(fill="x", pady=(2, 6))
        e.bind("<Return>", lambda _: self.keep())
        ttk.Button(end, text="Keep the design as a new version", command=self.keep).pack(fill="x", pady=2)
        ttk.Button(end, text="Go back to the picked version", command=self.back).pack(fill="x", pady=2)
        ttk.Button(end, text="Forget the picked version", command=self.forget).pack(fill="x", pady=2)
        frame, self.list = table(left, [("mark", "Version", 80, False), ("year", "Year", 55, False), ("note", "Note", 200, True)])
        frame.pack(fill="both", expand=True, pady=(0, 8))
        self.list.bind("<<TreeviewSelect>>", lambda e: self.show())
        right = ttk.Frame(self, padding=(8, 0, 14, 12))
        right.pack(side="left", fill="both", expand=True)
        self.title_ = tk.Label(right, bg=PANEL, fg=INK, anchor="w", font=(app.base[0], 13, "bold"))
        self.title_.pack(fill="x")
        self.cost = tk.Label(right, bg=PANEL, fg=SOFT, anchor="w", justify="left", wraplength=540)
        self.cost.pack(fill="x", pady=(0, 6))
        self.order_button = ttk.Button(right, text="Refit the ones I've built", command=self.order)
        self.order_button.pack(side="bottom", anchor="w", pady=(8, 0))
        self.said = tk.Label(right, bg=PANEL, fg=GOOD, anchor="w", justify="left", wraplength=540)
        self.said.pack(side="bottom", fill="x")
        frame, self.table = table(right, [("what", "What changes", 230, True), ("old", "Before", 145, False), ("new", "After", 145, False)])
        self.table.tag_configure("good", foreground=GOOD)
        self.table.tag_configure("bad", foreground=BAD)
        self.table.tag_configure("head", foreground=SOFT)
        frame.pack(fill="both", expand=True)
        self.refresh()

    def say(self, text, colour=GOOD):
        self.said.config(text=text, fg=colour)

    def refresh(self, at=None):
        """Also called by the main window whenever the design changes."""
        d = self.app.d
        old = refit.versions(d)
        self.head.config(text=d["name"][:40])
        self.state.config(text=f"The one in the main window is {refit.now(d)}." if old else "No versions kept yet. Press Keep to make this one Mk 1.")
        picked = at if at is not None else self.at()
        t = self.list
        t.delete(*t.get_children())
        for i, v in enumerate(old):
            t.insert("", "end", iid=str(i), text=f"Mk {v['mark']}", values=(v["year"], v["note"]))
        if old:
            t.selection_set(str(min(picked if picked is not None else len(old) - 1, len(old) - 1)))
        self.show()

    def at(self):
        s = self.list.selection()
        return int(s[0]) if s else None

    def show(self):
        d, i, t = self.app.d, self.at(), self.table
        t.delete(*t.get_children())
        self.order_button.state(["disabled"])
        if i is None or i >= len(refit.versions(d)):
            self.title_.config(text="")
            return self.cost.config(text="")
        v = refit.versions(d)[i]
        old = v["design"]
        self.title_.config(text=f"From Mk {v['mark']} to the one in the main window")
        work, magic, no = refit.price(old, d)
        cost = work + magic
        r = calculate(d)
        self.cost.config(text=no if no else f"A refit takes {price(cost)}, which is {100 * cost / max(r['cost'], 1e-9):.0f}% of a new one." + ("" if r["ok"] else " But the new design doesn't work yet."), fg=SOFT if not no or no.startswith("They're") else WARN)
        what = refit.changes(old, d)
        if what:
            t.insert("", "end", text="Parts", tags="head")
        for _, label, a, b, _, bone in what:
            t.insert("", "end", text=label, values=(a, b), tags="bad" if bone else "")
        rows = [x for x in compare.rows(old, dict(d, nation=old["nation"])) if x[1] != x[2]]
        if rows:
            t.insert("", "end", text="What that does", tags="head")
        for label, a, b, win in rows:
            t.insert("", "end", text=label, values=(a, b), tags="" if win is None else "good" if win else "bad")
        if not no and r["ok"] and self.built(old):
            self.order_button.state(["!disabled"])

    def built(self, old):
        """Which of the nation's own things are this version."""
        nation = self.app.d["nation"]
        if nation not in eco.STATE:
            return []
        old = eco.plain(old, nation)
        return [i for i, o in enumerate(eco.of(nation)["owned"]) if o["design"] and o["design"]["kind"] == old["kind"] and refit.same(o["design"], old)]

    def keep(self):
        d = self.app.d
        old = refit.versions(d)
        if old and refit.same(old[-1]["design"], d):
            return self.say(f"Nothing has changed since Mk {old[-1]['mark']}.", BAD)
        self.app.d = refit.keep(d, self.note.get().strip())
        self.note.set("")
        self.refresh(len(refit.versions(self.app.d)) - 1)
        self.say(f"Kept as Mk {refit.versions(self.app.d)[-1]['mark']}. Save the design to keep its history.")

    def back(self):
        i, d = self.at(), self.app.d
        if i is None:
            return
        if refit.now(d).endswith("since") and not messagebox.askyesno("Go back?", "The changes since the last version you kept will be lost. Carry on?", parent=self):
            return
        self.app.load(refit.back(d, i))
        self.refresh(i)
        self.say(f"The main window now shows Mk {refit.versions(d)[i]['mark']}.")

    def forget(self):
        i, d = self.at(), self.app.d
        if i is None or not messagebox.askyesno("Forget it?", f"Forget Mk {refit.versions(d)[i]['mark']}? You can't get it back once you save.", parent=self):
            return
        self.app.d = dict(d, versions=[v for k, v in enumerate(refit.versions(d)) if k != i])
        self.refresh()

    def order(self):
        i, d = self.at(), self.app.d
        have = self.built(refit.versions(d)[i]["design"])
        if have:
            self.app.budget()
            w = self.app.paying
            w.show(d["nation"])
            w.owned.selection_set(str(have[0]))
            w.refit_into(have[0], dict(d))
