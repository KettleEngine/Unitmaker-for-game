"""Rocket launchers, guided missiles and shoulder-fired anti-tank weapons. Rules of thumb tuned against 1940s and 1950s types."""
import math

import parts as kit
from ballistics import TUNE, aim, blast, mage_time, tuning
from nations import NATIONS, flag
from ship_draw import line, oval, person, poly, rect, ruler

MAGIC = dict(m_guns=False, m_engine=False, m_armour=False)
INK, DARK, STEEL = "#14160F", "#2F3128", "#8C9196"


def tint(c, f):
    return "#%02X%02X%02X" % tuple(max(0, min(255, int(int(c[i:i + 2], 16) * f))) for i in (1, 3, 5))


def tonnes(t):
    return f"{t * 1000:,.0f} kg" if t < 1 else f"{t:,.1f} t"


def weeks(r):
    return f"{max(1, r['months'] * 4.3):.0f} weeks"


def body(x, y, long, wide, nose, colour, tip="#B5472F", fins=0.0, angle=0.0):
    """A rocket seen from the side with its tail at (x, y), pointing along angle."""
    a = math.radians(angle)
    at = lambda u, v: (x + u * math.cos(a) - v * math.sin(a), y + u * math.sin(a) + v * math.cos(a))
    w, n = wide / 2, min(long * 0.4, nose)
    out = [poly([at(0, w + fins), at(-wide * 0.2, w + fins), at(0, w), at(fins * 1.8, w)], DARK), poly([at(0, -w - fins), at(-wide * 0.2, -w - fins), at(0, -w), at(fins * 1.8, -w)], DARK)] if fins else []
    curve = [at(long - n + n * i / 6, w * math.sqrt(max(0, 1 - (i / 6) ** 2)) ** 0.9) for i in range(7)]
    under = [at(long - n + n * i / 6, -w * math.sqrt(max(0, 1 - (i / 6) ** 2)) ** 0.9) for i in range(6, -1, -1)]
    return out + [poly([at(0, w), at(long - n, w), at(long - n, -w), at(0, -w)], colour), poly(curve + under, tip)]


def wheel(x, r, inside):
    return [oval(x, r, r, r, "#22231F"), oval(x, r, r * 0.56, r * 0.56, inside), oval(x, r, r * 0.16, r * 0.16, DARK)]


def tracks(x0, x1, high, colour):
    """A run of tracks from x0 to x1."""
    n = max(3, int((x1 - x0) / 0.75))
    s = [poly([(x0, high * 0.75), (x0 + high * 0.3, high), (x1 - high * 0.3, high), (x1, high * 0.7), (x1 - high * 0.5, 0), (x0 + high * 0.5, 0)], "#22231F", w=2)]
    return s + [oval(x0 + high * 0.55 + (x1 - x0 - high * 1.1) * i / (n - 1), high * 0.40, high * 0.33, high * 0.33, colour) for i in range(n)]


# --- rocket launchers --------------------------------------------------------------------------------------------
MOUNTS = ["Towed on wheels", "On a truck", "On an armoured half-track", "On armoured tracks"]
FILLS = {"High explosive": (1.0, 1.0), "Fire": (0.75, 1.0), "Smoke": (0.12, 1.0), "Splinters": (1.2, 1.0), "Nuclear": (60.0, 1.0)}
STEADY = {"Fins": 1.0, "Spin": 0.72}
POPS = {"When it hits": (1.0, 1.0), "Just after it hits (inside)": (0.85, 1.02), "Above the ground (timed)": (1.12, 1.05)}  # danger area, cost
LAUNCHER = dict(kind="Rocket launcher", name="New rocket launcher", nation="Union", cal=13.2, long=1.45, motor=17, share=22, fill="High explosive", steady="Fins", pop="When it hits", swift=0, agile=0, tubes=16, tidy=True, mount=MOUNTS[1], elev=45, aim=30, armour=0, reload=1, crew=6, mg=0, radio=True, sight=True, fast=False, mages=4, **MAGIC)
LAUNCHER_PRESETS = {
    "Truck rocket launcher": dict(LAUNCHER),
    "Towed rocket launcher": dict(LAUNCHER, cal=15, long=1.0, motor=20, share=9, steady="Spin", tubes=6, mount=MOUNTS[0], crew=4, reload=3, radio=False),
    "Heavy rocket launcher": dict(LAUNCHER, cal=30, long=1.75, motor=13, share=33, tubes=12, elev=45, crew=9, reload=0),
    "Half-track rocket launcher": dict(LAUNCHER, cal=15, long=1.15, steady="Spin", tubes=10, mount=MOUNTS[2], armour=8, crew=4, mg=1),
    "Armoured rocket battery": dict(LAUNCHER, cal=14, long=2.2, motor=32, share=18, steady="Spin", tubes=32, mount=MOUNTS[3], armour=14, crew=5, mg=1, fast=True, elev=50),
}
LAUNCHER_TABS = {
    "Rocket": [("cal", "Rocket width", 5, 60, 0.1, "cm"), ("long", "Rocket length", 0.5, 8, 0.05, "m"), ("motor", "Rocket fuel, share of its weight", 5, 55, 1, "%"), ("share", "Explosive, share of its weight", 3, 50, 1, "%"), ("fill", "Filling", list(FILLS)), ("steady", "Kept straight by", list(STEADY)), ("pop", "When it goes off", list(POPS)), TUNE[0], ("agile", "Engine set up for a steady flight", *TUNE[1][2:])],
    "Launcher": [("mount", "Carried", MOUNTS), ("tubes", "Rockets ready to fire", 1, 60, 1, ""), ("reload", "Extra full loads carried", 0, 4, 1, ""), ("elev", "Highest angle", 15, 65, 1, "°"), ("aim", "Angle in the picture", 0, 65, 1, "°"), ("armour", "Armour", 0, 40, 1, "mm"), ("crew", "Crew", 1, 14, 1, ""), ("mg", "Machine guns", 0, 3, 1, "")],
    "Tech": [("sight", "Precision sights"), ("radio", "Radio set"), ("fast", "Powered reloading")],
}


@kit.install
def launcher_calc(d):
    kg = math.pi / 4 * (d["cal"] / 100) ** 2 * d["long"] * 2160
    burn = d["motor"] / 100
    v = 1900 * math.log(1 / (1 - burn)) * (1.19 if d["m_engine"] else 1)
    reach = v * v / 9810 * 0.60 * (math.sin(math.radians(2 * d["elev"])) if d["elev"] < 45 else 1)
    quick, longer, turns = tuning(d)
    v, reach = v * quick, reach * longer
    boom, _ = FILLS[d["fill"]]
    filling = kg * d["share"] / 100
    hurt = blast(filling * 7) * boom ** 0.5 * (1.3 if d["m_guns"] else 1) * POPS[d["pop"]][0]
    error = reach * 1000 * (0.024 if d["sight"] else 0.034) * STEADY[d["steady"]] * (0.6 if d["m_guns"] else 1) / turns**2 / quick**0.5
    n, wide = d["tubes"], d["cal"] / 100 * 1.35
    rack = 0.25 + n * kg * 0.45 / 1000
    towed, tracked, half = d["mount"] == MOUNTS[0], d["mount"] == MOUNTS[3], d["mount"] == MOUNTS[2]
    load = n * kg / 1000 * (1 + (0 if towed else d["reload"]))
    base = {MOUNTS[0]: 0.22 + rack * 0.35, MOUNTS[1]: 3.3 + load * 0.5, MOUNTS[2]: 4.8 + load * 0.55, MOUNTS[3]: 6.5 + load * 0.8}[d["mount"]]
    plate = 0 if towed else 26 * d["armour"] * 7.85 / 1000
    tech = 0.12 * d["radio"] + 0.02 * d["sight"] + 0.5 * d["fast"] + 0.12 * d["mg"] + 0.09 * d["crew"] * (not towed)
    parts = {"Weapons": rack, "Ammunition": load, "Hull and tracks": base, "Armour": plate, "Crew and tech": tech}
    total = sum(parts.values())
    capacity = {MOUNTS[0]: 5, MOUNTS[1]: 14, MOUNTS[2]: 13, MOUNTS[3]: 45}[d["mount"]]
    kmh = {MOUNTS[0]: 35, MOUNTS[1]: 65, MOUNTS[2]: 50, MOUNTS[3]: 45}[d["mount"]] * min(1, 1.35 - 0.6 * total / capacity)
    again = (1.5 + n * (0.08 + kg / 260) / max(1, d["crew"] / 4)) * (0.45 if d["fast"] else 1)
    salvo = 0.35 * n + 2
    cols = max(1, min(int(2.3 / wide), math.ceil(math.sqrt(n * 2))))
    rows = math.ceil(n / cols)
    bad, warn = [], []
    if burn + d["share"] / 100 > 0.68:
        bad.append("Too much fuel and explosive: there's nothing left for the casing. Keep them under 68% together.")
    if total > capacity:
        bad.append(f"Too heavy by {tonnes(total - capacity)} for this. Use fewer or smaller rockets, or a stronger vehicle.")
    if rows * wide > 2.4:
        bad.append("The stack of rockets is too tall. Carry fewer.")
    if d["long"] > (3.2 if towed else 6.5):
        bad.append("These rockets are too long to carry like this.")
    if d["long"] / (d["cal"] / 100) > 18 and d["steady"] == "Spin":
        warn.append("Long thin rockets don't stay straight by spinning. Use fins.")
    if d["long"] / (d["cal"] / 100) < 4:
        warn.append("Short and fat, so it tumbles and loses range.")
    if d["crew"] < 3 + kg / 45:
        warn.append("Too few crew to reload quickly.")
    if d["fill"] == "Nuclear" and (d["cal"] < 28 or n > 4):
        bad.append("A nuclear warhead needs a rocket at least 28 cm wide, and no more than 4 of them.")
    if hurt > reach * 1000 * 0.4:
        warn.append("The blast would reach the crew who fired it.")
    if towed and d["armour"]:
        warn.append("Armour does nothing on a towed launcher.")
    if d["aim"] > d["elev"]:
        warn.append("The picture shows it higher than it can really point.")
    warn.append("The smoke trails show the enemy exactly where it is, so fire and move.") if not d["fast"] and n > 3 else None
    area = n * math.pi * hurt**2 / 10000
    power = min(1.5, n * filling / 160) * 34 + min(1.3, reach / 12) * 20 + min(1, area / 8) * 14 + min(1, 6 / again) * 10 + min(1, kmh / 60) * 8 + min(1, d["armour"] / 14) * 7 + 2 * d["mg"] + 20 * (d["fill"] == "Nuclear")
    hours = total * 700 * (d["m_guns"] + d["m_engine"]) + plate * 1300 * d["m_armour"]
    kind = "Towed rocket launcher" if towed else "Armoured rocket battery" if tracked else "Half-track rocket launcher" if half else "Rocket truck"
    return dict(ok=not bad, bad=bad, warn=warn, parts=parts, capacity=capacity, total=total, spare=capacity - total, type=kind, kg=kg, v=v, reach=reach, blast=hurt, error=error, again=again, salvo=salvo, kmh=kmh, area=area, cols=cols, rows=rows, filling=filling,
        power=power * (1.12 if d["m_armour"] else 1), hours=hours, years=mage_time(hours, d["mages"]), months=0.8 + total / 9, cost=2 + base * 2.1 + rack * 5 + plate * 3 + load * 3.2 * POPS[d["pop"]][1] + tech * 8 + 900 * (d["fill"] == "Nuclear"),
        hints={"Rocket": f"Each rocket weighs {kg:,.0f} kg and leaves at {v:,.0f} m/s. Fuel gives range, explosive gives a bigger bang.", "Launcher": f"A full salvo takes {salvo:.0f} seconds, then {again:.0f} minutes to load again."})


def launcher_stats(d, r, money, imbue):
    return [("Weight ready to fire", tonnes(r["total"])), ("Crew", str(d["crew"])), ("Range", f"{r['reach']:.1f} km"), ("Rockets in a salvo", f"{d['tubes']} × {d['cal']:g} cm"),
            ("One rocket", f"{r['kg']:,.0f} kg"), ("Salvo takes", f"{r['salvo']:.0f} seconds"), ("Time to reload", f"{r['again']:.0f} minutes"), ("Danger area across", f"{r['blast'] * 2:,.0f} m"),
            ("Speed on roads", f"{r['kmh']:.0f} km/h"), ("Build time and cost", f"{weeks(r)}, {money(r['cost'])}"), ("Imbuing time", imbue(r)), ("Combat rating", f"{r['power']:.0f}")]


def launcher_card(d, r):
    return [f"**Filling:** {d['fill'].lower()}, {r['filling']:.1f} kg in each  ", f"**Usually lands within:** {r['error']:,.0f} m at full range  ", f"**Carried:** {d['mount'].lower()}" + (f", {d['armour']} mm armour" if d["armour"] else "") + f"  ", f"**Extra loads:** {d['reload']}  "]


def launcher_views(d, r):
    nat = NATIONS[d["nation"]]
    col, light = nat["army"], tint(nat["army"], 1.18)
    wide, n = d["cal"] / 100 * 1.35, d["tubes"]
    cols, rows, L = r["cols"], r["rows"], d["long"]
    towed = d["mount"] == MOUNTS[0]
    s, t = [], []
    big = max(L * 1.15, 1.0)
    if towed:
        px, py = 0.0, 0.95 + rows * wide * 0.5
        s += [("thick", [(0, 0.55), (-1.9, 0.10)], col, 0.10), rect(-2.05, 0, -1.85, 0.25, DARK)]
        length = 1.6
    else:
        length = max(5.6, big + 3.1)
        if d["mount"] == MOUNTS[3]:
            s += tracks(-length * 0.55, length * 0.45, 0.95, light) + [poly([(-length * 0.56, 0.85), (length * 0.46, 0.85), (length * 0.42, 1.35), (length * 0.30, 1.75), (-length * 0.52, 1.75)], col), rect(length * 0.31, 1.40, length * 0.36, 1.55, "#14181B")]
            floor = 1.75
        else:
            half = d["mount"] == MOUNTS[2]
            if half:
                s += tracks(-length * 0.52, length * 0.05, 0.85, light)
            else:
                for x in (-0.42, -0.24):
                    s += wheel(length * x, 0.48, light)
            s += wheel(length * 0.36, 0.48, light)
            s += [rect(-length * 0.55, 0.85, length * 0.2, 1.10, DARK), poly([(length * 0.10, 0.80), (length * 0.10, 2.25), (length * 0.24, 2.25), (length * 0.28, 1.60), (length * 0.46, 1.45), (length * 0.47, 0.75)], col),
                  poly([(length * 0.20, 1.65), (length * 0.20, 2.1), (length * 0.235, 2.1), (length * 0.262, 1.65)], "#14181B" if half else "#C9DCE6")]
            floor = 1.10
            if half:
                s.append(poly([(-length * 0.55, 0.85), (-length * 0.56, 1.75), (length * 0.10, 1.75), (length * 0.10, 0.85)], col))
                floor = 1.75
        px, py = -length * 0.30, floor + 0.35 + rows * wide * 0.5
        s.append(poly([(px - 0.45, floor), (px + 0.45, floor), (px + 0.15, py), (px - 0.15, py)], DARK))
    a = d["aim"]
    nx, ny = -math.sin(math.radians(a)), math.cos(math.radians(a))
    for j in range(rows):
        off = (j - (rows - 1) / 2) * wide
        cx, cy = px + nx * off, py + ny * off
        tail = aim(cx, cy, -big * 0.45, a)
        s += [("thick", [tail, aim(cx, cy, big * 0.55, a)], tint(col, 0.75), wide * 0.92)]
        s += body(*aim(cx, cy, big * 0.55 - L * 0.98, a), L, d["cal"] / 100, L * 0.25, STEEL, angle=a)[-1:]
    if towed:
        s += wheel(0, 0.50, light)
    if d["mg"] and not towed:
        s += [line([(length * 0.15, 2.2 if d["mount"] != MOUNTS[3] else 1.75), (length * 0.15, 2.55)], DARK, 2), line([(length * 0.10, 2.55), (length * 0.28, 2.6)], INK, 3)]
    far = -length * 0.62 - 1.0 if not towed else -3.0
    s += person(far, 0)
    # the bank of tubes from the front, with a truck or carriage under it
    w = cols * wide
    hub = max(1.1, w / 2 + 0.1)
    low = py - rows * wide / 2
    for sg in (-1, 1):
        t.append(rect(sg * hub - 0.16, 0, sg * hub + 0.16, 0.98, "#22231F"))
    t += [rect(-hub, 0.45, hub, 0.65, DARK), rect(-hub + 0.1, 0.65, hub - 0.1, low - 0.05, col)] if not towed else [rect(-hub, 0.42, hub, 0.58, DARK), rect(-0.2, 0.5, 0.2, low, col)]
    t.append(rect(-w / 2 - 0.05, low - 0.05, w / 2 + 0.05, low + rows * wide + 0.05, tint(col, 0.75)))
    for i in range(n):
        x, y = (i % cols - (cols - 1) / 2) * wide, low + (i // cols + 0.5) * wide
        t += [oval(x, y, wide * 0.44, wide * 0.44, INK), oval(x, y, wide * 0.30, wide * 0.30, "#B5472F")]
    return [("Side", s, False), ("Front", t, False)]


# --- missiles ----------------------------------------------------------------------------------------------------
TARGETS = ["Aircraft", "Cities and bases", "Ships"]
GUIDES = {"Set before launch": (0.021, 0.5), "Steered by radio": (0.011, 3), "Rides a radar beam": (0.009, 6), "Homes in by itself": (0.004, 11), "Computer and gyroscopes": (0.0035, 14)}  # miss as a share of range, cost
BASES = ["Fixed launch pad", "Towed launcher", "Truck launcher", "Armoured tracks"]
WARHEADS = {"High explosive": 1.0, "Splinters": 1.35, "Nuclear": 0, "Hydrogen": 0}
HOMES = "Homes in by itself"
SEEKERS = {  # chance against aircraft, against ships, how far it can see in km, cost
    "Radar": (1.0, 1.0, 9999, 0), "Radar, lit up by the launcher": (0.96, 0.96, 70, -4), "Heat": (1.08, 0.94, 25, 2), "Enemy radar signals": (0.55, 0.86, 9999, 1), "Television camera": (0.90, 1.06, 40, 6)}
BOTH = ["Backup (if the first finds nothing)", "Double check (ignores decoys)"]
LOST = ["Blows itself up", "Searches again"]
DODGES = {"Straight in": (1.0, 1.0), "Weaves from side to side": (1.06, 0.97), "Corkscrews": (1.10, 0.94)}  # chance against ships, range
ROUTES = ["Straight there", "Follows a set route (around islands)"]
STARTS = ["Engine lights at once (hot)", "Pushed out first, then lights (cold)"]
AUX = {  # chance against ships, share of its weight, cost
    "None": (1.0, 0, 0), "Hardened skin": (1.07, 0.035, 2), "Radar-soaking paint": (1.06, 0.008, 3), "Jammer": (1.09, 0.025, 7), "Decoys": (1.13, 0.045, 9), "Cold gas jets": (1.05, 0.02, 1.5), "Quick-start electronics": (0.94, 0.005, 3)}
MISSILE = dict(kind="Missile", name="New missile", nation="Union", target=TARGETS[0], guide="Rides a radar beam", dia=30, long=7.0, burn=55, liquid=False, stages=1, boosters=1, warhead=60, fill="Splinters", base=BASES[0], ready=1, wings=True, prox=True, crew=12, radar=True, mages=8, seek="Radar", seek2="None", both=BOTH[0], lost=LOST[0], dodge="Straight in", route=ROUTES[0], start=STARTS[0], aux="None", swift=0, agile=0, **MAGIC)
MISSILE_PRESETS = {
    "Early anti-air missile": dict(MISSILE, dia=35, long=8.5, burn=50, warhead=130, crew=20),
    "Mobile anti-air missile": dict(MISSILE, dia=36, long=5.0, burn=52, warhead=55, guide="Homes in by itself", base=BASES[3], ready=3, crew=6, boosters=0),
    "Short-range ballistic missile": dict(MISSILE, target=TARGETS[1], guide="Set before launch", dia=165, long=14, burn=69, liquid=True, boosters=0, warhead=1000, fill="High explosive", base=BASES[1], crew=30, prox=False, radar=False),
    "Mid-range ballistic missile": dict(MISSILE, target=TARGETS[1], guide="Computer and gyroscopes", dia=240, long=19.8, burn=88, liquid=True, boosters=0, warhead=1000, fill="Hydrogen", crew=60, wings=False, prox=False, radar=False),
    "Anti-ship missile": dict(MISSILE, target=TARGETS[2], guide="Homes in by itself", dia=55, long=6.5, burn=42, warhead=450, fill="High explosive", base=BASES[2], ready=2, crew=8, boosters=1, prox=False),
}
MISSILE_TABS = {
    "Missile": [("target", "Meant for", TARGETS), ("dia", "Width", 8, 320, 1, "cm"), ("long", "Length", 1.5, 32, 0.1, "m"), ("burn", "Fuel, share of its weight", 20, 92, 1, "%"), ("liquid", "Liquid fuel (stronger, slow to prepare)"), ("stages", "Stages", 1, 3, 1, ""), ("boosters", "Launch booster rockets", 0, 4, 1, ""), ("wings", "Wings and fins")],
    "Warhead": [("warhead", "Warhead", 2, 5000, 1, "kg"), ("fill", "Filling", list(WARHEADS)), ("guide", "Guidance", list(GUIDES)), ("prox", "Goes off near the target")],
    "Seeker": [("seek", "First seeker", list(SEEKERS)), ("seek2", "Second seeker", ["None", *SEEKERS]), ("both", "The second one is for", BOTH), ("lost", "If it loses the target", LOST), ("dodge", "On the way in", list(DODGES)), ("route", "Path", ROUTES), ("start", "Launch", STARTS), ("aux", "Extra part", list(AUX)), *TUNE],
    "Launcher": [("base", "Launched from", BASES), ("ready", "Missiles ready to fire", 1, 8, 1, ""), ("crew", "Crew", 2, 120, 1, ""), ("radar", "Its own radar")],
}


def missile_calc(d):
    air = d["target"] == TARGETS[0]
    kg = math.pi / 4 * (d["dia"] / 100) ** 2 * d["long"] * (500 if d["liquid"] else 1350)
    burn = d["burn"] / 100
    left = kg * (1 - burn)
    homing = d["guide"] == HOMES
    also = homing and d["seek2"] not in ("None", d["seek"])
    quick, longer, turns = tuning(d)
    better, heavy, dear = AUX[d["aux"]]
    extra = kg * heavy + (6 + 0.01 * kg) * also
    shell = left - d["warhead"] - extra
    least = kg * (0.075 if d["liquid"] else 0.12) * (0.94 if d["stages"] > 1 else 1) + 8
    v = (2550 if d["liquid"] else 2150) * math.log(1 / (1 - burn)) * (1 + 0.16 * (d["stages"] - 1)) * (1.19 if d["m_engine"] else 1) + 90 * d["boosters"]
    v *= quick
    drag = 0.16 if air else 0.40 if d["wings"] and d["target"] == TARGETS[2] else 0.46
    reach = min(9000, v * v / 9810 * drag) if not air else min(160, v * v / 9810 * drag)
    reach *= longer / quick**2 * (DODGES[d["dodge"]][1] if not air else 1) * (0.96 if d["start"] == STARTS[1] else 1) * (0.9 if d["route"] == ROUTES[1] else 1)  # the speed is already in the range
    if d["target"] == TARGETS[2]:
        reach = min(reach, 200)
    if air:
        reach = min(reach, 160)
    if homing:
        reach = min(reach, max(SEEKERS[x][2] for x in (d["seek"], d["seek2"] if also else d["seek"])))
    if d["guide"] in ("Rides a radar beam", "Steered by radio"):
        reach = min(reach, 90)
    high = min(28000, reach * 480) if air else 0
    drift, price = GUIDES[d["guide"]]
    error = max(6, reach * 1000 * drift * (0.6 if d["m_guns"] else 1) * (0.55 if d["radar"] and not d["target"] == TARGETS[1] else 1) * (0.25 if air or d["target"] == TARGETS[2] else 1))
    nuke = d["fill"] in ("Nuclear", "Hydrogen")
    hurt = {"Nuclear": 1500, "Hydrogen": 7000}.get(d["fill"]) or blast(d["warhead"] * 4) * WARHEADS[d["fill"]] ** 0.5
    aimed = hurt * (1.6 if d["prox"] else 0.45) if air else 9.0
    chance = 0 if d["target"] == TARGETS[1] else min(0.92, 0.85 * aimed / (aimed + error) * (1.25 if d["guide"].startswith("Homes") else 1))
    if chance:
        ship = d["target"] == TARGETS[2]
        chance *= turns * (1 + 0.1 * d["swift"] / 100) * (better * DODGES[d["dodge"]][0] * (1.04 if d["route"] == ROUTES[1] else 1) if ship else 1.05 if d["aux"] == "Cold gas jets" else 0.92 if d["aux"].startswith("Quick") else 1)
        if homing:
            eyes = [SEEKERS[x][ship] for x in (d["seek"], d["seek2"] if also else d["seek"])]
            chance *= (max(eyes) * (1.05 if d["both"] == BOTH[0] else 1.10) if also else eyes[0]) * (1.04 if d["lost"] == LOST[1] else 1)
        chance = min(0.95, chance)
    n = d["ready"]
    gear = {BASES[0]: 6 + kg / 1000 * 0.8, BASES[1]: 1.5 + kg / 1000 * 0.45 * n, BASES[2]: 5 + kg / 1000 * 0.5 * n, BASES[3]: 9 + kg / 1000 * 0.9 * n}[d["base"]]
    parts = {"Hull and fittings": max(0, shell) / 1000, "Fuel": kg * burn / 1000, "Weapons": d["warhead"] / 1000, **({"Tech": extra / 1000} if extra else {})}
    capacity = kg / 1000
    prep = 45 * (kg / 1000) ** 0.35 if d["liquid"] else 1.5 if air else 6
    prep *= 0.35 if d["aux"].startswith("Quick") else 1
    bad, warn = [], []
    if shell < least:
        bad.append(f"No weight left for its shell and engine. Cut the fuel or warhead by {least - shell:,.0f} kg, or make it bigger.")
    if d["base"] != BASES[0] and kg * n > {BASES[1]: 18000, BASES[2]: 9000, BASES[3]: 12000}[d["base"]]:
        bad.append("Too heavy for this launcher. Use a fixed pad, or fewer or smaller missiles.")
    if nuke and d["dia"] < 45:
        bad.append("A nuclear warhead needs a missile at least 45 cm wide.")
    if nuke and d["warhead"] < (200 if d["fill"] == "Nuclear" else 600):
        bad.append(f"That warhead is too small to be {d['fill'].lower()}. It needs {200 if d['fill'] == 'Nuclear' else 600} kg.")
    if d["target"] != TARGETS[1] and d["guide"] in ("Set before launch", "Computer and gyroscopes"):
        bad.append("It can't follow a moving target. Choose radio, radar beam or homing.")
    if d["target"] == TARGETS[1] and d["guide"].startswith("Homes"):
        warn.append("A city doesn't give homing gear much to lock on to.")
    if d["guide"] == "Rides a radar beam" and not d["radar"]:
        bad.append("It has no radar beam to ride. Add a radar.")
    if air and v < 500:
        warn.append("Too slow to catch a jet.")
    if air and not d["prox"]:
        warn.append("It has to hit the plane directly. A fuse that goes off nearby would help a lot.")
    if air and not d["wings"]:
        bad.append("With no wings or fins, it can't turn to follow a plane.")
    if (also or d["aux"] != "None") and d["dia"] < 16:
        bad.append("Too slim for a second seeker or an extra part. Make it at least 16 cm wide.")
    if homing and d["seek"].endswith("launcher") and not d["radar"]:
        bad.append("The launcher needs a radar of its own to light up the target.")
    if homing and "Enemy radar signals" in (d["seek"], d["seek2"]) and not also:
        warn.append("If the enemy turns their radar off, it has nothing to follow.")
    if homing and "Television camera" in (d["seek"], d["seek2"]) and not also:
        warn.append("The camera sees nothing at night or through cloud.")
    if homing and d["lost"] == LOST[1]:
        warn.append("When it searches again, it may find one of your own.")
    if d["target"] == TARGETS[1] and (d["aux"] not in ("None", "Quick-start electronics") or d["dodge"] != "Straight in"):
        warn.append("Nobody can shoot down a missile aimed at a city yet, so its tricks don't help.")
    elif air and d["aux"] in ("Radar-soaking paint", "Jammer", "Decoys", "Hardened skin"):
        warn.append("Planes can't shoot it down, so that extra part is only weight.")
    if d["long"] * 100 / d["dia"] > 32:
        warn.append("Very long and thin: it bends in flight.")
    if d["long"] * 100 / d["dia"] < 5:
        warn.append("Short and fat, so the air slows it down badly.")
    if d["liquid"] and prep > 60:
        warn.append(f"It takes about {prep / 60:.1f} hours to fuel, and the fuel is dangerous to handle.")
    if d["target"] == TARGETS[1] and not nuke and error > 1500:
        warn.append("With an ordinary warhead, it can only hope to hit a whole city.")
    kind = ("Mobile anti-air missile" if d["base"] == BASES[3] else "Anti-air missile") if air else "Anti-ship missile" if d["target"] == TARGETS[2] else "Rocket" if reach < 60 else "Short-range ballistic missile" if reach < 1000 else "Mid-range ballistic missile" if reach < 5500 else "Long-range ballistic missile"
    power = (min(1, reach / 45) * 26 + chance * 45 + min(1, n / 3) * 12 + 8 * (d["base"] != BASES[0]) if air else min(1.3, (reach / 2500) ** 0.5) * 40 + min(1, d["warhead"] / 1000) * 14 + min(1, 1500 / error) * 14 + 45 * nuke if d["target"] == TARGETS[1] else min(1, reach / 80) * 25 + chance * 35 + min(1.2, d["warhead"] / 500) * 25)
    hours = kg * (0.9 * d["m_guns"] + 1.2 * d["m_engine"]) + kg * 0.4 * d["m_armour"]
    each = 1.5 + kg / 1000 * 6 + price * (2 + kg / 2500) + 700 * (d["fill"] == "Nuclear") + 1500 * (d["fill"] == "Hydrogen") + dear + homing * (SEEKERS[d["seek"]][3] + (4 + SEEKERS[d["seek2"]][3] if also else 0)) + (d["route"] == ROUTES[1]) * 2
    return dict(ok=not bad, bad=bad, warn=warn, parts=parts, capacity=capacity, total=sum(parts.values()), spare=max(0, capacity - sum(parts.values())), type=kind, kg=kg, v=v, reach=reach, high=high, error=error, chance=chance, blast=hurt, prep=prep, gear=gear, each=each, nuke=nuke,
        power=power, hours=hours, years=mage_time(hours, d["mages"]), months=1.2 + (kg / 1000) ** 0.6 * 0.5 + 6 * nuke, cost=each * n + gear * 2 + 60 * d["radar"],
        hints={"Missile": f"It burns out at {v:,.0f} m/s. More fuel means more range, as long as there's weight left for its shell.", "Warhead": "Set before launch means it can't be corrected in flight, so it misses by more the further it goes."})


def missile_stats(d, r, money, imbue):
    far = lambda m: f"{m:,.0f} m" if m < 1000 else f"{m / 1000:,.1f} km"
    last = ("Hits a plane", f"{r['chance'] * 100:.0f}% of the time") if d["target"] == TARGETS[0] else ("Hits a ship", f"{r['chance'] * 100:.0f}% of the time") if d["target"] == TARGETS[2] else ("Usually lands within", far(r["error"]))
    return [("Weight at launch", tonnes(r["kg"] / 1000)), ("Crew", str(d["crew"])), ("Range", f"{r['reach']:,.0f} km"), ("Top speed", f"{r['v'] * 3.6:,.0f} km/h"),
            ("Reaches up to", f"{r['high']:,.0f} m") if r["high"] else ("Size", f"{d['long']:g} m × {d['dia']:g} cm"), ("Warhead", tonnes(d["warhead"] / 1000)), last, ("Danger area across", far(r["blast"] * 2)),
            ("Time to prepare", f"{r['prep']:.0f} minutes"), ("Build time and cost", f"{weeks(r)}, {money(r['cost'])}"), ("Imbuing time", imbue(r)), ("Combat rating", f"{r['power']:.0f}")]


def missile_card(d, r):
    few = lambda n, w: f"{n} {w}{'' if n == 1 else 's'}"
    return [f"**Meant for:** {d['target'].lower()}  ", f"**Guidance:** {d['guide'].lower()}  ", f"**Filling:** {d['fill'].lower()}  ", f"**Engine:** {'liquid' if d['liquid'] else 'solid'} fuel, {few(d['stages'], 'stage')}, {few(d['boosters'], 'booster')}  ", f"**Launched from:** {d['base'].lower()}, {d['ready']} ready  "]


def missile_views(d, r):
    nat = NATIONS[d["nation"]]
    col, skin = nat["army"], nat["skin"]
    L, w = d["long"], d["dia"] / 100
    fin = w * (0.75 if d["wings"] else 0.28)
    s = body(0, 0, L, w, w * 2.6, skin, "#B5472F" if not r["nuke"] else "#D9A441", fin)
    for i in range(1, d["stages"]):
        x = L * i / d["stages"] * 0.92
        s.append(rect(x, -w / 2, x + w * 0.18, w / 2, DARK))
    if d["wings"]:
        x = L * 0.52
        s += [poly([(x, w / 2), (x + L * 0.14, w / 2), (x + L * 0.02, w / 2 + w * 0.9), (x - L * 0.02, w / 2 + w * 0.9)], tint(skin, 0.75)), poly([(x, -w / 2), (x + L * 0.14, -w / 2), (x + L * 0.02, -w / 2 - w * 0.9), (x - L * 0.02, -w / 2 - w * 0.9)], tint(skin, 0.75))]
    s += flag(L * 0.30, w * 0.36, min(L * 0.10, w * 1.0), d["nation"], "army")
    if d["boosters"]:
        s += body(-L * 0.42, 0, L * 0.42, w * 0.8, 0.01, tint(col, 0.9), DARK, fin * 0.9)[:3]
    s += [poly([(-0.02 - L * 0.42 * bool(d["boosters"]), w * 0.25), (-0.02 - L * 0.42 * bool(d["boosters"]), -w * 0.25), (-w * 0.7 - L * 0.42 * bool(d["boosters"]), -w * 0.38), (-w * 0.7 - L * 0.42 * bool(d["boosters"]), w * 0.38)], DARK)]
    # on its launcher
    t = []
    tall = d["target"] == TARGETS[1] and d["base"] in BASES[:2]
    if tall:
        t += [rect(-w * 1.6, 0, w * 1.6, 0.25, STEEL), poly([(-w * 0.9, 0.25), (w * 0.9, 0.25), (w * 0.45, 0.25 + w * 0.6), (-w * 0.45, 0.25 + w * 0.6)], DARK)]
        t += body(0, 0.25 + w * 0.6, L, w, w * 2.6, skin, "#B5472F" if not r["nuke"] else "#D9A441", fin, 90)
        t += person(-w * 1.6 - 1.0 - fin, 0)
    else:
        long = max(5.0, L * 0.95)
        if d["base"] == BASES[3]:
            t += tracks(-long * 0.5, long * 0.5, 0.9, tint(col, 1.18)) + [poly([(-long * 0.51, 0.8), (long * 0.51, 0.8), (long * 0.42, 1.5), (-long * 0.5, 1.5)], col)]
            top = 1.5
        elif d["base"] == BASES[2]:
            for x in (-0.40, -0.24, 0.36):
                t += wheel(long * x, 0.5, tint(col, 1.18))
            t += [rect(-long * 0.5, 0.85, long * 0.45, 1.12, DARK), poly([(long * 0.28, 0.8), (long * 0.28, 2.2), (long * 0.44, 2.2), (long * 0.50, 1.5), (long * 0.50, 0.8)], col)]
            top = 1.12
        elif d["base"] == BASES[1]:
            t += wheel(-0.6, 0.45, tint(col, 1.18)) + wheel(0.5, 0.45, tint(col, 1.18)) + [rect(-long * 0.4, 0.6, long * 0.4, 0.8, DARK)]
            top = 0.8
        else:
            t += [rect(-long * 0.4, 0, long * 0.4, 0.3, STEEL)]
            top = 0.3
        px, py, a = -long * 0.14, top + 0.7, 35
        t.append(poly([(px - 0.6, top), (px + 0.6, top), (px + 0.15, py + 0.1), (px - 0.15, py + 0.1)], DARK))
        nx, ny = -math.sin(math.radians(a)), math.cos(math.radians(a))
        for i in range(min(3, (d["ready"] + 1) // 2)):
            q = (px + nx * i * w * 2.2, py + ny * i * w * 2.2)
            t += [("thick", [aim(*q, -L * 0.42, a), aim(*q, L * 0.30, a)], DARK, max(0.08, w * 0.25))]
            z = aim(q[0] + nx * w * 0.65, q[1] + ny * w * 0.65, -L * 0.42, a)
            t += body(*z, L, w, w * 2.6, skin, "#B5472F" if not r["nuke"] else "#D9A441", fin, a)
        t += person(-long * 0.5 - 1.4, 0)
    return [("Side", s, False), ("On its launcher", t, False)]


# --- handheld anti-tank weapons ----------------------------------------------------------------------------------
TUBES = {"Rocket tube, thrown away after use": (95, 0.55, 0.45), "Rocket tube, reloaded": (150, 1.0, 1.0), "Recoilless gun": (330, 1.0, 3.2), "Missile steered by wire": (110, 1.0, 2.2)}  # speed in m/s, aim, weight of the tube
RESTS = {"On the shoulder": 1.0, "Two legs": 1.25, "Three legs": 1.7, "On a small car": 1.8}
AT = dict(kind="Anti-tank launcher", name="New anti-tank launcher", nation="Union", action=list(TUBES)[1], cal=8.8, head=8.8, tube=1.5, cone="Steel", rounds=4, crew=2, rest="On the shoulder", scope=False, night=False, shield=False, mages=1, **MAGIC)
AT_PRESETS = {
    "Reloadable rocket launcher": dict(AT),
    "One-shot anti-tank launcher": dict(AT, action=list(TUBES)[0], cal=4.5, head=15, tube=0.8, rounds=1, crew=1),
    "Light rocket launcher": dict(AT, cal=6, head=6, tube=1.4, rounds=6),
    "Recoilless gun": dict(AT, action=list(TUBES)[2], cal=10.5, head=10.5, tube=3.0, cone="Copper", rounds=6, crew=5, rest="Three legs", scope=True),
    "Wire-guided missile": dict(AT, action=list(TUBES)[3], cal=14, head=14, tube=0.9, cone="Copper", rounds=2, crew=3, rest="Three legs", scope=True),
}
AT_TABS = {
    "Weapon": [("action", "Type", list(TUBES)), ("cal", "Tube width", 3, 20, 0.1, "cm"), ("tube", "Tube length", 0.4, 4, 0.05, "m"), ("rest", "Fired from", list(RESTS)), ("crew", "Crew", 1, 6, 1, "")],
    "Round": [("head", "Warhead width", 3, 25, 0.1, "cm"), ("cone", "Cone inside the warhead", ["Steel", "Copper"]), ("rounds", "Rounds carried", 1, 20, 1, "")],
    "Tech": [("scope", "Optical sight"), ("night", "Night sight"), ("shield", "Blast shield for the face")],
}


def at_calc(d):
    v, steady, heavy = TUBES[d["action"]]
    once, gun, wire = (d["action"] == list(TUBES)[i] for i in (0, 2, 3))
    shot = (0.0045 * d["head"] ** 3 + 0.5 if not once else 0.0009 * d["head"] ** 3 + 0.25) + (3.5 if wire else 0)
    v *= (d["tube"] / 1.4) ** 0.35 * (3.4 / max(1.2, shot)) ** 0.18 if not wire else 1
    tube = 0.40 * d["cal"] * d["tube"] * heavy * (0.7 if once else 1) + 1
    rest = {"On the shoulder": 0, "Two legs": 1.5, "Three legs": 12 + tube * 0.2, "On a small car": 25}[d["rest"]]
    extra = 0.8 * d["scope"] + 3.5 * d["night"] + 1.6 * d["shield"]
    ammo = shot * d["rounds"]
    total = tube + rest + extra + ammo
    capacity = d["crew"] * 24 * (4 if d["rest"] == "On a small car" else 1)
    pen = d["head"] * (22 if d["cone"] == "Copper" else 15) * (1.6 if d["m_guns"] else 1)
    reach = 1600 if wire else min(1500, v * v * 0.0092 * steady * RESTS[d["rest"]] ** 0.8 * (1.25 if d["scope"] else 1))
    chance = min(0.9, (0.78 if wire else 0.42 * steady ** 0.4 * RESTS[d["rest"]] ** 0.4 * (1.2 if d["scope"] else 1)))
    rate = 0 if once else min(10, 60 / (7 + shot * 1.6 + 6 * wire)) * min(1, 0.55 + 0.25 * d["crew"])
    back = 0 if wire else d["cal"] * (3.2 if gun else 1.6)
    parts = {"Barrel": tube, "Stand": rest, "Extras": extra, "Ammunition": ammo}
    bad, warn = [], []
    if total > capacity:
        bad.append(f"Too heavy for {d['crew']} to carry, by {total - capacity:.0f} kg.")
    if d["head"] < d["cal"] - 0.05:
        bad.append("The warhead rattles about in the tube. Make them the same width, or the warhead wider.")
    if d["head"] > d["cal"] + 0.05 and not once:
        bad.append("A warhead wider than the tube only works on a one-shot launcher.")
    if d["head"] > d["cal"] * 4:
        bad.append("The warhead is far too big for that tube.")
    if tube + shot > 16 and d["rest"] == "On the shoulder":
        bad.append("Too heavy to fire from the shoulder. Give it legs.")
    if once and d["rounds"] > 1:
        warn.append("Each round is a whole new launcher, so the rest are carried on the back.")
    if d["rest"] == "On the shoulder" and not d["shield"] and not wire and d["cal"] >= 7:
        warn.append("The hot blast reaches the firer's face. Add a shield, or issue goggles.")
    if back:
        warn.append(f"Deadly to anyone within {back:.0f} m behind it.")
    if d["crew"] < 2 and not once:
        warn.append("One person has to aim and load, so it's slow.")
    kind = {0: "One-shot anti-tank launcher", 1: "Anti-tank rocket launcher", 2: "Recoilless gun", 3: "Anti-tank missile"}[list(TUBES).index(d["action"])]
    power = min(1.6, pen / 220) * 34 + min(1.3, reach / 700) * 22 + chance * 22 + min(1, rate / 6) * 10 + min(1, 14 / total) * 12 + 6 * d["night"]
    hours = 40 * d["m_guns"] * (1 + total / 20)
    return dict(ok=not bad, bad=bad, warn=warn, parts=parts, capacity=capacity, total=total, spare=capacity - total, type=kind, shot=shot, weapon=tube + rest + extra, v=v, pen=pen, reach=reach, chance=chance, rate=rate, back=back, power=power, hours=hours, years=mage_time(hours, d["mages"]), months=0,
        cost=(12 + tube * 9 + rest * 3 + ammo * 6 + 60 * d["scope"] + 240 * d["night"] + 700 * wire * d["rounds"] ** 0.8) / 1000,
        hints={"Round": f"It burns through {pen:.0f} mm of armour at any distance. Wider warheads go deeper, and copper beats steel.", "Weapon": "Rockets push nothing back on the firer, but the blast behind is deadly."})


def at_stats(d, r, money, imbue):
    return [("Weapon weight", f"{r['weapon']:.1f} kg"), ("With ammunition", f"{r['total']:.1f} kg"), ("Crew", str(d["crew"])), ("Useful range", f"{r['reach']:,.0f} m"),
            ("Armour beaten", f"{r['pen']:.0f} mm"), ("Hits a tank", f"{r['chance'] * 100:.0f}% of the time"), ("Shots a minute", f"{r['rate']:.0f}" if r["rate"] else "One shot"), ("One round", f"{r['shot']:.1f} kg"),
            ("Danger behind it", f"{r['back']:.0f} m" if r["back"] else "None"), ("Cost", f"{r['cost'] * 1000:,.0f} each"), ("Imbuing time", imbue(r)), ("Combat rating", f"{r['power']:.0f}")]


def at_card(d, r):
    return [f"**Tube:** {d['cal']:g} cm wide, {d['tube']:g} m long  ", f"**Warhead:** {d['head']:g} cm, {d['cone'].lower()} cone  ", f"**Fired from:** {d['rest'].lower()}  ", f"**Rounds carried:** {d['rounds']}  "]


def at_views(d, r):
    col = NATIONS[d["nation"]]["army"]
    light = tint(col, 1.18)
    c, L, h = d["cal"] / 100, d["tube"], d["head"] / 100
    once, gun, wire = (d["action"] == list(TUBES)[i] for i in (0, 2, 3))
    y = 0.55 if d["rest"] != "On the shoulder" else 0.35
    s = []
    mid = L * 0.5
    if d["rest"] == "Two legs":
        s += [line([(L * 0.7, y), (L * 0.78, 0.12)], DARK, 4), line([(L * 0.7, y), (L * 0.62, 0.12)], DARK, 4)]
    elif d["rest"] == "Three legs":
        s += [line([(mid, y), (mid - 0.4, 0.05)], DARK, 5), line([(mid, y), (mid + 0.4, 0.05)], DARK, 5), line([(mid, y), (mid + 0.05, 0.05)], DARK, 5)]
    elif d["rest"] == "On a small car":
        s += [rect(mid - 0.55, 0.30, mid + 0.55, 0.38, col)] + wheel(mid - 0.3, 0.2, light) + wheel(mid + 0.3, 0.2, light) + [rect(mid - 0.05, 0.38, mid + 0.05, y, DARK)]
    if gun:
        s += [poly([(-L * 0.12, y + c * 1.2), (0, y + c * 0.7), (0, y - c * 0.7), (-L * 0.12, y - c * 1.2)], DARK), rect(0, y - c * 0.95, L * 0.22, y + c * 0.95, light)]
    s.append(rect(0, y - c * 0.6, L, y + c * 0.6, col))
    if once or wire:
        s += body(L - h * 0.2, y, h * 2.6, h, h * 1.7, light, "#B5472F", h * 0.35 if wire else 0)
    elif not gun:
        s += [poly([(-0.06, y + c * 0.95), (0.03, y + c * 0.6), (0.03, y - c * 0.6), (-0.06, y - c * 0.95)], DARK), rect(L - 0.03, y - c * 0.7, L, y + c * 0.7, DARK)]
    if d["rest"] == "On the shoulder" or d["rest"] == "Two legs":
        s += [poly([(L * 0.50, y - c * 0.6), (L * 0.56, y - c * 0.6), (L * 0.54, y - c * 0.6 - 0.13), (L * 0.49, y - c * 0.6 - 0.13)], "#8B5E34"), poly([(L * 0.66, y - c * 0.6), (L * 0.71, y - c * 0.6), (L * 0.70, y - c * 0.6 - 0.12), (L * 0.66, y - c * 0.6 - 0.12)], "#8B5E34"),
              poly([(L * 0.26, y - c * 0.6), (L * 0.40, y - c * 0.6), (L * 0.36, y - c * 0.6 - 0.09), (L * 0.27, y - c * 0.6 - 0.09)], "#8B5E34")]
    if d["scope"] or d["night"]:
        s += [rect(L * 0.52, y + c * 0.6, L * 0.55, y + c * 0.6 + 0.05, DARK), rect(L * 0.45, y + c * 0.6 + 0.05, L * 0.45 + 0.22, y + c * 0.6 + 0.10 + 0.04 * d["night"], INK)]
    else:
        s += [rect(L * 0.62, y + c * 0.6, L * 0.63, y + c * 0.6 + 0.06, DARK), rect(L * 0.45, y + c * 0.6, L * 0.46, y + c * 0.6 + 0.06, DARK)]
    if d["shield"]:
        s.append(poly([(L * 0.60, y - c * 0.6 - 0.10), (L * 0.63, y - c * 0.6 - 0.10), (L * 0.63, y + c * 0.6 + 0.18), (L * 0.60, y + c * 0.6 + 0.18)], light))
    if not once:
        s += body(L + 0.18, y - 0.02, max(0.35, h * 5), h, h * 2.0, light, "#B5472F", h * 0.4)
    s += ruler(0, 0.0, 0.5 if L < 2.2 else 1.0)
    return [("Side", s, False)]
