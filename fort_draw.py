"""Draws a fort: a cut through the middle, seen from the side with the enemy on the right, and a plan from above with the enemy at the top."""
import math

import turrets
from nations import NATIONS
from ship_draw import line, oval, person, poly, rect

DARK, INK, STEEL = "#2F3128", "#14160F", "#5B6166"
GROUND, GRASS, SEA, SAND, WIRE = "#A58C66", "#7E8A57", "#7FA9BD", "#D8C593", "#5E5647"
ROOMS = {"guns": "#D9C9A0", "ammo": "#E3C071", "live": "#C6CFA4", "store": "#CDB08A", "power": "#D9A08C", "command": "#A9BCCB"}
WALLS = {"Earth and logs": "#7B5F3D", "Brick": "#A65F48", "Stone": "#9F988A", "Concrete": "#B7B3A7", "Reinforced concrete": "#9DA0A0"}


def shade(col, k):
    return "#%02X%02X%02X" % tuple(min(255, max(0, int(int(col[i:i + 2], 16) * k))) for i in (1, 3, 5))


def turned(shapes, angle, cx=0.0, cy=0.0):
    """Turns shapes that point right by an angle around a point."""
    a = math.radians(angle)
    at = lambda x, y: (cx + (x - cx) * math.cos(a) - (y - cy) * math.sin(a), cy + (x - cx) * math.sin(a) + (y - cy) * math.cos(a))
    out = []
    for kind, p, *style in shapes:
        if kind == "oval":
            x, y, rx, ry = (p[0] + p[2]) / 2, (p[1] + p[3]) / 2, (p[2] - p[0]) / 2, (p[3] - p[1]) / 2
            if abs(rx - ry) > 0.02 * rx:
                out.append(("poly", [at(x + rx * math.cos(q * math.pi / 12), y + ry * math.sin(q * math.pi / 12)) for q in range(24)], *style))
                continue
            x, y = at(x, y)
            out.append(("oval", (x - rx, y - ry, x + rx, y + ry), *style))
        else:
            out.append((kind, [at(*q) for q in p], *style))
    return out


def rooms(d, r):
    """What fills the levels, from the top down, in the order a builder would put it."""
    p = r["parts"]
    jobs = [("command", p["Command"]), ("live", p["Quarters"]), ("store", p["Stores"]), ("power", p["Power"]), ("ammo", p["Shells"])]
    return [j for j in jobs if j[1] > 0.02 * r["total"]] or [("live", 1)]


def fill_room(job, x0, x1, y, h):
    """A few things inside a room, so you can tell what it's for."""
    s, w = [], x1 - x0
    if w < 1.9:
        return s
    n = max(1, int(w / 2.6))
    for i in range(min(n, 14)):
        x = x0 + w * (i + 0.5) / min(n, 14)
        if job == "ammo":
            s += [poly([(x - 0.5 + q * 0.4, y), (x - 0.5 + q * 0.4 + 0.28, y), (x - 0.5 + q * 0.4 + 0.28, y + 0.8), (x - 0.5 + q * 0.4 + 0.14, y + 1.25), (x - 0.5 + q * 0.4, y + 0.8)], "#C49A3A") for q in range(3)]
        elif job == "live":
            s += [rect(x - 0.95, y + q, x + 0.95, y + q + 0.16, "#6B5A3E") for q in (0.35, 1.25)] if i % 3 else person(x, y)
        elif job == "store":
            s += [rect(x - 0.7, y, x + 0.1, y + 0.75, "#8B6B43"), rect(x + 0.15, y, x + 0.85, y + 0.6, "#9E7B4E"), rect(x - 0.4, y + 0.78, x + 0.35, y + 1.35, "#9E7B4E")]
        elif job == "power":
            s += [rect(x - 0.9, y, x + 0.7, y + 1.1, "#8C4633"), oval(x + 0.75, y + 0.6, 0.42, 0.42, DARK), rect(x - 0.6, y + 1.1, x - 0.35, y + min(h - 0.2, 1.9), DARK)]
        elif job == "command":
            s += person(x - 0.5, y) if i % 2 else [rect(x - 0.8, y + 0.75, x + 0.8, y + 0.9, "#6B5A3E"), rect(x - 0.65, y, x - 0.5, y + 0.75, "#6B5A3E"), rect(x + 0.5, y, x + 0.65, y + 0.75, "#6B5A3E")]
    return s


def barrel(x, y, long, c, angle, f=1):
    """A gun barrel with its breech."""
    a = math.radians(angle)
    at = lambda q: (x + f * q * math.cos(a), y + q * math.sin(a))
    return [("thick", [at(-c * 5), at(c * 2)], INK, c * 2.6), ("thick", [at(0), at(long * 0.4)], DARK, c * 2.1), ("thick", [at(0), at(long)], DARK, c * 1.5)]


def mount_side(d, x, y, c, long, col, light, where):
    """One main gun on its mounting, standing at (x, y) and pointing right."""
    import forts
    a, s = min(d["pose"], d["telev"]), []
    if d["mount"] == forts.TURRET:
        half = forts.turret_half(d) * d["tsize"] / 100
        tall = (1.3 + 0.05 * d["gun"]) * d["theight"] / 100
        return [rect(x - half * 0.82, y - min(2.5, where), x + half * 0.82, y, shade(col, 0.7))] + turrets.barrels_side(d, d["per"], x + half * 0.3, y + tall * 0.48, long, c * 1.5, a, 1) + turrets.side(d, x, y, half, tall, 1, light, col)
    pivot = y + max(1.1, c * 5.5)
    if d["mount"] == forts.SINKS:
        pivot = y + max(2.2, c * 9)
        s += [("thick", [(x - c * 7, y + c), (x + c * 1.5, pivot - c)], col, c * 2), ("thick", [(x + c * 6, y + c), (x - c * 0.5, pivot - c)], light, c * 1.6)]
    return s + [poly([(x - c * 7, y), (x + c * 7, y), (x + c * 2.2, pivot - c * 0.5), (x - c * 3, pivot - c * 0.5)], light)] + barrel(x, pivot, long * 0.9, c, a) + ([poly([(x + c * 3, y + 0.2), (x + c * 3.8, y + 0.2), (x + c * 3.2, pivot + c * 4), (x + c * 2.2, pivot + c * 4)], col)] if d["mount"] == forts.OPEN else [])


def side(d, r):
    import forts
    nat = NATIONS[d["nation"]]
    col, light = nat["army"], shade(nat["army"], 1.18)
    wallc = WALLS[d["wall"]]
    site, coast = d["site"], d["kind"] == forts.COAST_FORT
    _, s0 = forts.blocks(d)
    W = d["wide"] if d["plan"] == forts.ONE else min(d["wide"], 40) if d["plan"] == forts.STAR else min(d["wide"], max(s0, 5))
    F, t, roof = forts.FLOOR, d["thick"], d["roof"]
    c, long = d["gun"] / 100, d["gun"] / 100 * d["barrel"]
    guns = bool(d["mounts"])
    x0, x1 = -W / 2, W / 2
    floor = 0.0 if d["up"] else 0.4 - roof
    top = d["up"] * F + roof if d["up"] else 0.4
    bare = top
    legs = site == forts.LEGS
    s, ground = [], []
    # the ground in front, with whatever is in the way
    x = x1 + (3 if d["ditch"] or d["wire"] or d["trench"] or d["teeth"] else 1.5)
    front, stuff = [(x, 0)], []
    if d["ditch"]:
        deep = min(6, 1.5 + d["ditch"] * 0.35)
        front += [(x + 0.01, 0), (x + 0.6, -deep), (x + d["ditch"] - 0.6, -deep), (x + d["ditch"], 0)]
        x += d["ditch"] + 1.5
    if d["trench"]:
        front += [(x, 0), (x + 0.1, -1.9), (x + 1.2, -1.9), (x + 1.3, 0.35), (x + 2.6, 0)]
        stuff += person(x + 0.65, -1.9)
        x += 4
    if d["teeth"]:
        for i in range(3):
            stuff.append(poly([(x, -0.2), (x + 1.1, -0.2), (x + 0.75, 0.9 + 0.2 * i), (x + 0.35, 0.9 + 0.2 * i)], WALLS["Concrete"]))
            x += 1.7
        x += 0.8
    for i in range(min(5, math.ceil(d["wire"] / 2))):
        stuff += [line([(x, 0), (x, 1.1)], WIRE, 2), line([(x + 1.6, 0), (x + 1.6, 1.1)], WIRE, 2)] + [line([(x + 1.6 * q / 8, 0.25 + 0.6 * (q % 2) + 0.1 * j) for q in range(9)], WIRE, 1) for j in (0, 1)]
        x += 1.9
    if d["mines"]:
        stuff += [oval(x + 0.8 + 1.5 * i, -0.18, 0.28, 0.12, DARK) for i in range(3)]
        x += 5
    x += 1.5
    back = x0 - 4 - max(0, W * 0.05)
    drop = 0
    if coast:
        drop = {forts.CLIFF: min(16, max(8, W * 0.5)), forts.HARBOUR: 3, forts.BEACH: 2, forts.ISLAND: 4, forts.LEGS: 9}[site]
    low = min(floor - d["down"] * F - 1.6, -drop - 3.5, -2.0)
    end = x + (drop * (0.35 if site == forts.CLIFF else 2.2)) + (max(8, W * 0.35) if coast else 2)
    if legs:
        sea = -drop
        s.append(rect(x0 - 8, low - 1, x1 + 12, sea, SEA, SEA, 0))
        s.append(rect(x0 - 8, low - 2.2, x1 + 12, low - 1, SAND, SAND, 0))
        n = max(2, min(5, round(W / 7)))
        for i in range(n):
            q = x0 + W * (0.12 + 0.76 * i / (n - 1))
            s.append(rect(q - 0.9, low - 1.2, q + 0.9, 0, shade(wallc, 0.92)))
        s += [line([(x0 + W * 0.12, 0), (x1 - W * 0.12, sea)], STEEL, 2), line([(x1 - W * 0.12, 0), (x0 + W * 0.12, sea)], STEEL, 2), rect(x0 - 0.6, -0.9, x1 + 0.6, 0, shade(wallc, 0.85))]
    else:
        pts = [(back, low), (back, 0)]
        if site == forts.ROCK:  # the mountain stands behind and over the fort
            high = top + 9 + W * 0.25
            pts = [(back - 6, low), (back - 6, high), (x0 + W * 0.25, high * 0.93), (x1 - 1.5, top + 1.5), (x1 + 0.2, top * 0.6), (x1 + 1, 0)]
        elif site in (forts.HILL, forts.ISLAND):
            pts = [(back - 7, low), (back - 7, -min(5, -low - 0.5)), (back, 0)]
        if coast:
            shore = x + drop * (0.3 if site == forts.CLIFF else 1.9)
            s.append(rect(shore - drop * (0.3 if site == forts.CLIFF else 1.9), low, end, -drop, SEA, SEA, 0))
            if site == forts.ISLAND:
                s.append(rect(back - 12, low, back, -drop, SEA, SEA, 0))
            slope = [(x, 0), (shore, -drop - 0.4), (shore + 3, -drop - 2), (shore + 3, low)]
        else:
            slope = [(x, 0), (end, 0 if site not in (forts.HILL, forts.ROCK) else -2), (end, low)]
        ground = pts + front + slope
        s.append(poly(ground, "#8E8778" if site == forts.ROCK else SAND if site == forts.BEACH else GROUND, shade(GRASS, 0.8), 1))
    # earth heaped over it
    e = d["earth"]
    if e and not legs:
        s.append(poly([(x0 - 1.4 * (top + e) * 0.7, 0), (x0 - 0.5, top + e * 0.9), (x0 + W * 0.3, top + e), (x1 - W * 0.2, top + e), (x1, top + e * 0.8), (x1 + 0.7 * (top + e) * 0.5, 0)], GRASS, shade(GRASS, 0.7)))
    # levels under the ground
    jobs = rooms(d, r)
    levels = d["up"] + d["down"]
    weights = [v for _, v in jobs]
    def split(a, b, lot):
        whole, out, q = sum(v for _, v in lot), [], a
        for job, v in lot:
            m = q + (b - a) * v / whole
            out.append((job, q, m))
            q = m
        return out
    # share the jobs out: each level gets what comes next, by size
    plan, left, each = [], [list(j) for j in jobs], sum(weights) / max(1, levels)
    for i in range(levels):
        lot, need = [], each
        while left and need > 1e-6:
            take = min(need, left[0][1])
            if take > 0.12 * each or not lot:
                lot.append((left[0][0], take))
            left[0][1] -= take
            need -= take
            if left[0][1] < 1e-6:
                left.pop(0)
        plan.append(lot or [(jobs[-1][0], 1)])
    fy = []
    for i in range(d["down"]):
        y = floor - 0.5 - (i + 1) * F + 0.35
        fy.append(y)
        s.append(rect(x0, y - 0.35, x1, y + F - 0.35, wallc))
        for job, a, b in split(x0 + 0.5, x1 - 0.5, plan[d["up"] + i]):
            s.append(rect(a + 0.06, y, b - 0.06, y + F - 0.75, ROOMS[job]))
            s += fill_room(job, a + 0.1, b - 0.1, y, F - 0.75)
    if d["tunnel"] and not legs and fy:
        y = fy[-1]
        s += [rect(back + 0.3 if site != forts.ROCK else back - 5.5, y, x0, y + 2.1, "#57503F"), *person(back + 2, y)]
    # the building
    if d["up"]:
        s.append(rect(x0, -0.5, x1, top, wallc))
        for i in range(d["up"]):
            y = (d["up"] - 1 - i) * F
            a0, b0 = x0 + t * 0.5, x1 - t
            if b0 - a0 < 1:
                continue
            fight = i == 0 and (guns and d["mount"] == forts.CASEMATE or d["mgs"] and not guns or d["sec"])
            cut = b0 - min((b0 - a0) * 0.6, max(3, long * 0.4 if guns else 3)) if fight else b0
            for job, a, b in split(a0, cut, plan[i]) if cut - a0 > 1 else []:
                s.append(rect(a + 0.05, y, b - 0.05, y + F - 0.35, ROOMS[job]))
                s += fill_room(job, a + 0.1, b - 0.1, y, F - 0.35)
            if fight:
                s.append(rect(cut, y, b0, y + F - 0.35, ROOMS["guns"]))
    else:
        s.append(rect(x0, 0.4 - roof, x1, 0.4, wallc))
    if d["double"]:
        s += [rect(x0 - 0.8, top + 0.5, x1 + 0.8, top + 0.5 + roof * 0.25, shade(wallc, 0.9))] + [rect(q - 0.25, top, q + 0.25, top + 0.5, shade(wallc, 0.8)) for q in (x0 + 0.8, 0, x1 - 0.8)]
        top += 0.5 + roof * 0.25
    # guns
    y = (d["up"] - 1) * F
    if guns and d["mount"] == forts.CASEMATE and d["up"]:
        h = y + min(F - 0.9, max(1.1, c * 6))
        gx = x1 - t - max(0.8, min(long * 0.15, W * 0.2))
        s.append(poly([(x1 - t, h - 0.35 - c), (x1, h - 0.7 - c * 2), (x1, h + 0.7 + c * 2), (x1 - t, h + 0.35 + c)], "#4A473E"))
        s += [poly([(gx - c * 6, y), (gx + c * 6, y), (gx + c * 2, h), (gx - c * 2, h)], light)] + barrel(gx, h, max(long, t + 1.5), c, min(d["pose"], 15, d["telev"]))
    elif guns and d["mount"] != forts.CASEMATE:
        half = forts.turret_half(d)
        gx = x1 - max(half * 1.1, W * 0.28) if W > half * 2.6 else 0
        if d["mount"] in (forts.OPEN, forts.SINKS):
            p = 1.1 if d["mount"] == forts.OPEN else 1.9
            s.append(rect(min(x1 - 0.2, gx + 1.6 + c * 9), top, min(x1 + 0.6, gx + 2.3 + c * 9), top + p, shade(wallc, 0.9)))
        elif d["down"] + d["up"]:  # the lift shaft down to the shells
            deep = fy[-1] if fy else 0
            s.append(rect(gx - half * 0.3, deep, gx + half * 0.3, top, shade(wallc, 0.78)))
            s.append(line([(gx, deep), (gx, top)], DARK, 1))
        s += mount_side(d, gx, top, c, long, col, light, roof)
        if r["guns"] and d["mounts"] > 2 and W > half * 7 and d["plan"] == forts.ONE:
            s += mount_side(d, x0 + half * 1.6, top, c, long, col, light, roof)
    if d["up"] and (d["mgs"] or d["sec"]) and not (guns and d["mount"] == forts.CASEMATE):
        small = d["seccal"] / 100 if d["sec"] else 0.03
        h = y + 1.35
        s.append(poly([(x1 - t, h - 0.2 - small), (x1, h - 0.4 - small * 2), (x1, h + 0.4 + small * 2), (x1 - t, h + 0.2 + small)], "#4A473E"))
        s += barrel(x1 - t * 0.9 - 0.3, h, max(small * 40, t + 0.9), small, 0) + (person(x1 - t - 1.3, y) if W - 1.5 * t > 3 else [])
    # on the roof and around
    edge = x0 + 1.2
    if d["aa"]:
        a = math.radians(55)
        s += [poly([(edge - 0.6, top), (edge + 0.6, top), (edge + 0.15, top + 1.2), (edge - 0.15, top + 1.2)], col), ("thick", [(edge, top + 1.2), (edge + 2.6 * math.cos(a), top + 1.2 + 2.6 * math.sin(a))], DARK, 0.14)]
        edge += 2
    if d["scope"]:
        s += [rect(edge - 0.06, top, edge + 0.06, top + 1.3, DARK), rect(edge - 0.06, top + 1.15, edge + 0.3, top + 1.35, DARK)]
        edge += 0.8
    if d["radar"]:
        s += [line([(edge, top), (edge, top + 5)], DARK, 2), poly([(edge - 1.3, top + 3.6), (edge + 1.3, top + 3.6), (edge + 1.3, top + 5.4), (edge - 1.3, top + 5.4)], "#C9CDC9"), line([(edge - 1.3, top + 4.5), (edge + 1.3, top + 4.5)], DARK, 1), line([(edge, top + 3.6), (edge, top + 5.4)], DARK, 1)]
    elif d["radio"] and not d["camo"]:
        s.append(line([(x0 + 0.4, top), (x0 + 0.4, top + 5)], DARK, 1))
    if coast and d["lights"]:
        q = x1 + 1.2 if not legs else x1 - 1
        b = 0 if not legs else top
        s += [poly([(q + 0.5, b + 1.25), (q + 7, b + 2.4), (q + 7, b - 0.4 + (1.0 if not legs else 0.6)), (q + 0.5, b + 0.75)], "#F4E9AE", "#F4E9AE", 0), rect(q - 0.3, b, q + 0.3, b + 0.6, col), oval(q + 0.1, b + 1.0, 0.5, 0.5, light)]
    if d["camo"] and not legs:
        s += [oval(x0 + W * (i + 0.5) / 6, (bare + e if e else top) + 0.25, W / 10, 0.35 + 0.15 * (i % 2), ("#5E6B3A", "#4C5A30", "#77804C")[i % 3], w=0) for i in range(6) if not (guns and d["mount"] != forts.CASEMATE and i >= 3)]
    s += stuff
    if coast:
        if d["seamines"]:
            q = end - 2.2 if not legs else x1 + 8
            s += [line([(q, low if not legs else low - 1), (q, -drop - 1.9)], DARK, 1), oval(q, -drop - 1.4, 0.55, 0.55, DARK)]
        if d["tubes"] and not legs:
            s.append(("thick", [(x + 0.5, -drop + 0.5 if site != forts.HARBOUR else -1.4), (x + 6.5, -drop + 0.1 if site != forts.HARBOUR else -1.8)], STEEL, 0.6))
    s += person(x0 - 1.8, 0) if not legs else person(x0 + 0.8, top)
    return s


def spots(d, r):
    """(places of the buildings, size of one, places of the guns and where they point, in degrees)"""
    import forts
    n, b = forts.blocks(d)
    L, W, m, p = d["long"], d["wide"], d["mounts"], d["plan"]
    if p == forts.ROW:
        bw = min(b, L / n)
        at = [(-L / 2 + L * (i + 0.5) / n, 0) for i in range(n)]
        return at, (bw, min(W, b * b / bw)), [(x, y, 90) for x, y in at[:m]] if m == n else [(at[(i * 2 + 1) * n // (2 * m)][0], 0, 90) for i in range(m)]
    if p == forts.RING:
        at = []
        for i in range(n):
            a = math.pi / 2 + 2 * math.pi * (i + (0.5 if n % 2 == 0 else 0)) / n
            at.append(((L - b) / 2 * math.cos(a), (W - b) / 2 * math.sin(a), math.degrees(a)))
        step = n / max(1, m)
        front = sorted(at, key=lambda q: -q[1])
        chosen = [at[int(i * step)] for i in range(m)] if m >= 3 else front[:m]
        return [(x, y) for x, y, _ in at], (b, b), [(x, y, 90 if m < 3 else a) for x, y, a in chosen]
    if p == forts.SPREAD:
        rows = 2 if n > 3 else 1
        across = math.ceil(n / rows)
        at = [(-L / 2 + L * (i // rows + (0.3 if i % rows else 0.7)) / across, (W / 2 - b / 2) * (0.8 if i % rows == 0 else -0.7) + (i * 37 % 10 - 5) / 30 * W * 0.25) for i in range(n)]
        front = sorted(at, key=lambda q: -q[1])
        return at, (b, b), [(x, y, 90) for x, y in front[:m]]
    if p == forts.STAR:
        pts = []
        for i in range(m):
            a = math.pi / 2 + 2 * math.pi * i / max(1, m)
            pts.append((L * 0.33 * math.cos(a), W * 0.33 * math.sin(a), math.degrees(a)))
        return [(0, 0)], (L, W), pts
    rows = 1 if m <= 2 or d["mount"] == forts.CASEMATE else 2
    per, pts = math.ceil(m / rows) if m else 0, []
    for i in range(m):
        q = i // rows
        pts.append((-L / 2 + L * (q + 0.5) / per, W * (0.25 if rows > 1 and i % rows == 0 else -0.25 if rows > 1 else 0), 90 if rows == 1 or i % rows == 0 else -90))
    return [(0, 0)], (L, W), pts


def above(d, r):
    import forts
    nat = NATIONS[d["nation"]]
    col, light = nat["army"], shade(nat["army"], 1.18)
    wallc = GRASS if d["earth"] or not d["up"] else WALLS[d["wall"]]
    if d["camo"]:
        wallc = "#7C8060"
    coast, legs, site = d["kind"] == forts.COAST_FORT, d["site"] == forts.LEGS, d["site"]
    L, W = d["long"], d["wide"]
    at, (bw, bh), guns = spots(d, r)
    c, long = d["gun"] / 100, d["gun"] / 100 * d["barrel"]
    u = max(1.0, L / 90)  # small things are drawn a little bigger on a big fort, so they can be seen
    s, y = [], W / 2 + 1.5 * u
    side_ = L / 2 + 4 * u
    if d["plan"] == forts.STAR and d["ditch"]:  # the ditch goes all the way round
        y, side_ = y + d["ditch"], side_ + d["ditch"]
    extras = (d["ditch"] + 2 * u) * (bool(d["ditch"]) and d["plan"] != forts.STAR) + 4 * u * bool(d["trench"]) + (4 * u) * d["teeth"] + 1.3 * u * math.ceil(d["wire"] / 2) + 4 * u * bool(d["mines"])
    shore = y + extras + 2 * u
    sea = (8 + 4 * bool(d.get("seamines")) + 3 * bool(d.get("boom"))) * u
    # land and sea
    if legs or site == forts.ISLAND:
        m = 7 * u
        s.append(rect(-side_ - m, -W / 2 - m, side_ + m, shore + sea, SEA, SEA, 0))
        if not legs:
            s.append(poly([(side_ * 1.03 * math.cos(q * math.pi / 14) * (1 + 0.05 * (q * 7 % 5 - 2) / 2), (shore + W / 2) / 2 - W / 2 - 0.2 * u + (shore + W / 2 + 5 * u) / 2 * math.sin(q * math.pi / 14) * (1 + 0.04 * (q * 5 % 7 - 3) / 3)) for q in range(28)], SAND, shade(SAND, 0.8)))
    else:
        s.append(rect(-side_, -W / 2 - 3 * u - (d["ditch"] if d["plan"] == forts.STAR else 0), side_, shore, "#B9AE95" if site == forts.TOWN else "#A39B8B" if site == forts.ROCK else "#B9B98C", "#8E8A68"))
        if coast:
            s.append(rect(-side_, shore, side_, shore + sea, SEA, SEA, 0))
            edge = [(-side_ + 2 * side_ * i / 24, shore + (math.sin(i * 0.9) + 0.6 * math.sin(i * 2.3)) * 0.45 * u) for i in range(25)]
            s.append(poly([(-side_, shore - 2.2 * u), *edge, (side_, shore - 2.2 * u)], SAND if site != forts.CLIFF else "#8E8778", shade(SAND, 0.75)))
        elif site == "River bank":
            s.append(rect(-side_, shore - 1.5 * u, side_, shore + 5 * u, SEA, shade(SEA, 0.8)))
        elif site == forts.TOWN:
            for i in range(9):
                x = -side_ + 2 * side_ * (i + 0.5) / 9
                s.append(rect(x - side_ / 13, shore + 0.5 * u, x + side_ / 13, shore + (3.5 + i * 5 % 3) * u, ("#A98A70", "#B59A80", "#9A7C64")[i % 3]))
    # in front of it
    star = lambda k: [(k * L / 2 * (1 if i % 2 == 0 else 0.68) * math.cos(math.pi / 2 + math.pi * i / 5), k * W / 2 * (1 if i % 2 == 0 else 0.68) * math.sin(math.pi / 2 + math.pi * i / 5)) for i in range(10)]
    if d["ditch"]:
        if d["plan"] == forts.STAR:
            s.append(poly(star(1 + 2 * d["ditch"] / min(L, W)), "#7B6D4E"))
        else:
            s.append(rect(-side_ + u, y, side_ - u, y + d["ditch"], "#7B6D4E"))
            y += d["ditch"] + 2 * u
    if d["trench"]:
        n = max(6, int(2 * side_ / (4 * u)))
        zig = [(-side_ + u + (2 * side_ - 2 * u) * i / n, y + u + (1.3 * u if i % 4 in (1, 2) else 0)) for i in range(n + 1)]
        s += [("thick", zig, "#8B7650", 1.5 * u), ("thick", zig, "#4B4030", 0.8 * u)]
        for i in (n // 4, 3 * n // 4):
            s.append(("thick", [zig[i], (zig[i][0] * 0.8, W / 2 - bh * 0.1)], "#4B4030", 0.6 * u))
        y += 4 * u
    if d["teeth"]:
        for j in range(2):
            s += [rect(x - 0.55 * u, y + j * 1.7 * u, x + 0.55 * u, y + (j * 1.7 + 1.1) * u, WALLS["Concrete"]) for x in [-side_ + u + (1.9 * i + 0.9 * j) * u for i in range(int(2 * (side_ - u) / (1.9 * u)))]]
        y += 4 * u
    for i in range(math.ceil(d["wire"] / 2)):
        n = int(2 * side_ / (1.4 * u))
        s.append(line([(-side_ + u + (2 * side_ - 2 * u) * q / n, y + (0.5 * u if q % 2 else 0)) for q in range(n + 1)], WIRE, 1))
        y += 1.3 * u
    if d["mines"]:
        n = min(60, max(8, d["mines"] // 25))
        s += [oval(-side_ + 2 * u + (2 * side_ - 4 * u) * (q + 0.5) / n, y + (0.6 + 1.1 * (q * 7 % 3)) * u, 0.32 * u, 0.32 * u, DARK) for q in range(n)]
    # the fort
    if d["plan"] == forts.STAR:
        s += [poly(star(1), wallc), poly(star(0.8), shade(wallc, 0.85)), rect(-L * 0.13, -W * 0.13, L * 0.13, W * 0.13, WALLS[d["wall"]])]
    else:
        joined = d["tunnel"] or d["down"] or d["plan"] in (forts.ROW, forts.RING)
        if len(at) > 1 and joined:
            loop = at + at[:1] if d["plan"] == forts.RING else sorted(at)
            s.append(("thick", loop, shade(wallc, 0.82), min(3 * u, bh * 0.35)))
        for x, v in at:
            s.append(rect(x - bw / 2, v - bh / 2, x + bw / 2, v + bh / 2, wallc))
            k = min(d["thick"], bw * 0.3, bh * 0.3)
            s.append(rect(x - bw / 2 + k * 0.5, v - bh / 2 + k * 0.5, x + bw / 2 - k * 0.5, v + bh / 2 - k * 0.5, shade(wallc, 1.07), shade(wallc, 0.75)))
    for x, v, a in guns:
        g = []
        if d["mount"] == forts.TURRET:
            half = forts.turret_half(d) * d["tsize"] / 100
            n = turrets.columns(d, d["per"])
            g.append(oval(x, v, half * 1.15, half * 1.15, shade(wallc, 0.7)))
            g += [("thick", [(x, v + (i - (n - 1) / 2) * half * 0.5), (x + long, v + (i - (n - 1) / 2) * half * 0.5)], INK, max(c * 1.5, 0.12 * u)) for i in range(n)]
            g += turrets.top(d, x, v, half, half * 0.85, 1, light, col)
        else:
            q = max(1.2, c * 9) * (1 + 0.25 * (d["per"] - 1))
            hid = d["mount"] == forts.CASEMATE
            gx = x + (bh / 2 - q if hid else 0)
            if not hid:
                g.append(oval(x, v, q * 1.5, q * 1.5, "#8F8A7C"))
            g += [("thick", [(gx - c * 4, v + (i - (d["per"] - 1) / 2) * q * 0.7), (gx + long * 0.9, v + (i - (d["per"] - 1) / 2) * q * 0.7)], INK, max(c * 1.7, 0.12 * u)) for i in range(d["per"])]
            g.append(rect(gx - q * 0.6, v - q * 0.7, gx + q * 0.3, v + q * 0.7, light))
        s += turned(g, a, x, v)
    places = [(x + bw * (0.5 - 0.0) * f, v + bh * 0.3) for x, v in at for f in (-0.8, 0.8)]
    if d["plan"] == forts.STAR:
        places = [(0.8 * x, 0.8 * v) for x, v in star(1)]
    for i in range(min(d["sec"], 24)):  # smaller guns poke out of the front and sides
        x, v = places[i % len(places)]
        x += (i // len(places)) * 1.5 * u * (-1 if x > 0 else 1)
        k = d["seccal"] / 100
        s += [("thick", [(x, v), (x, v + max(k * 38, 2.2 * u))], INK, max(k * 1.5, 0.14 * u)), oval(x, v, max(0.8, 0.5 * u), max(0.8, 0.5 * u), light)]
    for i in range(min(d["mgs"], 24)):
        n = min(d["mgs"], 24)
        x, v = -L / 2 + L * (i + 0.5) / n, W / 2 + 0.6 * u
        if d["plan"] == forts.STAR:
            x, v = (0.88 * q for q in star(1)[(i * 2 + (i >= 5)) % 10])
        s += [line([(x, v), (x, v + 1.1 * u)], INK, 2), oval(x, v, 0.5 * u, 0.5 * u, col)]
    for i in range(min(d["aa"], 30)):
        n = min(d["aa"], 30)
        x, v = -L * 0.46 + L * 0.92 * (i + 0.5) / n, -W / 2 + (1.1 + 1.6 * (i % 2)) * u
        s += [oval(x, v, 0.75 * u, 0.75 * u, "#8F8A7C"), line([(x - 0.15 * u, v - 0.2 * u), (x - 0.15 * u, v + 1.1 * u)], INK, 1), line([(x + 0.15 * u, v - 0.2 * u), (x + 0.15 * u, v + 1.1 * u)], INK, 1)]
    if coast:
        for i in range(d["lights"]):
            x = -side_ * 0.94 + 2 * side_ * 0.94 * (i + 0.5) / d["lights"]
            v = shore - 1.6 * u if not legs else W / 2
            s += [poly([(x - 0.3 * u, v), (x + 0.3 * u, v), (x + 2.2 * u, v + 6 * u), (x - 2.2 * u, v + 6 * u)], "#F4E9AE", "#F4E9AE", 0), oval(x, v, 0.6 * u, 0.6 * u, light)]
        if d["tubes"]:
            for i in range(d["tubes"]):
                x = (i - (d["tubes"] - 1) / 2) * 1.5 * u
                s.append(("thick", [(x, shore - 2 * u), (x, shore + 1.8 * u)], STEEL, 0.7 * u))
        if d["boom"]:
            n = int(2 * side_ / (2 * u))
            v = shore + 6.5 * u
            s += [line([(-side_, v), (side_, v)], DARK, 1)] + [oval(-side_ + 2 * side_ * (q + 0.5) / n, v, 0.45 * u, 0.45 * u, "#B5472F") for q in range(n)]
        if d["seamines"]:
            n = min(40, max(6, d["seamines"] // 8))
            s += [oval(-side_ + u + (2 * side_ - 2 * u) * (q + 0.5) / n, shore + sea - (1 + 1.3 * (q * 5 % 3)) * u, 0.5 * u, 0.5 * u, DARK) for q in range(n)]
    return s


def extent(shapes):
    xs = [q for kind, p, *_ in shapes for q in ((p[0], p[2]) if kind == "oval" else [a for a, _ in p])]
    ys = [q for kind, p, *_ in shapes for q in ((p[1], p[3]) if kind == "oval" else [b for _, b in p])]
    return max(xs) - min(xs), max(ys) - min(ys)


def bigger(shapes, k):
    return [(kind, tuple(q * k for q in p) if kind == "oval" else [(a * k, b * k) for a, b in p], *(style if kind != "thick" else (style[0], style[1] * k))) for kind, p, *style in shapes]


def views(d, r):
    """The cut is drawn at a bigger scale than the plan, or a big fort's rooms would be too small to see. The people show its size."""
    cut, plan = side(d, r), above(d, r)
    (w, h), (pw, ph) = extent(cut), extent(plan)
    return [("Cut through the middle, enemy on the right", bigger(cut, max(1, min(1.15 * pw / w, ph / h))), False), ("From above, enemy at the top", plan, False)]
