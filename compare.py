"""Putting two designs next to each other: which number is better, and a picture of it for Discord."""
import re

import raster
import research
import share
from common import facts, price, stats, weight
from kinds import KINDS, bounds, calculate, layout

LOW = {"Landing speed", "Crash dive", "Tightest turn", "Time to set up", "Time to reload", "Salvo takes", "Usually lands within", "Time to prepare", "Grounds in", "Time to unload", "Danger behind it", "Kick",
       "Work to build", "Enchanting it", "Time to run 2 km", "Weapon weight", "With ammunition", "Weight per person", "Total carried", "Earliest year"}  # less is better here
PLAIN = {"Displacement", "Crew", "Weight", "Weight ready to fire", "Weight in the air", "Weight, loaded", "Weight at launch", "Total lift", "Size", "Main guns", "Balance", "Belt stops own shells", "Gas volume", "Wing area", "Speed limited by",
         "Crosses rivers", "Weapons", "Guns", "Carries", "Crew and passengers", "Crew and soldiers", "Rockets in a salvo", "One rocket", "One round", "Length", "Fuse", "Lasts for", "Goes off if dropped", "Filling", "Trail in the water",
         "Moving speed", "Pressure", "Falls for", "Surfaced / submerged", "One step", "Heat", "Where it stands"}  # neither is better, or it depends
RANKS = [["Nothing", "Rifles", "Heavy MGs", "Light cannon", "Field guns", "Nearly anything", "Most big guns"], ["Light", "Mild", "Hard", "Brutal"], ["None", "A week or less"]]
UNITS = {"km": 1000, "m": 1, "cm": 0.01, "mm": 0.001, "t": 1000, "kg": 1, "g": 0.001, "seconds": 1, "second": 1, "minutes": 60, "minute": 60, "hours": 3600, "weeks": 604800, "months": 2.63e6, "years": 3.156e7}


def value(text):
    """The numbers in a box as a list, in one unit, or None if there aren't any."""
    for rank in RANKS:
        if text in rank:
            return [rank.index(text) / 1000]
    if text in ("None", "Nothing", "No", "Same as normal", "One shot"):
        return [0]
    if text in ("Months", "Years", "Unlimited", "As long as you like"):
        return [1e12 + len(text)]
    out = []
    for m in re.finditer(r"([\d,]*\.?\d+)([mk]\b)?\s*([a-z%]+)?", text):
        v = float(m.group(1).replace(",", ""))
        out.append(v * {"m": 1e6, "k": 1e3}.get(m.group(2), 1) * UNITS.get(m.group(3), 1))
    if " / " in text:
        unit = re.search(r"([a-z]+)$", text)
        return [v if i else v * UNITS.get(unit.group(1) if unit else "", 1) for i, v in reversed(list(enumerate(reversed(out[:2]))))] or None
    if not out:
        return None
    return [-out[0] if text.endswith("less") else out[0]]


def better(label, a, b):
    """0 if the first is better, 1 if the second is, None if it's a draw or a matter of taste."""
    if label in PLAIN or a == b:
        return None
    x, y = value(a), value(b)
    if not x or not y or len(x) != len(y) or x == y:
        return None
    if label in LOW:
        x, y = y, x
    if all(p >= q for p, q in zip(x, y)):
        return 0
    return 1 if all(p <= q for p, q in zip(x, y)) else None


def split(rows):
    out = []
    for label, text in rows:
        if label == "Broadside, and its range":
            t, _, c = text.partition(", ")
            out += [("Broadside", t), ("Gun range", c or "None")]
        else:
            out.append((label, text))
    return out


def year(r):
    return f"{research.earliest(r['needs'])}" if r["needs"] else "From the start"


def rows(a, b):
    """[(label, first, second, which is better)] for two designs."""
    ra, rb = calculate(a), calculate(b)
    if a["kind"] == b["kind"]:
        def boxes(d, r):
            out = dict(split(stats(d, r)))
            for k in ("1,000 workers build", "1,000 workers make"):  # one number compares better than "in 5 weeks" and "3 a week"
                if out.pop(k, None):
                    out["Work to build"] = price(r["work"])
            return out
        one, two = boxes(a, ra), boxes(b, rb)
        pairs = [(k, one.get(k, "None"), two.get(k, "None")) for k in [*one, *(k for k in two if k not in one)]]
    else:
        def plain(d, r):
            f = facts(d, r)
            dash = "Doesn't apply"
            return {"Weight": weight(f.tonnes), "Crew": f"{f.crew:,.0f}", "Top speed": dash if f.kmh is None else f"{f.kmh:,.0f} km/h", "Range": dash if f.reach is None else f"{f.reach:,.0f} km",
                    "Work to build": price(f.work), "Enchanting it": price(f.magic) if f.magic else "None", "Combat rating": f"{f.power:.0f}"}
        one, two = plain(a, ra), plain(b, rb)
        pairs = [(k, one[k], two[k]) for k in one]
    out = []
    for k, x, y in pairs:
        w = better(k, x, y)
        out.append((k, x, y, w))
    last = ("Earliest year", year(ra), year(rb))
    p, q = (research.earliest(r["needs"]) if r["needs"] else 0 for r in (ra, rb))
    out.append((*last, None if p == q else int(q < p)))
    return out


def size(d, r):
    """How big the drawing is in metres, so two can share a scale."""
    bs = [bounds(s) for _, s, _ in KINDS[d["kind"]].views(d, r)]
    return max(b[2] - b[0] for b in bs), max(b[3] - b[1] for b in bs)


def drawings(a, b, w, h):
    """Both drawings, each on a sheet of w by h, at the same scale: two lists like layout() gives."""
    out = []
    for d in (a, b):
        out.append(layout(d, calculate(d), w, h))
    k = min(p[2] for sheet in out for p in sheet)
    for i, sheet in enumerate(out):
        fitted = []
        for x, y, z, shapes, water in sheet:
            q = k / z
            fitted.append((w / 2 + (x - w / 2) * q, h / 2 + (y - h / 2) * q, k, shapes, water))
        out[i] = fitted
    return out


def picture(a, b):
    """The comparison as a PNG."""
    table = rows(a, b)
    ra, rb = calculate(a), calculate(b)
    W, pad, half, step, art = 1200, 32, 600, 38, 330
    H = 110 + art + 16 + step * len(table) + 60
    p = raster.Picture(W, H, share.SHEET)
    sheets = drawings(a, b, half - 10, art)
    p.rect(0, 110, W, 110 + art, share.PAPER)
    for i, (d, r) in enumerate(((a, ra), (b, rb))):
        x = pad + i * half
        p.text(x, 58, raster.shorten(d["name"], half - 2 * pad, 38, "serif"), 38, share.INK, "serif")
        p.text(x, 92, raster.shorten(f"{r['type']}, {d['nation']}", half - 2 * pad, 22), 22, share.SOFT)
        for tx, ty, k, shapes, water in sheets[i]:
            if water:
                p.rect(i * half + 6, round(110 + ty), (i + 1) * half - 6, round(110 + ty) + 2, "#4F86A6")
            p.shapes(shapes, tx + i * half + 5, 110 + ty, k, 1.1)
    p.rect(half - 1, 0, half + 1, 110 + art, share.LINE)
    y = 110 + art + 16
    for n, (label, x1, x2, win) in enumerate(table):
        if n % 2 == 0:
            p.rect(0, y, W, y + step, share.CELL)
        p.text(pad, y + 26, raster.shorten(label, 370, 22), 22, share.SOFT)
        for i, t in enumerate((x1, x2)):
            font = "bold" if win == i else "sans"
            p.text(430 + i * 380, y + 26, raster.shorten(t, 360, 22, font), 22, share.GOOD if win == i else share.INK, font)
        y += step
    p.rect(0, H - 44, W, H, "#35444F")
    p.text(pad, H - 15, "Ship Maker comparison. Both drawings are at the same scale. Green is better.", 19, "#F3E6C8")
    return p.png()
