"""The "Air wings" tab: a card for every air wing a ship carries, with its aircraft and how many, and a picture menu to choose aircraft from."""
import tkinter as tk
from tkinter import filedialog, ttk

import air_group as air
import munitions
import pane
import saved_tabs
from common import read_design
from kinds import CONTROLS, bounds, calculate

PANEL, INK, SOFT, LINE, GOOD, BAD = "#F8F4E9", "#1B1B1B", "#5A5344", "#D8CFB8", "#3D6B2E", "#A32A2A"
TITLE = air.WINGS


def about(s):
    """One line on what a squadron's aircraft is for."""
    if not s.design:
        return "Does a bit of everything. Range 450 km"
    load = "a torpedo" if s.torp else f"{s.bombs:,.0f} kg of bombs" if s.bombs else "no bombs"
    return f"{s.kind}. Range {s.reach:,.0f} km, {load}"


class AirPage:
    def __init__(self, app):
        self.app, self.page, self.cards = app, None, {}

    def fill(self, page=None):
        app, d = self.app, self.app.d
        self.page = page = page or self.page
        for w in page.winfo_children():
            w.destroy()
        self.cards, deck = {}, d["flightdeck"]
        self.says = tk.Label(page, bg=PANEL, fg=INK, anchor="w", font=(app.base[0], 12, "bold"))
        self.says.pack(fill="x")
        self.room = tk.Canvas(page, height=16, bg="#E4DAC0", highlightthickness=1, highlightbackground="#B9AF97")
        if deck:
            self.room.pack(fill="x", pady=(4, 6))
            self.room.bind("<Configure>", lambda e: self.refresh())
        slots = air.used(d)
        for i in slots:
            self.card(page, i)
        line = ttk.Frame(page)
        line.pack(fill="x", pady=(6, 0))
        if len(slots) < air.MOST:
            ttk.Button(line, text="+ Add an air wing", width=18, command=self.add).pack(side="left")
        else:
            ttk.Label(line, text=f"{air.MOST} different air wings is the most she can have.", foreground=SOFT).pack(side="left")
        if deck and slots:
            self.fix = ttk.Button(line, text="Fill her up", width=12, command=self.fill_up)
            self.fix.pack(side="right")
        else:
            self.fix = None
        if deck and slots:
            ttk.Button(page, text="Load bombs, torpedoes and fuel to match these planes", command=self.stock).pack(fill="x", pady=(6, 4))
        rows = CONTROLS["Warship"][TITLE]
        app.control(page, *rows[-1])
        if deck:
            self.usual(page, rows)
        app.tab_saver(page, TITLE, rows)
        app.wheel(page)
        self.refresh()

    def card(self, page, i):
        app, d = self.app, self.app.d
        box = tk.Frame(page, bg="white", highlightthickness=1, highlightbackground=LINE)
        box.pack(fill="x", pady=2)
        tk.Frame(box, bg=air.COLOURS[i - 1], width=8).pack(side="left", fill="y")
        pic = tk.Canvas(box, width=84, height=76, bg="white", highlightthickness=0, cursor="hand2")
        pic.pack(side="left", padx=(4, 6))
        side = tk.Frame(box, bg="white")
        side.pack(side="left", fill="both", expand=True, padx=(0, 8), pady=5)
        top = tk.Frame(side, bg="white")
        top.pack(fill="x")
        ttk.Button(top, text="Remove", width=8, style="Small.TButton", command=lambda: self.remove(i)).pack(side="right")
        ttk.Button(top, text="Design", width=7, style="Small.TButton", command=lambda: app.design_ammo(f"plane{i}")).pack(side="right", padx=3)
        ttk.Button(top, text="Change", width=8, style="Small.TButton", command=lambda: self.choose(i)).pack(side="right")
        name = tk.Label(top, bg="white", fg=INK, anchor="w", font=(app.base[0], 11, "bold"))
        name.pack(side="left", fill="x", expand=True)
        plane = tk.Label(side, bg="white", fg=INK, anchor="w", cursor="hand2", font=(app.base[0], 11))
        plane.pack(fill="x")
        note = tk.Label(side, bg="white", fg=SOFT, anchor="w", font=(app.base[0], 9))
        note.pack(fill="x")
        for w in (pic, plane, note):
            w.bind("<Button-1>", lambda e: self.choose(i))
        row = self.stepper(side, f"n{i}", 60, "planes in each")
        scale = ttk.Scale(row, from_=1, to=60, value=d[f"n{i}"])
        scale.pack(side="left", fill="x", expand=True)
        scale.configure(command=lambda s: (app.vars[f"n{i}"].set(str(round(float(s)))), app.changed(f"n{i}", round(float(s)))))
        app.vars[f"n{i}"].trace_add("write", lambda *_: scale.set(self.app.d[f"n{i}"]) if scale.winfo_exists() and round(scale.get()) != self.app.d[f"n{i}"] else None)
        whole = tk.Label(self.stepper(side, f"w{i}", air.ALIKE, "wings like this"), bg="white", fg=INK, font=(app.base[0], 10, "bold"))
        whole.pack(side="right")
        self.cards[i] = (pic, plane, note, name, whole)

    def stepper(self, side, key, most, label):
        """A number with a button on each side. Returns its row."""
        app = self.app
        row = tk.Frame(side, bg="white")
        row.pack(fill="x", pady=(2, 0))
        v = app.vars[key] = tk.StringVar(value=str(app.d[key]))

        def put(n):
            n = max(1, min(most, int(round(n))))
            app.changed(key, n)
            v.set(str(n))

        def typed(_=None):
            try:
                put(float(v.get().replace(",", ".")))
            except (ValueError, OverflowError):
                v.set(str(app.d[key]))

        for text, by in (("−", -1), ("+", 1)):
            b = tk.Button(row, text=text, width=2, relief="groove", bg="#ECE4D0", activebackground="#DDD2B6", font=(app.base[0], 11, "bold"), pady=0, repeatdelay=400, repeatinterval=90, command=lambda by=by: put(app.d[key] + by))
            b.pack(side="left")
            if by < 0:
                entry = ttk.Entry(row, textvariable=v, width=4, justify="center")
                entry.pack(side="left", padx=4)
                entry.bind("<Return>", typed)
                entry.bind("<FocusOut>", typed)
        tk.Label(row, text=label, bg="white", fg=SOFT, font=(app.base[0], 10)).pack(side="left", padx=(6, 8))
        return row

    def refresh(self):
        """Keeps the cards and the bar up to date with the design."""
        if not self.page or not self.page.winfo_exists() or self.app.d["kind"] != "Warship" or not self.cards.keys() == set(air.used(self.app.d)):
            return
        a, d = self.app.r["air"], self.app.d
        bad = " ".join(a.bad)
        at = 1
        for s in a.squads:
            pic, plane, note, name, whole = self.cards[s.slot]
            name.config(text=f"Air wing {at}" if s.many == 1 else f"Wings {at} to {at + s.many - 1}")
            at += s.many
            whole.config(text=f"{s.n} in all" if s.many > 1 else "")
            plane.config(text=s.name)
            wrong = s.name in bad and s.design
            note.config(text="Can't fly from here. The reason is under the picture." if wrong else about(s), fg=BAD if wrong else SOFT)
            draw(self.app, pic, s, 84, 76)
        many = sum(s.many for s in a.squads)
        if not many:
            return self.says.config(text="No planes aboard yet")
        text = f"{a.n} plane{'s' * (a.n != 1)} in {many} air wing{'s' * (many != 1)}"
        if d["flightdeck"]:
            more = 0 if a.left else air.spare_room(d)
            text += f". No room for {a.left} of them" if a.left else f". Room for about {more} more" if more else ". She's full"
            c, w = self.room, self.room.winfo_width()
            c.delete("all")
            whole, x = a.n + more, 0
            for s in a.squads:
                for _ in range(s.many):
                    c.create_rectangle(x, 0, x + w * s.each / whole, 18, fill=s.colour, outline="white")
                    x += w * s.each / whole
            if a.left:
                c.create_rectangle(w * (1 - a.left / whole), 0, w, 18, fill=BAD, outline="")
            if self.fix:
                self.fix.config(text="Make them fit" if a.left else "Fill her up")
        self.says.config(text=text, fg=BAD if d["flightdeck"] and a.left else INK)

    # changes ----------------------------------------------------------------
    def now(self, new):
        """Puts several settings on the ship at once."""
        app = self.app
        app.d.update(new)
        app.r = calculate(app.d)
        self.fill()
        app.later()

    def add(self):
        d, own = self.app.d, []
        if not saved_tabs.builtin():  # only your own, so start with one of those
            own = [s.name for s, why in air.choices(d, self.app.r["capacity"], 1) if s.name in mine() and not why]
        self.now(air.another(d, own))

    def remove(self, i):
        self.now({f"n{i}": 0, f"w{i}": 1})

    def fill_up(self):
        d, fits = self.app.d, self.app.r["air"].left == 0
        was = set(self.app.r["bad"])
        new = air.fitted(d, lambda e: len(calculate(e)["bad"]) <= len(was) if fits else True, grow=fits)
        if all(d[k] == v for k, v in new.items()):
            return pane.showinfo("Fill her up", "She can't take any more planes like these." if fits else "These planes won't fit, however few there are. Change them, or make the hangar taller.")
        self.now(new)

    def stock(self):
        d = self.app.d
        was = len(calculate(dict(d, avgas=0, nbomb=0, nbomb2=0, ntorp=0, mgammo=0))["bad"])
        self.now(air.stores(d, lambda e: len(calculate(e)["bad"]) <= was))

    def choose(self, i):
        name = pick_plane(self.app, i)
        if name:
            self.now({f"plane{i}": name})

    # what new carriers start with -------------------------------------------
    def usual(self, page, rows):
        nation = self.app.nation.get()
        have = saved_tabs.usual(nation, rows)
        box = ttk.Frame(page)
        box.pack(fill="x", pady=(8, 0))
        ttk.Label(box, wraplength=440, foreground=SOFT, text=f"New {nation} carriers start with: {air.listed(have)}." if have else f"New {nation} carriers start with the planes that come with each type.").pack(anchor="w")
        line = ttk.Frame(box)
        line.pack(fill="x", pady=(3, 0))
        ttk.Button(line, text="Start new carriers with these", width=27, command=lambda: self.keep(nation, {row[0]: self.app.d[row[0]] for row in rows})).pack(side="left")
        if have:
            ttk.Button(line, text="Stop doing that", width=15, command=lambda: self.keep(nation, None)).pack(side="right")

    def keep(self, nation, values):
        try:
            saved_tabs.set_usual(nation, values)
        except OSError as e:
            return pane.showerror("Can't save that", str(e))
        self.fill()


def draw(app, canvas, s, w, h):
    """One aircraft from above, as big as the space allows."""
    canvas.delete("all")
    shapes = air.plane_plan(s, 0, 0, folded=False)
    x0, y0, x1, y1 = bounds(shapes)
    k = min((w - 8) / (x1 - x0), (h - 8) / (y1 - y0))
    app.shapes(shapes, w / 2 - k * (x0 + x1) / 2, h / 2 + k * (y0 + y1) / 2, k, canvas)


def mine():
    """The names of the aircraft you've made or been sent."""
    return [n for n in munitions.LIBRARY["Aircraft"] if n not in munitions.BUILDERS["Aircraft"][1]]


def from_file(parent):
    """Adds a saved aircraft or a card from anywhere on the computer to your own. Returns its name, or None."""
    p = filedialog.askopenfilename(parent=parent, title="Choose an aircraft", filetypes=[("Cards and designs", "*.png *.json"), ("Any file", "*")])
    if not p:
        return None
    try:
        d = read_design(p)
        if d["kind"] != "Aircraft":
            return pane.showinfo("Not an aircraft", f"{d['name']} is a {d['kind'].lower()}, so it can't go in an air wing.", parent=parent)
        if d["name"] in munitions.BUILDERS["Aircraft"][1] or d["name"] in munitions.TAKEN:
            d["name"] = f"My {d['name']}"[:60]
        munitions.refresh()
        have = munitions.LIBRARY["Aircraft"].get(d["name"])
        if have == d and ("Aircraft", d["name"]) in munitions.PATHS:
            return d["name"]
        if have and have != d and not pane.askyesno("Replace it?", f"You already have an aircraft called {d['name']}. Replace it with this one?", parent=parent):
            return None
        munitions.SAVES.mkdir(exist_ok=True)
        munitions.store(d)
    except (ValueError, OSError) as e:
        return pane.showerror("Can't open that", str(e), parent=parent)
    return d["name"]


def pick_plane(app, i):
    """Shows your own aircraft with their pictures, then the built-in ones unless they're switched off. Returns a name, or None."""
    munitions.refresh()  # one may have been saved since
    got, w = [], pane.Pane(app)
    w.title("Choose the aircraft for this air wing")
    w.geometry("790x640")
    top = ttk.Frame(w, padding=(12, 8))
    top.pack(fill="x")
    builtin = tk.BooleanVar(value=saved_tabs.builtin())
    ttk.Checkbutton(top, text="Show the built-in aircraft", variable=builtin, command=lambda: switch()).pack(side="left")
    ttk.Button(top, text="Add one from a file", width=20, command=lambda: add()).pack(side="right")
    view = tk.Canvas(w, bg=PANEL, highlightthickness=0)
    slide = ttk.Scrollbar(w, orient="vertical", command=view.yview)
    slide.pack(side="right", fill="y")
    view.pack(side="left", fill="both", expand=True)
    view.config(yscrollcommand=slide.set)
    page = tk.Frame(view, bg=PANEL, padx=10)
    view.create_window(0, 0, anchor="nw", window=page)
    fit = lambda _=None: view.config(scrollregion=(0, 0, 1, max(page.winfo_reqheight(), view.winfo_height())))
    page.bind("<Configure>", fit)
    view.bind("<Configure>", fit)

    def press(name):
        got.append(name)
        w.destroy()

    def add():
        name = from_file(w)
        if name:
            press(name)

    def switch():
        try:
            saved_tabs.set_builtin(builtin.get())
        except OSError:
            pass  # it still works until the program closes
        show()

    def roll(e):
        view.yview_scroll(-1 if e.num == 4 or e.delta > 0 else 1, "units")
        return "break"

    def bind(c):
        for event in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            c.bind(event, roll)
        for x in c.winfo_children():
            bind(x)

    def show():
        for c in page.winfo_children():
            c.destroy()
        own = mine()
        found = sorted(((why, s) for s, why in air.choices(app.d, app.r["capacity"], i)), key=lambda x: bool(x[0]))
        groups = [("Aircraft you've made", [x for x in found if x[1].name in own])]
        if builtin.get():
            rest = [x for x in found if x[1].name not in own]
            groups += [("Built-in aircraft that can fly from this ship", [x for x in rest if not x[0]]), ("Built-in aircraft that can't", [x for x in rest if x[0]])]
        at = 0
        for head, items in groups:
            if not items and head != groups[0][0]:
                continue
            tk.Label(page, text=head, bg=PANEL, fg=INK, font=(app.base[0], 12, "bold")).grid(row=at, column=0, columnspan=3, sticky="w", pady=(6, 2))
            at += 1
            if not items:
                tk.Label(page, bg=PANEL, fg=SOFT, justify="left", wraplength=730, text="None yet. Press Design on an air wing to make one, or build an aircraft on its own and save it in the designs folder. "
                         "If you saved one somewhere else, press “Add one from a file”.").grid(row=at, column=0, columnspan=3, sticky="w", pady=(0, 6))
                at += 1
            for j, (why, s) in enumerate(items):
                on = s.name == app.d[f"plane{i}"]
                box = tk.Frame(page, bg="white", width=244, height=150, cursor="hand2", highlightthickness=2, highlightbackground="#C8402F" if on else LINE)
                box.grid(row=at + j // 3, column=j % 3, padx=3, pady=3)
                box.pack_propagate(False)
                pic = tk.Canvas(box, width=150, height=70, bg="white", highlightthickness=0)
                pic.pack(pady=(4, 0))
                draw(app, pic, s, 150, 70)
                for text, colour, font in ((s.name, INK, (app.base[0], 11, "bold")), (why or about(s), BAD if why else SOFT, (app.base[0], 9))):
                    tk.Label(box, text=text, bg="white", fg=colour, font=font, wraplength=228, justify="center").pack()
                for c in (box, *box.winfo_children()):
                    c.bind("<Button-1>", lambda e, n=s.name: press(n))
            at += (len(items) + 2) // 3
        bind(view)
        view.yview_moveto(0)

    show()
    w.bind("<Escape>", lambda e: w.destroy())
    w.press, w.page, w.builtin, w.switch, w.add = press, page, builtin, switch, add  # for tests
    app.picking = w
    w.grab_set()
    app.wait_window(w)
    return got[0] if got else None
