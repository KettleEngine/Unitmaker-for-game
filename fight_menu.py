"""The Battle window: pick two sides, the weather and the distance, and see who wins and why."""
import time
import tkinter as tk
from tkinter import ttk

import doctrine
import fight
import fight_picture
import forces
import pane
from chooser import pick, show_sent, table

PANEL, INK, SOFT, GOOD, BAD = "#F8F4E9", "#1B1B1B", "#5A5344", "#3E6B2F", "#A32D2D"
BLUE, RED, GREY = fight_picture.BLUE, fight_picture.RED, fight_picture.GREY
FIGHTS = 200
OWN, NONE = "Each nation's own", "None"


class FightMenu(pane.Pane):
    def __init__(self, app, sides=None):
        super().__init__(app)
        self.app = app
        self.title("Battle tester")
        self.configure(bg=PANEL)
        self.geometry("1080x780")
        self.minsize(900, 660)
        self.transient(app)
        self.sides, self.named = [[], []], [None, None]
        self.fight, self.job = None, None
        self.lists, self.heads = [], []
        first = app.d if app.d["kind"] in fight.FIGHTERS else None
        if first:
            self.sides[0].append([dict(first), 1])
        for i, s in enumerate(sides or []):
            if s:
                self.sides[i], self.named[i] = [[dict(d), n] for d, n in s["units"] if d["kind"] in fight.FIGHTERS], s["name"]
        top = ttk.Frame(self, padding=(12, 10, 12, 0))
        top.pack(fill="x")
        for i in (0, 1):
            top.columnconfigure(i, weight=1, uniform="x")
            self.side(top, i).grid(row=0, column=i, sticky="nsew", padx=4)
        bar = ttk.Frame(self, padding=(16, 10))
        bar.pack(fill="x")
        ttk.Label(bar, text="Weather").pack(side="left")
        self.sky = tk.StringVar(value="Clear day")
        ttk.Combobox(bar, textvariable=self.sky, values=list(fight.SKIES), state="readonly", width=11).pack(side="left", padx=(6, 16))
        ttk.Label(bar, text="Start").pack(side="left")
        self.start = tk.StringVar()
        e = ttk.Entry(bar, textvariable=self.start, width=7, justify="right")
        e.pack(side="left", padx=(6, 4))
        e.bind("<Return>", lambda _: self.go())
        ttk.Label(bar, text="km apart (leave empty for a sensible distance)", foreground=SOFT).pack(side="left")
        self.button = ttk.Button(bar, text="Fight!", command=self.go, width=12)
        self.button.pack(side="right")
        end = ttk.Frame(self, padding=12)
        end.pack(side="bottom", fill="x")
        self.copy_button = ttk.Button(end, text="Copy the result for Discord", width=26, command=self.copy)
        self.copy_button.pack(side="left")
        self.said = tk.Label(end, bg=PANEL, fg=GOOD, anchor="w")
        self.said.pack(side="left", fill="x", expand=True, padx=10)
        self.verdict = tk.Label(self, bg=PANEL, fg=INK, anchor="w", font=(app.base[0], 14, "bold"))
        self.verdict.pack(fill="x", padx=16)
        self.odds = tk.Canvas(self, height=34, bg=PANEL, highlightthickness=0)
        self.odds.pack(fill="x", padx=16, pady=6)
        self.odds.bind("<Configure>", lambda e: self.bar())
        frame = ttk.Frame(self)
        frame.pack(fill="both", expand=True, padx=16)
        slide = ttk.Scrollbar(frame, orient="vertical")
        slide.pack(side="right", fill="y")
        self.text = tk.Text(frame, wrap="word", bg=PANEL, fg=INK, relief="flat", highlightthickness=0, font=app.base, cursor="arrow", height=6, yscrollcommand=slide.set, state="disabled")
        self.text.pack(side="left", fill="both", expand=True)
        slide.config(command=self.text.yview)
        self.text.tag_configure("soft", foreground=SOFT)
        self.text.tag_configure("head", font=(app.base[0], 11, "bold"), spacing1=8)
        self.text.tag_configure("tale", lmargin2=110, tabs=(110,))
        for i in (0, 1):
            self.fill(i)
        self.blank()

    def side(self, parent, i):
        f = ttk.Frame(parent)
        head = tk.Label(f, bg=(BLUE, RED)[i], fg="white", anchor="w", padx=8, pady=3, font=(self.app.base[0], 11, "bold"))
        head.pack(fill="x")
        self.heads.append(head)
        frame, t = table(f, [("name", "Design", 230, True), ("n", "How many", 90, False), ("kind", "Kind", 130, False)], 4)
        frame.pack(fill="both", expand=True)
        t.bind("<<TreeviewSelect>>", lambda e: self.picked(i))
        self.lists.append(t)
        row = ttk.Frame(f)
        row.pack(fill="x", pady=(5, 0))
        ttk.Button(row, text="Add design", command=lambda: self.add(i), style="Bar.TButton").pack(side="left")
        ttk.Button(row, text="Use a force", command=lambda: self.use_force(i), style="Bar.TButton").pack(side="left", padx=4)
        ttk.Button(row, text="Remove", command=lambda: self.remove(i), style="Bar.TButton").pack(side="left")
        n = tk.StringVar()
        e = ttk.Entry(row, textvariable=n, width=6, justify="right")
        e.pack(side="right")
        ttk.Label(row, text="How many").pack(side="right", padx=5)
        for event in ("<Return>", "<FocusOut>"):
            e.bind(event, lambda _: self.count(i))
        self.counts = getattr(self, "counts", []) + [n]
        row = ttk.Frame(f)
        row.pack(fill="x", pady=(5, 0))
        ttk.Label(row, text="Doctrine").pack(side="left")
        ways = [d for b in doctrine.BRANCHES for d in doctrine.choices(b)]
        box = ttk.Combobox(row, state="readonly", height=16, values=[OWN, NONE] + [f"{doctrine.SERVICE[d['branch']][0]}: {d['name']}" for d in ways])
        box.current(0)
        box.pack(side="left", fill="x", expand=True, padx=(8, 0))
        box.bind("<<ComboboxSelected>>", lambda e: self.blank())
        self.orders = getattr(self, "orders", []) + [lambda: ("own", None, *ways)[box.current()]]
        return f

    # the two sides ---------------------------------------------------------
    def fill(self, i, at=0):
        t = self.lists[i]
        t.delete(*t.get_children())
        for k, (d, n) in enumerate(self.sides[i]):
            t.insert("", "end", iid=str(k), text=d["name"], values=(f"{n:,}", d["kind"]))
        if self.sides[i]:
            t.selection_set(str(min(at, len(self.sides[i]) - 1)))
        else:
            self.counts[i].set("")
        self.heads[i].config(text=f"Side {'AB'[i]}" + (f": {self.named[i]}" if self.named[i] else ""))

    def at(self, i):
        s = self.lists[i].selection()
        return int(s[0]) if s else None

    def picked(self, i):
        k = self.at(i)
        if k is not None:
            self.counts[i].set(self.sides[i][k][1])

    def add(self, i):
        d = pick(self.app, self, f"Add to side {'AB'[i]}", fight.FIGHTERS)
        if d and self.winfo_exists():
            self.sides[i].append([d, 1])
            self.fill(i, len(self.sides[i]) - 1)
            self.blank()

    def use_force(self, i):
        have = forces.load_all()
        if not have:
            return self.said.config(text="You haven't saved any forces yet. Make one with the Forces button.", fg=SOFT)
        pane.choices(self.lists[i], [f"{f['name']} ({forces.sort(f).lower()}, {f['nation']})" for _, f in have], lambda k: self.set_force(i, have[k][1]))

    def set_force(self, i, f):
        self.sides[i], self.named[i] = [[d, n] for d, n in f["units"] if d["kind"] in fight.FIGHTERS], f["name"]
        self.fill(i)
        self.blank()

    def remove(self, i):
        k = self.at(i)
        if k is not None:
            del self.sides[i][k]
            self.named[i] = self.named[i] if self.sides[i] else None
            self.fill(i, k)
            self.blank()

    def count(self, i):
        k = self.at(i)
        try:
            n = min(forces.MANY, max(1, int(float(self.counts[i].get().replace(",", "")))))
        except (ValueError, OverflowError):
            return self.picked(i)
        if k is not None and n != self.sides[i][k][1]:
            self.sides[i][k][1] = n
            self.lists[i].set(str(k), "n", f"{n:,}")
            self.blank()
        self.counts[i].set(n)

    # fighting --------------------------------------------------------------
    def blank(self):
        if self.job:
            self.after_cancel(self.job)
            self.job = None
            self.button.state(["!disabled"])
        self.fight = None
        ready = all(self.sides)
        self.verdict.config(text="Press Fight! to see who wins." if ready else "Add something to each side to start.", fg=SOFT)
        self.write([])
        self.copy_button.state(["disabled"])
        self.said.config(text="")
        self.bar()

    def go(self):
        for i in (0, 1):
            self.count(i)
        if not all(self.sides):
            return self.blank()
        start = None
        if self.start.get().strip():
            try:
                start = float(self.start.get().replace(",", "."))
            except ValueError:
                start = 0
            if not 0.01 <= start <= 500:
                return self.said.config(text="The starting distance has to be a number from 0.01 to 500.", fg=BAD)
        self.blank()
        self.fight = fight.Fight(*[[(d, n) for d, n in s] for s in self.sides], self.sky.get(), start, self.named, [get() for get in self.orders])
        self.button.state(["disabled"])
        self.until = time.monotonic() + 4
        self.verdict.config(text="Fighting...", fg=SOFT)
        self.job = self.after(5, self.some)

    def some(self):
        """A few battles at a time, so the window stays alive."""
        stop = time.monotonic() + 0.05
        f = self.fight
        while time.monotonic() < stop and len(f.runs) < FIGHTS:
            f.go()
        self.bar()
        if len(f.runs) < FIGHTS and time.monotonic() < self.until or len(f.runs) < 20:
            self.job = self.after(1, self.some)
        else:
            self.job = None
            self.button.state(["!disabled"])
            self.done()

    def done(self):
        f = self.fight
        self.verdict.config(text=f.verdict(), fg=INK)
        out = [(f"• {t}\n", "") for t in f.reasons()]
        out.append((f"\nFought {len(f.runs)} times. It takes about {fight.clock(f.time())}, starting {fight.far(f.start)} apart. On average side A keeps {f.left(0):.0%} of its strength and side B {f.left(1):.0%}.\n", "soft"))
        ways = [f"side {'AB'[i]} fights by {' and '.join(f.doctrines(i))}" for i in (0, 1) if f.doctrines(i)]
        if ways:
            text = ", and ".join(ways)
            out.append((f"{text[0].upper()}{text[1:]}.\n", "soft"))
        out.append(("How a typical battle goes\n", "head"))
        out += [(f"{fight.clock(t) if t else 'Start'}\t{text}\n", "tale") for t, text in f.usual().log]
        broken = [d["name"] for s in self.sides for d, _ in s if not fight.calculate(d)["ok"]]
        if broken:
            out.append((f"\nNot a fair test: {', '.join(broken[:4])} {'has' if len(broken) == 1 else 'have'} problems that would stop {'it' if len(broken) == 1 else 'them'} working.\n", "soft"))
        self.write(out)
        self.copy_button.state(["!disabled"])

    def write(self, bits):
        self.text.config(state="normal")
        self.text.delete("1.0", "end")
        for t, tag in bits:
            self.text.insert("end", t, tag)
        self.text.config(state="disabled")

    def bar(self):
        c, w = self.odds, self.odds.winfo_width()
        c.delete("all")
        if not self.fight or not self.fight.runs or w < 50:
            c.create_rectangle(0, 0, w, 34, fill="#ECE4D0", outline="")
            return
        a, b = self.fight.odds()
        x1, x2 = w * a, w * (1 - b)
        for x, y, colour, text, ink in ((0, x1, BLUE, f"A wins {a:.0%}", "white"), (x1, x2, GREY, f"Draw {1 - a - b:.0%}", INK), (x2, w, RED, f"B wins {b:.0%}", "white")):
            c.create_rectangle(x, 0, y, 34, fill=colour, outline="")
            if y - x > 95:
                c.create_text((x + y) / 2, 17, text=text, fill=ink, font=(self.app.base[0], 10, "bold"))

    def copy(self):
        self.said.config(fg=GOOD)
        show_sent(self.said, fight_picture.picture(self.fight, self.sides), f"Battle - {self.fight.name(0)} v {self.fight.name(1)}")
