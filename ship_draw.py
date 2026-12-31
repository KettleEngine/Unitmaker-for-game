"""Turns a design into simple shapes (in metres), used by both the window and the SVG export."""
import math

from nations import NATIONS, flag

BOTTOM, CREAM = "#7A3328", "#F3E6C8"


def paint(nation):
    n = NATIONS[nation]
    return n["hull"], n["upper"], n["dark"]


def poly(pts, fill, line="#1B1B1B", w=1):
    return ("poly", pts, fill, line, w)


def line(pts, col="#1B1B1B", w=1):
    return ("line", pts, col, w)


def oval(x, y, rx, ry, fill, col="#1B1B1B", w=1):
    return ("oval", (x - rx, y - ry, x + rx, y + ry), fill, col, w)


def rect(x0, y0, x1, y1, fill, col="#1B1B1B", w=1):
    return poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], fill, col, w)


def person(x, y):
    """A 1.8 m figure, to show the size."""
    c = "#6B6351"
    return [oval(x, y + 1.65, 0.13, 0.15, c, c, 0), poly([(x - 0.24, y + 1.45), (x + 0.24, y + 1.45), (x + 0.17, y + 0.8), (x + 0.2, y), (x + 0.03, y), (x, y + 0.7), (x - 0.03, y), (x - 0.2, y), (x - 0.17, y + 0.8)], c, c, 0)]


def ruler(x, y, long=0.5):
    """A marked scale, so sizes can be compared."""
    s = [rect(x, y - 0.012, x + long, y, "#E8DDC0")]
    n = round(long * 20)
    for i in range(n):
        if i % 2 == 0:
            s.append(rect(x + long * i / n, y - 0.012, x + long * (i + 1) / n, y, "#6B6351"))
    return s


def turret_places(d):
    """(x, raised level, facing, guns, length) for each main turret. x runs from 0 at the stern to L at the bow."""
    from ship_model import turret_body, turret_pitch
    L, per, back = d["length"], d["per"], d["perb"] or d["per"]
    out = []
    for i in range(d["fore"]):
        out.append((L * 0.845 - i * turret_pitch(d, per), i % 2 * d["traise"], 1, per, turret_body(d, per)))
    for i in range(d["aft"]):
        out.append((L * 0.135 + i * turret_pitch(d, back), i % 2 * d["traise"], -1, back, turret_body(d, back)))
    for i in range(d["mid"]):
        out.append((L * (0.44 - 0.09 * i), 0, -1, per, turret_body(d, per)))
    return out, max(turret_body(d, per), turret_body(d, back) if d["aft"] else 0)


def half_beam(u, half, blunt):
    """Deck half-width at u (0 stern, 1 bow)."""
    if u > 0.62:
        k = (u - 0.62) / 0.38
        return half * max(0.0, 1 - k ** (1.9 + blunt)) ** 0.9
    if u < 0.25:
        k = (0.25 - u) / 0.25
        return half * (1 - 0.42 * k**2.2)
    return half


def warship_side(d, r):
    L, T, F = d["length"], d["draught"], r["freeboard"]
    hullc, up, dark = paint(d["nation"])
    s = []
    low = d["type"] if "type" in d else r["type"]
    small = low in ("Destroyer", "Escort", "Torpedo boat", "Patrol boat")
    step = 0.60 if small else None  # small ships have a raised forecastle
    fa = F * 0.62 if small else F * 0.86
    rake = L * 0.028
    deck = [(L * 0.0, fa), (L * step if step else L * 0.30, fa)]
    if step:
        deck += [(L * step, F * 0.98)]
    deck += [(L * 0.8, F * 1.0), (L + rake * 0.4, F * 1.22)]
    s.append(poly([(L * 0.012, 0)] + [(-L * 0.006, fa * 0.6)] + deck + [(L * 0.985, 0)], hullc))
    s.append(poly([(L * 0.012, 0), (L * 0.985, 0), (L * 0.965, -T * 0.75), (L * 0.93, -T), (L * 0.13, -T), (L * 0.06, -T * 0.45)], BOTTOM))
    s.append(poly([(L * 0.022, -T * 0.42), (L * 0.05, -T * 0.42), (L * 0.052, -T), (L * 0.025, -T)], dark))
    s.append(oval(L * 0.066, -T * 0.72, max(0.5, T * 0.07), T * 0.24, "#B08A3C"))
    if d["belt"] > 0:
        s.append(rect(L * 0.2, -0.33 * T * 0.6, L * 0.8, 2.0 + 0.1 * T, up if d["belt"] < 150 else dark, "#1B1B1B"))
    n = int(L / 7)
    for i in range(n):  # portholes
        x = L * (0.07 + 0.86 * i / n)
        s.append(oval(x, fa * 0.72, 0.28, 0.28, "#14181B", "#14181B"))

    def deck_at(x):
        return F * 0.98 if (step is None or x > L * step) and x > L * 0.3 else (fa + (F * 0.98 - fa) * max(0, (x / L - 0.0)) if not step else fa)

    unit = 14.7 * (L / 215) ** 0.75  # size of the bridge, funnels and masts
    places, body = turret_places(d)
    if d["flightdeck"]:
        y = F + unit * 0.42
        for i in range(12):
            x = L * (0.06 + 0.08 * i)
            s.append(rect(x, fa, x + L * 0.05, y, up))
        s.append(poly([(-L * 0.005, y), (L * 0.99, y), (L * 1.0, y + 1.6), (-L * 0.005, y + 1.6)], dark))
        ix, iy = L * 0.57, y + 1.6
        s += [rect(ix, iy, ix + unit * 1.9, iy + unit * 0.35, up), rect(ix + unit * 0.9, iy + unit * 0.35, ix + unit * 1.6, iy + unit * 0.75, up),
              poly([(ix + unit * 0.05, iy + unit * 0.35), (ix + unit * 0.75, iy + unit * 0.35), (ix + unit * 0.68, iy + unit * 1.0), (ix + unit * 0.02, iy + unit * 1.0)], up),
              rect(ix + unit * 0.02, iy + unit * 0.9, ix + unit * 0.68, iy + unit * 1.0, dark), line([(ix + unit * 1.25, iy + unit * 0.75), (ix + unit * 1.25, iy + unit * 1.7)], dark, 2)]
        s += flag(ix + unit * 1.25, iy + unit * 1.7, unit * 0.6, d["nation"], "navy", True)
        for i in range(min(r["air"].parked, 9)):
            x = L * (0.93 - 0.040 * i)
            s += plane_side(x, y + 1.6)
        for i in range((d["sec"] + 1) // 2):
            x = L * (0.1 + 0.8 * i / max(1, (d["sec"] + 1) // 2))
            s.append(line([(x, y - 1.8), (x + 0.4 * d["seccal"], y - 1.2)], dark, 2))
            s.append(rect(x - 1.6, y - 3, x + 1.2, y - 0.6, up))
        return s

    fore_end = min([x - b for x, _, f, _, b in places if f == 1 and x > L * 0.5] + [L * 0.74])
    aft_end = max([x + b for x, _, f, _, b in places if f == -1 and x < L * 0.33] + [L * 0.24])
    base = deck_at(L * 0.5)
    h1 = unit * 0.24
    s.append(rect(aft_end + 0.01 * L, base * 0.98, fore_end - 0.005 * L, base + h1, up))  # deckhouse
    bx = fore_end - 0.01 * L  # bridge, just behind the forward guns
    bw = unit * 0.95
    bh = unit * (0.72 if small else 0.95) + (h1 if d["fore"] > 1 else 0)
    s.append(poly([(bx - bw, base + h1), (bx, base + h1), (bx - bw * 0.08, base + h1 + bh * 0.6), (bx - bw * 0.25, base + h1 + bh), (bx - bw * 0.85, base + h1 + bh)], up))
    s.append(rect(bx - bw * 0.86, base + h1 + bh * 0.72, bx - bw * 0.16, base + h1 + bh * 0.84, "#C9DCE6"))
    top = base + h1 + bh
    mx = bx - bw * 0.7
    mast = unit * (0.95 if small else 1.35)
    s.append(line([(mx, top), (mx - unit * 0.05, top + mast)], dark, 3))
    s.append(line([(mx - unit * 0.3, top + mast * 0.7), (mx + unit * 0.2, top + mast * 0.7)], dark, 2))
    if not small:
        s.append(rect(mx - unit * 0.2, top + mast * 0.32, mx + unit * 0.2, top + mast * 0.46, up))  # gunnery top
    # funnels: coal ships need more of them
    reactor = d["engine"].startswith(("Spice", "Uranium"))
    nf = 1 + (r["shp"] > 24000) + (r["shp"] > 130000) + (d["engine"].startswith("Coal") and r["shp"] > 15000)
    fw = unit * 0.42 * (0.8 if small else 1)
    fh = unit * (0.8 if small else 1.0)
    x0, x1 = bx - bw - fw * 1.6, aft_end + 0.03 * L + unit * 0.7
    if d["mid"]:
        x1 = max(x1, L * 0.44 + body * 1.2)
    for i in range(nf):
        x = x0 - i * min(fw * 2.9, max(fw * 1.3, (x0 - x1) / max(1, nf)))
        col = "#5FA8A0" if reactor else up
        s.append(poly([(x - fw / 2, base + h1), (x + fw / 2, base + h1), (x + fw * 0.36, base + h1 + fh), (x - fw * 0.62, base + h1 + fh)], col))
        s.append(poly([(x + fw * 0.39, base + h1 + fh * 0.82), (x + fw * 0.36, base + h1 + fh), (x - fw * 0.62, base + h1 + fh), (x - fw * 0.6, base + h1 + fh * 0.82)], dark))
    ax = aft_end + 0.03 * L + unit * 0.25
    s.append(rect(ax - unit * 0.3, base + h1, ax + unit * 0.35, base + h1 + unit * 0.35, up))
    s.append(line([(ax, base + h1 + unit * 0.35), (ax, base + h1 + unit * 1.35)], dark, 2))
    s += flag(ax, base + h1 + unit * 1.35, unit * 0.62, d["nation"], "navy", True)
    # secondaries
    k = min(7, (d["sec"] + 1) // 2)
    for i in range(k):
        x = aft_end + 0.05 * L + (fore_end - aft_end - 0.12 * L) * (i + 0.5) / k
        c = 0.10 * d["seccal"] + 0.6
        f = 1 if i >= k / 2 else -1
        s.append(line([(x, base + c * 0.55), (x + f * 0.42 * d["seccal"], base + c * 0.75)], dark, 2))
        mount = d["secmount"]
        if mount == "Open mounts":
            s.append(poly([(x - c * 0.5, base * 0.98), (x + c * 0.5, base * 0.98), (x + c * 0.2, base + c * 0.6), (x - c * 0.2, base + c * 0.6)], dark))
        elif mount == "Shielded mounts":
            s += [rect(x - c * 0.3, base * 0.98, x + c * 0.3, base + c * 0.4, dark), poly([(x + f * c * 0.7, base + c * 0.1), (x + f * c * 0.5, base + c * 1.05), (x - f * c * 0.4, base + c * 1.05), (x - f * c * 0.4, base + c * 0.8), (x + f * c * 0.2, base + c * 0.8), (x + f * c * 0.3, base + c * 0.1)], up)]
        elif mount == "Small turrets":
            s.append(poly([(x - f * c * 1.1, base * 0.98), (x + f * c * 1.1, base * 0.98), (x + f * c * 0.8, base + c * 0.9), (x - f * c * 0.9, base + c * 1.1), (x - f * c * 1.1, base + c)], up))
        else:
            s.append(rect(x - c, base * 0.98, x + c, base + c, hullc))
    if d["tubes"] and small:
        for i in range(min(3, math.ceil(d["tubes"] / 3))):
            x = L * (0.36 - 0.1 * i)
            s.append(rect(x - 3.6, fa + 0.7, x + 3.6, fa + 1.6, dark))
    if d["mines"]:
        for i in range(min(14, 2 + d["mines"] // 14)):
            s.append(oval(L * 0.012 + i * 2.1, fa + 1.0, 0.9, 0.9, "#2B2B2B"))
    if d["charges"]:
        for i in range(min(5, 1 + d["charges"] // 12)):
            s.append(rect(L * 0.02 + i * 1.5, fa, L * 0.02 + i * 1.5 + 1.1, fa + 1.5, "#4B4F54"))
    if d["director"] and not d["flightdeck"]:
        s.append(rect(bx - bw * 0.62, top, bx - bw * 0.40, top + unit * 0.16, dark))
    if d["lights"]:
        s.append(oval(x0 - fw * 1.1, base + h1 + fh * 0.55, unit * 0.055, unit * 0.055, "#F2E6A8"))
    if d["radar"]:
        s.append(rect(mx - unit * 0.17, top + mast * 0.98, mx + unit * 0.07, top + mast * 1.12, "#5FA8A0"))
    if d["fcradar"]:
        s.append(oval(bx - bw * 0.51, top + unit * 0.24, unit * 0.09, unit * 0.09, "#5FA8A0"))
    if d["missiles"] and not d["flightdeck"]:
        x = aft_end + unit * 0.5
        s.append(rect(x - unit * 0.12, deck_at(x), x + unit * 0.12, deck_at(x) + unit * 0.22, dark))
        for k in (0, 0.13):
            s.append(("thick", [(x - unit * 0.30, deck_at(x) + unit * (0.20 + k)), (x + unit * 0.30, deck_at(x) + unit * (0.42 + k))], "#E9E6DC", unit * 0.07))
    if d["radio"]:
        s.append(line([(mx - unit * 0.05, top + mast * 0.95), (ax, base + h1 + unit * 1.3)], dark, 1))
    if r["air"].n:
        px = (aft_end + x1) / 2 + unit * 0.3
        s += plane_side(px, base + h1 + 0.8)
    # main guns
    import turrets
    for x, lev, f, per, b in places:
        y = deck_at(x) + (body * 0.36 if lev else 0)
        th = b / (d["tsize"] / 100) * 0.30 * d["theight"] / 100
        if lev:
            s.append(rect(x - b * 0.28, deck_at(x) * 0.98, x + b * 0.28, y, hullc))
        s += turrets.barrels_side(d, per, x + f * b * 0.38, y + th * 0.52, d["gun"] / 100 * d["barrel"] * 0.9, d["gun"] * 0.022, 3 if d["telev"] < 50 else 14, f, dark)
        s += turrets.side(d, x, y, b / 2, th, f, up, hullc)
    return s


def plane_side(x, y):
    c = "#C9B06A"
    return [poly([(x - 4, y + 1.6), (x + 3, y + 1.0), (x + 4, y + 1.6), (x + 3, y + 2.2), (x - 4, y + 1.9)], c), poly([(x - 4.2, y + 1.7), (x - 3, y + 1.8), (x - 4, y + 3.1)], c),
            line([(x + 0.2, y + 3.4), (x + 2.8, y + 3.4)], "#6B5B2E", 2), oval(x + 1.5, y + 0.6, 0.6, 0.6, "#222222")]


def plane_top(x, y, c="#C9B06A"):
    return [rect(x + 0.4, y - 5, x + 2.4, y + 5, c), poly([(x - 4, y - 0.4), (x + 3.6, y - 0.6), (x + 3.6, y + 0.6), (x - 4, y + 0.4)], c), rect(x - 4, y - 1.8, x - 3, y + 1.8, c)]


def warship_top(d, r):
    L, half = d["length"], d["beam"] / 2
    hullc, up, dark = paint(d["nation"])
    wood = NATIONS[d["nation"]]["deck"]
    blunt = (d["fullness"] - 45) / 20
    us = [i / 60 for i in range(61)]
    side = [(u * L, half_beam(u, half, blunt)) for u in us]
    s = []
    if d["bulge"]:
        s.append(poly([(L * 0.22, -half * 1.1), (L * 0.72, -half * 1.1), (L * 0.76, 0), (L * 0.72, half * 1.1), (L * 0.22, half * 1.1), (L * 0.18, 0)], dark))
    s.append(poly(side + [(x, -y) for x, y in reversed(side)], hullc))
    inner = [(x, max(0, y - half * 0.06)) for x, y in side]
    s.append(poly(inner + [(x, -y) for x, y in reversed(inner)], wood))
    unit = 14.7 * (L / 215) ** 0.75
    places, body = turret_places(d)
    if d["flightdeck"]:
        w = half * 1.02
        s.append(poly([(0, -w * 0.8), (L * 0.05, -w), (L * 0.9, -w), (L * 0.995, -w * 0.6), (L * 0.995, w * 0.6), (L * 0.9, w), (L * 0.05, w), (0, w * 0.8)], "#8A7A5C"))
        s.append(line([(L * 0.03, 0), (L * 0.97, 0)], CREAM, 2))
        import air_group
        s += air_group.deck_marks(d, w)
        s.append(rect(L * 0.57, -w * 1.02, L * 0.57 + unit * 1.9, -w * 0.72, up))
        s.append(oval(L * 0.57 + unit * 0.4, -w * 0.87, unit * 0.3, w * 0.1, dark))
        k = (d["sec"] + 1) // 2
        for i in range(k):
            x = L * (0.1 + 0.8 * i / k)
            for sg in (-1, 1):
                s.append(oval(x, sg * w * 1.03, 1.8, 1.4, up))
        return s
    fore_end = min([x - b for x, _, f, _, b in places if f == 1 and x > L * 0.5] + [L * 0.74])
    aft_end = max([x + b for x, _, f, _, b in places if f == -1 and x < L * 0.33] + [L * 0.24])
    s.append(rect(aft_end + 0.01 * L, -half * 0.52, fore_end - 0.005 * L, half * 0.52, up))
    small = r["type"] in ("Destroyer", "Escort", "Torpedo boat", "Patrol boat")
    bw = unit * 0.95
    bx = fore_end - 0.01 * L
    s.append(poly([(bx - bw, -half * 0.42), (bx - bw * 0.3, -half * 0.42), (bx, -half * 0.2), (bx, half * 0.2), (bx - bw * 0.3, half * 0.42), (bx - bw, half * 0.42)], hullc))
    nf = 1 + (r["shp"] > 24000) + (r["shp"] > 130000) + (d["engine"].startswith("Coal") and r["shp"] > 15000)
    fw = unit * 0.42 * (0.8 if small else 1)
    x0, x1 = bx - bw - fw * 1.6, aft_end + 0.03 * L + unit * 0.7
    if d["mid"]:
        x1 = max(x1, L * 0.44 + body * 1.2)
    for i in range(nf):
        x = x0 - i * min(fw * 2.9, max(fw * 1.3, (x0 - x1) / max(1, nf)))
        s.append(oval(x, 0, fw * 0.5, min(half * 0.3, fw * 0.36), "#5FA8A0" if d["engine"].startswith("Spice") else dark))
    s.append(oval(aft_end + 0.03 * L + unit * 0.25, 0, unit * 0.2, half * 0.2, hullc))
    k = (d["sec"] + 1) // 2
    for i in range(k):
        x = aft_end + 0.05 * L + (fore_end - aft_end - 0.12 * L) * (i + 0.5) / k
        c = 0.10 * d["seccal"] + 0.6
        f = 1 if i >= k / 2 else -1
        for sg in (-1, 1):
            if sg == 1 and i * 2 + 1 >= d["sec"]:
                continue
            y = sg * half * 0.78
            s.append(line([(x, y), (x + f * 0.42 * d["seccal"], y + sg * 0.5)], dark, 2))
            s.append(oval(x, y, c, min(c, half * 0.2), up if d["secmount"] == "Small turrets" else dark if d["secmount"] == "Open mounts" else hullc))
    for i in range(math.ceil(d["tubes"] / 3)):
        x, y = (L * (0.36 - 0.1 * (i % 3)), 0) if small else (L * (0.38 + 0.05 * (i // 2)), (1 if i % 2 else -1) * half * 0.66)
        for j in range(min(3, d["tubes"] - 3 * i)):
            s.append(rect(x - 3.6, y - 0.9 + j * 0.65, x + 3.6, y - 0.4 + j * 0.65, dark))
    if d["mines"]:
        for i in range(min(14, 2 + d["mines"] // 14)):
            for sg in (-1, 1):
                s.append(oval(L * 0.012 + i * 2.1, sg * half * 0.40, 0.8, 0.8, "#2B2B2B"))
    if d["charges"]:
        for i in range(min(5, 1 + d["charges"] // 12)):
            s.append(rect(L * 0.02 + i * 1.5, -half * 0.3, L * 0.02 + i * 1.5 + 1.1, half * 0.3, "#4B4F54"))
    for i in range(min(r["air"].n, 3)):
        s += plane_top((aft_end + x1) / 2 + unit * 0.3 + i * 9 - 4, 0)
    import turrets
    from ship_model import turret_width
    for x, lev, f, per, b in sorted(places, key=lambda p: p[1]):
        w = turret_width(d, per) / 2
        n = turrets.columns(d, per)
        for g in range(n):
            y = (g - (n - 1) / 2) * (2 * w * 0.72 / n)
            s.append(("thick", [(x, y), (x + f * (b * 0.38 + d["gun"] / 100 * d["barrel"] * 0.9), y)], dark, d["gun"] * 0.022))
        s += turrets.top(d, x, 0, b / 2, w, f, up, hullc)
    return s


def envelope(L, W, n=50):
    """Half-height of the gas bag along its length: blunt nose at L, tapered tail at 0."""
    out = []
    for i in range(n + 1):
        u = 1 - (1 - math.sin(math.pi / 2 * i / n)) if i else 0.0
        v = 1 - u
        out.append((u * L, W / 2 * min(1.0, (1 - max(0, 1 - v / 0.28) ** 2) ** 0.5 if v < 0.28 else 1.0) * (1 - max(0, (0.5 - u) / 0.5) ** 2.1)))
    return out


def airship_side(d, r):
    L, W = d["length"], d["width"]
    hullc, up, dark = paint(d["nation"])
    skin = NATIONS[d["nation"]]["skin"]
    s = []
    e = envelope(L, W)
    fin = W * 0.62
    for sg in (1, -1):
        s.append(poly([(L * 0.21, sg * W * 0.24), (L * 0.10, sg * (W * 0.18 + fin * 0.62)), (L * 0.015, sg * (W * 0.12 + fin * 0.62)), (L * 0.012, sg * W * 0.03)], up))
        s.append(line([(L * 0.055, sg * W * 0.12), (L * 0.05, sg * (W * 0.12 + fin * 0.60))], dark, 2))
    s.append(poly(e + [(x, -y) for x, y in reversed(e)], skin))
    if d["rigid"]:
        for k in (0.62, 0.25, -0.2, -0.6):
            s.append(line([(x, y * k) for x, y in e[2:-1]], "#7E8486", 1))
        for i in range(5, 48, 4):
            x, y = e[i]
            s.append(line([(x, -y), (x + W * 0.03, 0), (x, y)], "#7E8486", 1))
    s.append(poly([(L * 0.21, -W * 0.03), (L * 0.09, W * 0.05), (L * 0.012, W * 0.03), (L * 0.012, -W * 0.05), (L * 0.09, -W * 0.08)], up))
    # markings
    s += flag(L * 0.56 - W * 0.66, W * 0.22, W * 0.66, d["nation"], "air")
    # gondola, engines, guns
    gl = L * (0.085 if d["rigid"] else 0.17)
    gx = L * (0.76 if d["rigid"] else 0.46)
    gy = -W * 0.5
    gh = max(2.6, W * 0.10)
    s.append(poly([(gx - gl / 2, gy + W * 0.05), (gx + gl / 2, gy + W * 0.05), (gx + gl * 0.42, gy - gh), (gx - gl * 0.38, gy - gh)], dark if d["armour"] else hullc))
    s.append(rect(gx - gl * 0.32, gy - gh * 0.6, gx + gl * 0.36, gy - gh * 0.25, "#C9DCE6"))
    ne = max(1, min(5, math.ceil(r["hp"] / 1100)))
    for i in range(ne):
        x = L * (0.62 - 0.42 * i / max(1, ne - 1)) if ne > 1 else L * (0.40 if d["rigid"] else 0.30)
        y = -W * 0.5 * (1 - max(0, (0.5 - x / L) / 0.5) ** 2.1)
        s += [line([(x, y), (x, y - gh * 0.5)], dark, 2), oval(x, y - gh * 0.75, L * 0.012 + 1, gh * 0.33, hullc), line([(x - L * 0.012 - 1.6, y - gh * 1.5), (x - L * 0.012 - 1.6, y)], dark, 2)]
    import munitions
    import turrets
    load = r["bombs"]
    if load.n:
        long, wide = munitions.bomb_size(load.design)
        k = max(1.0, 2.6 / long)  # small bombs are drawn larger, or you couldn't see them
        for i in range(min(6, 1 + int(d["bombs"] // 6), load.n)):
            x = L * 0.53 - i * (long * k * 1.45 + 0.3) - (0 if d["rigid"] else L * 0.17)
            s.append(line([(x, -W * 0.5), (x, -W * 0.5 - 0.9)], dark, 2))
            s += munitions.bomb_side(load.design, x, -W * 0.5 - 0.7 - wide * k / 2, k, True)
    size = 1.0 + W * 0.018
    for i in range(d["ttop"]):
        x = L * (0.72 - 0.42 * i / max(1, d["ttop"] - 1)) if d["ttop"] > 1 else L * 0.66
        s += turrets.air_side(d, x, next(b for a, b in e if a >= x), 1, 1 if i % 2 == 0 else -1, size, dark)
    for i in range(d["tbelly"]):
        x = L * (0.88 - 0.62 * i / max(1, d["tbelly"] - 1)) if d["tbelly"] > 1 else L * 0.34
        s += turrets.air_side(d, x, -next(b for a, b in e if a >= x), -1, 1 if x > L * 0.5 else -1, size, dark)
    if d["tnose"]:
        s += turrets.air_side(d, L * 0.995, 0, 0, 1, size, dark)
    if d["ttail"]:
        s += turrets.air_side(d, L * 0.004, 0, 0, -1, size, dark)
    for i in range(min(6, d["fighters"])):
        x = L * 0.47 - i * 10.5
        y = -W * 0.5 - 6.2
        s.append(line([(x, y + 6.4), (x + 0.6, y + 3)], dark, 2))
        s += plane_side(x, y)
    for i in range(min(3, 1 + d["mgs"] // 6) if d["mgs"] else 0):
        x = L * (0.8 - 0.22 * i)
        y = next(b for a, b in e if a >= x)
        s += [rect(x - 1.6, y - 0.3, x + 1.6, y + 1.3, dark), line([(x, y + 1.2), (x + 2.6, y + 3)], dark, 2)]
    if d["seamines"]:
        for i in range(min(8, 1 + d["seamines"] // 3)):
            s.append(oval(L * 0.60 - i * 2.4, -W * 0.5 - 1.2, 1.0, 1.0, "#4B4F54"))
    if d["basket"]:
        s += [line([(gx - gl * 0.6, gy), (gx - gl * 0.75, gy - W * 0.62)], dark, 1), poly([(gx - gl * 0.75 - 1.8, gy - W * 0.62), (gx - gl * 0.75 + 1.8, gy - W * 0.62), (gx - gl * 0.75 + 1.2, gy - W * 0.62 - 1.8), (gx - gl * 0.75 - 1.2, gy - W * 0.62 - 1.8)], hullc)]
    if d["cannon"]:
        s.append(line([(gx + gl * 0.3, gy - gh * 0.85), (gx + gl * 0.62, gy - gh * 1.15)], dark, 4))
    return s


def airship_front(d, r):
    W = d["width"]
    hullc, up, dark = paint(d["nation"])
    skin = NATIONS[d["nation"]]["skin"]
    f = W * 0.80
    s = [rect(-0.5, -f, 0.5, f, up), rect(-f, -0.5, f, 0.5, up), oval(0, 0, W / 2, W / 2, skin)]
    if d["rigid"]:
        s += [line([(0, 0), (W / 2 * math.cos(a * math.pi / 8), W / 2 * math.sin(a * math.pi / 8))], "#7E8486", 1) for a in range(16)]
    g = max(2.6, W * 0.10)
    s.append(poly([(-g * 0.8, -W * 0.48), (g * 0.8, -W * 0.48), (g * 0.6, -W * 0.5 - g), (-g * 0.6, -W * 0.5 - g)], hullc))
    s.append(rect(-g * 0.55, -W * 0.5 - g * 0.65, g * 0.55, -W * 0.5 - g * 0.25, "#C9DCE6"))
    return s
