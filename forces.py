"""Fleets, armies and air forces: lists of designs with how many of each, saved in the "forces" folder, with a card for Discord."""
import json
from pathlib import Path

import doctrine
import industry
import munitions
import raster
import research
import share
from common import facts, file_name, price, read_raw, time_text, weight
from parts import FORTS
from kinds import KINDS, NATIONS, calculate, corner_flag, bounds, layout

FOLDER = Path(__file__).resolve().parent / "forces"
SORTS = {"navy": "Fleet", "army": "Army", "air": "Air force"}
MOST, MANY = 30, 9999  # different designs in one force, and how many of each


def new(nation, name="New force"):
    return {"kind": "Force", "name": name, "nation": nation, "units": []}


def sort(force):
    """What to call it: a fleet, an army, an air force or a mix."""
    if force["units"] and all(d["kind"] in FORTS for d, _ in force["units"]):
        return "Defence line"
    kinds = {KINDS[d["kind"]].service for d, _ in force["units"]}
    return SORTS[kinds.pop()] if len(kinds) == 1 else "Combined force" if kinds else "Empty force"


def pack(force):
    return dict(force, units=[{"n": n, "design": munitions.pack(d)} for d, n in force["units"]])


def read(raw):
    """A force from a file or card, checked piece by piece."""
    if raw.get("kind") != "Force" or not isinstance(raw.get("units"), list):
        raise ValueError("That isn't a force.")
    name = " ".join(str(raw.get("name") or "New force").split())[:60]
    nation = raw.get("nation") if raw.get("nation") in NATIONS else next(iter(NATIONS))
    units = []
    for u in raw["units"][:MOST]:
        if not isinstance(u, dict) or not isinstance(u.get("design"), dict) or str(u["design"].get("kind")) not in KINDS:
            continue
        n = u.get("n")
        d = read_raw(u["design"])
        units.append([d, int(min(MANY, max(1, n))) if isinstance(n, (int, float)) and not isinstance(n, bool) and n == n else 1])
    return {"kind": "Force", "name": name, "nation": nation, "units": units}


def load_all():
    """[(path, force)] for everything in the folder."""
    out = []
    for p in sorted(FOLDER.glob("*.json")) if FOLDER.is_dir() else []:
        try:
            out.append((p, read(share.read_file(p))))
        except (ValueError, OSError, TypeError):
            continue
    return out


def save(force, path=None):
    """Writes it to the folder. Returns where."""
    FOLDER.mkdir(exist_ok=True)
    if not path:
        stem, n = file_name(force["name"], "force"), 2
        path = FOLDER / f"{stem}.json"
        while path.exists():
            path, n = FOLDER / f"{stem} {n}.json", n + 1
    spare = path.with_suffix(".new")
    spare.write_text(json.dumps(pack(force), indent=1, ensure_ascii=False), encoding="utf-8")
    spare.replace(path)
    return path


def totals(force):
    """The twelve boxes: [(label, value)]."""
    rows = []
    for d, n in force["units"]:
        r = calculate(d)
        rows.append((d, n, r, facts(d, r)))
    add = lambda get: sum(get(f) * n for _, n, _, f in rows)
    sea = rows and all(KINDS[d["kind"]].service == "navy" for d, *_ in rows)
    movers = [(f.kmh, d) for d, _, _, f in rows if f.kmh is not None]
    slow = min(movers, key=lambda x: x[0], default=None)
    reach = min(((f.reach, d) for d, _, _, f in rows if f.reach is not None), key=lambda x: x[0], default=None)
    needs = sorted({t for _, _, r, _ in rows for t in r["needs"]}, key=lambda t: research.TREE[t].year)
    return [("Units", f"{sum(n for _, n, *_ in rows):,}"), ("People", f"{add(lambda f: f.crew):,.0f}"), ("Worker-weeks to build", industry.few(add(lambda f: f.work)) if rows else "None"), ("Combined weight", weight(add(lambda f: f.tonnes)) if rows else "None"),
            ("Speed together", "None" if not slow else f"{slow[0] / 1.852:.0f} knots" if sea else f"{slow[0]:.0f} km/h"), ("Range together", f"{reach[0]:,.0f} km" if reach else "Doesn't apply"), ("Fuel to fill up", weight(add(lambda f: f.fuel)) if add(lambda f: f.fuel) else "None"),
            ("10,000 workers take", time_text(add(lambda f: f.work) / 1e4)), ("A million workers take", time_text(add(lambda f: f.work) / 1e6)), ("Different designs", str(len(rows))),
            ("Earliest year", str(research.earliest(needs)) if needs else "From the start"), ("Enchanting them", "+" + industry.few(add(lambda f: f.magic)) if add(lambda f: f.magic) else "None")]


def notes(force):
    """What's worth knowing: [(text, is it a problem)]."""
    out, movers = [], []
    for d, n in force["units"]:
        r = calculate(d)
        f = facts(d, r)
        if not r["ok"]:
            out.append((f"{d['name']} doesn't work yet: {r['bad'][0]}", True))
        if f.kmh is not None:
            movers.append((f.kmh, d["name"]))
    if len(movers) > 1:
        movers.sort()
        if movers[0][0] < 0.6 * movers[1][0]:
            out.append((f"{movers[0][1]} is much slower than the rest and holds everyone back.", False))
    lacks = sorted({t for d, _ in force["units"] for t in calculate(d)["missing"]})
    if lacks:
        out.append((f"{force['nation']} still needs {len(lacks)} tech{'s' * (len(lacks) > 1)}: {', '.join(lacks[:3])}{' and more' if len(lacks) > 3 else ''}.", False))
    out += [(t, False) for t in doctrine.notes(force["nation"], force["units"])]
    return out


def newest(force, designs):
    """Swaps in your latest saved version of each design. Returns how many changed."""
    found, changed = {(d["kind"], d["name"]): d for d in designs}, 0
    for u in force["units"]:
        d = found.get((u[0]["kind"], u[0]["name"]))
        if d and d != u[0]:
            u[0], changed = dict(d), changed + 1
    return changed


def card(force):
    """The force as a PNG, with everything in it hidden inside."""
    units = sorted(force["units"], key=lambda u: -facts(u[0], calculate(u[0])).cost * u[1])
    shown = units[:12]
    W, pad = 1200, 32
    across = min(4, max(1, len(shown))) if len(shown) != 5 else 3
    tall = 190 if len(shown) > 4 else 260
    art = tall * -(-len(shown) // across) if shown else 0
    boxes = totals(force)
    lines = raster.wrap("Also: " + ", ".join(f"{n:,} × {d['name']}" for d, n in units[12:]), W - 2 * pad, 21) if len(units) > 12 else []
    H = 118 + art + 18 + 3 * 92 + 14 + 31 * len(lines) + 62
    p = raster.Picture(W, H, share.SHEET)
    like = {"nation": force["nation"], "kind": force["units"][0][0]["kind"] if force["units"] else "Warship"}
    flags = corner_flag(like, W, 150)
    b = bounds(flags)
    fit = min(1, 92 / (b[3] - b[1]))
    wide = (b[2] - b[0]) * fit
    p.text(pad, 66, raster.shorten(force["name"], W - 2 * pad - wide - 24, 50, "serif"), 50, share.INK, "serif")
    p.text(pad, 102, f"{sort(force)}, {force['nation']}", 26, share.SOFT)
    p.shapes(flags, W - pad - b[2] * fit, 14 + b[3] * fit, fit, 1)
    if art:
        p.rect(0, 118, W, 118 + art, share.PAPER)
    w = W // across
    for i, (d, n) in enumerate(shown):
        x0, y0 = i % across * w, 118 + i // across * tall
        for tx, ty, k, shapes, water in layout(d, calculate(d), w - 20, tall - 56, KINDS[d["kind"]].views(d, calculate(d))[:1]):
            if water:
                p.rect(x0 + 14, round(y0 + 8 + ty), x0 + w - 14, round(y0 + 8 + ty) + 2, "#4F86A6")
            p.shapes(shapes, tx + x0 + 10, y0 + 8 + ty, k, 1)
        text = raster.shorten(f"{n:,} × {d['name']}", w - 30, 22, "bold")
        p.text(x0 + (w - raster.text_width(text, 22, "bold")) / 2, y0 + tall - 16, text, 22, share.INK, "bold")
    if art:
        p.rect(0, 118, W, 120, share.LINE)
        p.rect(0, 116 + art, W, 118 + art, share.LINE)
    share.boxes(p, boxes, pad, 118 + art + 18, W - 2 * pad)
    y = 118 + art + 18 + 3 * 92 + 28
    for t in lines:
        p.text(pad, y, t, 21, share.INK)
        y += 31
    p.rect(0, H - 44, W, H, "#35444F")
    p.text(pad, H - 15, "Ship Maker force. Download it, then press Open in Ship Maker to load every design in it.", 19, "#F3E6C8")
    share.hide(p, pack(force))
    return p.png()
