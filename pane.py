"""Menus, questions and drop-down lists that open inside the main window.

Discord and other programs can show just one window on a stream, so anything in a window of its own would be missing from it.
Only the computer's own file and colour windows are still separate.
"""
import tkinter as tk
from tkinter import messagebox, simpledialog, ttk

PANEL, INK, BAR, EDGE = "#F8F4E9", "#1B1B1B", "#1F4E79", "#8A8371"
WIDE = 800  # menus at least this wide fill the whole window


class Pane(tk.Frame):
    """Stands in for a tk.Toplevel. It draws itself over the window it belongs to, with a title and a button to close it."""

    def __init__(self, parent):
        self.p_top, self.p_kids, self.p_keys, self.p_shut, self.p_before, self.p_gone = parent.winfo_toplevel(), [], {}, self.destroy, None, False
        self.p_box = tk.Frame(self.p_top, bg=EDGE, padx=2, pady=2)
        bar = tk.Frame(self.p_box, bg=BAR)
        bar.pack(fill="x")
        self.p_label = tk.Label(bar, bg=BAR, fg="white", padx=12, pady=5)
        self.p_label.pack(side="left")
        self.p_back = ttk.Button(bar, text="Close", style="Bar.TButton", command=lambda: self.p_shut())
        self.p_back.pack(side="right", padx=4, pady=3)
        super().__init__(self.p_box, bg=PANEL)
        self.pack(fill="both", expand=True)
        over = parent
        while over is not None and not isinstance(over, Pane):
            over = over.master
        if over:
            over.p_kids.append(self)  # goes when the menu it came from goes
        self.p_box.place(relx=0.5, rely=0.5, anchor="center")
        self.p_box.lift()
        self.focus_set()
        self.after(20, self.make_room)
        self.p_box.bind("<Configure>", lambda e: self.after_idle(self.make_room))

    def make_room(self):
        """Grows the main window if a menu needs more space than it has."""
        if self.p_gone or self.p_top.state() == "zoomed":
            return
        have, need = (self.p_top.winfo_width(), self.p_top.winfo_height()), (self.p_box.winfo_reqwidth(), self.p_box.winfo_reqheight())
        if have[0] > 1 and (need[0] > have[0] or need[1] > have[1]):
            self.p_top.geometry(f"{max(have[0], need[0])}x{max(have[1], need[1])}")

    # what a window of its own would understand
    def title(self, text):
        self.p_label.config(text=text)

    def geometry(self, size):
        if size[:1] in "+-":
            return
        w, h = (int(v) for v in size.split("+")[0].split("x"))
        if w >= WIDE:
            self.p_box.place(relx=0, rely=0, anchor="nw", relwidth=1, relheight=1)
        else:
            self.p_box.place(width=w, height=h)

    def protocol(self, _, command):
        self.p_shut = command

    def transient(self, _):
        pass

    def minsize(self, *_):
        pass

    def resizable(self, *_):
        pass

    def lift(self):
        self.p_box.lift()
        self.focus_set()

    def bind(self, event=None, command=None, add=None):
        """Return and Escape count anywhere in the menu, like in a window."""
        if event not in ("<Return>", "<Escape>"):
            return super().bind(event, command, add)
        self.p_keys[event] = command

    def grab_set(self):
        self.p_before = holder(self.p_top)
        self.p_box.grab_set()

    def destroy(self):
        if self.p_gone:
            return super().destroy()
        self.p_gone = True
        for w in self.p_kids:
            if not w.p_gone:
                w.destroy()
        give_back(self.p_before)
        self.p_box.destroy()


def holder(top):
    """The widget that has the mouse and keyboard to itself, if any."""
    try:
        return top.grab_current()
    except KeyError:  # one of tkinter's own
        return None


def give_back(before):
    try:
        if before is not None and before.winfo_exists():
            before.grab_set()
    except tk.TclError:  # the program is closing
        pass


def key(event, e):
    w = e.widget
    while w is not None and not isinstance(w, str):
        if isinstance(w, Pane) and event in w.p_keys:
            return None if w.p_gone else w.p_keys[event](e)
        w = w.master


# --- questions -----------------------------------------------------------------------------------------------------
REAL = {n: getattr(messagebox, n) for n in ("showinfo", "showwarning", "showerror", "askyesno")}


def question(title, text, parent, buttons, entry=False):
    """Waits for an answer: the value of the button pressed, or None."""
    parent = parent or tk._get_default_root()
    w, got, v = Pane(parent), [], tk.StringVar()
    w.title(title)
    w.configure(padx=18, pady=14)
    w.p_back.pack_forget()
    tk.Label(w, bg=PANEL, fg=INK, text=text, justify="left", wraplength=460).pack(anchor="w")
    if entry:
        e = ttk.Entry(w, textvariable=v, width=36)
        e.pack(anchor="w", fill="x", pady=(8, 0))

    def press(value):
        got.append(v.get() if entry and value else value)
        w.destroy()

    row = ttk.Frame(w)
    row.pack(fill="x", pady=(14, 0))
    made = [ttk.Button(row, text=t, command=lambda x=x: press(x)) for t, x in buttons]
    for b in made:
        b.pack(side="right", padx=(6, 0))
    w.bind("<Return>", lambda e: press(buttons[made.index(e.widget)][1] if e.widget in made else buttons[0][1]))
    w.bind("<Escape>", lambda e: press(buttons[-1][1]))
    w.grab_set()
    (e if entry else made[0]).focus_set()
    parent.wait_window(w)
    return got[0] if got else None


def ask(name, buttons):
    def show(title, text, parent=None):
        now = getattr(messagebox, name)
        if now is not REAL[name]:  # the updater silences these while it tries a new version out
            return now(title, text, parent=parent)
        return question(title, text, parent, buttons)
    return show


showinfo, showwarning, showerror = (ask(n, [("OK", True)]) for n in ("showinfo", "showwarning", "showerror"))
askyesno = ask("askyesno", [("Yes", True), ("No", False)])
REAL_STRING = simpledialog.askstring


def askstring(title, prompt, parent=None):
    if simpledialog.askstring is not REAL_STRING:
        return simpledialog.askstring(title, prompt, parent=parent)
    return question(title, prompt, parent, [("OK", True), ("Cancel", None)], entry=True)


# --- drop-down lists -----------------------------------------------------------------------------------------------
def choices(near, values, done, rows=12, at=None):
    """A list just under a widget, or above it if there's no room. done gets the number of the line picked."""
    top = near.winfo_toplevel()
    before, moved = holder(top), []
    box = tk.Frame(top, bg=EDGE, padx=1, pady=1)
    x, y, tall = near.winfo_rootx() - top.winfo_rootx(), near.winfo_rooty() - top.winfo_rooty(), near.winfo_height()
    lst = tk.Listbox(box, bg="white", fg=INK, selectbackground=BAR, selectforeground="white", activestyle="none", exportselection=False, highlightthickness=0, borderwidth=0)
    lst.insert("end", *values)
    lst.update_idletasks()
    each = max(12, (lst.winfo_reqheight() - 2) / int(lst.cget("height")))
    under, over = top.winfo_height() - y - tall - 6, y - 6
    up = under < min(len(values), rows) * each and over > under
    lst.config(height=max(1, int(min(len(values), rows, (over if up else under) // each))))
    if int(lst.cget("height")) < len(values):
        bar = ttk.Scrollbar(box, command=lst.yview)
        bar.pack(side="right", fill="y")
        lst.config(yscrollcommand=bar.set)
    lst.pack(side="left", fill="both", expand=True)
    box.place(x=x, y=y if up else y + tall, anchor="sw" if up else "nw", width=near.winfo_width())
    box.lift()

    def mark(i):
        lst.selection_clear(0, "end")
        lst.selection_set(i)
        lst.activate(i)
        lst.see(i)

    def close(pick=None):
        if box.winfo_exists():
            box.grab_release()
            box.destroy()
            give_back(before)
            if near.winfo_exists():
                near.focus_set()
                if pick is not None:
                    done(pick)
        return "break"

    def inside(e, w):
        return 0 <= e.x_root - w.winfo_rootx() < w.winfo_width() and 0 <= e.y_root - w.winfo_rooty() < w.winfo_height()

    def move(e):
        if inside(e, lst):
            moved.append(1)
            mark(lst.nearest(e.y_root - lst.winfo_rooty()))
        return "break"

    def press(e):
        if not inside(e, box):
            return close()
        return move(e)

    def release(e):
        if moved and inside(e, lst):
            return close(lst.nearest(e.y_root - lst.winfo_rooty()))

    def step(by):
        now = lst.curselection()
        mark(max(0, min(len(values) - 1, (now[0] if now else -1) + by)))
        return "break"

    lst.bind("<Motion>", move)
    lst.bind("<B1-Motion>", move)
    lst.bind("<Button-1>", press)
    box.bind("<Button>", press)
    lst.bind("<ButtonRelease-1>", release)
    for k, by in (("<Up>", -1), ("<Down>", 1), ("<Prior>", -8), ("<Next>", 8)):
        lst.bind(k, lambda e, by=by: step(by))
    lst.bind("<Return>", lambda e: close(lst.curselection()[0]) if lst.curselection() else close())
    lst.bind("<Escape>", lambda e: close())
    lst.bind("<Tab>", lambda e: close())
    if at is not None and 0 <= at < len(values):
        mark(at)
    box.grab_set()
    lst.focus_set()
    return lst


def install(root):
    """Makes every drop-down list in the program open inside its window, and lets the menus hear Return and Escape."""
    for event in ("<Return>", "<Escape>"):
        root.bind_all(event, lambda e, event=event: key(event, e), add="+")

    def post(path):
        cb = root.nametowidget(path)
        if cb.instate(["disabled"]):
            return
        if cb.cget("postcommand"):
            root.tk.eval(str(cb.cget("postcommand")))
        values = root.tk.splitlist(cb.cget("values"))

        def done(i):
            cb.current(i)
            cb.event_generate("<<ComboboxSelected>>")

        if values:
            choices(cb, values, done, int(str(cb.cget("height"))), cb.current())

    root.tk.eval("proc ::ttk::combobox::Post {cb} {%s $cb}" % root.register(post))
