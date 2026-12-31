"""The Research window: every nation's progress through the tech tree."""
import tkinter as tk
from tkinter import messagebox, ttk

import research as lab
from nations import NATIONS

PANEL, INK, SOFT, GOOD, WARN = "#F8F4E9", "#1B1B1B", "#5A5344", "#3E6B2F", "#8A5A00"
SHOW = ["Everything", "Can research now", "Already researched", "Not researched"]


def rp(v):
    return f"{v:,.0f}" if abs(v - round(v)) < 0.05 else f"{v:,.1f}"


class ResearchMenu(tk.Toplevel):
    def __init__(self, app, tech=None):
        super().__init__(app)
        self.app = app
        self.title("Research")
        self.configure(bg=PANEL)
        self.geometry("1180x740")
        self.minsize(1040, 640)
        self.transient(app)
        self.pick = None
        self.build()
        self.go_to(app.nation.get(), tech)

    def build(self):
        small = (self.app.base[0], 10)
        ttk.Style(self).configure("Research.Treeview", rowheight=24, font=small, background="white", fieldbackground="white")
        ttk.Style(self).configure("Research.Treeview.Heading", font=small)
        self.nation, self.power, self.stance, self.show, self.find = (tk.StringVar() for _ in range(5))
        self.year, self.week, self.peace, self.war, self.amount = (tk.StringVar() for _ in range(5))
        self.strict = tk.BooleanVar(value=lab.STATE["strict"])

        top = ttk.Frame(self, padding=(12, 10, 12, 4))
        top.pack(fill="x")
        ttk.Label(top, text="Nation").grid(row=0, column=0, sticky="w")
        self.nation_box = ttk.Combobox(top, textvariable=self.nation, values=list(NATIONS), state="readonly", width=20)
        self.nation_box.grid(row=0, column=1, padx=(6, 16), pady=3)
        self.nation_box.bind("<<ComboboxSelected>>", lambda e: self.refresh())
        ttk.Label(top, text="Size").grid(row=0, column=2, sticky="w")
        box = ttk.Combobox(top, textvariable=self.power, values=list(lab.POWERS), state="readonly", width=21)
        box.grid(row=0, column=3, padx=(6, 16))
        box.bind("<<ComboboxSelected>>", lambda e: self.set("power", self.power.get()))
        ttk.Label(top, text="Focus").grid(row=0, column=4, sticky="w")
        box = ttk.Combobox(top, textvariable=self.stance, values=list(lab.FOCUS), state="readonly", width=11)
        box.grid(row=0, column=5, padx=(6, 16), sticky="w")
        box.bind("<<ComboboxSelected>>", lambda e: self.set("focus", self.stance.get()))
        self.income = ttk.Label(top, foreground=SOFT)
        self.income.grid(row=0, column=6, sticky="w")

        ttk.Label(top, text="Date").grid(row=1, column=0, sticky="w")
        date = ttk.Frame(top)
        date.grid(row=1, column=1, sticky="w", padx=(6, 0), pady=3)
        ttk.Label(date, text="year").pack(side="left")
        self.entry(date, self.year, 6, self.typed_date).pack(side="left", padx=(4, 8))
        ttk.Label(date, text="week").pack(side="left")
        self.entry(date, self.week, 4, self.typed_date).pack(side="left", padx=4)
        go = ttk.Frame(top)
        go.grid(row=1, column=2, columnspan=2, sticky="w")
        ttk.Button(go, text="Next week", width=10, command=lambda: self.advance(1)).pack(side="left", padx=(0, 4))
        ttk.Button(go, text="Next year", width=10, command=lambda: self.advance(lab.WEEKS)).pack(side="left")
        bank = ttk.Frame(top)
        bank.grid(row=1, column=4, columnspan=3, sticky="w")
        ttk.Label(bank, text="Saved up: peacetime").pack(side="left")
        self.entry(bank, self.peace, 8, self.typed_bank).pack(side="left", padx=(4, 12))
        ttk.Label(bank, text="wartime").pack(side="left")
        self.entry(bank, self.war, 8, self.typed_bank).pack(side="left", padx=4)
        ttk.Label(bank, text="RP").pack(side="left")

        bar = ttk.Frame(self, padding=(12, 4))
        bar.pack(fill="x")
        ttk.Label(bar, text="Show").pack(side="left")
        box = ttk.Combobox(bar, textvariable=self.show, values=SHOW, state="readonly", width=19)
        box.pack(side="left", padx=(6, 14))
        self.show.set(SHOW[0])
        box.bind("<<ComboboxSelected>>", lambda e: self.fill())
        ttk.Label(bar, text="Search").pack(side="left")
        ttk.Entry(bar, textvariable=self.find, width=20).pack(side="left", padx=6)
        self.find.trace_add("write", lambda *_: self.fill())
        ttk.Checkbutton(bar, text="Block designs that need something not researched", variable=self.strict, command=self.set_strict).pack(side="right")

        body = ttk.Frame(self, padding=(12, 4, 12, 12))
        body.pack(fill="both", expand=True)
        side = ttk.Frame(body, width=390)
        side.pack(side="right", fill="y", padx=(12, 0))
        side.pack_propagate(False)
        slide = ttk.Scrollbar(body, orient="vertical")
        slide.pack(side="right", fill="y")
        t = self.tree = ttk.Treeview(body, columns=("state", "year", "tier", "kind", "cost"), style="Research.Treeview", selectmode="browse", yscrollcommand=slide.set)
        slide.config(command=t.yview)
        t.pack(side="left", fill="both", expand=True)
        for col, text, wide, stretch in (("#0", "Tech", 315, True), ("state", "Progress", 110, False), ("year", "Year", 50, False), ("tier", "Tier", 45, False), ("kind", "Paid with", 95, False), ("cost", "RP", 55, False)):
            t.heading(col, text=text, anchor="w")
            t.column(col, width=wide, minwidth=40, stretch=stretch, anchor="w")
        for tag, colour in (("done", GOOD), ("ready", "#1F4E79"), ("locked", "#7D7668"), ("group", INK)):
            t.tag_configure(tag, foreground=colour)
        t.bind("<<TreeviewSelect>>", self.chosen)

        self.title_ = ttk.Label(side, font=(self.app.base[0], 14, "bold"), wraplength=380)
        self.title_.pack(anchor="w", fill="x")
        self.about = tk.Text(side, wrap="word", bg=PANEL, fg=INK, relief="flat", highlightthickness=0, font=self.app.base, cursor="arrow", height=8)
        end = ttk.Frame(side)
        end.pack(side="bottom", fill="x")
        self.about.pack(fill="both", expand=True, pady=8)
        self.about.tag_configure("soft", foreground=SOFT)
        self.about.tag_configure("good", foreground=GOOD)
        self.about.tag_configure("warn", foreground=WARN)
        pay = ttk.Frame(end)
        pay.pack(fill="x", pady=3)
        self.entry(pay, self.amount, 8, None).pack(side="left")
        ttk.Label(pay, text="RP").pack(side="left", padx=(4, 8))
        self.pay_button = ttk.Button(pay, text="Invest", command=self.invest)
        self.pay_button.pack(side="left", fill="x", expand=True)
        self.done_button = ttk.Button(end, command=self.toggle)
        self.done_button.pack(fill="x", pady=3)
        self.copy_button = ttk.Button(end, text="Copy a request for Discord", command=self.copy)
        self.copy_button.pack(fill="x", pady=3)
        ttk.Button(end, text="Unlock everything up to this year", command=self.catch_up).pack(fill="x", pady=(12, 3))
        self.note = ttk.Label(end, foreground=GOOD, wraplength=380)
        self.note.pack(anchor="w")

    def entry(self, parent, var, width, done):
        e = ttk.Entry(parent, textvariable=var, width=width, justify="right")
        if done:
            e.bind("<Return>", done)
            e.bind("<FocusOut>", done)
        else:
            e.bind("<Return>", lambda _: self.invest())
        return e

    # showing ---------------------------------------------------------------
    def go_to(self, nation, tech=None):
        self.nation.set(nation if nation in NATIONS else next(iter(NATIONS)))
        if tech in lab.TREE:
            self.show.set(SHOW[0])
            self.find.set("")
            self.pick = tech
        self.refresh()
        if self.pick and self.tree.exists(self.pick):
            self.tree.see(self.pick)

    def nations_changed(self):
        self.nation_box.config(values=list(NATIONS))
        self.go_to(self.nation.get() if self.nation.get() in NATIONS else self.app.nation.get())

    def refresh(self):
        s, state = lab.of(self.nation.get()), lab.STATE
        self.power.set(s["power"])
        self.stance.set(s["focus"])
        self.year.set(state["year"])
        self.week.set(state["week"])
        self.peace.set(rp(s["P"]))
        self.war.set(rp(s["W"]))
        a, b = (lab.POWERS[s["power"]] * x for x in lab.FOCUS[s["focus"]])
        self.income.config(text="Each week: " + " + ".join(f"{rp(v)} {w}" for v, w in ((a, "peacetime"), (b, "wartime")) if v) + " RP")
        self.fill()

    def fill(self):
        t, nation, word, show = self.tree, self.nation.get(), self.find.get().strip().casefold(), self.show.get()
        shut = {g for g in t.get_children() if not t.item(g, "open")} if not word else set()
        top = t.yview()[0]
        t.delete(*t.get_children())
        have = lab.done(nation)
        paid = lab.of(nation)["paid"]
        groups = {}
        for n, x in lab.TREE.items():
            got, can = n in have, n not in have and all(m in have for m in x.needs)
            groups.setdefault(x.group, [0, 0])
            groups[x.group][0] += got
            groups[x.group][1] += 1
            if word and word not in f"{n} {x.effect} {lab.MAKES.get(n, '')}".casefold() or show == SHOW[1] and not can or show == SHOW[2] and not got or show == SHOW[3] and got:
                continue
            if not t.exists("g:" + x.group):
                t.insert("", "end", iid="g:" + x.group, open="g:" + x.group not in shut, tags="group")
            state = "Researched" if got else f"{100 * paid[n] / x.cost:.0f}% paid" if paid.get(n) else "Ready" if can else "Locked"
            t.insert("g:" + x.group, "end", iid=n, text=n, tags="done" if got else "ready" if can else "locked", values=(state, x.year, x.tier, "" if not x.cost else lab.TAGS[x.tag], rp(x.cost) if x.cost else "Free"))
        for g, (a, b) in groups.items():
            if t.exists("g:" + g):
                t.item("g:" + g, text=f"{g} ({a} of {b})")
        if self.pick and t.exists(self.pick):
            t.selection_set(self.pick)
        t.yview_moveto(top)
        self.detail()

    def chosen(self, _=None):
        at = self.tree.selection()
        if at and at[0] in lab.TREE and at[0] != self.pick:
            self.pick = at[0]
            self.note.config(text="")
            self.detail()

    def detail(self):
        n, nation, a = self.pick, self.nation.get(), self.about
        a.config(state="normal")
        a.delete("1.0", "end")
        for b in (self.pay_button, self.done_button, self.copy_button):
            b.state(["disabled"])
        if not n:
            self.title_.config(text="Pick a tech from the list")
            self.done_button.config(text="Mark as researched")
            a.config(state="disabled")
            return
        x, have = lab.TREE[n], lab.done(nation)
        got = n in have
        self.title_.config(text=n)
        a.insert("end", x.effect + "\n\n")
        if x.cost:
            paid = lab.of(nation)["paid"].get(n, 0)
            a.insert("end", f"{x.year}, {x.tier}, {rp(x.cost)} RP. " + {"P": "Needs peacetime RP.", "W": "Needs wartime RP.", "D": "Takes peacetime or wartime RP."}[x.tag] + "\n", "soft")
            if paid and not got:
                a.insert("end", f"{rp(paid)} RP paid, {rp(lab.left(nation, n))} to go.\n")
            soon = lab.earliest([n])
            if not got and soon > lab.STATE["year"]:
                a.insert("end", f"Ahead of its time: the tree puts this in {soon}.\n", "warn")
        else:
            a.insert("end", "Every nation starts with this.\n", "soft")
        if x.needs:
            a.insert("end", "\nNeeds first\n", "soft")
            for m in x.needs:
                a.insert("end", ("✓ " if m in have else "✗ ") + m + "\n", "good" if m in have else "warn")
        if n in lab.MAKES:
            a.insert("end", "\nIn the ship maker\n", "soft")
            a.insert("end", lab.MAKES[n] + "\n")
        opens = [m for m, y in lab.TREE.items() if n in y.needs]
        if opens:
            a.insert("end", "\nLeads to\n", "soft")
            a.insert("end", "\n".join(opens) + "\n")
        a.config(state="disabled")
        self.done_button.config(text="Take this back" if got and x.cost else "Mark as researched")
        if x.cost:
            self.done_button.state(["!disabled"])
        if x.cost and not got:
            self.copy_button.state(["!disabled"])
            if lab.ready(nation, n):
                self.pay_button.state(["!disabled"])
            self.amount.set(rp(min(lab.left(nation, n), lab.can_spend(nation, n)) or lab.left(nation, n)))
        else:
            self.amount.set("")

    # changing ----------------------------------------------------------------
    def saved(self, note=""):
        self.app.keep_research(self)
        self.refresh()
        self.note.config(text=note)
        self.app.later()

    def set(self, key, value):
        lab.of(self.nation.get())[key] = value
        self.saved()

    def set_strict(self):
        lab.STATE["strict"] = self.strict.get()
        self.saved()

    def value(self, var):
        try:
            return lab.number(float(var.get().replace(",", "")))
        except ValueError:
            return None

    def typed_date(self, _=None):
        y, w, s = self.value(self.year), self.value(self.week), lab.STATE
        new = (int(min(9999, max(lab.START, y))) if y is not None else s["year"], int(min(lab.WEEKS, max(1, w))) if w is not None else s["week"])
        if new != (s["year"], s["week"]):
            s["year"], s["week"] = new
            self.saved("Date changed. No RP was added.")
        else:
            self.year.set(s["year"])
            self.week.set(s["week"])

    def typed_bank(self, _=None):
        s, changed = lab.of(self.nation.get()), False
        for key, var in (("P", self.peace), ("W", self.war)):
            v = self.value(var)
            if v is not None and rp(v) != rp(s[key]):
                s[key], changed = v, True
        if changed:
            self.saved("RP changed.")
        else:
            self.peace.set(rp(s["P"]))
            self.war.set(rp(s["W"]))

    def advance(self, weeks):
        self.focus_set()  # finishes anything half typed first
        self.typed_date()
        self.typed_bank()
        news = self.app.advance(weeks, self).get(self.nation.get(), [])
        self.saved("Every nation has been paid its RP." + (f" Finished building: {', '.join(news[:3])}{' and more' if len(news) > 3 else ''}." if news else ""))

    def invest(self):
        n, nation, v = self.pick, self.nation.get(), self.value(self.amount)
        if not n or not lab.ready(nation, n):
            return
        if not v:
            return messagebox.showinfo("How much?", "Type how many RP to put in.", parent=self)
        self.typed_bank()
        if not lab.can_spend(nation, n):
            kind = {"P": "peacetime ", "W": "wartime ", "D": ""}[lab.TREE[n].tag]
            return messagebox.showinfo("Not enough RP", f"{nation} has no {kind}RP saved up. Press Next week to earn some, or type an amount at the top.", parent=self)
        spent = lab.invest(nation, n, v)
        self.saved(f"{n} is researched!" if n in lab.done(nation) else f"{rp(spent)} RP put in.")

    def toggle(self):
        n, nation = self.pick, self.nation.get()
        if n in lab.done(nation):
            more = lab.built_on(nation, n)
            if more and not messagebox.askyesno("Take it back?", f"{len(more)} other tech{'s rely' if len(more) > 1 else ' relies'} on this, and will be taken back too. The RP isn't refunded. Carry on?", parent=self):
                return
            lab.undo(nation, n)
            return self.saved("Taken back.")
        first = [m for m in lab.missing(nation, lab.chain([n])) if m != n]
        if first and not messagebox.askyesno("Unlock those too?", f"This needs {len(first)} other tech{'s' * (len(first) > 1)} first. Mark {'them' if len(first) > 1 else 'it'} as researched too?", parent=self):
            return
        lab.grant(nation, [n])
        self.saved("Marked as researched, without spending any RP.")

    def catch_up(self):
        nation, year = self.nation.get(), lab.STATE["year"]
        new = lab.missing(nation, [n for n in lab.TREE if lab.earliest([n]) <= year])
        if not new:
            return self.note.config(text=f"{nation} already has everything up to {year}.")
        if messagebox.askyesno("Unlock them all?", f"Give {nation} all {len(new)} techs up to {year} that it doesn't have, without spending RP?", parent=self):
            lab.grant(nation, new)
            self.saved(f"{len(new)} techs unlocked.")

    def copy(self):
        n, nation, v = self.pick, self.nation.get(), self.value(self.amount) or 0
        x = lab.TREE[n]
        lacks = lab.missing(nation, x.needs)
        paid = lab.of(nation)["paid"].get(n, 0)
        text = f"@Neblium **{nation}** would like to invest **{rp(v)} RP** in **{n}** ({x.group}, {x.year}, {lab.TAGS[x.tag].lower()} RP). Paid so far: {rp(paid)} of {rp(x.cost)} RP. " + (f"Still needs: {', '.join(lacks)}." if lacks else "All prerequisites are met.")
        self.clipboard_clear()
        self.clipboard_append(text)
        self.note.config(text="Copied. Paste it into Discord.")
