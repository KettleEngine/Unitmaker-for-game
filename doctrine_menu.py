"""The Doctrines window: make doctrines, pick which ones each nation uses, and try them out."""
import re
import time
import tkinter as tk
from tkinter import filedialog, ttk

import doctrine
import fight
import forces
import pane
import share
from chooser import show_sent, table
from doctrine import ALIKE, ARMS, BRANCHES, PLAN, POINTS, READY, SERVICE, SKILLS, TOP
from kinds import NATIONS

PANEL, INK, SOFT, GOOD, WARN, BAD, CELL, BLUE, RED, GREY = "#F8F4E9", "#1B1B1B", "#5A5344", "#3E6B2F", "#8A5A00", "#A32D2D", "#ECE4D0", "#1F4E79", "#A33B2D", "#CFC6AF"
NONE, USUAL, FIGHTS = "None", "A usual force", 60


class DoctrineMenu(pane.Pane):
    def __init__(self, app, bring=None):
        super().__init__(app)
        self.app, self.d, self.job, self.busy = app, None, None, False
        self.small = (app.base[0], 9)
        self.title("Doctrines")
        self.configure(bg=PANEL)
        self.geometry("1120x740")
        self.transient(app)
        side = ttk.Frame(self, padding=(12, 10, 0, 10), width=262)
        side.pack(side="left", fill="y")
        side.pack_propagate(False)
        ttk.Label(side, text="What this nation uses").pack(anchor="w")
        self.nation = tk.StringVar(value=app.nation.get())
        self.nation_box = ttk.Combobox(side, textvariable=self.nation, values=list(NATIONS), state="readonly")
        self.nation_box.pack(fill="x", pady=(4, 6))
        self.nation_box.bind("<<ComboboxSelected>>", lambda e: self.show_uses())
        self.uses = {}
        for b in BRANCHES:
            row = ttk.Frame(side)
            row.pack(fill="x", pady=2)
            ttk.Label(row, text=SERVICE[b][0], width=8).pack(side="left")
            box = ttk.Combobox(row, state="readonly", height=14)
            box.pack(side="left", fill="x", expand=True)
            box.bind("<<ComboboxSelected>>", lambda e, b=b: self.pick_use(b))
            self.uses[b] = box
        row = ttk.Frame(side)
        row.pack(side="bottom", fill="x", pady=(6, 0))
        for text, cmd in (("New", self.new), ("Copy", self.twin), ("Delete", self.delete)):
            ttk.Button(row, text=text, command=cmd, style="Bar.TButton").pack(side="left", fill="x", expand=True, padx=(0, 4))
        frame, self.pile = table(side, [("name", "Your doctrines", 165, True), ("branch", "For", 55, False)])
        frame.pack(fill="both", expand=True, pady=(12, 0))
        self.pile.bind("<<TreeviewSelect>>", self.chosen)

        main = ttk.Frame(self, padding=(14, 10, 12, 10))
        main.pack(side="left", fill="both", expand=True)
        head = ttk.Frame(main)
        head.pack(fill="x")
        self.name, self.branch, self.start = tk.StringVar(), tk.StringVar(), tk.StringVar()
        ttk.Label(head, text="Name").pack(side="left")
        e = ttk.Entry(head, textvariable=self.name, width=24)
        e.pack(side="left", padx=(6, 12))
        for event in ("<Return>", "<FocusOut>"):
            e.bind(event, lambda _: self.rename())
        ttk.Label(head, text="For the").pack(side="left")
        box = ttk.Combobox(head, textvariable=self.branch, values=[SERVICE[b][0].lower() for b in BRANCHES], state="readonly", width=9)
        box.pack(side="left", padx=(6, 12))
        box.bind("<<ComboboxSelected>>", lambda e: self.change_branch())
        ttk.Label(head, text="Start from").pack(side="left")
        self.ready = ttk.Combobox(head, textvariable=self.start, state="readonly", width=20, height=14)
        self.ready.pack(side="left", padx=6)
        self.ready.bind("<<ComboboxSelected>>", lambda e: self.start_from())
        end = ttk.Frame(main)
        end.pack(side="bottom", fill="x", pady=(8, 0))
        for text, cmd in (("Copy the card for Discord", self.copy), ("Save the card as...", self.save_card), ("Copy as a code", self.copy_code)):
            ttk.Button(end, text=text, command=cmd, width=len(text)).pack(side="left", padx=(0, 6))
        self.said = tk.Label(main, bg=PANEL, fg=GOOD, anchor="w", width=1)
        self.said.pack(side="bottom", fill="x")

        test = tk.Frame(main, bg=CELL, padx=10, pady=7)
        test.pack(side="bottom", fill="x", pady=(8, 0))
        row = tk.Frame(test, bg=CELL)
        row.pack(fill="x")
        say = lambda text: tk.Label(row, text=text, bg=CELL, fg=INK)
        say("Try it with").pack(side="left")
        self.force, self.sky = tk.StringVar(value=USUAL), tk.StringVar(value="Clear day")
        self.force_box = ttk.Combobox(row, textvariable=self.force, state="readonly", width=24, postcommand=self.find_forces)
        self.force_box.pack(side="left", padx=6)
        say("in").pack(side="left")
        ttk.Combobox(row, textvariable=self.sky, values=list(fight.SKIES), state="readonly", width=10).pack(side="left", padx=6)
        self.button = ttk.Button(row, text="Try it out", command=self.try_it)
        self.button.pack(side="right")
        self.find_forces()
        self.score = tk.Canvas(test, height=60, bg=CELL, highlightthickness=0)
        self.score.pack(fill="x", pady=(6, 2))
        self.score.bind("<Configure>", lambda e: self.bars())
        self.who = tk.Label(test, bg=CELL, fg=SOFT, anchor="w", justify="left", font=self.small, wraplength=760)
        self.who.pack(fill="x")
        self.short = tk.Label(main, bg=PANEL, fg=INK, anchor="w", justify="left", height=2, wraplength=760)
        self.short.pack(side="bottom", fill="x", pady=(6, 0))
        self.short.bind("<Configure>", lambda e: self.short.config(wraplength=max(200, e.width - 10)))

        body = ttk.Frame(main)
        body.pack(fill="both", expand=True, pady=(8, 0))
        body.columnconfigure(0, weight=1, uniform="x")
        body.columnconfigure(1, weight=1, uniform="x")
        left, right = ttk.Frame(body), ttk.Frame(body)
        left.grid(row=0, column=0, sticky="new", padx=(0, 16))
        right.grid(row=0, column=1, sticky="new")
        bold = (app.base[0], 11, "bold")
        row = ttk.Frame(left)
        row.pack(fill="x", pady=(0, 2))
        tk.Label(row, text="Training", bg=PANEL, fg=INK, font=bold).pack(side="left")
        self.points = tk.Label(row, bg=PANEL, fg=SOFT)
        self.points.pack(side="right")
        self.rows = {}
        for k in SKILLS:
            row = ttk.Frame(left)
            row.pack(fill="x", pady=2)
            words = ttk.Frame(row)
            words.pack(side="left", fill="x", expand=True)
            a, b = tk.Label(words, bg=PANEL, fg=INK, anchor="w", pady=0, font=(app.base[0], 10)), tk.Label(words, bg=PANEL, fg=SOFT, anchor="w", justify="left", pady=0, font=(app.base[0], 9), wraplength=220)
            a.pack(fill="x")
            b.pack(fill="x")
            b.bind("<Configure>", lambda e, b=b: b.config(wraplength=max(80, e.width - 4)))
            pips = tk.Canvas(row, width=TOP * 22 + 2, height=20, bg=PANEL, highlightthickness=0, cursor="hand2")
            pips.pack(side="right")
            pips.bind("<Button-1>", lambda e, k=k: self.train(k, min(TOP, e.x // 22 + 1)))
            self.rows[k] = (a, b, pips)
        tk.Label(right, text="How they fight", bg=PANEL, fg=INK, font=bold, anchor="w").pack(fill="x", pady=(0, 2))
        self.plan = {}
        for key, question in [("arm", "What is it built around?")] + [(k, q) for k, (q, _) in PLAN.items()]:
            row = ttk.Frame(right)
            row.pack(fill="x", pady=(2, 0))
            tk.Label(row, text=question, bg=PANEL, fg=INK, anchor="w", font=(app.base[0], 10)).pack(side="left")
            box = ttk.Combobox(row, state="readonly", width=21, font=(app.base[0], 10), values=[] if key == "arm" else list(PLAN[key][1]))
            box.pack(side="right")
            box.bind("<<ComboboxSelected>>", lambda e, k=key: self.choose(k))
            note = tk.Label(right, bg=PANEL, fg=SOFT, anchor="w", justify="left", font=(app.base[0], 9), pady=0, wraplength=360)
            note.pack(fill="x")
            note.bind("<Configure>", lambda e, n=note: n.config(wraplength=max(120, e.width - 4)))
            self.plan[key] = (box, note)
        tk.Label(right, text="In your own words (goes on the card)", bg=PANEL, fg=INK, anchor="w", font=(app.base[0], 10)).pack(fill="x", pady=(6, 2))
        self.words = tk.Text(right, height=3, width=30, wrap="word", bg="white", fg=INK, relief="solid", borderwidth=1, highlightthickness=0, font=(app.base[0], 10), padx=5, pady=3)
        self.words.pack(fill="x")
        self.words.bind("<KeyRelease>", lambda e: self.wrote())

        if bring:
            same = next((d for d in doctrine.STATE["list"] if d == bring), None)
            if same is None:
                bring["name"] = doctrine.free(bring["name"])
                doctrine.STATE["list"].append(bring)
                self.keep()
                same = bring
            self.say(f"{same['name']} is now one of your doctrines. Pick it on the left to use it.")
            self.d = same
        else:
            b = {"navy": "Sea", "air": "Air"}.get(forces.KINDS[app.d["kind"]].service, "Land")
            used = doctrine.of(self.nation.get(), b)
            mine = doctrine.STATE["list"]
            self.d = next((d for d in mine if d is used), mine[0] if mine else None)
            if not self.d:
                self.d = doctrine.copy(next(iter(READY[b].values())))
                doctrine.STATE["list"].append(self.d)
                self.keep()
        self.show_list()
        self.show()
        self.show_uses()

    def say(self, text, colour=GOOD):
        self.said.config(text=text, fg=colour)

    def keep(self):
        """Every change is saved straight away."""
        try:
            doctrine.save_state()
        except OSError as e:
            self.say(f"Can't save that: {e}", BAD)

    # the nation's choices ------------------------------------------------------
    def show_uses(self):
        n = self.nation.get()
        for b, box in self.uses.items():
            box.config(values=[NONE] + [d["name"] for d in doctrine.choices(b)])
            d = doctrine.of(n, b)
            box.set(d["name"] if d else NONE)

    def pick_use(self, b):
        name = self.uses[b].get()
        doctrine.use(self.nation.get(), b, None if self.uses[b].current() == 0 else name)
        self.keep()
        self.say(f"{self.nation.get()}'s {SERVICE[b][0].lower()} now fights by {name}." if self.uses[b].current() else f"{self.nation.get()}'s {SERVICE[b][0].lower()} has no doctrine now.")

    def nations_changed(self):
        self.nation_box.config(values=list(NATIONS))
        if self.nation.get() not in NATIONS:
            self.nation.set(self.app.nation.get())
        self.show_uses()

    # your doctrines ------------------------------------------------------------
    def show_list(self):
        t, mine = self.pile, doctrine.STATE["list"]
        t.delete(*t.get_children())
        for i, d in enumerate(mine):
            t.insert("", "end", iid=str(i), text=d["name"], values=(SERVICE[d["branch"]][0],))
        at = next(i for i, d in enumerate(mine) if d is self.d)
        t.selection_set(str(at))
        t.see(str(at))

    def chosen(self, _=None):
        s = self.pile.selection()
        d = doctrine.STATE["list"][int(s[0])] if s else None
        if d is not None and d is not self.d:
            self.rename()
            self.d = d
            self.say("")
            self.show()

    def add(self, d):
        self.rename()
        d["name"] = doctrine.free(d["name"])
        doctrine.STATE["list"].append(d)
        self.d = d
        self.changed()
        self.show_list()
        self.show()
        self.show_uses()

    def new(self):
        self.add(doctrine.blank(self.d["branch"]))
        self.say("A blank one. Spend the points, or pick one to start from.")

    def twin(self):
        self.add(doctrine.copy(self.d))

    def delete(self):
        users = [n for n in NATIONS if doctrine.of(n, self.d["branch"]) is self.d]
        more = f" {', '.join(users[:3])}{' and others' if len(users) > 3 else ''} will have no doctrine for this." if users and self.d["name"] not in READY[self.d["branch"]] else ""
        if not pane.askyesno("Delete it?", f"Delete {self.d['name']}?{more}", parent=self):
            return
        mine = doctrine.STATE["list"]
        at = next(i for i, d in enumerate(mine) if d is self.d)
        del mine[at]
        if not mine:
            mine.append(doctrine.blank())
        self.d = mine[min(at, len(mine) - 1)]
        self.keep()
        self.show_list()
        self.show()
        self.show_uses()

    # the one that's open ---------------------------------------------------------
    def show(self):
        d = self.d
        b = d["branch"]
        self.name.set(d["name"])
        self.branch.set(SERVICE[b][0].lower())
        self.ready.config(values=list(READY[b]))
        self.start.set(next((n for n, r in READY[b].items() if all(r[k] == d[k] for k in ("arm", "skills", *PLAN))), ""))
        self.plan["arm"][0].config(values=[ALIKE] + list(ARMS[b]))
        if self.words.get("1.0", "end").strip() != d["words"]:
            self.words.delete("1.0", "end")
            self.words.insert("1.0", d["words"])
        left = POINTS - doctrine.spent(d)
        self.points.config(text=f"{left} of {POINTS} points left" if left else "All points spent", fg=WARN if left else SOFT)
        for k, (a, t, pips) in self.rows.items():
            n = d["skills"][k]
            a.config(text=doctrine.skill_name(k, b))
            t.config(text=doctrine.effect(k, n))
            pips.delete("all")
            for i in range(TOP):
                pips.create_rectangle(i * 22 + 1, 2, i * 22 + 19, 18, fill=BLUE if i < n else CELL, outline="" if i < n else "#C9BFA6" if i < n + left else CELL)
        for k, (box, note) in self.plan.items():
            box.set(d[k])
            note.config(text=PLAN[k][1][d[k]] if k != "arm" else "Nobody gets special treatment." if d[k] == ALIKE else "They hit 10% more often and are 6% tougher. Everyone else hits 5% less often.")
        self.short.config(text=doctrine.in_short(d))
        self.blank()

    def changed(self):
        self.keep()

    def rename(self):
        d = self.d
        name = " ".join(self.name.get().split())[:50]
        if not self.winfo_exists() or not name or name == d["name"]:
            return self.name.set(d["name"])
        name = doctrine.free(name, d)
        doctrine.renamed(d["name"], name, d["branch"])
        d["name"] = name
        self.name.set(name)
        at = next(i for i, x in enumerate(doctrine.STATE["list"]) if x is d)
        self.pile.item(str(at), text=name)
        self.keep()
        self.show_uses()

    def change_branch(self):
        b = next(b for b in BRANCHES if SERVICE[b][0].lower() == self.branch.get())
        if b == self.d["branch"]:
            return
        doctrine.renamed(self.d["name"], None, self.d["branch"])
        self.d.update(branch=b, arm=ALIKE)
        self.keep()
        self.show_list()
        self.show()
        self.show_uses()

    def start_from(self):
        """Takes over a ready-made one. Your own name stays, unless it was only the name of another ready-made one."""
        new, d = READY[self.d["branch"]][self.start.get()], self.d
        old = re.sub(r" \d+$", "", d["name"])
        d.update({k: v for k, v in doctrine.copy(new).items() if k != "name"})
        if old == "New doctrine" or any(old in r for r in READY.values()):
            self.name.set(new["name"])
            self.rename()
        self.keep()
        self.show()

    def train(self, k, n):
        """Click a box to train up to there. Click the last full one to take it away."""
        s = self.d["skills"]
        if s[k] == n:
            n -= 1
        most = s[k] + POINTS - doctrine.spent(self.d)
        if n > most:
            self.say("No more points. Take some away from something else first.", WARN)
            n = max(s[k], most)
        else:
            self.say("")
        s[k] = n
        self.keep()
        self.show()

    def choose(self, k):
        self.d[k] = self.plan[k][0].get()
        self.keep()
        self.show()

    def wrote(self):
        text = self.words.get("1.0", "end").strip()
        if text[:400] != self.d["words"]:
            self.d["words"] = text[:400]
            self.keep()

    # trying it out ---------------------------------------------------------------
    def find_forces(self):
        self.mine = [f for _, f in forces.load_all() if any(d["kind"] in fight.FIGHTERS for d, _ in f["units"])]
        self.force_box.config(values=[USUAL] + [f["name"] for f in self.mine])

    def blank(self):
        if self.job:
            self.after_cancel(self.job)
            self.job = None
        self.button.state(["!disabled"])
        self.pair = None
        self.who.config(text="Fights the same battle with and without the doctrine, so you can see what it's worth.")
        self.bars()

    def try_it(self):
        self.blank()
        at = self.force_box.current()
        force = self.mine[at - 1] if at > 0 else None
        a, b, text = doctrine.trial(self.d, self.sky.get(), force)
        if not b.doctrines(0):
            return self.who.config(text=f"There's nothing in {force['name']} that follows {SERVICE[self.d['branch']][0].lower()} doctrine.")
        self.pair, self.until = (a, b), time.monotonic() + 8
        self.button.state(["disabled"])
        self.who.config(text=text)
        self.job = self.after(5, self.some)

    def some(self):
        """A few battles at a time, so the window stays alive."""
        stop = time.monotonic() + 0.05
        while time.monotonic() < stop and len(self.pair[1].runs) < FIGHTS:
            for f in self.pair:
                f.go()
        self.bars()
        if len(self.pair[1].runs) < FIGHTS and (time.monotonic() < self.until or len(self.pair[1].runs) < 12):
            self.job = self.after(1, self.some)
        else:
            self.job = None
            self.button.state(["!disabled"])

    def bars(self):
        c, w = self.score, self.score.winfo_width()
        c.delete("all")
        wide, font = 130, (self.app.base[0], 9, "bold")
        for i, label in enumerate(("Without it", "With it")):
            y = i * 31
            c.create_text(0, y + 14, text=label, anchor="w", fill=INK, font=(self.app.base[0], 10))
            f = self.pair[i] if self.pair and self.pair[i].runs else None
            if not f:
                c.create_rectangle(wide, y, w, y + 27, fill=GREY, outline="")
                continue
            a, b = f.odds()
            x1, x2 = wide + (w - wide) * a, w - (w - wide) * b
            for x0, x3, colour, text, ink in ((wide, x1, BLUE, f"Wins {a:.0%}", "white"), (x1, x2, GREY, f"Draws {1 - a - b:.0%}", INK), (x2, w, RED, f"Loses {b:.0%}", "white")):
                c.create_rectangle(x0, y, x3, y + 27, fill=colour, outline="")
                if x3 - x0 > 85:
                    c.create_text((x0 + x3) / 2, y + 14, text=text, fill=ink, font=font)

    # sending -----------------------------------------------------------------------
    def png(self):
        self.rename()
        try:
            return doctrine.card(self.d, self.nation.get())
        except ValueError as e:
            self.say(str(e), BAD)

    def copy(self):
        png = self.png()
        if png:
            self.said.config(fg=GOOD)
            show_sent(self.said, png, f"Doctrine - {self.d['name']}")

    def save_card(self):
        png = self.png()
        p = png and filedialog.asksaveasfilename(parent=self, initialfile=f"Doctrine - {re.sub(r'[^A-Za-z0-9_ -]', '', self.d['name'])}.png", defaultextension=".png", filetypes=[("Picture card", "*.png")])
        if p:
            try:
                with open(p, "wb") as f:
                    f.write(png)
                self.say("Saved.")
            except OSError as e:
                self.say(f"Can't save that: {e}", BAD)

    def copy_code(self):
        self.rename()
        self.clipboard_clear()
        self.clipboard_append(share.code(dict(self.d, nation=self.nation.get())))
        self.say("Copied. Friends press Share, then Load a code I've copied.")
