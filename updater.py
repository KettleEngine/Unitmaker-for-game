"""Keeps Ship Maker up to date. Each time the program starts, this looks at the GitHub page below, and if something has
changed there it downloads it, tries it out in a spare folder, and only then puts it in place.

Your own things are never overwritten: designs, forces, cards, saved tabs, nations, flags, research and industry.
The program files it replaces are kept in "previous version". A folder that git looks after is never changed.
"""
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
import zipfile
from pathlib import Path

OWNER, REPO, BRANCH = "KettleEngine", "Unitmaker-for-game", "main"
LATEST = f"https://github.com/{OWNER}/{REPO}.git/info/refs?service=git-upload-pack"  # what git itself asks, so there is no limit on how often
DOWNLOAD = f"https://codeload.github.com/{OWNER}/{REPO}/zip/"

HERE = Path(__file__).resolve().parent
NOTE = HERE / "update.json"  # which version this is, and what its files looked like when they were put here
OLD = HERE / "previous version"
YOURS = ("nations.json", "nations.backup.json", "research.json", "economy.json")
YOUR_FOLDERS = ("designs", "forces", "cards", "parts", "flags")
SKIP = ("__pycache__", ".git", ".github", ".vscode", "previous version")
NEEDED = ("ship_maker.py", "updater.py")
BIGGEST = 80_000_000  # bytes
TRIED = "SHIP_MAKER_STARTED"  # set when the new version is started, so it doesn't look again

status = ""  # a few words for the title of the window
TEST = """
import sys
sys.path.insert(0, sys.argv[1])
from tkinter import messagebox
for quiet in ("showinfo", "showwarning", "showerror"):
    setattr(messagebox, quiet, lambda *a, **k: None)
import ship_maker
app = ship_maker.App()
app.withdraw()
app.update_idletasks()
app.destroy()
"""


class Problem(Exception):
    """Something worth telling the person about."""


# --- asking GitHub -----------------------------------------------------------------------------------------------
def fetch(url, wait, stop=lambda: False):
    ask = urllib.request.Request(url, headers={"User-Agent": "ship-maker-updater"})
    out = bytearray()
    with urllib.request.urlopen(ask, timeout=wait) as page:
        while True:
            piece = page.read(65536)
            if not piece:
                return bytes(out)
            out += piece
            if stop():
                raise InterruptedError
            if len(out) > BIGGEST:
                raise Problem("the download is far too big")


def newest():
    """The id of the newest version on GitHub."""
    m = re.search(rb"([0-9a-f]{40}) refs/heads/" + BRANCH.encode() + rb"\s", fetch(LATEST, 4))
    if not m:
        raise ValueError("no such branch")
    return m.group(1).decode()


def unpack(data):
    """(the files by name, the day it was made) from GitHub's zip. Everything in it sits in one folder."""
    files, day = {}, ""
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            if sum(i.file_size for i in z.infolist()) > BIGGEST:
                raise Problem("the download is far too big")
            for i in z.infolist():
                name = i.filename.partition("/")[2]
                steps = name.split("/")
                if i.is_dir() or not name or steps[0] in SKIP or "__pycache__" in steps:
                    continue
                if any(s in ("", ".", "..") for s in steps) or re.search(r'[\\:*?"<>|\x00-\x1f]', name):
                    raise Problem("the download has a file with a strange name")
                files[name] = z.read(i)
                day = day or time.strftime("%d %b %Y", (*i.date_time, 0, 0, -1)).lstrip("0")
    except (zipfile.BadZipFile, EOFError, NotImplementedError, RuntimeError):
        raise Problem("the download is damaged") from None
    return files, day


# --- working out what to change ----------------------------------------------------------------------------------
def mark(data):
    """A fingerprint that doesn't care how the lines end, which differs between computers."""
    return hashlib.sha256(data if b"\0" in data else data.replace(b"\r\n", b"\n")).hexdigest()


def yours(name):
    return name in YOURS or name.split("/")[0] in YOUR_FOLDERS


def read_note():
    try:
        note = json.loads(NOTE.read_text(encoding="utf-8"))
        return note if isinstance(note, dict) else {}
    except (OSError, ValueError):
        return {}


def write_note(note):
    spare = NOTE.with_suffix(".new")
    spare.write_text(json.dumps(note, indent=1, ensure_ascii=False), encoding="utf-8")
    os.replace(spare, NOTE)


def add_nations(mine, theirs, seen):
    """Your nations, plus any new ones from GitHub. One you deleted stays deleted. None if there's nothing to add."""
    try:
        have, got = json.loads(mine), json.loads(theirs)
        new = {k: v for k, v in got.items() if k not in have and k not in seen}
        return json.dumps({**have, **new}, indent=2, ensure_ascii=False).encode("utf-8") if new else None
    except (ValueError, AttributeError, TypeError):
        return None


def plan(files, note):
    """What has to be written, leaving alone anything of yours that you have changed."""
    was, out = note.get("files", {}), {}
    for name, data in files.items():
        here = HERE / name
        now = here.read_bytes() if here.is_file() else None
        if now is not None and mark(now) == mark(data):
            continue
        if yours(name) and now is None and name in was:
            continue  # you deleted it
        if yours(name) and now is not None and mark(now) != was.get(name):
            data = add_nations(now, data, note.get("nations", [])) if name == "nations.json" else None
            if data is None:
                continue
        out[name] = data
    return out


def try_out(files):
    """Starts the new version in a spare folder, so a broken one never reaches you."""
    with tempfile.TemporaryDirectory(prefix="ship-maker-", ignore_cleanup_errors=True) if sys.version_info >= (3, 10) else tempfile.TemporaryDirectory(prefix="ship-maker-") as spare:
        put(Path(spare), files)
        hidden = {"creationflags": subprocess.CREATE_NO_WINDOW} if sys.platform == "win32" else {}
        try:
            r = subprocess.run([sys.executable, "-B", "-c", TEST, spare], cwd=spare, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=90, **hidden)
        except subprocess.TimeoutExpired:
            return "it took too long to start"
        if r.returncode:
            return (r.stderr.decode("utf-8", "replace").strip().splitlines() or ["it didn't start"])[-1]
    return ""


def put(folder, files):
    for name, data in files.items():
        p = folder / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)


def install(change):
    """Swaps the files in. If one can't be replaced, everything goes back to how it was."""
    spares, done = {n: (HERE / n).with_name((HERE / n).name + ".new") for n in change}, []
    before = {n: (HERE / n).read_bytes() for n in change if (HERE / n).is_file()}
    try:
        if before:
            shutil.rmtree(OLD, ignore_errors=True)
            put(OLD, before)
        for n, data in change.items():
            spares[n].parent.mkdir(parents=True, exist_ok=True)
            spares[n].write_bytes(data)
        for n in change:
            os.replace(spares[n], HERE / n)
            done.append(n)
    except OSError as e:
        for n in done:
            if n in before:
                (HERE / n).write_bytes(before[n])
            else:
                (HERE / n).unlink()
        for p in spares.values():
            if p.exists():
                p.unlink()
        raise Problem(f"the files couldn't be replaced ({e.strerror or e}). Is the folder read-only, or still inside a zip?") from None


# --- the whole job -----------------------------------------------------------------------------------------------
def known_to_git(sha):
    """Whether this git folder has already had that version, as its newest or as GitHub's."""
    logs = HERE / ".git" / "logs"
    return any(sha in p.read_text(encoding="utf-8", errors="replace") for p in logs.rglob("*") if p.is_file())


def update(say=lambda text: None, stop=lambda: False):
    """Brings this folder up to date. Returns True if the program changed and has to start again."""
    global status
    git, note = (HERE / ".git").exists(), read_note()
    day = note.get("day", "")
    status = f"version of {day}" if day else ""
    try:
        sha = newest()
    except Exception:  # no internet, or GitHub is having a bad day. Carry on with this version
        status = "working copy" if git else ", ".join(x for x in (status, "couldn't check for updates") if x)
        return False
    if git:
        try:
            status = "working copy, same as GitHub or newer" if known_to_git(sha) else "working copy, GitHub has changes to pull"
        except OSError:
            status = "working copy"
        return False
    if sha == note.get("version"):
        status = f"up to date, {status}" if day else "up to date"
        return False
    if sha == note.get("broken"):
        return False
    say("Getting the newest Ship Maker…")
    try:
        files, day = unpack(fetch(DOWNLOAD + sha, 20, stop))
    except OSError:
        raise Problem("the download stopped halfway") from None
    if any(n not in files for n in NEEDED):  # a version from before there were updates
        return False
    change = plan(files, note)
    if change:
        say("Checking that it works…")
        wrong = try_out(files)
        if wrong:
            write_note({**note, "broken": sha})  # wait for the next one instead of trying this again each time
            raise Problem(f"the new version doesn't start on this computer ({wrong})")
        if stop():
            return False
        say("Putting it in place…")
        install(change)
    try:
        names = list(json.loads(files["nations.json"]))
    except (KeyError, ValueError):
        names = []
    write_note({"version": sha, "day": day, "nations": sorted({*names, *note.get("nations", [])}), "files": {n: mark(d) for n, d in files.items()}})
    status = f"up to date, version of {day}"
    return any(not yours(n) for n in change)


def run():
    """Called before anything else. Shows a small window if it takes more than a moment."""
    if os.environ.pop(TRIED, None):
        global status
        status = f"just updated, version of {read_note().get('day', 'today')}"
        return
    try:
        import tkinter as tk
        from tkinter import messagebox, ttk
    except ImportError:
        return  # the program explains this itself
    root = tk.Tk()
    root.withdraw()
    root.title("Ship Maker")
    root.configure(bg="#F8F4E9")
    root.resizable(False, False)
    words = tk.StringVar(value="Looking for updates…")
    tk.Label(root, textvariable=words, bg="#F8F4E9", fg="#1B1B1B", width=36, pady=14, font=("Segoe UI" if sys.platform == "win32" else "DejaVu Sans", 11)).pack()
    bar = ttk.Progressbar(root, mode="indeterminate", length=300)
    bar.pack(padx=24, pady=(0, 20))
    bar.start(15)
    found = {"text": words.get(), "again": False, "trouble": "", "stop": False, "end": False}

    def work():
        try:
            found["again"] = update(lambda t: found.update(text=t), lambda: found["stop"])
        except InterruptedError:
            pass
        except Exception as e:  # an update must never stop the program from starting
            found["trouble"] = str(e) or type(e).__name__
        found["end"] = True

    def look(ticks=0):
        words.set(found["text"])
        if found["end"]:
            root.quit()
            return
        if ticks == 8:  # most checks are over before this, so there's no flicker
            root.update_idletasks()
            root.geometry(f"+{(root.winfo_screenwidth() - root.winfo_reqwidth()) // 2}+{(root.winfo_screenheight() - root.winfo_reqheight()) // 3}")
            root.deiconify()
        root.after(80, look, ticks + 1)

    def close():
        found.update(stop=True, text="Starting without updating…")

    root.protocol("WM_DELETE_WINDOW", close)
    threading.Thread(target=work, daemon=True).start()
    root.after(20, look)
    root.mainloop()
    bar.stop()
    root.withdraw()
    if found["trouble"]:
        messagebox.showwarning("Ship Maker", f"There's a new version, but it wasn't installed because {found['trouble'].rstrip('.')}.\n\nYou can carry on with the version you have.", parent=root)
    root.destroy()
    if found["again"]:
        sys.exit(subprocess.call([sys.executable, str(HERE / "ship_maker.py"), *sys.argv[1:]], env={**os.environ, TRIED: "1"}))
