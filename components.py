"""Builders for the other parts of a vehicle: its guns, armour plate, suspension and radio.

Every result is compared with the standard part that Ship Maker fits when you don't choose one: 1 means the same.
"""
import math

import munitions as ammo
from ballistics import punch, shot_range, speed
from ship_draw import line, oval, person, poly, rect, ruler

INK, DARK, STEEL, LIGHT, BRASS, COPPER, RED, WOOD, RUBBER = "#25282B", "#35383B", "#7C838B", "#D7DBDD", "#C49A3A", "#A9683B", "#B5472F", "#9A7444", "#22231F"
pc = ammo.percent


def times(v):
    """How a number compares with the standard part, in words."""
    return pc(v)


def worked(v):
    return f"{v:,.0f} worker-weeks" if v >= 10 else f"{v:.1f} worker-weeks"


# --- guns --------------------------------------------------------------------------------------------------------
MAKES = {"Cast in one piece": (1.15, 0.85, 0.75), "Built up in layers": (1.0, 1.0, 1.0), "Stretched from the inside (very strong)": (0.84, 1.28, 1.35)}  # weight, strength, work
BREECHES = {  # shells a minute, weight, work, the biggest calibre it works for
    "Screw plug": (0.85, 0.95, 0.9, 99), "Sliding block": (1.0, 1.0, 1.0, 46), "Block that opens itself": (1.3, 1.04, 1.2, 22), "Automatic loader": (1.9, 1.5, 1.9, 21), "Drum, like a revolver": (3.0, 1.6, 2.1, 6.5)}
RIFLED, SMOOTH = "Rifled (spins the shell)", "Smooth (for finned darts)"
SIGHTS = {"Open sights": (0.84, 0.93), "Telescope": (1.0, 1.0), "Telescope with a rangefinder": (1.14, 1.15), "Rangefinder and gun computer": (1.28, 1.45)}  # aim, work
GUN = dict(kind="Vehicle gun", name="New gun", nation="Union", cal=7.5, barrel=30, charge=100, walls=100, make="Built up in layers", bore=RIFLED, breech="Sliding block", recoil=34, sight="Telescope", brake=False, fumes=False, liner=False, sleeve=False, **ammo.MAGIC)
GUN_PRESETS = {
    "Light tank gun": dict(GUN, cal=3.7, barrel=40, recoil=25),
    "Field gun for vehicles": dict(GUN),
    "Long anti-tank gun": dict(GUN, barrel=48, charge=125, walls=115, breech="Block that opens itself", brake=True, recoil=50),
    "Short infantry gun": dict(GUN, barrel=18, charge=65, walls=80, recoil=35),
    "Rapid-fire cannon": dict(GUN, cal=3, barrel=60, charge=110, breech="Drum, like a revolver", recoil=20),
    "Heavy tank gun": dict(GUN, cal=10, barrel=52, charge=120, walls=110, make="Stretched from the inside (very strong)", breech="Block that opens itself", sight="Telescope with a rangefinder", fumes=True, recoil=55),
    "Smooth tank gun": dict(GUN, cal=12, barrel=48, charge=130, walls=112, make="Stretched from the inside (very strong)", bore=SMOOTH, breech="Block that opens itself", sight="Rangefinder and gun computer", fumes=True, sleeve=True, recoil=45),
    "Destroyer gun": dict(GUN, cal=12, barrel=45, breech="Block that opens itself", recoil=50),
    "Cruiser gun": dict(GUN, cal=20.3, barrel=50, charge=105, breech="Screw plug", liner=True, recoil=70),
    "Battleship gun": dict(GUN, cal=38, barrel=45, breech="Screw plug", liner=True, recoil=110),
}
GUN_TABS = {
    "Barrel": [("cal", "Calibre", 1.5, 50, 0.1, "cm"), ("barrel", "Barrel length, in calibres", 8, 70, 1, "cal"), ("make", "How the barrel is made", list(MAKES)), ("walls", "Thickness of the barrel", 60, 160, 1, "%"), ("bore", "Inside of the barrel", [RIFLED, SMOOTH]), ("charge", "Strength of the charge", 40, 160, 1, "%")],
    "Loading": [("breech", "How it opens and loads", list(BREECHES)), ("recoil", "How far it slides back when fired", 8, 140, 1, "cm"), ("sight", "Sights", list(SIGHTS))],
    "Extras": [("brake", "Muzzle brake (less kick, more dust)"), ("fumes", "Fume extractor (keeps the crew's air clean)"), ("liner", "Lining you can swap when it wears out"), ("sleeve", "Heat sleeve (stops the barrel bending in the sun)")],
}
SHEET_GUNS = [(1.5, 12), (2, 18), (3.7, 50), (5, 80), (7.5, 140), (10.5, 220), (12, 290), (15.5, 480), (20.3, 4500), (30.5, 13500), (38, 22500), (50, 42000)]  # cm, worker-weeks with its mounting


def gun_work(cal):
    """What an ordinary gun of this calibre takes to build, read between the points above."""
    pts = SHEET_GUNS
    c = min(50, max(1.5, cal))
    for (a, x), (b, y) in zip(pts, pts[1:]):
        if c <= b:
            return math.exp(math.log(x) + (math.log(y) - math.log(x)) * (math.log(c) - math.log(a)) / (math.log(b) - math.log(a)))
    return pts[-1][1]


def gun_calc(d):
    bad, warn = [], []
    c, L = d["cal"], d["barrel"]
    heavy, strong, work = MAKES[d["make"]]
    rate, block, effort, biggest = BREECHES[d["breech"]]
    aim, glass = SIGHTS[d["sight"]]
    push, wall = d["charge"] / 100, d["walls"] / 100
    smooth = d["bore"] == SMOOTH
    strain = push / (strong * wall**0.8)
    if c > biggest:
        bad.append(f"That breech only works up to {biggest:g} cm. Choose another.")
    if strain > 1.22:
        bad.append("The barrel would burst. Use a weaker charge, thicker walls or a stronger make.")
    elif strain > 1.06:
        warn.append("The barrel is strained and wears out fast.")
    want = 14 + 2.6 * c * push  # cm of slide it would like
    short = d["recoil"] / want
    if short < 0.4:
        bad.append("It slides back too little, so each shot would tear it off its mounting.")
    elif short < 0.75:
        warn.append("With so little slide, it jolts the whole vehicle.")
    if L > 62:
        warn.append("A barrel this long droops and shakes.")
    if smooth and L < 35:
        warn.append("Finned darts need a long barrel to pay off.")
    if d["brake"]:
        warn.append("The muzzle brake kicks up dust that gives it away.")
    v = push**0.5 * (1.06 if smooth else 1)
    kick = v * (0.72 if d["brake"] else 1) * min(2.2, max(0.55, short**-0.6))
    steady = (0.90 if smooth else 1) * (1.05 if d["sleeve"] else 1) * (1 - 0.006 * max(0, L - 55))
    shots = (1400 if c < 6 else 900 if c < 16 else 300) * (1 / max(0.3, strain)) ** 2.5 * (1.5 if smooth else 1)
    kg = 6.0 * c * c * (0.4 + 0.6 * L / 30) * heavy * (0.25 + 0.75 * wall) * (0.8 + 0.2 * block) * (1.04 if d["brake"] else 1) * (1.05 if d["liner"] else 1) + 0.05 * 1000 * block * min(1, c / 5)
    plain = 6.0 * c * c * (0.4 + 0.6 * L / 30) + 50 * min(1, c / 5)
    rate *= 1.03 if d["fumes"] else 1
    own = gun_work(c) * (L / 35) ** 0.35 * work * effort * glass * (0.6 + 0.4 * wall) * (1.05 if d["brake"] else 1) * (1.04 if d["fumes"] else 1) * (1.15 if d["liner"] else 1) * (1.03 if d["sleeve"] else 1) * (1.1 if smooth else 1)
    fx = dict(cal=c, barrel=L, weight=kg / plain, rate=rate, aim=aim * steady, pen=v**1.3 * (1.12 if smooth else 1), reach=v**1.6 * (0.94 if smooth else 1), kick=kick)
    v0 = speed(L, 1.05) * v
    pen, far = punch(c, speed(L, 1.05)) * fx["pen"], shot_range(c, v0, 20)
    per_min = min(60, 15 * (7.7 / c) ** 1.05) * rate
    parts = {"Barrel": kg * 0.62, "Breech": kg * 0.16 * block, "Cradle": kg * 0.22}
    kg = sum(parts.values())
    kind = ("Smooth-bore gun" if smooth else "Automatic cannon" if c < 6.5 and rate > 2 else "Howitzer" if L < 24 else "Long gun" if L >= 45 else "Gun")
    return dict(ok=not bad, bad=bad, warn=warn, parts=parts, capacity=kg, total=kg, spare=0, type=kind, kg=kg, v=v0, pen=pen, far=far, rate=per_min, shots=shots, fx=fx, own=own, power=min(99, 30 * (fx["pen"] * fx["rate"] ** 0.5 * fx["aim"]) ** 0.9), cost=own / 100, hours=0, years=0, months=0,
        hints={"Barrel": f"Against a standard gun this size. Armour beaten: {pc(fx['pen']).lower()}. Range: {pc(fx['reach']).lower()}. Weight: {pc(fx['weight']).lower()}.", "Loading": f"It wants about {want:.0f} cm of slide. Kick: {pc(kick).lower()} than normal." if round((kick - 1) * 100) else f"It wants about {want:.0f} cm of slide."})


def gun_stats(d, r, money, imbue):
    fx = r["fx"]
    return [("Weight", ammo.kilos(r["kg"])), ("Shell speed", f"{r['v']:.0f} m/s"), ("Armour beaten at 500 m", f"{r['pen']:.0f} mm"), ("Range at 20°", f"{r['far']:.1f} km"), ("Shells a minute", f"{r['rate']:.1f}" if r["rate"] < 10 else f"{r['rate']:.0f}"), ("Aim against standard", pc(fx["aim"])),
            ("Kick against standard", pc(fx["kick"])), ("Shots before it wears out", f"{r['shots']:,.0f}"), ("Barrel length", f"{d['cal'] * d['barrel'] / 100:.2f} m"), ("Work to build one", worked(r["own"])), ("Cost", ""), ("Quality score", f"{r['power']:.0f}")]


def gun_card(d, r):
    return [f"**Barrel:** {d['cal']:g} cm, L/{d['barrel']}, {d['bore'].split(' (')[0].lower()}, {d['make'].split(' (')[0].lower()}  ", f"**Breech:** {d['breech'].lower()}  ", f"**Sights:** {d['sight'].lower()}  ", f"**Charge:** {d['charge']}%  "]


def gun_views(d, r):
    c = d["cal"] / 100
    L = c * d["barrel"]
    t = c * (0.5 + 0.55 * d["walls"] / 100)
    s = [poly([(0, t * 1.15), (L * 0.35, t), (L, c * 0.5 + (t - c * 0.5) * 0.45), (L, -c * 0.5 - (t - c * 0.5) * 0.45), (L * 0.35, -t), (0, -t * 1.15)], STEEL)]
    if d["make"].startswith("Built"):
        s += [rect(-c * 0.2, -t * 1.35, L * 0.22, t * 1.35, STEEL), rect(L * 0.22, -t * 1.16, L * 0.45, t * 1.16, STEEL)]
    if d["sleeve"]:
        s += [rect(L * (0.5 + 0.15 * i), -t * 1.05, L * (0.64 + 0.15 * i), t * 1.05, "#4E6B3A") for i in range(3)]
    if d["fumes"]:
        s.append(rect(L * 0.62, -t * 1.45, L * 0.74, t * 1.45, DARK))
    if d["brake"]:
        s += [rect(L, -t * 1.2, L + c * 0.7, t * 1.2, DARK), rect(L + c * 1.0, -t * 1.2, L + c * 1.6, t * 1.2, DARK), rect(L + c * 0.7, -t * 0.6, L + c, t * 0.6, INK)]
    b = c * 2.3
    s += [rect(-b, -t * 1.7, -c * 0.1, t * 1.7, DARK)]
    k = d["breech"]
    if k.startswith("Screw"):
        s += [oval(-b, 0, c * 0.35, c * 0.62, BRASS), line([(-b, 0), (-b - c * 0.9, -c * 0.7)], INK, 4)]
    elif k.startswith("Drum"):
        s += [oval(-b * 1.15, 0, c * 1.1, t * 3.0, BRASS), *[line([(-b * 1.15 - c, t * 2.2 * q), (-b * 1.15 + c, t * 2.2 * q)], INK, 2) for q in (-0.8, -0.3, 0.3, 0.8)]]
    else:
        s.append(rect(-b * 0.75, -t * 2.1, -b * 0.35, t * 2.1, BRASS))
        if k.startswith("Auto"):
            s += [rect(-b * 2.9, -t * 2.2, -b * 1.05, t * 2.2, DARK), *[rect(-b * 2.75, t * (-1.9 + 0.95 * i), -b * 1.2, t * (-1.25 + 0.95 * i), BRASS) for i in range(4)]]
        elif "itself" in k:
            s.append(line([(-b * 0.55, t * 2.1), (-b * 0.55, t * 2.9), (c, t * 2.9), (c, t * 1.4)], INK, 3))
    slide = d["recoil"] / 100
    y = -t * 2.3 - c * 0.25
    s += [rect(-c * 0.2, y - c * 0.28, -c * 0.2 + slide * 1.6 + c, y + c * 0.28, "#4E6B3A"), rect(-c * 0.2 + slide * 1.6 + c, y - c * 0.12, -c * 0.2 + slide * 2.1 + c * 1.6, y + c * 0.12, LIGHT), rect(c * 1.2, y - c * 1.0, c * 2.6, y - c * 0.28, INK)]
    if "Telescope" in d["sight"] or "Range" in d["sight"]:
        s.append(rect(-b * 0.5, t * 2.5, c * 2.2, t * 2.5 + c * 0.28, INK))
    if "angefinder" in d["sight"]:
        s.append(rect(-b * 0.1, t * 2.5 + c * 0.35, c * 0.9, t * 2.5 + c * 1.1, INK))
    big = L > 2
    under = y - c * 1.1
    if big:
        s += person(-b * (3.2 if k.startswith("Auto") else 1.9) - 0.5, under)
    s += ruler(c * 3, under, 1.0 if big else 0.5)
    f = [oval(0, 0, t, t, STEEL), oval(0, 0, c / 2, c / 2, INK)]
    if d["bore"] == RIFLED:
        for i in range(16):
            a = 2 * math.pi * i / 16
            f.append(line([(c * 0.5 * math.cos(a), c * 0.5 * math.sin(a)), (c * 0.43 * math.cos(a + 0.1), c * 0.43 * math.sin(a + 0.1))], LIGHT, 2))
    if d["liner"]:
        f.insert(1, oval(0, 0, c * 0.60, c * 0.60, BRASS))
    grow = min(6.0, max(1.0, L * 0.12 / t))  # drawn bigger, so you can see the grooves
    f = [(a, tuple(v * grow for v in p) if a == "oval" else [(x * grow, y * grow) for x, y in p], *st) for a, p, *st in f]
    return [("Side", s, False), (f"Down the barrel, {grow:.0f} times bigger" if grow > 1.4 else "Down the barrel", f, False)]


# --- armour plate ------------------------------------------------------------------------------------------------
STEELS = {  # stops shots, weight, work, colour, best hardness
    "Mild steel (ordinary)": (0.72, 1.0, 0.55, "#8A8F94", 180), "Nickel-chrome steel": (1.0, 1.0, 1.0, "#7C838B", 320), "Manganese steel (tough, hard to cut)": (0.96, 1.01, 1.15, "#6E7672", 260),
    "Face-hardened steel (hard outside)": (1.20, 1.0, 1.55, "#5F676E", 480), "Molybdenum alloy steel": (1.14, 1.0, 1.30, "#737F88", 340), "Cast steel": (0.90, 1.0, 0.80, "#83827C", 270), "Aluminium alloy": (0.44, 0.35, 1.05, "#B9C0C5", 130)}
JOINS = {"Bolts": (0.93, 1.05, 0.90), "Rivets": (1.0, 1.0, 1.0), "Welds": (1.06, 0.95, 1.10), "Slots together, then welded": (1.10, 0.96, 1.30), "Cast in one piece": (1.06, 0.97, 0.90)}  # strength, weight, work
LININGS = {"Nothing": (0, 0, 1.0), "Wood": (0.25, 0.008, 1.02), "Rubber": (0.45, 0.012, 1.08), "Woven cloth": (0.7, 0.006, 1.15)}  # splinters caught, weight in t/m², work
PLATE = dict(kind="Armour plate", name="New armour", nation="Union", steel="Nickel-chrome steel", join="Rivets", hard=320, nickel=3, chrome=1, thick=40, layers=1, gap=0, lining="Nothing", tiles=False, bars=False, **ammo.MAGIC)
PLATE_PRESETS = {
    "Cheap riveted plate": dict(PLATE, steel="Mild steel (ordinary)", hard=180, nickel=0, chrome=0),
    "Riveted nickel-chrome plate": dict(PLATE),
    "Face-hardened plate": dict(PLATE, steel="Face-hardened steel (hard outside)", hard=480, nickel=4, chrome=2),
    "Welded alloy plate": dict(PLATE, steel="Molybdenum alloy steel", join="Welds", hard=340, nickel=2),
    "Cast armour": dict(PLATE, steel="Cast steel", join="Cast in one piece", hard=270),
    "Light aluminium plate": dict(PLATE, steel="Aluminium alloy", join="Welds", hard=130, nickel=0, chrome=0),
    "Spaced plate with lining": dict(PLATE, steel="Molybdenum alloy steel", join="Slots together, then welded", hard=340, layers=2, gap=90, lining="Woven cloth"),
}
PLATE_TABS = {
    "Steel": [("steel", "Made from", list(STEELS)), ("hard", "Hardness", 120, 650, 10, "HB"), ("nickel", "Nickel in it", 0, 8, 0.1, "%"), ("chrome", "Chrome in it", 0, 5, 0.1, "%"), ("join", "Held together by", list(JOINS))],
    "Layers": [("layers", "Layers", 1, 4, 1, ""), ("gap", "Gap between the layers", 0, 300, 5, "mm"), ("lining", "Lining inside", list(LININGS)), ("thick", "Thickness shown here (it scales to fit anything)", 5, 400, 1, "mm")],
    "Extras": [("tiles", "Ceramic tiles on the front"), ("bars", "Cage of bars (sets off rockets early)")],
}


def plate_calc(d):
    bad, warn = [], []
    stop, heavy, work, _, best = STEELS[d["steel"]]
    hold, more, effort = JOINS[d["join"]]
    catch, lin, trim = LININGS[d["lining"]]
    soft = d["steel"].startswith(("Mild", "Alum"))
    off = (d["hard"] - best) / best
    stop *= max(0.45, 1 - (0.55 if off < 0 else 0.30) * off * off - 0.10 * abs(off)) * (1 + (0.022 * min(4, d["nickel"]) + 0.030 * min(3, d["chrome"]) - 0.096) * (0.3 if soft else 1) * 1.0)
    brittle = max(0, (d["hard"] - 380) / 260) * (1.0 if not d["steel"].startswith("Face") else 0.6) * (1 - 0.06 * min(5, d["nickel"]))
    n = d["layers"]
    spaced = n > 1 and d["gap"] > 0
    stop *= hold * (1 - 0.05 * (n - 1))  # thin plates add up to less than one thick one
    rocket = (1 + 0.5 * min(1, d["gap"] / 150) * (n - 1) ** 0.5 if spaced else 1) * (1.25 if d["bars"] else 1) * (1.35 if d["tiles"] else 1)
    stop *= 1 + 0.06 * spaced * min(1, d["gap"] / 100)
    weight = heavy * more * (1.05 + 0.02 * n if spaced else 1) + lin / (0.00785 * 40) + 0.05 * d["bars"]
    if d["tiles"]:
        stop *= 1.18
        weight += 0.06
    safe = 1 - (1 - catch) * (0.55 + 0.45 * min(1, brittle)) * (0.8 if d["join"] in ("Welds", "Slots together, then welded", "Cast in one piece") else 1.15)
    safe = max(0.02, min(0.95, safe))
    if d["join"] == "Cast in one piece" and d["steel"] != "Cast steel":
        bad.append("Only cast steel can be cast in one piece. Choose another way to join it.")
    if d["join"] in ("Welds", "Slots together, then welded") and (d["hard"] > 430 or d["steel"].startswith("Mang")):
        bad.append("Steel this hard cracks along the welds. Make it softer, or use rivets.")
    if d["join"] == "Rivets":
        warn.append("Hit rivets fly around inside like bullets.")
    if brittle > 0.55:
        warn.append("So hard that it can shatter like glass.")
    if d["gap"] and n == 1:
        warn.append("A gap needs at least two layers.")
    if n > 1 and not d["gap"]:
        warn.append("Layers with no gap are weaker than one solid plate.")
    if d["nickel"] > 5:
        warn.append("Past about 4% nickel, it only gets dearer.")
    if d["tiles"]:
        warn.append("Ceramic tiles shatter, so each one only stops one hit.")
    factor = work * effort * trim * (1 + 0.05 * (d["nickel"] - 3) * (d["nickel"] > 3) + 0.035 * min(3, d["nickel"]) - 0.105 * (not soft) + 0.05 * d["chrome"] - 0.05 * (not soft)) * (1 + 0.10 * (n - 1) + 0.05 * spaced) * (1 + 0.25 * max(0, d["hard"] - 400) / 200) * (1.45 if d["tiles"] else 1) * (1.05 if d["bars"] else 1)
    fx = dict(strong=stop, weight=weight, work=max(0.3, factor), safe=safe, rocket=rocket)
    kg = d["thick"] * 7.85 * weight
    parts = {"Plate": kg - lin * 1000 if lin * 1000 < kg else kg * 0.5, "Lining": min(kg * 0.5, lin * 1000)}
    name = {"Mild": "Mild steel", "Nickel-chrome": "Nickel-chrome", "Manganese": "Manganese steel", "Face-hardened": "Face-hardened", "Molybdenum": "Alloy steel", "Cast": "Cast steel", "Aluminium": "Aluminium"}[d["steel"].split()[0]]
    return dict(ok=not bad, bad=bad, warn=warn, parts=parts, capacity=kg, total=kg, spare=0, type=f"{'Spaced ' + name[0].lower() + name[1:] if spaced else name} armour", kg=kg, fx=fx, safe=safe, own=WORK_TONNE * fx["work"], power=min(99, 45 * stop / weight**0.5 * (0.7 + 0.5 * safe)), cost=factor, hours=0, years=0, months=0,
        hints={"Steel": f"Stops shots like {stop * d['thick']:.0f} mm of standard plate. This steel works best at a hardness of about {best}.", "Layers": f"{d['thick'] / n:.0f} mm in each layer. Gaps make rockets and shaped charges go off too soon."})


WORK_TONNE = 18.0  # worker-weeks for a tonne of standard plate, from a medium tank on the sheet


def plate_stats(d, r, money, imbue):
    fx = r["fx"]
    return [("Weight of a square metre", ammo.kilos(r["kg"])), ("As good as standard plate", f"{fx['strong'] * d['thick']:.0f} mm thick"), ("Strength for its thickness", pc(fx["strong"])), ("Strength for its weight", pc(fx["strong"] / fx["weight"])), ("Weight against standard", pc(fx["weight"])),
            ("Against rockets", pc(fx["rocket"])), ("Splinters caught", f"{r['safe'] * 100:.0f}%"), ("Hardness", f"{d['hard']} HB"), ("Work against standard", pc(fx["work"])), ("Work for each tonne", worked(r["own"])), ("Cost", ""), ("Quality score", f"{r['power']:.0f}")]


def plate_card(d, r):
    return [f"**Steel:** {d['steel'].split(' (')[0].lower()}, {d['nickel']:g}% nickel, {d['chrome']:g}% chrome  ", f"**Joined by:** {d['join'].lower()}  ", f"**Layers:** {d['layers']}{', ' + str(d['gap']) + ' mm apart' if d['layers'] > 1 and d['gap'] else ''}, lined with {d['lining'].lower()}  "]


def plate_views(d, r):
    """A piece of the armour, cut through, and its face."""
    col = STEELS[d["steel"]][3]
    th = d["thick"] / 1000
    n = d["layers"]
    each, gap = th / n, d["gap"] / 1000 if n > 1 else 0
    H = max(0.35, th * 2.2, (n * each + (n - 1) * gap) * 1.3)
    s, x = [], 0
    if d["bars"]:
        s += [oval(-H * 0.22, H * (0.06 + 0.11 * i), H * 0.016, H * 0.016, DARK) for i in range(9)]
    if d["tiles"]:
        k = 6
        s += [rect(-H * 0.05, H * i / k + H * 0.005, 0, H * (i + 1) / k - H * 0.005, "#E9E6DC") for i in range(k)]
    for i in range(n):
        s.append(rect(x, 0, x + each, H, col))
        if d["steel"].startswith("Face") and i == 0:
            s.append(rect(x, 0, x + each * 0.28, H, "#3B4248"))
        if i < n - 1:
            if gap:
                s += [rect(x + each, H * q, x + each + gap, H * q + H * 0.02, DARK) for q in (0.15, 0.8)]
            x += each + gap
    end = x + each
    if d["join"] in ("Rivets", "Bolts"):
        for q in (0.25, 0.75):
            s += [oval(0, H * q, H * 0.02, H * 0.045, LIGHT), oval(end, H * q, H * 0.02, H * 0.045, LIGHT), line([(0, H * q + H * 0.02), (end, H * q + H * 0.02)], INK, 1), line([(0, H * q - H * 0.02), (end, H * q - H * 0.02)], INK, 1)]
    lin = {"Wood": (WOOD, 0.06), "Rubber": (RUBBER, 0.035), "Woven cloth": ("#D9C79A", 0.045)}.get(d["lining"])
    if lin:
        s.append(rect(end + H * 0.01, 0, end + H * (0.01 + lin[1]), H, lin[0]))
    # a shell arriving
    c = H * 0.10
    s.append(poly(ammo.profile(-H * 0.75, H * 0.5, c * 3.4, c, 0.5, 0.6), "#4B4F54"))
    s += [line([(-H * 0.95, H * 0.5 + c * q), (-H * 0.8, H * 0.5 + c * q)], "#8A8270", 2) for q in (-0.35, 0, 0.35)]
    s += ruler(-H * 0.3, -H * 0.06, 0.2 if H < 0.9 else 0.5)
    W = H * 1.3
    f = [rect(0, 0, W, H, col)]
    if d["tiles"]:
        f += [rect(W * i / 8, H * j / 6, W * (i + 1) / 8, H * (j + 1) / 6, "#E9E6DC") for i in range(8) for j in range(6)]
    if d["join"] in ("Rivets", "Bolts"):
        k = 7
        for i in range(k):
            for p in ((W * (i + 0.5) / k, H * 0.06), (W * (i + 0.5) / k, H * 0.94)):
                f.append(oval(*p, H * 0.022, H * 0.022, LIGHT) if d["join"] == "Rivets" else poly([(p[0] + H * 0.026 * math.cos(a * math.pi / 3), p[1] + H * 0.026 * math.sin(a * math.pi / 3)) for a in range(6)], LIGHT))
    elif d["join"] == "Cast in one piece":
        f += [oval(W * (0.13 + 0.37 * i), H * (0.3 + 0.35 * (i % 2)), W * 0.05, H * 0.02, "#6F6E69", "#6F6E69", 0) for i in range(3)]
    else:
        zig = [(W * 0.5 + (H * 0.012 if i % 2 else -H * 0.012), H * i / 24) for i in range(25)] if d["join"] == "Welds" else [(W * (0.47 if (i // 2) % 2 else 0.53), H * ((i + 1) // 2) / 6) for i in range(12)] + [(W * 0.5, H)]
        f.append(line(zig, LIGHT, 4))
    if d["bars"]:
        f += [rect(-W * 0.02, H * (0.05 + 0.11 * i), W * 1.02, H * (0.065 + 0.11 * i), DARK) for i in range(9)]
    return [("Cut through", s, False), ("Front", f, False)]


# --- suspension --------------------------------------------------------------------------------------------------
NO_SPRINGS = "None (bolted to the hull)"
SPRINGS = {  # smoothness, weight, work, longest travel in mm
    NO_SPRINGS: (0.35, 0.93, 0.60, 30), "Leaf springs": (0.95, 1.0, 1.0, 170), "Coil springs": (1.0, 1.0, 1.05, 210), "Cone springs (take up little room)": (1.02, 0.99, 1.10, 190),
    "Big coil springs inside the hull": (1.18, 1.10, 1.35, 420), "Torsion bars (twisting rods)": (1.15, 0.99, 1.45, 360), "Gas and oil": (1.28, 1.04, 2.10, 480)}
TYRES = {"Bare steel": (0.72, 0.96, 0.85), "Rubber": (1.0, 1.0, 1.0), "Steel with rubber inside": (0.92, 1.05, 1.1)}  # top speed, weight, work
LINKS = {"Cast steel": (1.0, 1.0, 1.0), "Manganese steel (lasts longest)": (1.0, 1.02, 1.12), "Steel with rubber pads": (1.08, 1.06, 1.25)}  # top speed, weight, work
BOXES = {"Sliding gears (crunchy)": (0.94, 0.85), "Gears that are always meshed": (1.0, 1.0), "Chooses the next gear in advance": (1.06, 1.35), "Automatic": (1.03, 1.7)}  # share of the power that gets through, work
STEERS = {"Brakes one side": (0.88, 0.85), "Lets go of one side and brakes it": (1.0, 1.0), "Geared steering": (1.06, 1.2), "Keeps power on both tracks": (1.14, 1.5)}  # handling, work
GEAR = dict(kind="Suspension", name="New suspension", nation="Union", springs="Leaf springs", travel=110, dampers=False, wheels=6, size=55, tyres="Rubber", overlap=False, link="Cast steel", pitch=14, spikes=20, sealed=False, box="Gears that are always meshed", gears=4, steer="Lets go of one side and brakes it", final=100, **ammo.MAGIC)
GEAR_PRESETS = {
    "Leaf springs, small wheels": dict(GEAR),
    "No springs (trench tank)": dict(GEAR, springs=NO_SPRINGS, travel=10, wheels=10, size=30, tyres="Bare steel", box="Sliding gears (crunchy)", gears=3, steer="Brakes one side", final=75),
    "Fast tank, big wheels": dict(GEAR, springs="Big coil springs inside the hull", travel=300, wheels=5, size=80, gears=5, final=125, box="Sliding gears (crunchy)"),
    "Cone springs, rubber pads": dict(GEAR, springs="Cone springs (take up little room)", travel=130, size=50, link="Steel with rubber pads", gears=5),
    "Torsion bars": dict(GEAR, springs="Torsion bars (twisting rods)", travel=240, dampers=True, size=70, gears=6, steer="Geared steering", sealed=True),
    "Heavy overlapping wheels": dict(GEAR, springs="Torsion bars (twisting rods)", travel=200, dampers=True, wheels=8, size=80, tyres="Steel with rubber inside", overlap=True, gears=8, box="Chooses the next gear in advance", steer="Geared steering"),
    "Gas and oil springs": dict(GEAR, springs="Gas and oil", travel=380, dampers=True, size=65, gears=6, box="Automatic", steer="Keeps power on both tracks", sealed=True, link="Steel with rubber pads"),
}
GEAR_TABS = {
    "Springs": [("springs", "Springs", list(SPRINGS)), ("travel", "How far a wheel can move", 5, 480, 5, "mm"), ("dampers", "Dampers (stop it bouncing)")],
    "Wheels": [("wheels", "Wheels on each side", 3, 12, 1, ""), ("size", "Wheel height", 20, 110, 1, "cm"), ("tyres", "Tyres", list(TYRES)), ("overlap", "Wheels that overlap (spread the weight)")],
    "Tracks": [("link", "Track links", list(LINKS)), ("pitch", "Length of each link", 6, 30, 1, "cm"), ("spikes", "Grips on the links", 0, 80, 1, "mm"), ("sealed", "Sealed, oiled pins")],
    "Gears": [("box", "Gearbox", list(BOXES)), ("gears", "Forward gears", 2, 12, 1, ""), ("final", "Geared for speed (low pulls harder)", 50, 180, 1, "%"), ("steer", "Steers by", list(STEERS))],
}


def gear_calc(d):
    bad, warn = [], []
    soft, heavy, work, most = SPRINGS[d["springs"]]
    fast, w1, k1 = TYRES[d["tyres"]]
    f2, w2, k2 = LINKS[d["link"]]
    through, k3 = BOXES[d["box"]]
    handle, k4 = STEERS[d["steer"]]
    bare = d["springs"] == NO_SPRINGS
    if d["travel"] > most:
        bad.append(f"These springs only let a wheel move {most} mm.")
    ride = soft * (1 if bare else (min(most, d["travel"]) / 110) ** 0.32) * (1.10 if d["dampers"] else 1) * (0.9 + 0.1 * d["size"] / 55)
    spread = (d["wheels"] / 6 * (1.3 if d["overlap"] else 1)) ** 0.30 * (d["size"] / 55) ** 0.12  # how evenly the tracks press down
    if not d["overlap"] and (d["size"] / 100) * d["wheels"] > 6.2:
        bad.append("The wheels don't fit side by side. Use fewer, smaller or overlapping ones.")
    if d["overlap"]:
        warn.append("To change an inner wheel, you have to take the outer ones off. Mud freezes between them too.")
    top = fast * f2 * ride**0.45 * (d["final"] / 100) ** 0.8 * (1 + 0.02 * (d["gears"] - 4)) * (1 - 0.012 * max(0, d["pitch"] - 14))
    pull = through * (1 + 0.035 * (min(8, d["gears"]) - 4)) * (1.04 if d["sealed"] else 1) * (1 if d["final"] <= 130 else 1 - 0.004 * (d["final"] - 130))
    grip = 0.90 + 0.10 * min(2, d["spikes"] / 20) ** 0.7 + (100 - min(130, d["final"])) * 0.002
    weight = heavy * (0.72 + 0.28 * w1 * d["wheels"] / 6 * (d["size"] / 55) ** 1.4) * (0.85 + 0.15 * w2) * (1.06 if d["overlap"] else 1)
    trust = 0.90 * (0.97 if d["overlap"] else 1) * (1.05 if d["sealed"] else 1) * (1.05 if d["link"].startswith("Mang") else 1) * (0.93 if d["box"].startswith("Sliding") else 1) * (0.94 if d["box"] == "Automatic" else 1) * (1.03 if d["dampers"] else 1) * (0.95 if bare else 1) * (1 - 0.01 * max(0, d["gears"] - 6))
    trust = min(0.99, trust)
    if d["spikes"] > 50:
        warn.append("Grips this deep tear up roads and shake the crew.")
    if d["gears"] > 8 and d["box"].startswith("Sliding"):
        warn.append("That many crunchy gears wear out the driver as well as the gearbox.")
    if d["tyres"] == "Bare steel":
        warn.append("Steel wheels on steel tracks can be heard for kilometres.")
    if bare:
        warn.append("With no springs, every bump goes straight through the crew.")
    factor = (0.45 * work * (1.08 if d["dampers"] else 1) + 0.30 * k1 * k2 * (d["wheels"] / 6) ** 0.5 * (1.12 if d["overlap"] else 1) * (1.1 if d["sealed"] else 1) + 0.25 * k3 * k4 * (1 + 0.04 * (d["gears"] - 4)))
    fx = dict(top=top, ride=ride, pull=pull, grip=grip, weight=weight, spread=spread, handle=handle, trust=trust / 0.9, work=factor, sprung=not bare)
    kg = 2400 * weight  # for a 10-tonne tank
    parts = {"Springs": kg * 0.25, "Wheels": kg * 0.25, "Tracks": kg * 0.35, "Gears": kg * 0.15}
    kind = {NO_SPRINGS: "Unsprung tracks", "Gas and oil": "Gas-sprung tracks"}.get(d["springs"], d["springs"].split(" (")[0].split(" inside")[0].replace("Big coil springs", "Big-wheel springs") + " suspension")
    return dict(ok=not bad, bad=bad, warn=warn, parts=parts, capacity=kg, total=kg, spare=0, type=kind, kg=kg, fx=fx, trust=trust, own=40 * factor, power=min(99, 42 * ride**0.6 * pull * handle * (trust / 0.9)), cost=factor, hours=0, years=0, months=0,
        hints={"Springs": f"Smoothness: {pc(ride).lower()} than standard." if round((ride - 1) * 100) else "As smooth as the standard one.", "Gears": "Wheeled cars use the springs and gears, but not the tracks.", "Wheels": f"Ground pressure: {pc(1 / spread).lower()} than standard." if round((1 / spread - 1) * 100) else "Presses on the ground like the standard one."})


def gear_stats(d, r, money, imbue):
    fx = r["fx"]
    return [("Top speed", pc(fx["top"])), ("Rough ground speed", pc(fx["ride"] ** 0.6)), ("Power that gets through", pc(fx["pull"])), ("Grip", pc(fx["grip"])), ("Handling", pc(fx["handle"])), ("Ground pressure", pc(1 / fx["spread"])), ("Weight", pc(fx["weight"])),
            ("Weight on a 10 t tank", ammo.kilos(r["kg"])), ("Reliability", f"{r['trust'] * 100:.0f}%"), ("Work against standard", pc(fx["work"])), ("Cost", ""), ("Quality score", f"{r['power']:.0f}")]


def gear_card(d, r):
    return [f"**Springs:** {d['springs'].split(' (')[0].lower()}, {d['travel']} mm of travel  ", f"**Wheels:** {d['wheels']} on each side, {d['size']} cm, {d['tyres'].lower()}{', overlapping' if d['overlap'] else ''}  ", f"**Gearbox:** {d['gears']} gears, {d['box'].split(' (')[0].lower()}  ", f"**Steers by:** {d['steer'][0].lower() + d['steer'][1:]}  "]


def gear_views(d, r):
    R = d["size"] / 200
    n = d["wheels"]
    step = max(2.05 * R, 3.9 / n) if not d["overlap"] else max(R * 1.25, 3.9 / n)
    long = step * (n - 1)
    th = 0.05
    top = th + R * 2 + d["travel"] / 1000 * 0.5 + 0.32
    a, b = -R - 0.55, long + R + 0.55
    rim = 0.30
    belt = [(0 - R * 0.3, 0), (long + R * 0.3, 0), (b + 0.1, top - rim * 1.3), (b + 0.02, top - 0.05), (b - 0.28, top), (a + 0.28, top), (a - 0.02, top - 0.05), (a - 0.1, top - rim * 1.3)]
    s = [poly([(a + 0.1, top + 0.10), (b - 0.1, top + 0.10), (b - 0.2, top + 0.42), (a + 0.3, top + 0.42)], "#8E9A78"), line(belt + [belt[0]], INK, 2)]
    whole = belt + [belt[0]]
    p = d["pitch"] / 100
    for (x0, y0), (x1, y1) in zip(whole, whole[1:]):  # the links, one by one
        k = max(1, round(math.hypot(x1 - x0, y1 - y0) / p))
        nx, ny = (y1 - y0) / math.hypot(x1 - x0, y1 - y0), -(x1 - x0) / math.hypot(x1 - x0, y1 - y0)
        for i in range(k):
            u, v = (i + 0.08) / k, (i + 0.92) / k
            A, B = (x0 + (x1 - x0) * u, y0 + (y1 - y0) * u), (x0 + (x1 - x0) * v, y0 + (y1 - y0) * v)
            s.append(poly([A, B, (B[0] + nx * th, B[1] + ny * th), (A[0] + nx * th, A[1] + ny * th)], "#4B4F54" if not d["link"].startswith("Steel") else RUBBER))
            g = d["spikes"] / 1000
            if g > 0.004:
                M = ((A[0] + B[0]) / 2, (A[1] + B[1]) / 2)
                s.append(("thick", [(M[0] + nx * th, M[1] + ny * th), (M[0] + nx * (th + g), M[1] + ny * (th + g))], INK, p * 0.16))
    s += [oval(a + 0.27, top - rim, rim * 0.92, rim * 0.92, STEEL), oval(b - 0.27, top - rim, rim * 0.92, rim * 0.92, STEEL)]
    for cx in (a + 0.27, b - 0.27):
        s += [oval(cx + rim * 0.6 * math.cos(i * math.pi / 3), top - rim + rim * 0.6 * math.sin(i * math.pi / 3), 0.03, 0.03, INK) for i in range(6)]
    mount = top + 0.12
    for i in range(n):
        x = step * i
        k = d["springs"]
        y = R
        if k.startswith("Leaf"):
            s += [line([(x - step * 0.45, mount - 0.10 - 0.03 * j), (x, mount - 0.16 - 0.03 * j), (x + step * 0.45, mount - 0.10 - 0.03 * j)], DARK, 3) for j in range(3)] + [("thick", [(x, mount - 0.2), (x, y)], DARK, 0.06)]
        elif k.startswith(("Coil", "Big", "Cone")):
            w = 0.07 if not k.startswith("Cone") else 0.10
            z = [(x + (w if j % 2 else -w) * (1 if not k.startswith("Cone") else 0.45 + 0.55 * j / 9), mount - (mount - y - R * 0.6) * j / 9) for j in range(10)]
            s += [line(z, COPPER, 4)]
        elif k.startswith("Torsion"):
            s += [("thick", [(x - step * 0.32, y + R * 0.55 + 0.1), (x, y)], DARK, 0.08), oval(x - step * 0.32, y + R * 0.55 + 0.1, 0.07, 0.07, COPPER)]
        elif k.startswith("Gas"):
            s += [("thick", [(x - step * 0.3, mount - 0.1), (x - step * 0.12, (mount + y) / 2)], BRASS, 0.12), ("thick", [(x - step * 0.12, (mount + y) / 2), (x, y)], LIGHT, 0.06)]
        else:
            s += [rect(x - 0.05, y, x + 0.05, mount, DARK)]
        if d["dampers"] and i in (0, n - 1):
            s.append(("thick", [(x + step * 0.25, mount), (x + step * 0.05, y + 0.05)], RED, 0.05))
    for i in sorted(range(n), key=lambda i: i % 2):
        x = step * i
        bare = d["tyres"] == "Bare steel"
        s += [oval(x, R, R, R, RUBBER if not bare else STEEL), oval(x, R, R * 0.80, R * 0.80, "#8E9A78" if i % 2 == 0 or not d["overlap"] else "#6F7A5D"), oval(x, R, R * 0.22, R * 0.22, DARK)]
        if d["tyres"].startswith("Steel with"):
            s.append(oval(x, R, R * 0.45, R * 0.45, RUBBER))
    s += person(a - 0.8, -th) + ruler(0, -th - 0.08, 1.0)
    # the gears, seen from the side
    f = [rect(0, 0, 0.34 + 0.13 * d["gears"], 0.8, "#9AA0A4")]
    for i in range(d["gears"]):
        x = 0.24 + 0.13 * i
        u = 0.13 + 0.16 * i / max(1, d["gears"] - 1)
        f += [rect(x - 0.045, 0.52 - u, x + 0.045, 0.52 + u - 0.02, BRASS), rect(x - 0.045, 0.06 + u * 0.15, x + 0.045, 0.52 - u - 0.01, COPPER)]
    f += [rect(-0.14, 0.49, 0.48 + 0.13 * d["gears"], 0.55, LIGHT), line([(0.3, 0.8), (0.26, 1.15)], INK, 4) if not d["box"].startswith("Auto") else rect(0.12, 0.8, 0.42, 1.0, DARK), oval(0.26, 1.17, 0.045, 0.045, RED) if not d["box"].startswith("Auto") else rect(0.17, 0.86, 0.37, 0.94, BRASS)]
    return [("Side", s, False), ("Gearbox", f, False)]


# --- radios ------------------------------------------------------------------------------------------------------
MORSE, VOICE, BOTH = TALKS = ["Morse code only", "Voice", "Morse code and voice"]
WAVES = {  # km for a good set, how much it leaks to listeners, note
    "Long wave": (1.6, 1.5), "Medium wave": (1.0, 1.1), "Short wave (bounces off the sky)": (1.9, 1.2), "Very short wave (clear, but only as far as you can see)": (0.55, 0.55)}
AERIALS = {"Whip": (1.0, 0.4), "Rail round the hull": (0.75, 1.5), "Tall mast": (1.7, 6.0), "Wire on a balloon or kite": (2.3, 3.0)}  # reach, kg for each metre
RADIO = dict(kind="Radio", name="New radio", nation="Union", talk=BOTH, wave="Medium wave", watts=20, valves=8, aerial="Whip", high=3.0, battery=40, crystal=False, finder=False, scramble=False, intercom=True, rugged=False, **ammo.MAGIC)
RADIO_PRESETS = {
    "Tank radio": dict(RADIO),
    "Command radio": dict(RADIO, watts=75, valves=15, aerial="Rail round the hull", high=6.0, battery=120, crystal=True, rugged=True),
    "Clear voice radio": dict(RADIO, talk=VOICE, wave="Very short wave (clear, but only as far as you can see)", watts=30, valves=18, crystal=True),
    "Aircraft radio": dict(RADIO, wave="Short wave (bounces off the sky)", watts=40, valves=11, battery=25, high=5.0),
    "Ship radio": dict(RADIO, watts=2000, valves=24, aerial="Tall mast", high=35.0, battery=400, finder=True, intercom=False),
    "Secret radio": dict(RADIO, talk=MORSE, wave="Short wave (bounces off the sky)", watts=300, valves=20, aerial="Tall mast", high=12.0, battery=200, scramble=True, crystal=True),
}
RADIO_TABS = {
    "Set": [("talk", "Sends", TALKS), ("wave", "Wave", list(WAVES)), ("watts", "Power sent out", 1, 20000, 1, "W"), ("valves", "Valves (more hear fainter signals)", 1, 48, 1, ""), ("battery", "Batteries", 2, 2000, 1, "kg")],
    "Aerial": [("aerial", "Aerial", list(AERIALS)), ("high", "Length of the aerial", 0.5, 80, 0.5, "m")],
    "Extras": [("crystal", "Crystal (stays in tune by itself)"), ("intercom", "Lets the crew talk to each other"), ("finder", "Finds where other radios are"), ("scramble", "Scrambles messages"), ("rugged", "Sprung case (survives rough rides)")],
}


def radio_calc(d):
    bad, warn = [], []
    go, leak = WAVES[d["wave"]]
    up, per = AERIALS[d["aerial"]]
    morse = d["talk"] != VOICE
    line_of_sight = d["wave"].startswith("Very")
    reach = 2.3 * d["watts"] ** 0.5 * go * up * (d["high"] / 3) ** 0.45 * (d["valves"] / 8) ** 0.35 / 1.0
    talk = reach * 0.45 if not line_of_sight else min(reach, 4.1 * (math.sqrt(d["high"] * up) + math.sqrt(3)) * 2)
    far = reach if morse and not line_of_sight else talk
    hours = d["battery"] * 22 / max(4, d["watts"] * 2.2 + d["valves"] * 2.5)
    parts = {"Set": 6 + 0.9 * d["valves"] + 0.42 * d["watts"] ** 0.72 + 4 * d["crystal"] + 14 * d["finder"] + 12 * d["scramble"] + 3 * d["intercom"] + 5 * d["rugged"], "Batteries": d["battery"], "Aerial": per * d["high"] + 2}
    kg = sum(parts.values())
    clear = (0.75 + 0.15 * d["crystal"] + 0.1 * d["rugged"] + 0.1 * (d["valves"] >= 10) + 0.15 * line_of_sight) * (1 if morse or d["crystal"] or line_of_sight else 0.85)
    clear = min(1.0, clear)
    heard = min(0.95, leak * 0.32 * (d["watts"] / 20) ** 0.15 * (0.35 if d["scramble"] else 1) * (0.7 if not morse and line_of_sight else 1))
    if hours < 0.5:
        bad.append("The batteries are flat within half an hour. Add more, or send less power.")
    elif hours < 3:
        warn.append("The batteries only last a few hours of talking.")
    if d["talk"] != MORSE and d["valves"] < 4:
        bad.append("A voice radio needs at least 4 valves.")
    if d["aerial"] == "Whip" and d["high"] > 9:
        bad.append("A whip longer than 9 m bends right over. Use a mast.")
    if d["aerial"] == "Wire on a balloon or kite":
        warn.append("The wire only works while standing still, and everybody can see it.")
    if d["wave"] == "Long wave" and d["high"] < 15:
        warn.append("Long waves need a very long aerial.")
        far *= 0.5
        talk *= 0.5
    if line_of_sight:
        warn.append("Hills block very short waves.")
    if morse and d["talk"] == MORSE:
        warn.append("It needs someone on board who knows Morse code.")
    own = 4.5 * (d["valves"] / 8) ** 0.8 * (0.6 + 0.4 * (d["watts"] / 20) ** 0.45) * (1 + 0.15 * d["crystal"] + 0.5 * d["finder"] + 0.9 * d["scramble"] + 0.1 * d["intercom"] + 0.15 * d["rugged"]) * (1.25 if line_of_sight else 1)
    return dict(ok=not bad, bad=bad, warn=warn, parts=parts, capacity=kg, total=kg, spare=0, type={MORSE: "Morse radio", VOICE: "Voice radio", BOTH: "Radio"}[d["talk"]], kg=kg, far=far, talk=talk if d["talk"] != MORSE else 0, hours_on=hours, clear=clear, heard=heard,
        fx=dict(far=far, clear=clear, kg=kg, hidden=1 - heard, crew=d["intercom"]), own=own, power=min(99, 22 * (far / 8) ** 0.3 * (0.5 + 0.5 * clear) * 2), cost=own / 100, hours=0, years=0, months=0, hints={"Set": f"Batteries last {hours:.1f} hours of sending.", "Aerial": f"Reaches about {far:,.0f} km."})


def radio_stats(d, r, money, imbue):
    return [("Reaches with Morse", f"{r['far']:,.0f} km" if d["talk"] != VOICE else "No Morse"), ("Reaches with voice", f"{r['talk']:,.0f} km" if r["talk"] else "No voice"), ("Weight", ammo.kilos(r["kg"])), ("Batteries last", f"{r['hours_on']:,.0f} hours" if r["hours_on"] >= 10 else f"{r['hours_on']:.1f} hours"), ("Clearness", f"{r['clear'] * 100:.0f}%"),
            ("Chance of being overheard", f"{r['heard'] * 100:.0f}%"), ("Valves", str(d["valves"])), ("Power", f"{d['watts']:,} W"), ("Aerial", f"{d['high']:g} m"), ("Work to build one", worked(r["own"])), ("Cost", ""), ("Quality score", f"{r['power']:.0f}")]


def radio_card(d, r):
    return [f"**Sends:** {d['talk'].lower()} on {d['wave'].split(' (')[0].lower()}  ", f"**Aerial:** {d['aerial'].lower()}, {d['high']:g} m  ", f"**Valves:** {d['valves']}  "]


def radio_views(d, r):
    w = 0.42 + 0.012 * d["valves"] + 0.02 * d["watts"] ** 0.33
    h = 0.30 + 0.014 * d["watts"] ** 0.4
    s = [rect(0, 0, w, h, "#5B6153"), rect(w * 0.04, h * 0.06, w * 0.96, h * 0.94, "#35383B")]
    s += [oval(w * 0.20, h * 0.68, h * 0.17, h * 0.17, "#F3E6C8"), line([(w * 0.20, h * 0.62), (w * 0.20 + h * 0.10, h * 0.76)], RED, 2), oval(w * 0.20, h * 0.27, h * 0.11, h * 0.11, INK), oval(w * 0.42, h * 0.27, h * 0.09, h * 0.09, INK), oval(w * 0.42, h * 0.68, h * 0.11, h * 0.11, "#F3E6C8")]
    if d["talk"] != MORSE:
        s += [oval(w * 0.72, h * 0.55, h * 0.24, h * 0.24, "#6B6351"), *[line([(w * 0.72 - h * 0.2, h * (0.45 + 0.07 * i)), (w * 0.72 + h * 0.2, h * (0.45 + 0.07 * i))], INK, 1) for i in range(4)]]
    if d["crystal"]:
        s.append(rect(w * 0.88, h * 0.72, w * 0.94, h * 0.88, "#5FA8A0"))
    if d["scramble"]:
        s += [rect(w * 1.06, 0, w * 1.06 + h * 0.8, h * 0.8, "#3B4248"), *[oval(w * 1.06 + h * (0.18 + 0.2 * i), h * (0.25 + 0.25 * j), h * 0.06, h * 0.06, BRASS) for i in range(3) for j in range(2)]]
    if d["talk"] != VOICE:
        s += [rect(-0.30, 0, -0.10, 0.03, WOOD), line([(-0.28, 0.06), (-0.12, 0.05)], BRASS, 4), oval(-0.28, 0.08, 0.02, 0.015, INK)]
    b = (d["battery"] / 1800) ** (1 / 3)
    s += [rect(-0.45 - b, 0, -0.45, b, "#8B5E34"), oval(-0.45 - b * 0.75, b, b * 0.07, b * 0.05, RED), oval(-0.45 - b * 0.25, b, b * 0.07, b * 0.05, INK)]
    s += ruler(0, -0.05, 0.5)
    # the valves, from behind
    cols = min(12, d["valves"])
    rows = math.ceil(d["valves"] / cols)
    f = [rect(-0.03, -0.03, cols * 0.075 + 0.03, rows * 0.17, "#35383B")]
    for i in range(d["valves"]):
        x, y = 0.0375 + 0.075 * (i % cols), 0.17 * (i // cols)
        f += [oval(x, y + 0.085, 0.027, 0.045, "#E9C98A"), rect(x - 0.02, y, x + 0.02, y + 0.045, INK), line([(x, y + 0.05), (x, y + 0.105)], RED, 2)]
    y0 = rows * 0.17
    tall = min(1.1, 0.2 + d["high"] * 0.03)
    mid = cols * 0.0375
    f += [line([(mid, y0), (mid, y0 + tall)], INK, 3 if d["aerial"] == "Whip" else 6)]
    if d["aerial"] == "Tall mast":
        f += [line([(mid - 0.3, y0), (mid, y0 + tall), (mid + 0.3, y0)], INK, 1)]
    elif d["aerial"].startswith("Rail"):
        f += [("thick", [(mid - 0.35, y0 + tall * 0.55), (mid + 0.35, y0 + tall * 0.55)], BRASS, 0.02)]
    elif d["aerial"].startswith("Wire"):
        f += [oval(mid, y0 + tall + 0.12, 0.14, 0.12, "#D9C79A")]
    if d["finder"]:
        f += [oval(mid + 0.32, y0 + 0.22, 0.13, 0.13, "#EFE7D3", BRASS, 4), line([(mid + 0.32, y0), (mid + 0.32, y0 + 0.09)], BRASS, 4)]
    return [("Front", s, False), ("Inside, and its aerial", f, False)]
