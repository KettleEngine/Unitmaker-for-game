"""The Share window: a picture card for Discord, a code to paste, and a way to load a friend's."""
import re
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import share
from chooser import show_sent
from kinds import calculate

PANEL, SOFT, GOOD = "#F8F4E9", "#5A5344", "#3E6B2F"


class ShareMenu(tk.Toplevel):
    def __init__(self, app):
        super().__init__(app)
        self.app, self.d = app, dict(app.d)
        self.title(f"Share {self.d['name']}")
        self.configure(bg=PANEL)
        self.transient(app)
        self.resizable(False, False)
        r = calculate(self.d)
        numbers = app.numbers(self.d, r)
        self.config(cursor="watch")
        side = ttk.Frame(self, padding=14)
        side.pack(side="right", fill="y")
        self.face = tk.Label(self, bg=PANEL, text="Drawing the card...", fg=SOFT, width=70, height=26)
        self.face.pack(side="left", padx=(14, 0), pady=14)
        button = lambda text, cmd: ttk.Button(side, text=text, width=30, command=cmd).pack(fill="x", pady=2)
        note = lambda text: ttk.Label(side, text=text, wraplength=290, foreground=SOFT).pack(anchor="w", pady=(0, 12))
        button("Copy the card", self.copy_card)
        note("Then press Ctrl+V in Discord. Friends download it and press Open in Ship Maker.")
        button("Save the card as...", self.save_card)
        note("Saves the PNG somewhere you choose, so you can drag it into a chat.")
        button("Copy as a code", self.copy_code)
        note("A block of text with the whole design in it. Quicker, but with no picture, and no nation or flag.")
        button("Load a code I've copied", self.load_code)
        note("Copy a friend's code first, then press this.")
        button("Drawing and lore sheet...", lambda: app.export(self))
        note("A large SVG drawing and a text file, like the old Export button.")
        self.said = tk.Label(side, bg=PANEL, fg=GOOD, wraplength=290, justify="left", anchor="w")
        self.said.pack(fill="x", pady=(4, 0))
        self.update()
        self.png = share.card(self.d, r, numbers, r["type"])
        self.small = tk.PhotoImage(master=self, data=share.picture(self.d, r, numbers, r["type"], 0.6).png(), format="png")
        self.face.config(image=self.small, text="", width=0, height=0)
        self.config(cursor="")

    def file(self):
        name = re.sub(r"[^\w \-]", "", self.d["name"]).strip() or self.d["kind"]
        return f"{self.d['kind']} - {name}.png"

    def copy_card(self):
        show_sent(self.said, self.png, self.file()[:-4])

    def save_card(self):
        p = filedialog.asksaveasfilename(parent=self, initialfile=self.file(), defaultextension=".png", filetypes=[("Picture card", "*.png")])
        if p:
            try:
                with open(p, "wb") as f:
                    f.write(self.png)
                self.said.config(text="Saved.")
            except OSError as e:
                messagebox.showerror("Can't save the card", str(e), parent=self)

    def copy_code(self):
        text = share.code(self.d)
        if len(text) > share.MOST:
            messagebox.showinfo("Too long", "This design carries too many designs of its own to fit in one Discord message. Send the card instead.", parent=self)
            return
        self.clipboard_clear()
        self.clipboard_append(f"**{self.d['name']}** ({self.d['kind']}, {self.d['nation']})\n```\n{text}\n```")
        self.said.config(text="Copied. Press Ctrl+V in Discord.")

    def load_code(self):
        if self.app.paste_code(self):
            self.destroy()
