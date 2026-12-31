"""The Industry window: a nation's workers, what they're making and what it owns."""
import tkinter as tk
from tkinter import messagebox, ttk

import economy as eco
import forces
import industry
import refit
import research as lab
from chooser import pick, table
from common import price, time_text
from kinds import NATIONS, calculate
from sheet_menu import SheetMenu

PANEL, INK, SOFT, GOOD, WARN, BAD = "#F8F4E9", "#1B1B1B", "#5A5344", "#3E6B2F", "#8A5A00", "#A32D2D"
MANY = 1000000000


def amount(text):
    """Reads a number of people the way people type it: 40m, 12k, 1,200,000."""
    t = text.strip().lower().replace(",", "").replace(" ", "")
    scale = {"k": 1e3, "m": 1e6, "b": 1e9}.get(t[-1:], None)
    v = float(t[:-1]) * scale if scale else float(t)
    if not 0 <= v <= 1e12:
        raise ValueError
    return v


def heads(v):
    return f"{v:,.0f}"


def short(v):
    """Work, squeezed into a column."""
    return f"{v / 1e6:,.2f}m" if v >= 1e6 else f"{v:,.0f}" if v >= 100 else industry.few(v) if v else "0"


class BudgetMenu(tk.Toplevel):
    def __init__(self, app):
        super().__init__(app)
        self.app = app
        self.title("Industry")
        self.configure(bg=PANEL)
        self.geometry("1200x780")
        self.minsize(1180, 660)
        self.transient(app)
        self.nation, self.folk, self.focus_, self.wise, self.n = (tk.StringVar() for _ in range(5))
        top = ttk.Frame(self, padding=(12, 10, 12, 4))
        top.pack(fill="x")
        ttk.Label(top, text="Nation").grid(row=0, column=0, sticky="w")
        self.box = ttk.Combobox(top, textvariable=self.nation, values=list(NATIONS), state="readonly", width=16)
        self.box.grid(row=0, column=1, padx=(6, 10), pady=3)
        self.box.bind("<<ComboboxSelected>>", lambda e: self.refresh())
        self.entry(top, "Population", self.folk, 0, 2, 13)
        self.entry(top, "Educated mages", self.wise, 1, 2, 13)
        ttk.Label(top, text="Economy").grid(row=0, column=4, sticky="w")
        self.pool = ttk.Combobox(top, textvariable=self.focus_, values=[f"{k}, {100 * v:g}%" for k, v in industry.POOLS.items() if k in lab.FOCUS], state="readonly", width=14)
        self.pool.grid(row=0, column=5, padx=(6, 10), pady=3)
        self.pool.bind("<<ComboboxSelected>>", self.pooled)
        self.hands = ttk.Label(top)
        self.hands.grid(row=1, column=4, columnspan=2, sticky="w")
        self.date = ttk.Label(top)
        self.date.grid(row=1, column=0, columnspan=2, sticky="w")
        go = ttk.Frame(top)
        go.grid(row=0, column=6, rowspan=2, sticky="e", padx=(16, 0))
        top.columnconfigure(6, weight=1)
        ttk.Button(go, text="Next week", style="Bar.TButton", command=lambda: self.advance(1)).pack(side="left", padx=4)
        ttk.Button(go, text="Next month", style="Bar.TButton", command=lambda: self.advance(4)).pack(side="left")
        ttk.Button(go, text="Next year", style="Bar.TButton", command=lambda: self.advance(lab.WEEKS)).pack(side="left", padx=4)
        self.summary = tk.Label(self, bg=PANEL, fg=SOFT, anchor="w", justify="left", wraplength=1100)
        self.summary.pack(fill="x", padx=14)
        self.said = tk.Label(self, bg=PANEL, fg=GOOD, anchor="nw", justify="left", wraplength=1100, height=2)
        self.said.pack(side="bottom", fill="x", padx=14, pady=(0, 8))

        body = ttk.Frame(self, padding=(12, 4))
        body.pack(fill="both", expand=True)
        body.rowconfigure(1, weight=3)
        body.rowconfigure(4, weight=2)
        body.columnconfigure(0, weight=1)
        ttk.Label(body, text="Being made, in order. The top ones get workers first.").grid(row=0, column=0, sticky="w")
        frame, self.queue = table(body, [("name", "What", 250, True), ("n", "Finished", 130, False), ("state", "State", 165, False), ("used", "Workers on it", 115, False), ("done", "Worker-weeks done", 170, False), ("when", "Ready", 215, False)], 8)
        frame.grid(row=1, column=0, sticky="nsew")
        row = ttk.Frame(body)
        row.grid(row=2, column=0, sticky="ew", pady=(5, 10))
        for text, cmd in (("Order a design...", self.order), ("Order from the worker sheet...", self.sheet), ("Set its workers...", self.staff), ("Move up", lambda: self.move(-1)), ("Move down", lambda: self.move(1)), ("Stop it", self.cancel)):
            ttk.Button(row, text=text, command=cmd, width=max(9, len(text))).pack(side="left", padx=(0, 5))
        ttk.Label(body, text="What it owns").grid(row=3, column=0, sticky="w")
        frame, self.owned = table(body, [("name", "What", 260, True), ("n", "How many", 130, False), ("kind", "Kind", 230, False), ("worth", "Worker-weeks in it", 160, False)], 5)
        frame.grid(row=4, column=0, sticky="nsew")
        row = ttk.Frame(body)
        row.grid(row=5, column=0, sticky="ew", pady=(5, 4))
        for text, cmd in (("Refit into...", self.refit), ("Open the design", self.look), ("Add some I already have...", self.have_some), ("Lose or scrap...", self.lose), ("Make a force of it all", self.force)):
            ttk.Button(row, text=text, command=cmd, width=len(text)).pack(side="left", padx=(0, 5))
        self.show(app.nation.get())

    def entry(self, parent, text, var, r, c, width):
        ttk.Label(parent, text=text).grid(row=r, column=c, sticky="w")
        e = ttk.Entry(parent, textvariable=var, width=width, justify="right")
        e.grid(row=r, column=c + 1, sticky="w", padx=(6, 10), pady=3)
        for event in ("<Return>", "<FocusOut>"):
            e.bind(event, self.typed)

    def say(self, text, colour=GOOD):
        self.said.config(text=text, fg=colour)

    def show(self, nation):
        self.nation.set(nation if nation in NATIONS else next(iter(NATIONS)))
        self.refresh()

    def nations_changed(self):
        self.box.config(values=list(NATIONS))
        self.show(self.nation.get())

    # showing --------------------------------------------------------------------
    def refresh(self, at=None, mine=None):
        nation = self.nation.get()
        s = eco.of(nation)
        idle = eco.settle(nation)
        hands, sets = eco.workers(nation), eco.machinery(nation)
        focus = lab.of(nation)["focus"]
        self.folk.set(heads(eco.people(nation)))
        self.wise.set(heads(eco.mages(nation)))
        self.focus_.set(f"{focus}, {100 * eco.share(nation):g}%")
        self.hands.config(text=f"{heads(hands)} workers")
        self.date.config(text=f"Year {lab.STATE['year']}, week {lab.STATE['week']}")
        text = f"{lab.of(nation)['power']}. {100 * eco.share(nation):g}% of its people work in industry"
        text += f", and {sets:,} set{'s' * (sets != 1)} of enchanted machinery let them do the work of {heads(hands * eco.faster(sets, hands))}. " if sets else ". "
        text += "Nothing is being made." if not s["queue"] else f"{heads(idle)} workers have nothing to do." if idle >= 1 else "Every worker is busy."
        self.summary.config(text=text)
        t = self.queue
        t.delete(*t.get_children())
        when = eco.forecast(nation)
        for i, j in enumerate(s["queue"]):
            total = lab.STATE["week"] - 1 + (when[i] or 0)
            ready = (f"{industry.few(j['rate'])} a week" if j["rate"] >= 1 else f"one every {industry.few(1 / j['rate'])} weeks" if j["rate"] > 0 else "Not moving") if j["keep"] else "Not in sight" if when[i] is None else f"week {total % lab.WEEKS + 1} of {lab.STATE['year'] + total // lab.WEEKS}, in {when[i]:,}"
            all_ = j["n"] * (j["work"] + j["magic"])
            t.insert("", "end", iid=str(i), text=j["name"] + (" (refit)" if j["what"] == "refit" else ""), values=(f"{j['made']:,}" + ("" if j["keep"] else f" of {j['n']:,}"), j["state"], heads(j["used"]), short(j["done"] + j["cast"]) + ("" if j["keep"] else f" of {short(all_)}"), ready))
        if at is not None and s["queue"]:
            t.selection_set(str(max(0, min(at, len(s["queue"]) - 1))))
        t = self.owned
        t.delete(*t.get_children())
        for i, o in enumerate(s["owned"]):
            if o["design"]:
                r = calculate(o["design"])
                name, kind, work = o["design"]["name"], r["type"], r["cost"]
            else:
                x = industry.SHEET.get(o["item"])
                name, kind, work = eco.item_name(o["item"], o["fine"]), x.group if x else "No longer on the sheet", sum(eco.quote_item(x, o["fine"])) if x else 0
            t.insert("", "end", iid=str(i), text=name, values=(f"{o['n']:,}", kind, short(work * o["n"])))
        if mine is not None and s["owned"]:
            t.selection_set(str(max(0, min(mine, len(s["owned"]) - 1))))
        if self.sheeted():
            self.sheets.refresh()

    def keep(self, at=None, mine=None):
        self.app.keep_budget(self)
        self.refresh(at, mine)

    # people and time --------------------------------------------------------------
    def typed(self, _=None):
        nation, changed = self.nation.get(), False
        s = eco.of(nation)
        for key, var, now in (("people", self.folk, eco.people(nation)), ("mages", self.wise, eco.mages(nation))):
            if var.get().strip() == heads(now):
                continue
            try:
                s[key], changed = amount(var.get()) if var.get().strip() else None, True  # empty goes back to the usual number
            except (ValueError, OverflowError):
                self.say("Type a number of people, like 40m or 250,000.", BAD)
        if changed:
            self.say("Changed.")
            self.keep()
        else:
            self.refresh(self.at(self.queue), self.at(self.owned))

    def pooled(self, _=None):
        """The economy is the same setting as in the Research window."""
        lab.of(self.nation.get())["focus"] = self.focus_.get().split(",")[0]
        self.app.keep_research(self)
        if self.app.showing("lab"):
            self.app.lab.refresh()
        self.refresh(self.at(self.queue), self.at(self.owned))
        self.say(f"{self.nation.get()} now has {heads(eco.workers(self.nation.get()))} industrial workers.")

    def advance(self, weeks):
        self.focus_set()
        self.typed()
        self.told(self.app.advance(weeks, self))

    def told(self, news):
        """Says what was finished, wherever the button was pressed."""
        mine = news.get(self.nation.get(), [])
        others = [f"{n}: {', '.join(v[:3])}{' and more' if len(v) > 3 else ''}" for n, v in news.items() if n != self.nation.get()]
        text = f"Finished: {', '.join(mine[:8])}{f' and {len(mine) - 8} more' if len(mine) > 8 else ''}." if mine else "Nothing was finished this time."
        self.say(text + (f" Elsewhere, {'; '.join(others[:3])}." if others else ""))
        self.refresh(self.at(self.queue), self.at(self.owned))

    # the queue -----------------------------------------------------------------------
    def at(self, t):
        s = t.selection()
        return int(s[0]) if s else None

    def ask(self, title, text, most, first=1):
        """Asks for a whole number. None if they change their mind."""
        w = tk.Toplevel(self)
        w.title(title)
        w.configure(bg=PANEL, padx=16, pady=14)
        w.transient(self)
        w.resizable(False, False)
        got, v = [], tk.StringVar(value=str(first))
        note = tk.Label(w, bg=PANEL, justify="left", wraplength=400)
        tk.Label(w, bg=PANEL, text="How many?").pack(anchor="w")
        e = ttk.Entry(w, textvariable=v, width=10, justify="right")
        e.pack(anchor="w", pady=6)
        note.pack(anchor="w")

        def read():
            try:
                n = int(float(v.get().replace(",", "")))
                return n if 1 <= n <= most else None
            except (ValueError, OverflowError):
                return None

        def update(*_):
            note.config(text=text(read()) if read() else f"Type a number from 1 to {most:,}.", fg=SOFT if read() else BAD)

        def done(*_):
            if read():
                got.append(read())
                w.destroy()

        v.trace_add("write", update)
        update()
        row = ttk.Frame(w)
        row.pack(fill="x", pady=(12, 0))
        ttk.Button(row, text=title, command=done, width=max(9, len(title))).pack(side="right")
        ttk.Button(row, text="Cancel", command=w.destroy).pack(side="right", padx=6)
        e.bind("<Return>", done)
        w.bind("<Escape>", lambda _: w.destroy())
        e.focus_set()
        e.select_range(0, "end")
        w.grab_set()
        self.wait_window(w)
        return got[0] if got else None

    def ask_order(self, title, name, work, magic, first=1, enchant=None):
        """How many, how many workers, and whether to keep going. enchant is a function giving (work, magic) with and without it, if that's a choice.
        Returns {n, keep, hands, fine}, or None if they change their mind."""
        w = tk.Toplevel(self)
        w.title(title)
        w.configure(bg=PANEL, padx=16, pady=14)
        w.transient(self)
        w.resizable(False, False)
        nation, got = self.nation.get(), []
        n, hands, keep, fine = tk.StringVar(value=str(first)), tk.StringVar(), tk.BooleanVar(), tk.BooleanVar()
        tk.Label(w, bg=PANEL, text=name, font=(self.app.base[0], 13, "bold")).pack(anchor="w", pady=(0, 6))
        for text, value in (("Make this many", False), ("Keep making them until I stop it", True)):
            row = ttk.Frame(w)
            row.pack(fill="x", pady=1)
            ttk.Radiobutton(row, text=text, variable=keep, value=value).pack(side="left")
            if not value:
                e = ttk.Entry(row, textvariable=n, width=12, justify="right")
                e.pack(side="left", padx=8)
        row = ttk.Frame(w)
        row.pack(fill="x", pady=(8, 0))
        ttk.Label(row, text="Most workers on it").pack(side="left")
        ttk.Entry(row, textvariable=hands, width=12, justify="right").pack(side="left", padx=8)
        ttk.Label(row, text="Empty: everyone who's free", foreground=SOFT).pack(side="left")
        if enchant:
            ttk.Checkbutton(w, text="Enchant them", variable=fine).pack(anchor="w", pady=(8, 0))
        note = tk.Label(w, bg=PANEL, justify="left", anchor="nw", wraplength=430, height=5, width=52)
        note.pack(anchor="w", pady=(8, 0))

        def read():
            """What's typed, or a string saying what's wrong."""
            try:
                k = 1 if keep.get() else amount(n.get())
                if not 1 <= k <= MANY:
                    raise ValueError
            except (ValueError, OverflowError):
                return f"Type how many, from 1 to {MANY:,}."
            try:
                h = amount(hands.get()) if hands.get().strip() else None
                if h is not None and h < 1:
                    raise ValueError
            except (ValueError, OverflowError):
                return "Type a number of workers, like 5,000, or leave it empty."
            return {"n": int(k), "keep": keep.get(), "hands": h, "fine": fine.get()}

        def update(*_):
            o = read()
            if isinstance(o, str):
                return note.config(text=o, fg=BAD)
            job, magic_ = enchant(o["fine"]) if enchant else (work, magic)
            all_ = eco.workers(nation)
            crew = min(all_, o["hands"] or all_)
            boost = eco.faster(eco.machinery(nation), all_)
            text = f"Each takes {price(job)}" + (f" and {price(magic_)} by educated mages" if magic_ else "") + (f". All of them take {price(job * o['n'])}" if o["n"] > 1 else "") + ". "
            if o["keep"]:
                text += f"{heads(crew)} workers make {industry.pace(job, max(1, crew * boost)).replace('in ', 'one every ')}."
            else:
                text += f"{heads(crew)} workers finish in {time_text(job * o['n'] / max(1, crew * boost))}."
            if magic_ and eco.mages(nation) > 0:
                text += f" {heads(eco.mages(nation))} mages need {time_text(magic_ * o['n'] / eco.mages(nation))}."
            elif magic_:
                text += f" {nation} has no educated mages, so it would never be finished."
            note.config(text=text, fg=SOFT)

        def done(*_):
            if isinstance(read(), dict):
                got.append(read())
                w.destroy()

        for v in (n, hands, keep, fine):
            v.trace_add("write", update)
        update()
        row = ttk.Frame(w)
        row.pack(fill="x", pady=(8, 0))
        ttk.Button(row, text="Order", command=done).pack(side="right")
        ttk.Button(row, text="Cancel", command=w.destroy).pack(side="right", padx=6)
        w.bind("<Return>", done)
        w.bind("<Escape>", lambda _: w.destroy())
        e.focus_set()
        e.select_range(0, "end")
        w.grab_set()
        self.wait_window(w)
        return got[0] if got else None

    def full(self):
        if len(eco.of(self.nation.get())["queue"]) >= eco.MOST:
            self.say("That queue is full. Finish or stop something first.", BAD)
            return True
        return False

    def ordered(self, o, name):
        self.say(f"{self.nation.get()} now keeps making {name}." if o["keep"] else f"Ordered {o['n']:,} × {name}." if o["n"] > 1 else f"Ordered {name}.")
        self.keep(at=len(eco.of(self.nation.get())["queue"]) - 1)

    def order(self):
        nation = self.nation.get()
        d = pick(self.app, self, f"What should {nation} build?")
        if not d or not self.winfo_exists() or self.full():
            return
        d = dict(d, nation=nation)
        r = calculate(d)
        if not r["ok"]:
            return messagebox.showerror("Can't build that", f"{d['name']} doesn't work yet: {r['bad'][0]}", parent=self)
        if r["missing"] and not messagebox.askyesno("Not researched", f"{nation} hasn't researched {', '.join(r['missing'][:3])}{' and more' if len(r['missing']) > 3 else ''} yet. Build it anyway?", parent=self):
            return
        o = self.ask_order("Order", d["name"], *eco.quote(d))
        if o and self.winfo_exists():
            eco.order(nation, d, o["n"], o["keep"], o["hands"])
            self.ordered(o, d["name"])

    def sheeted(self):
        return bool(getattr(self, "sheets", None) and self.sheets.winfo_exists())

    def sheet(self):
        if self.sheeted():
            self.sheets.lift()
        else:
            self.sheets = SheetMenu(self)

    def order_item(self, x):
        """Called by the worker sheet."""
        if self.full():
            return
        o = self.ask_order("Order", x.name, *eco.quote_item(x), enchant=None if x.only else lambda fine: eco.quote_item(x, fine))
        if o and self.winfo_exists():
            eco.order_item(self.nation.get(), x, o["n"], o["keep"], o["hands"], o["fine"])
            self.ordered(o, x.name)

    def has_item(self, x):
        nation = self.nation.get()
        n = self.ask("Add", lambda n: f"Adds {n:,} × {x.name} to what {nation} owns, for free.", MANY)
        if n and self.winfo_exists():
            eco.own_item(nation, x.name, x.only, n)
            self.say(f"{nation} now has them.")
            self.keep(mine=len(eco.of(nation)["owned"]) - 1)

    def staff(self):
        i = self.at(self.queue)
        if i is None:
            return self.say("Pick something in the list first.", BAD)
        j = eco.of(self.nation.get())["queue"][i]
        most = int(eco.workers(self.nation.get()))
        n = self.ask("Set", lambda n: f"At most {n:,} workers on {j['name']}." + (" That's everyone, so it takes as many as are free." if n == most else ""), most, int(j["hands"] or most))
        if n and self.winfo_exists():
            j["hands"] = None if n >= most else float(n)
            self.say("Changed.")
            self.keep(at=i)

    def move(self, step):
        i, q = self.at(self.queue), eco.of(self.nation.get())["queue"]
        if i is not None and 0 <= i + step < len(q):
            q[i], q[i + step] = q[i + step], q[i]
            self.keep(at=i + step)

    def cancel(self):
        i, nation = self.at(self.queue), self.nation.get()
        if i is None:
            return self.say("Pick something in the list first.", BAD)
        j = eco.of(nation)["queue"][i]
        lost = j["done"] - j["made"] * j["work"]
        if lost >= 1 and not messagebox.askyesno("Stop it?", f"Stop work on {j['name']}? {nation} keeps the {j['made']:,} already finished. The {price(lost)} put into the next one is lost.", parent=self):
            return
        eco.cancel(nation, i)
        self.say(f"Stopped {j['name']}.")
        self.keep(at=i)

    # what it owns -----------------------------------------------------------------------
    def mine(self):
        i = self.at(self.owned)
        if i is None:
            self.say("Pick something it owns first.", BAD)
            return None, None
        return i, eco.of(self.nation.get())["owned"][i]

    def refit(self):
        i, o = self.mine()
        if not o:
            return
        if not o["design"]:
            return self.say("Only your own designs can be refitted.", BAD)
        d = pick(self.app, self, f"Refit {o['design']['name']} into which design?", [o["design"]["kind"]])
        if not d or not self.winfo_exists():
            return
        self.refit_into(i, d)

    def refit_into(self, i, d):
        nation = self.nation.get()
        o = eco.of(nation)["owned"][i]
        d = eco.plain(d, nation)
        work, magic, no = refit.price(o["design"], d)
        r = calculate(d)
        if no or not r["ok"]:
            return messagebox.showinfo("Can't refit that", no or f"{d['name']} doesn't work yet: {r['bad'][0]}", parent=self)
        if r["missing"] and not messagebox.askyesno("Not researched", f"{nation} hasn't researched {', '.join(r['missing'][:3])}{' and more' if len(r['missing']) > 3 else ''} yet. Do it anyway?", parent=self):
            return
        cost, new = work + magic, r["cost"]
        text = lambda n: f"Turning {o['design']['name']} into {d['name']} takes {price(cost)}" + (f" each, {price(cost * n)} together" if n > 1 else "") + f", against {price(new)} for a new one. {'They are' if n > 1 else 'It is'} away from the fighting until it's done."
        n = self.ask("Refit", text, o["n"], o["n"])
        if n and self.winfo_exists():
            eco.order_refit(nation, i, n, d)
            self.say(f"Sent {n:,} × {o['design']['name']} for a refit." if n > 1 else f"Sent {o['design']['name']} for a refit.")
            self.keep(at=len(eco.of(nation)["queue"]) - 1)

    def look(self):
        _, o = self.mine()
        if o and not o["design"]:
            self.say("That comes straight off the worker sheet, so it has no design.", BAD)
        elif o:
            self.app.load(o["design"])
            self.say(f"{o['design']['name']} is open in the main window.")

    def have_some(self):
        nation = self.nation.get()
        d = pick(self.app, self, f"What does {nation} already have?")
        if not d or not self.winfo_exists():
            return
        n = self.ask("Add", lambda n: f"Adds {n:,} × {d['name']} to what {nation} owns, for free.", MANY)
        if n and self.winfo_exists():
            eco.own(nation, eco.plain(d, nation), n)
            self.say(f"{nation} now has them.")
            self.keep(mine=len(eco.of(nation)["owned"]) - 1)

    def lose(self):
        i, o = self.mine()
        if not o:
            return
        n = self.ask("Remove", lambda n: f"Takes {n:,} × {o['design']['name'] if o['design'] else o['item']} off the list. None of the work comes back.", o["n"])
        if n and self.winfo_exists():
            o["n"] -= n
            if not o["n"]:
                eco.of(self.nation.get())["owned"].remove(o)
            self.say("Removed.")
            self.keep(mine=i)

    def force(self):
        nation = self.nation.get()
        own = [o for o in eco.of(nation)["owned"] if o["design"] and o["design"]["kind"] not in ("Shell", "Bomb", "Torpedo")]
        if not own:
            return self.say(f"{nation} doesn't own any designs yet.", BAD)
        own.sort(key=lambda o: -calculate(o["design"])["cost"] * o["n"])
        f = forces.new(nation, f"Forces of {nation}, {lab.STATE['year']}")
        f["units"] = [[dict(o["design"]), min(forces.MANY, o["n"])] for o in own[:forces.MOST]]
        self.app.forces(f)
