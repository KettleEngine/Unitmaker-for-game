"""Draws the section builder: the strip of sections above the picture, and the tab that says what goes in each one."""
import tkinter as tk
from tkinter import ttk

import builder
from kinds import CONTROLS, calculate

PAPER, PANEL, INK, SOFT, LINE, MARK = "#EFE7D3", "#F8F4E9", "#1B1B1B", "#5A5344", "#25282B", "#C8402F"
TITLE, TALL, EDGE = "Build", 118, 34


class Builder:
    def __init__(self, app, parent):
        self.app, self.picked, self.page, self.rows, self.holding = app, {}, None, [], False
        self.strip = tk.Canvas(parent, height=TALL, bg=PAPER, highlightthickness=1, highlightbackground="#C9BFA6")
        self.strip.bind("<Configure>", lambda e: self.draw())
        self.strip.bind("<Button-1>", self.press)
        self.strip.bind("<B1-Motion>", self.pull)
        self.strip.bind("<ButtonRelease-1>", self.let_go)
        self.strip.bind("<Motion>", lambda e: self.strip.config(cursor="sb_h_double_arrow" if self.on_marker(e) else "hand2"))

    @property
    def kind(self):
        return builder.KINDS.get(self.app.d["kind"])

    @property
    def at(self):
        return self.picked.setdefault(self.app.d["kind"], self.kind.first)

    def show(self):
        """Puts the strip above the picture for the kinds that have sections."""
        self.app.canvas.config(height=92 if self.kind else 200)
        if self.kind and not self.strip.winfo_manager():
            self.strip.pack(fill="x", pady=(0, 6), before=self.app.canvas)
        elif not self.kind and self.strip.winfo_manager():
            self.strip.pack_forget()

    # the strip ------------------------------------------------------------
    def places(self):
        """[(left, right)] of every section, in pixels."""
        w = self.strip.winfo_width()
        return [(EDGE + a * (w - 2 * EDGE), EDGE + b * (w - 2 * EDGE)) for a, b in self.kind.sizes(self.app.d)]

    def draw(self):
        c, b, d = self.strip, self.kind, self.app.d
        c.delete("all")
        w = c.winfo_width()
        if not b or w < 50:
            return
        cy, half, places = 38, 21, self.places()
        whole = w - 2 * EDGE
        size = lambda x: half * max(0.0, builder.outline(d["kind"], d, min(1, max(0, (x - EDGE) / whole))))
        finned = {"Missile": d.get("wings"), "Rocket launcher": d.get("steady") == "Fins", "Torpedo": True, "Bomb": d.get("fins", "").startswith(("Four", "Fins")), "Anti-tank launcher": True}.get(d["kind"])
        if finned:
            for s in (-1, 1):
                c.create_polygon(EDGE - 8, cy + s * (half + 9), EDGE + 22, cy + s * (half + 9), EDGE + 60, cy + s * half * 0.55, EDGE, cy + s * half * 0.2, fill="#4B4F54", outline=LINE)
        slot = whole / len(b.parts)
        for i, (s, (x0, x1)) in enumerate(zip(b.parts, places)):
            xs = [x0 + (x1 - x0) * k / 14 for k in range(15)]
            top, low = [(x, cy - size(x)) for x in xs], [(x, cy + size(x)) for x in reversed(xs)]
            on = i == self.at
            empty = s.options and builder.name_of(d["kind"], i, d) in ("None", "Nothing", "No motor", "No boosters")
            c.create_polygon(top + low, fill="#CFC8B6" if empty else s.colour, outline=LINE, width=1)
            mid, name = (x0 + x1) / 2, EDGE + slot * (i + 0.5)
            c.create_line(mid, cy + size(mid), mid, 66, name, 76, fill=MARK if on else "#A89F8A", width=2 if on else 1)
            c.create_text(name, 77, anchor="n", text=s.name, fill=MARK if on else INK, font=(self.app.base[0], 10 if slot > 88 else 8, "bold"), width=slot + 4, justify="center")
            if slot > 88 or on:
                c.create_text(name, 96, anchor="n", text=self.short(builder.name_of(d["kind"], i, d), slot), fill=SOFT, font=(self.app.base[0], 9))
        x0, x1 = places[self.at]
        mid = (x0 + x1) / 2
        c.create_rectangle(x0, cy - half - 4, x1, cy + half + 4, outline=MARK, width=2)
        c.create_polygon(mid - 6, 1, mid + 6, 1, mid, 10, fill=MARK, outline="")
        if b.marker:
            x = places[b.marker[0]][1]
            c.create_line(x, cy - half - 2, x, cy + half + 2, fill="white", width=3)
            c.create_line(x, cy - half - 2, x, cy + half + 2, fill=INK, width=1)
            for s in (-1, 1):
                c.create_polygon(x - 9, cy + s * (half + 13), x + 9, cy + s * (half + 13), x, cy + s * (half + 1), fill="#D9852F", outline=LINE)

    def short(self, text, slot):
        most = max(4, int(slot / 6.6))
        return text if len(text) <= most else text[:most - 1].rstrip(" ,") + "…"

    def on_marker(self, e):
        return bool(self.kind and self.kind.marker and e.y < 70 and abs(e.x - self.places()[self.kind.marker[0]][1]) < 9)

    def press(self, e):
        self.holding = self.on_marker(e)
        if self.holding or not self.kind:
            return
        places, w = self.places(), self.strip.winfo_width()
        if e.y > 70:  # the names underneath
            i = int((e.x - EDGE) / ((w - 2 * EDGE) / len(places)))
        else:
            i = next((i for i, (a, b) in enumerate(places) if a <= e.x <= b), 0 if e.x < w / 2 else len(places) - 1)
        self.pick(max(0, min(len(places) - 1, i)))

    def pull(self, e):
        if self.holding:
            self.set(builder.drag(self.app.d, (e.x - EDGE) / max(1, self.strip.winfo_width() - 2 * EDGE)))

    def let_go(self, _):
        if self.holding:
            self.holding = False
            self.fill()

    def pick(self, i):
        self.picked[self.app.d["kind"]] = i
        self.app.go_to_tab(TITLE)
        self.fill()
        self.draw()

    def set(self, new):
        self.app.d.update(new)
        self.draw()
        self.app.later()

    # the tab --------------------------------------------------------------
    def fill(self, page=None):
        """Lists what can go in the section, and the controls for what's in it."""
        app, d = self.app, self.app.d
        self.page = page or self.page
        page = self.page
        for w in page.winfo_children():
            w.destroy()
        s, kind = self.kind.parts[self.at], d["kind"]
        head = ttk.Frame(page)
        head.pack(fill="x")
        n = len(self.kind.parts)
        ttk.Button(head, text="<", width=2, style="Bar.TButton", command=lambda: self.pick((self.at - 1) % n)).pack(side="left")
        ttk.Button(head, text=">", width=2, style="Bar.TButton", command=lambda: self.pick((self.at + 1) % n)).pack(side="left", padx=(4, 10))
        tk.Label(head, text=s.name, bg=PANEL, fg=INK, font=(app.base[0], 14, "bold")).pack(side="left")
        ttk.Label(page, text=s.about, foreground=SOFT, wraplength=430).pack(fill="x", pady=(6, 8))
        self.rows = []
        for j, (label, note, new) in enumerate(s.options):
            box = tk.Frame(page, bg="white", padx=8, pady=3, highlightthickness=2, cursor="hand2")
            box.pack(fill="x", pady=1)
            bits = [tk.Label(box, text=label, bg="white", fg=INK, anchor="w", font=(app.base[0], 11, "bold")), tk.Label(box, text=note, bg="white", fg=SOFT, anchor="w", justify="left", wraplength=410, font=(app.base[0], 10)),
                    tk.Label(box, bg="white", fg="#1F4E79", anchor="w", font=(app.base[0], 9))]
            for w in bits[:2]:
                w.pack(fill="x")
            for w in (box, *bits):
                w.bind("<Button-1>", lambda e, new=new: self.choose(new))
            self.rows.append((box, bits, new))
        table = {row[0]: row for rows in CONTROLS[kind].values() for row in rows}
        if s.tune:
            self.triangle(page, "Steady" if kind == "Rocket launcher" else "Turning")
        for key in builder.rows(s, d):
            app.control(page, *table[key])
        ours = [row for t in self.kind.tabs for row in CONTROLS[kind][t]]
        app.tab_saver(page, TITLE, ours, self.kind.tabs)
        app.wheel(page)
        self.compare()

    def choose(self, new):
        self.app.d.update(new)
        self.app.r = calculate(self.app.d)
        self.fill()
        self.draw()
        self.app.later()

    def compare(self):
        """Marks what's fitted, and says what each of the others would change."""
        d, now = self.app.d, builder.current(self.app.d["kind"], self.at, self.app.d)
        for j, (box, bits, new) in enumerate(self.rows):
            on = j == now
            box.config(highlightbackground=MARK if on else "#D8CFB8")
            text = "Fitted" if on else builder.change(d, self.app.r, new, calculate)
            bits[2].config(text=text, fg=MARK if on else "#1F4E79")
            if text and not bits[2].winfo_manager():
                bits[2].pack(fill="x")
            elif not text and bits[2].winfo_manager():
                bits[2].pack_forget()

    def refresh(self):
        if self.kind and self.page and self.page.winfo_exists():
            self.draw()
            if not self.holding:
                self.compare()

    def triangle(self, page, third):
        """Three corners and a dot: the closer to a corner, the more the engine is set up for it."""
        d = self.app.d
        c = tk.Canvas(page, height=176, width=300, bg=PANEL, highlightthickness=0, cursor="crosshair")
        c.pack(anchor="center", pady=(8, 2))
        top, left, right = (150, 24), (60, 150), (240, 150)
        c.create_polygon(top, left, right, fill="white", outline=LINE, width=2)
        for a in (top, left, right):
            c.create_line(150, 108, *a, fill="#D8CFB8")
        c.create_text(150, 10, text="Speed", fill=INK, font=(self.app.base[0], 10, "bold"))
        c.create_text(60, 164, text="Range", fill=INK, font=(self.app.base[0], 10, "bold"))
        c.create_text(240, 164, text=third, fill=INK, font=(self.app.base[0], 10, "bold"))

        def dot():
            a, b = (d["swift"] + 33) / 100, (d["agile"] + 33) / 100
            r = max(0, 1 - a - b)
            x, y = (a * top[i] + b * right[i] + r * left[i] for i in (0, 1))
            c.delete("dot")
            c.create_oval(x - 7, y - 7, x + 7, y + 7, fill=MARK, outline=LINE, width=2, tags="dot")

        def move(e):
            a = (left[1] - e.y) / (left[1] - top[1])
            b = (e.x - left[0] - a * (top[0] - left[0])) / (right[0] - left[0])
            a, b = max(0, min(1, a)), max(0, b)
            if a + b > 1:
                b = max(0, b - (a + b - 1) / 2) if b > a else b
                a = min(a, 1 - min(1, b))
                b = min(b, 1 - a)
            self.set({"swift": round(a * 100) - 33, "agile": min(round(b * 100) - 33, 34 - (round(a * 100) - 33))})
            dot()

        def reset(_=None):
            self.set({"swift": 0, "agile": 0})
            dot()

        c.bind("<Button-1>", move)
        c.bind("<B1-Motion>", move)
        c.bind("<Double-Button-1>", reset)
        dot()
        ttk.Button(page, text="Even mix", command=reset).pack(anchor="center", pady=(0, 4))
