"""Sharing designs: a reference card (a PNG with the design hidden inside), a short code to paste into a chat, and reading both back."""
import base64
import io
import json
import re
import subprocess
import sys
import zlib
from pathlib import Path
from xml.etree.ElementTree import ParseError

import industry
import munitions
import nations
import raster
import research
from kinds import KINDS, NATIONS, PREFIXED, bounds, corner_flag, layout

CARDS = Path(__file__).resolve().parent / "cards"
PAPER, SHEET, CELL, INK, SOFT, LINE = "#EFE7D3", "#F8F4E9", "#E6DDC6", "#1B1B1B", "#5A5344", "#C9BFA6"
GOOD, BAD = "#3E6B2F", "#A32D2D"
MARK, CODE = b"NODSHIP1", "NOD1-"
MOST = 1900  # letters in a code. Discord allows 2,000 in one message
TOP = 4_000_000  # no real design is anywhere near this many bytes
WIDE = 1200


# --- packing and unpacking ---------------------------------------------------------------------------------------
def squash(raw):
    return zlib.compress(json.dumps(raw, separators=(",", ":"), ensure_ascii=False).encode("utf-8"), 9)


def unsquash(data):
    try:
        z = zlib.decompressobj()
        text = z.decompress(data, TOP)
        if not z.eof:
            raise ValueError
        raw = json.loads(text.decode("utf-8"))
    except (zlib.error, ValueError, RecursionError):
        raise ValueError("That design is damaged or incomplete. Try copying or downloading it again.") from None
    return check(raw)


def check(raw):
    if not isinstance(raw, dict) or str(raw.get("kind")) not in (*KINDS, "Force", "Doctrine"):
        raise ValueError("That isn't a Ship Maker design.")
    return raw


def home(d):
    """The design's nation with its flags, so a friend who doesn't have it can add it."""
    n = NATIONS[d["nation"]]
    art = {}
    for key, name in n["flags"].items():
        try:
            art[key] = (nations.HERE / "flags" / name).read_text(encoding="utf-8")
        except (OSError, ValueError):
            continue
    return dict(n, name=d["nation"], flags=art)


def code(d):
    """The whole design as one line of text."""
    d = {k: v for k, v in d.items() if k != "versions"}  # the history only travels in cards and files
    return CODE + base64.urlsafe_b64encode(squash(munitions.pack(d))).decode("ascii")


def read_code(text):
    m = re.search(CODE + r"([A-Za-z0-9_\-=]+)", text or "")
    if not m:
        raise ValueError("There's no design code on your clipboard. Copy the whole code, starting with NOD1, then try again.")
    body = m.group(1).rstrip("=")
    try:
        return unsquash(base64.urlsafe_b64decode(body + "=" * (-len(body) % 4)))
    except ValueError as e:
        raise ValueError(str(e) if "design" in str(e) else "That code is incomplete. Copy all of it and try again.") from None


def read_picture(data):
    if data[:4] == b"RIFF" or data[:3] == b"\xff\xd8\xff":
        raise ValueError("That's a converted copy of the card, so the design is gone from it. In Discord, open the card and download the original file, then open that.")
    source = raster.hidden_bytes(data)
    take = lambda n: bytes(b for _, b in zip(range(n), source))  # range first, or a byte goes missing
    lost = "There's no design in that picture. If it's a Ship Maker card, it may be a screenshot or a shrunken copy. Download the original file from Discord instead."
    if take(len(MARK)) != MARK:
        raise ValueError(lost)
    size, sums = int.from_bytes(take(4), "big"), int.from_bytes(take(4), "big")
    body = take(size) if size < TOP else b""
    if not size or zlib.crc32(body) != sums:
        raise ValueError("That card is damaged. Try downloading it again.")
    return unsquash(body)


def read_file(path):
    """A design from a card or a saved file, not yet checked value by value."""
    data = Path(path).read_bytes()
    if data[:1] in (b"\x89", b"\xff") or data[:4] == b"RIFF":
        return read_picture(data)
    try:
        return check(json.loads(data.decode("utf-8-sig")))
    except (UnicodeDecodeError, json.JSONDecodeError, RecursionError):
        raise ValueError("That isn't a Ship Maker card or design file.") from None


# --- nations that arrive with a design ---------------------------------------------------------------------------
def stranger(raw):
    """The name of the design's nation, if you don't have it but it came along and can be added."""
    n = raw.get("home")
    name = " ".join(str(raw.get("nation", "")).split())
    return name if isinstance(n, dict) and name and len(name) <= 40 and name.casefold() not in (x.casefold() for x in NATIONS) else None


def settle(raw):
    """Adds that nation to yours, checking everything about it."""
    from nations_menu import flag_svg
    name, n = stranger(raw), raw["home"]
    tone = lambda c, spare: c.upper() if isinstance(c, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", c) else spare
    words = lambda v, spare: [" ".join(w.split())[:40] for w in v if isinstance(w, str) and w.strip()][:200] or spare if isinstance(v, list) else spare
    entry = {k: tone(n.get(k), v) for k, v in nations.PLAIN.items() if isinstance(v, str) and v.startswith("#")}
    badge = n.get("roundel") if isinstance(n.get("roundel"), list) and len(n["roundel"]) == 3 else nations.PLAIN["roundel"]
    entry.update(prefix="".join(str(n.get("prefix", "")).split())[:8], roundel=[tone(c, s) for c, s in zip(badge, nations.PLAIN["roundel"])], first=words(n.get("first"), ["New"]), second=words(n.get("second"), [name]), flags={})
    folder = nations.HERE / "flags"
    folder.mkdir(exist_ok=True)
    slug = re.sub(r"[^a-z0-9]+", "_", name.casefold().replace("ß", "ss")).strip("_") or "nation"
    done = {}
    for key, svg in (n.get("flags") if isinstance(n.get("flags"), dict) else {}).items():
        if key not in ("main", *nations.SERVICES) or not isinstance(svg, str):
            continue
        if svg not in done:
            try:
                art = nations.parse_flag(io.StringIO(svg))
            except (ValueError, KeyError, IndexError, TypeError, ZeroDivisionError, RecursionError, ParseError):
                continue
            base, i = slug if not done else f"{slug}_{key}", 1
            f = f"{base}.svg"
            while (folder / f).exists():
                i += 1
                f = f"{base}_{i}.svg"
            (folder / f).write_text(flag_svg(art), encoding="utf-8")  # redrawn from scratch, never copied as it came
            done[svg] = f
        entry["flags"][key] = done[svg]
    NATIONS[name] = entry
    try:
        nations.save_nations()
    except OSError:
        del NATIONS[name]
        raise
    raw["nation"] = name
    return name


# --- the card ----------------------------------------------------------------------------------------------------
def facts(d, r):
    """The extra lines under the numbers: [(label, text)]."""
    out = []
    for text in (line.replace(" 1,000,000 km", " unlimited") for line in KINDS[d["kind"]].card(d, r)):
        m = re.match(r"\*\*(.+?):\*\*\s*(.*)", text)
        if m:
            parts = [t for t in re.sub(r"\*+", "", m.group(2)).strip().rstrip(".").split(", ") if not re.match(r"0 (?!mm)", t)]  # no need to list what she doesn't have
            if parts:
                out.append((m.group(1), ", ".join(parts)))
    out.append(("Worker sheet", industry.sentence(d, r)[:-1]))
    if r["needs"]:
        shown = r["needs"][:4]
        out.append(("Needs research", ", ".join(shown) + (f" and {len(r['needs']) - 4} more" if len(r["needs"]) > 4 else "") + f". Earliest year {research.earliest(r['needs'])}"))
    if r["bad"]:
        out.append(("Doesn't work yet", r["bad"][0]))
    return out


def hide(p, raw):
    """Hides a design (or a whole force) in the pixels, with its nation if there's room."""
    body = squash(dict(raw, home=home(raw)))
    if len(body) + 40 > p.w * p.h // 8:
        body = squash({k: v for k, v in dict(raw, home=home(raw)).items() if k != "versions"})
    if len(body) + 40 > p.w * p.h // 8:  # a flag made from a photo can be huge, so leave the nation behind
        body = squash({k: v for k, v in raw.items() if k != "versions"})
    if len(body) + 40 > p.w * p.h // 8:
        raise ValueError("There's too much in this to fit in one picture.")
    p.hide(MARK + len(body).to_bytes(4, "big") + zlib.crc32(body).to_bytes(4, "big") + body)


def boxes(p, numbers, left, y, room, scale=1.0):
    """The grid of labelled numbers, four across."""
    S = lambda v: round(v * scale)
    cell, gap = S(84), S(8)
    box = (room - 3 * gap) / 4
    for i, (label, value) in enumerate(numbers):
        x0 = left + round(i % 4 * (box + gap))
        y0 = y + i // 4 * (cell + gap)
        p.rect(x0, y0, x0 + int(box), y0 + cell, CELL)
        tight = box - S(24)
        p.text(x0 + S(12), y0 + S(29), raster.shorten(label, tight, 19 * scale), 19 * scale, SOFT)
        big = 30 * scale
        while big > 19 * scale and raster.text_width(value, big, "bold") > tight:
            big -= scale
        p.text(x0 + S(12), y0 + S(67), raster.shorten(value, tight, big, "bold"), big, INK, "bold")


def picture(d, r, numbers, kind_name, scale=1.0):
    """Draws the card. numbers are the twelve boxes, as [(label, value)]."""
    S = lambda v: round(v * scale)
    W, pad = S(WIDE), S(32)
    room = W - 2 * pad
    lines = []
    size = 21 * scale
    for label, text in facts(d, r):
        start = raster.text_width(label + "  ", size, "bold")
        # the first line starts after the label, the rest use the whole width
        words, first = text.split(), ""
        while words and raster.text_width(f"{first} {words[0]}".strip(), size) <= room - start:
            first = f"{first} {words.pop(0)}".strip()
        lines.append((label, first, start))
        lines += [(None, t, 0) for t in (raster.wrap(" ".join(words), room, size) if words else [])]
    head, art, cell, gap, step = S(118), S(370), S(84), S(8), S(31)
    H = head + art + S(18) + 3 * (cell + gap) + S(14) + step * len(lines) + S(62)
    p = raster.Picture(W, H, SHEET)
    # heading
    prefix = NATIONS[d["nation"]]["prefix"] if d["kind"] in PREFIXED else ""
    flags = corner_flag(d, W, S(150))
    b = bounds(flags)
    fit = min(1, S(92) / (b[3] - b[1]))
    wide = (b[2] - b[0]) * fit
    title = f"{prefix} {d['name']}".strip()
    big = 50 * scale
    while big > 30 * scale and raster.text_width(title, big, "serif") > room - wide - S(24):
        big -= 2 * scale
    p.text(pad, S(66), raster.shorten(title, room - wide - S(24), big, "serif"), big, INK, "serif")
    p.text(pad, S(102), raster.shorten(f"{kind_name}, {d['nation']}", room - wide - S(24), 26 * scale), 26 * scale, SOFT)
    p.shapes(flags, W - pad - b[2] * fit, S(14) + b[3] * fit, fit, scale)
    # drawing
    p.rect(0, head, W, head + art, PAPER)
    for tx, ty, k, shapes, water in layout(d, r, W, art):
        if water:
            y = round(head + ty)
            p.rect(0, y, W, y + max(1, S(2)), "#4F86A6")
        p.shapes(shapes, tx, head + ty, k, 1.2 * scale)
    p.rect(0, head, W, head + S(2), LINE)
    p.rect(0, head + art - S(2), W, head + art, LINE)
    y = head + art + S(18)
    boxes(p, numbers, pad, y, room, scale)
    # the details
    y += 3 * (cell + gap) + S(14) + S(18)
    for label, text, start in lines:
        if label:
            p.text(pad, y, label, size, BAD if label.startswith("Doesn't") else INK, "bold")
        p.text(pad + start, y, text, size, INK)
        y += step
    p.rect(0, H - S(44), W, H, "#35444F")
    p.text(pad, H - S(15), "Ship Maker card. Download it, then press Open in Ship Maker to load this design.", 19 * scale, "#F3E6C8")
    return p


def card(d, r, numbers, kind_name):
    """The finished PNG, with the design and its nation hidden inside."""
    p = picture(d, r, numbers, kind_name)
    hide(p, munitions.pack(d))
    return p.png()


def copy_file(path):
    """Puts a file on the Windows clipboard, so Ctrl+V in Discord uploads it. False if that isn't possible here."""
    if sys.platform != "win32":
        return False
    name = str(path).replace("'", "''")
    try:
        done = subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-STA", "-Command", f"Set-Clipboard -LiteralPath '{name}' -ErrorAction Stop"], capture_output=True, timeout=20, creationflags=0x08000000)
        return done.returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def deliver(png, name):
    """Saves a picture in the cards folder and copies it. Returns what to tell the person."""
    try:
        CARDS.mkdir(exist_ok=True)
        stem = re.sub(r"[^\w \-]", "", name).strip() or "card"
        p = CARDS / f"{stem}.png"
        p.write_bytes(png)
    except OSError as e:
        return f"I couldn't save the picture: {e}"
    if copy_file(p):
        return "Copied. Press Ctrl+V in Discord."
    return f"I couldn't copy it, but it's saved. Drag {p.name} into Discord from the cards folder."
