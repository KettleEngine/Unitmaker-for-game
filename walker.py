"""Walkers: tanks on legs. The legs are solved in 3D, so every view and the walking animation match."""
import math

import munitions as ammo
import parts as kit
import turrets
from aircraft import person, roundel
from ballistics import CANNON, GUN_TYPES, HOWITZER, aim, punch, shot_range, speed
from nations import NATIONS, flag
from ship_draw import line, oval, poly, rect
from ship_model import mage_time

SHAPES = ["Box", "Beetle (rounded)", "Wedge"]
KNEES = ["Spider (knees up high)", "Beast (knees bend forward and back)"]
DRIVES = {  # tonnes per horsepower, share of the power that reaches the legs, note
    "Petrol and hydraulics": (0.0085, 0.55), "Steam and pistons": (0.016, 0.50), "Electric motors": (0.012, 0.70), "Clockwork and cables": (0.0075, 0.38),
}
DEFAULT = dict(turrets.DEFAULTS, shell=ammo.STD_SHELL, shell2=ammo.NONE, bullets=ammo.BALL, minit=0, kind="Walker", name="New walker", nation="Union", shape="Beetle (rounded)", length=5.0, width=2.6, height=1.7, crew=4,
    legs=8, knees=KNEES[0], joints=1, leg=5.0, split=45, thick=28, foot=70, shield=6,
    clear=1.6, stance=2.4, splay=35, stride=1.6, pose=12,
    drive="Petrol and hydraulics", hp=240, fuel=400, front=16, side=12,
    turrets=1, gun=5.7, guns=1, mgs=3, flame=False, claws=True, alloy=False, stab=False, night=False, sealed=False, radio=False, smoke=False, light=False, arms=False, guntype=CANNON, barrel=30, mgcal=7.9, topmgs=0, opentop=False,
    m_engine=False, m_guns=False, m_armour=False, mages=8)
PRESETS = {
    "Spider tank": dict(DEFAULT),
    "Four-legged scout": dict(DEFAULT, shape="Wedge", length=3.8, width=1.9, height=1.5, crew=2, legs=4, knees=KNEES[1], leg=3.5, split=50, thick=24, foot=55, shield=0,
        clear=2.2, stance=0.7, splay=15, stride=1.8, hp=150, fuel=180, front=9, side=7, gun=0, guns=0, mgs=2, radio=True, claws=False),
    "Crab gun carrier": dict(DEFAULT, shape="Box", length=5.4, width=3.4, height=1.5, crew=5, legs=6, leg=5.0, thick=36, foot=100, shield=10,
        clear=1.0, stance=2.6, splay=30, stride=1.3, hp=280, front=22, side=14, gun=7.5, telev=18, tshape="Sloped wedge", mgs=1),
    "Tall stalker": dict(DEFAULT, length=4.2, width=2.4, height=1.7, crew=3, legs=6, joints=2, leg=12.5, split=48, thick=36, foot=90, shield=4,
        clear=5.5, stance=3.4, splay=40, stride=3.2, hp=300, front=12, side=9, gun=4.7, tshape="Dome", mgs=2, light=True),
    "Centipede assault walker": dict(DEFAULT, shape="Box", length=10.0, width=3.0, height=1.8, crew=9, legs=12, leg=4.4, thick=32, foot=85, shield=8,
        clear=1.2, stance=2.0, splay=20, stride=1.1, hp=480, fuel=900, front=22, side=16, turrets=2, gun=5.7, mgs=6, sealed=True, flame=True),
}
TABS = {
    "Body": [("shape", "Body shape", SHAPES), ("length", "Length", 2, 16, 0.1, "m"), ("width", "Width", 1.2, 7, 0.1, "m"), ("height", "Height of the body", 0.9, 4, 0.05, "m"), ("opentop", "Open-topped turrets"), ("crew", "Crew", 1, 20, 1, ""),
             ("front", "Front armour", 5, 100, 1, "mm"), ("side", "Side armour", 5, 80, 1, "mm")],
    "Legs": [("legs", "Number of legs", 4, 16, 2, ""), ("knees", "Leg style", KNEES), ("joints", "Knees on each leg", 1, 2, 1, ""), ("leg", "Leg length", 1.5, 18, 0.1, "m"),
             ("split", "Knee position (share above it)", 30, 70, 1, "%"), ("thick", "Leg thickness", 8, 110, 1, "cm"), ("foot", "Foot width", 15, 250, 5, "cm"), ("shield", "Leg armour", 0, 50, 1, "mm")],
    "Stance": [("clear", "Height off the ground", 0.3, 12, 0.1, "m"), ("stance", "How wide the feet stand out", 0.1, 9, 0.1, "m"), ("splay", "Front and back legs fan out", 0, 70, 1, "°"),
               ("stride", "Length of a step", 0.3, 7, 0.1, "m"), ("pose", "Pose (drag to walk)", 0, 100, 1, "%")],
    "Engine": [("drive", "What moves the legs", list(DRIVES)), ("hp", "Engine power", 30, 1500, 10, "hp"), ("fuel", "Fuel", 30, 4000, 10, "kg")],
    "Weapons": [("turrets", "Turrets", 0, 4, 1, ""), ("guns", "Guns in each turret", 0, 3, 1, ""), ("gun", "Gun calibre (0 for none)", 0, 24, 0.1, "cm"), ("guntype", "Gun type", GUN_TYPES), ("barrel", "Barrel length, in calibres", 8, 70, 1, "cal"), ("mgs", "Machine guns", 0, 12, 1, ""), ("topmgs", "Extra machine gun mounts on top", 0, 8, 1, ""), ("mgcal", "Machine gun calibre", 6, 20, 0.1, "mm"), ("flame", "Flamethrower")],
    "Turrets": [*turrets.rows(), ("minit", "Extra small machine gun turrets", 0, 4, 1, ""), *turrets.EXTRAS],
    "Ammo": [*ammo.SHELL_ROWS, ammo.BULLET_ROW],
    "Tech": [("claws", "Climbing claws"), ("arms", "Front grabbing arms"), ("sealed", "Sealed against spice gas (for NOD)"), ("radio", "Radio set"), ("smoke", "Smoke launchers"), ("light", "Searchlight"), ("alloy", "Welded alloy steel (tougher for its weight)"), ("stab", "Steadied guns (fire while walking)"), ("night", "Night vision")],
}


def hips(d):
    """(position along the body, fan angle in radians) for each leg on one side, back to front."""
    k = d["legs"] // 2
    out = []
    for i in range(k):
        u = i / (k - 1) if k > 1 else 0.5
        out.append((d["length"] * (0.10 + 0.80 * u), math.radians(d["splay"]) * (2 * u - 1)))
    return out


def leg_points(d, i, side, t):
    """Joints of one leg from hip to foot as (x forward, y sideways, z up). t is the point in the walking cycle."""
    x0, fan = hips(d)[i]
    stance = d["stance"]
    hip = (x0, side * d["width"] * 0.46, d["clear"] + d["height"] * 0.22)
    out = stance + d["width"] * 0.04
    rest = (x0 + out * math.tan(fan), side * (d["width"] * 0.5 + stance), 0.0)
    if d["legs"] == 4:  # one foot at a time, so three always hold it up
        phase, down = {(0, -1): 0.0, (1, -1): 0.25, (0, 1): 0.5, (1, 1): 0.75}[(i, side)], 0.75
    else:
        phase, down = 0.5 * ((i + (side > 0)) % 2), 0.5
    p = (t + phase) % 1
    if p < down:
        dx, lift = d["stride"] * (0.5 - p / down), 0.0
    else:
        q = (p - down) / (1 - down)
        dx, lift = d["stride"] * (-0.5 + (1 - math.cos(math.pi * q)) / 2), math.sin(math.pi * q) * min(0.35 * d["clear"] + 0.15, 0.22 * d["leg"])
    foot = (rest[0] + dx, rest[1], lift)
    pts, total = [hip], d["leg"]
    if d["joints"] == 2:  # a short first link swings up and out from the hip
        h = math.hypot(foot[0] - hip[0], foot[1] - hip[1]) or 1
        a = 0.24 * total
        ux, uy = (foot[0] - hip[0]) / h, (foot[1] - hip[1]) / h
        hip = (hip[0] + ux * a * 0.72, hip[1] + uy * a * 0.72, hip[2] + a * 0.69)
        pts.append(hip)
        total -= a
    a, b = total * d["split"] / 100, total * (1 - d["split"] / 100)
    v = [foot[k] - hip[k] for k in range(3)]
    dist = max(1e-6, math.sqrt(sum(c * c for c in v)))
    u = [c / dist for c in v]
    reach = min(max(dist, abs(a - b) + 1e-6), a + b - 1e-6)
    along = (a * a - b * b + reach * reach) / (2 * reach)
    up = math.sqrt(max(0, a * a - along * along))
    if d["knees"] == KNEES[0]:
        w = [0.0, 0.0, 1.0]
    else:
        w = [1.0 if i < d["legs"] / 4 else -1.0, 0.0, 0.0]
    dot = sum(w[k] * u[k] for k in range(3))
    w = [w[k] - dot * u[k] for k in range(3)]
    size = math.sqrt(sum(c * c for c in w)) or 1
    knee = tuple(hip[k] + u[k] * along + w[k] / size * up for k in range(3))
    return pts + [knee, foot]


def needed(d):
    """Shortest leg that still reaches at both ends of a step."""
    drop = d["clear"] + d["height"] * 0.22
    worst = 0
    for x0, fan in hips(d):
        out = d["stance"] + d["width"] * 0.04
        fx = abs(out * math.tan(fan)) + d["stride"] / 2
        worst = max(worst, math.sqrt(drop**2 + out**2 + fx**2))
    if d["joints"] == 2:  # the first link points away from the ground
        lo, hi = worst, worst * 3
        for _ in range(40):
            m = (lo + hi) / 2
            a = 0.24 * m
            h = math.sqrt(max(0, worst**2 - drop**2))
            ok = math.hypot(h - a * 0.72, drop + a * 0.69) <= m - a
            lo, hi = (lo, m) if ok else (m, hi)
        worst = hi
    return worst * 1.02


@kit.install
def calc(d):
    fit = d["fit"]
    mill, gun = fit.mill, fit.gun
    L, W, H, n = d["length"], d["width"], d["height"], d["legs"]
    d8 = 7.85 / 1000
    cannons = d["turrets"] * d["guns"] if d["gun"] else 0
    round_ = {"Box": 1.0, "Beetle (rounded)": 0.88, "Wedge": 0.92}[d["shape"]]
    plates = (2 * W * H * 0.8 * d["front"] + 2 * L * H * 0.85 * d["side"] + L * W * 1.9 * max(6, d["side"] * 0.5)) * d8 * round_ * fit.plate.weight
    size = (0.55 + 0.10 * d["gun"]) * d["tsize"] / 100
    tur = turrets.calc(d, (size * 2) ** 2 * d["front"] * d8)
    fx = ammo.shells(d)
    turret = fit.plate.weight * d["tarm"] / 100 * tur.weight * d["turrets"] * ((size * 2) ** 2 * 1.05 * d["front"] * d8 * 0.9 + 0.35) * (0.72 if d["opentop"] else 1)
    turret = kit.turret(d, turret, d["turrets"]) * (0.72 if d["opentop"] and fit.turret else 1)
    frame = 0.20 * L * W * (1 + 0.15 * H)
    per_hp, eff = DRIVES[d["drive"]]
    eng = kit.engine(d, d["hp"] * per_hp + 0.3, 0.0035)
    t = d["thick"] / 100
    one = 7.85 * 0.24 * math.pi / 4 * t * t * d["leg"] + 0.10 + 0.9 * t * d["joints"] + 0.12 * (d["foot"] / 100) ** 2
    shield = math.pi * t * d["leg"] * 0.6 * d["shield"] * d8
    legs = n * (one + shield)
    rounds = 60 * min(1, (7 / max(1, d["gun"])) ** 1.6)
    gunw = cannons * (0.006 * d["gun"] ** 2 * (0.4 + 0.6 * d["barrel"] / 30) * gun.weight + 0.05 + 0.0159 * d["gun"] ** 3 * 1.6 * fx.weight * rounds / 1000) + (d["mgs"] + d["topmgs"] + d["minit"]) * 0.11 * (d["mgcal"] / 7.9) ** 1.8 + d["minit"] * (0.16 + 0.9 * d["side"] * d8) + 0.35 * d["flame"]
    tech = (0.35 + 0.05 * L * W) * d["sealed"] + 0.12 * d["radio"] + 0.08 * d["smoke"] + 0.06 * d["light"] + 0.03 * n * d["claws"] + 1.1 * d["arms"]
    parts = {"Body": frame, "Legs": legs, "Engines": eng, "Fuel": d["fuel"] / 1000, "Armour": plates + turret, "Weapons": gunw, "Crew and tech": 0.11 * d["crew"] + tech}
    total = sum(parts.values())
    standing = max(3, n // 2)
    arm = max(0.4, math.hypot(d["stance"], 0.3 * d["stride"]))
    strong = 150e6 * 0.07 * t**3 * (1.4 if d["m_armour"] else 1)
    by_leg = standing * strong / (arm * 9810)
    by_mud = standing * math.pi / 4 * (d["foot"] / 100) ** 2 * 25
    capacity = min(by_leg, by_mud)
    pressure = total / (standing * math.pi / 4 * (d["foot"] / 100) ** 2) / 10
    # speed: whichever runs out first of engine power, leg swing and balance
    hp = d["hp"] * (2 if d["m_engine"] else 1)
    v_power = hp * 746 * eff / (total * 9810 * 0.26)
    swing = 0.44 * math.pi * math.sqrt(0.62 * d["leg"] / 9.81)
    v_swing = d["stride"] / swing * (0.6 if n == 4 else 1.0)
    v_step = math.sqrt(0.55 * 9.81 * (d["clear"] + 0.3 * H))
    v = min(v_power, v_swing, v_step)
    limit = "engine power" if v == v_power else "how fast the legs can swing" if v == v_swing else "losing its balance"
    kmh = v * 3.6
    trench = 0.9 * d["stride"] + (0.30 * L if n >= 6 else 0.05 * L)
    step = 0.62 * d["clear"] + 0.1 * d["leg"]
    lose = n // 2 - 2
    slope = 24 + 3 * min(n, 10) - 5 * max(0, d["clear"] - 2.5) + (14 if d["claws"] else 0)
    slope = max(5, min(65, slope))
    tall = d["clear"] + H + (0.45 + 0.02 * d["gun"]) * tur.high * (d["turrets"] > 0)
    body_t = total - legs
    cog = (body_t * (d["clear"] + H * 0.5) + legs * (d["clear"] * 0.6)) / total
    tip = (W / 2 + d["stance"]) / cog
    reach = d["fuel"] / (d["hp"] * (mill.burn * 1.35 if mill else 0.33) * max(0.25, min(1, v / max(0.01, v_power)))) * kmh * 0.7
    tough = fit.plate.strong * (1.4 if d["m_armour"] else 1) * (1.15 if d["alloy"] else 1)
    f, sd = d["front"] * tough, d["side"] * tough
    proof = "Nothing" if sd < 7 else "Rifles" if sd < 13 else "Heavy MGs" if f < 24 else "Light cannon" if f < 36 else "Field guns" if f < 60 else "Nearly anything"
    m = d["m_engine"] + d["m_guns"] + d["m_armour"]
    power = (min(1, cannons * d["gun"] ** 1.4 * ammo.score(fx) * gun.fire * tur.loading * tur.aim / 26) * 32 * (1 + 0.25 * d["stab"] + 0.1 * d["night"]) + min(1, (d["mgs"] + d["topmgs"] + 1.4 * d["minit"]) * ammo.BULLETS[d["bullets"]] * (d["mgcal"] / 7.9) ** 0.7 / 6) * 12 + min(1, (f + sd) / 90 * (0.8 + 0.2 * min(2, d["tarm"] / 100 * tur.prot) if d["turrets"] else 1)) * 28 + min(1, kmh / 25) * 10 + min(1, trench / 4) * 10 + min(1, lose / 4) * 6
             + min(1, d["shield"] / 15) * 4 + 6 * d["flame"] + 3 * d["arms"]) * 3 ** (m / 3) * (1 + 0.08 * d["radio"] + 0.04 * d["smoke"])
    hours = gunw * 2600 * d["m_guns"] + (eng + legs * 0.4) * 5200 * d["m_engine"] + (plates + turret + legs) * 1300 * d["m_armour"]
    bad, warn = [], []
    want = needed(d)
    if d["leg"] < want:
        bad.append(f"The legs don't reach. They need to be {want:.1f} m, or lower the body, or bring the feet in.")
    inner = d["leg"] * (0.76 if d["joints"] == 2 else 1)
    drop = d["clear"] + H * 0.22
    if math.hypot(drop, d["stance"]) < inner * abs(1 - 2 * d["split"] / 100):
        bad.append("The legs can't fold up that small. Shorten them, or move the knee nearer the middle.")
    if total > capacity:
        fix = "Use thicker or more legs, or stand narrower." if by_leg < by_mud else "Give it bigger feet or more legs."
        bad.append(f"Too heavy by {total - capacity:,.1f} tonnes: {'the legs would snap' if by_leg < by_mud else 'the feet would sink'}. {fix}")
    k = n // 2
    if k > 1:
        lateral = d["stance"] + W * 0.04
        gap = (hips(d)[1][0] + lateral * math.tan(hips(d)[1][1])) - (hips(d)[0][0] + lateral * math.tan(hips(d)[0][1]))
        if gap < d["foot"] / 100 + 0.05 or L * 0.8 / (k - 1) < t * 1.25:
            bad.append("The legs are packed too tightly and would trip each other. Use fewer or thinner legs, a longer body, or fan them out.")
        elif gap < d["foot"] / 100 + 0.5 * d["stride"] and n > 4:
            warn.append("The feet pass very close together. Shorter steps would be safer.")
    if tip < 0.55:
        bad.append("It would fall over sideways. Widen the stance or lower the body.")
    elif tip < 0.9:
        warn.append("Tall and narrow: a near miss could tip it over.")
    room = L * W * H * 0.55 * round_ - eng * 1.2 - d["fuel"] / 900 - cannons * d["gun"] * 0.10 - 0.8 * d["sealed"]
    if room < d["crew"] * 0.62:
        bad.append(f"Not enough room inside for {d['crew']} crew.")
    if d["turrets"] and (fit.turret.d["wide"] if fit.turret else size * 2) > W * 1.02:
        bad.append("The cannon needs a turret wider than the body.")
    if d["turrets"] * size * 2.1 > L * 0.98:
        bad.append("The turrets don't fit along the body.")
    if d["guns"] > 2 and d["gun"] > 6:
        bad.append("Three cannons that big won't fit in one turret.")
    how = d["guntype"] == HOWITZER
    v0 = speed(d["barrel"], 0.6 if how else 1.05)
    far = shot_range(d["gun"], v0, d["telev"]) * fx.reach if cannons else 0
    pen = punch(d["gun"], v0) * (0.8 if how else 1) * (1.6 if d["m_guns"] else 1) * fx.pen if cannons else 0
    if cannons:
        ammo.shell_faults(d, bad)
        turrets.faults(tur, bad, warn)
    if d["turrets"] and d["tarm"] / 100 * tur.prot < 0.7:
        warn.append("The turrets are the weak spot. Give them more armour.")
    if d["minit"] * 1.3 + d["turrets"] * size * size * 3 > L * W * 0.8:
        bad.append("There's no space for that many small turrets.")
    if d["opentop"] and d["sealed"]:
        bad.append("Open turrets can't be sealed against spice gas.")
    if d["topmgs"] > L * W / 2.4:
        bad.append("There's no space for that many machine guns on top.")
    if cannons and max(1, d["guns"]) * 0.0159 * d["gun"] ** 3 * v0 / (total * 1000) > 0.10 * (W + 2 * d["stance"]):
        warn.append("The recoil could knock it off its feet.")
    if kmh < 3:
        warn.append(f"Slower than a walking soldier, limited by {limit}.")
    if tall > 6:
        warn.append(f"{tall:.1f} m tall, so every gun for miles can see it.")
    if n == 4:
        warn.append("With four legs, losing one brings it down.")
    if not d["shield"]:
        warn.append("Bare legs: one grenade in a knee could cripple it.")
    if d["crew"] < 1 + (cannons > 0) + (d["mgs"] > 1) + d["minit"]:
        warn.append("Too few crew to walk and fight at once.")
    if d["sealed"]:
        warn.append("Sealed inside, the crew have a few hours of air. The filters still turn radioactive.")
    base = {4: "Four-legged walker", 6: "Six-legged walker", 8: "Spider tank"}.get(n, "Centipede tank")
    kind = ("Light " if total < 9 else "Heavy " if total > 28 else "") + (base.lower() if total < 9 or total > 28 else base)
    return dict(ok=not bad, bad=bad, warn=warn, parts=parts, capacity=capacity, total=total, spare=capacity - total, type=kind, pressure=pressure, kmh=kmh, limit=limit, trench=trench, step=step,
        lose=lose, slope=slope, tall=tall, reach=reach, proof=proof, cannons=cannons, tur=tur, hints={"Turrets": turrets.note(tur, d["front"] * d["tarm"] / 100, far if cannons else None) if d["turrets"] else "No main turrets. Add some in the Weapons tab.", "Ammo": ammo.shell_note(fx) if cannons else "No big guns to load."}, far=far, pen=pen, power=power, hours=hours, years=mage_time(hours, d["mages"]), months=1.5 + total / 9,
        cycle=max(0.7, min(5, d["stride"] / max(0.05, v) / (0.75 if n == 4 else 0.5))), cost=(frame * 1.4 + legs * 5 + eng * 6 + (plates + turret) * 1.9 + gunw * 5 + tech * 4) * 1.1)


def stats(d, r, money, imbue):
    return [("Weight", f"{r['total']:,.1f} t"), ("Crew", f"{d['crew']}"), ("Walking speed", f"{r['kmh']:.1f} km/h"), ("Speed limited by", {"engine power": "Engine", "how fast the legs can swing": "Leg swing"}.get(r["limit"], "Balance")),
            ("Steps across trenches", f"{r['trench']:.1f} m"), ("Steps over walls", f"{r['step']:.1f} m"), ("Climbs slopes", f"{r['slope']:.0f}°"), ("Legs it can lose", f"{r['lose']} of {d['legs']}"),
            ("Safe against", r["proof"]), ("Build time and cost", f"{max(1, r['months'] * 4.3):.0f} weeks, {money(r['cost'])}"), ("Imbuing time", imbue(r)), ("Combat rating", f"{r['power']:.0f}")]


def card(d, r):
    word = "howitzer" if d["guntype"] == HOWITZER else "cannon"
    mg = d["mgs"] + d["topmgs"] + d["minit"]
    gun = f"{r['cannons']} × {d['gun']:g} cm {word} (L/{d['barrel']}, reaches {r['far']:.1f} km, beats {r['pen']:.0f} mm), " if r["cannons"] else ""
    return [f"**Legs:** {d['legs']}, each {d['leg']:g} m long with {d['joints']} {'knee' if d['joints'] == 1 else 'knees'}  ", f"**Height:** {r['tall']:.1f} m tall, {d['clear']:g} m off the ground  ", f"**Range:** {r['reach']:,.0f} km  ",
            f"**Weapons:** {gun}{mg} × {d['mgcal']:g} mm machine gun{'' if mg == 1 else 's'}{', flamethrower' if d['flame'] else ''}  ", f"**Armour:** front {d['front']} mm, sides {d['side']} mm, legs {d['shield']} mm  ", f"**Engine:** {d['hp']} hp, {d['drive'].lower()}  "] + ([f"**Turrets:** {d['turrets']}, {d['tshape'].lower()}{', plus ' + str(d['minit']) + ' small ones' if d['minit'] else ''}  "] if d["turrets"] else []) + (ammo.loaded(d, "shell", "shell2") if r["cannons"] else [])


def shade(col, k):
    return "#%02X%02X%02X" % tuple(max(0, min(255, int(int(col[i : i + 2], 16) * k))) for i in (1, 3, 5))


def limb(a, b, wa, wb, col):
    """A tapered leg section."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    n = math.hypot(dx, dy)
    if n < 0.02:
        return []
    nx, ny = -dy / n, dx / n
    return [poly([(a[0] + nx * wa / 2, a[1] + ny * wa / 2), (b[0] + nx * wb / 2, b[1] + ny * wb / 2), (b[0] - nx * wb / 2, b[1] - ny * wb / 2), (a[0] - nx * wa / 2, a[1] - ny * wa / 2)], col)]


def draw_leg(d, pts, look, col, joint):
    """look turns a 3D point into the 2D view."""
    t = d["thick"] / 100
    p = [look(q) for q in pts]
    s = []
    f = d["foot"] / 100
    x, y = p[-1]
    seen_above = look((0, 0, 1)) == look((0, 0, 0))
    if seen_above:
        s.append(oval(x, y, f / 2, f / 2, joint))
    else:
        s.append(poly([(x - f / 2, y), (x + f / 2, y), (x + f * 0.26, y + 0.10 + f * 0.16), (x - f * 0.26, y + 0.10 + f * 0.16)], joint))
        if d["claws"]:
            s += [poly([(x + k * f / 2, y + 0.08), (x + k * (f / 2 + 0.16), y - 0.02), (x + k * f * 0.36, y)], "#D8D2C0") for k in (-1, 1)]
    for i in range(len(p) - 1):
        last = i == len(p) - 2
        end = p[i + 1] if not last or seen_above else (p[i + 1][0], p[i + 1][1] + 0.10 + f * 0.10)
        s += limb(p[i], end, t * (1.0 if not last else 0.95), t * (0.95 if not last else 0.5), col)
        if d["shield"] and not last:
            mid = [(p[i][k] * 0.75 + end[k] * 0.25, p[i][k] * 0.2 + end[k] * 0.8) for k in (0, 1)]
            s += limb((mid[0][0], mid[1][0]), (mid[0][1], mid[1][1]), t * 1.35, t * 1.25, shade(col, 1.15))
    s += [oval(q[0], q[1], t * 0.62, t * 0.62, joint) for q in p[:-1]]
    return s


def views(d, r):
    nat = NATIONS[d["nation"]]
    body = nat["army"]
    light, far, joint, dark, ink = shade(body, 1.18), shade(body, 0.62), shade(body, 0.45), "#2F3128", "#14160F"
    L, W, H, C = d["length"], d["width"], d["height"], d["clear"]
    top = C + H
    k = d["legs"] // 2
    t = d["pose"] / 100
    size = (0.55 + 0.10 * d["gun"]) * d["tsize"] / 100
    th = (0.42 + 0.022 * d["gun"]) * d["theight"] / 100
    barrel = d["gun"] / 100 * d["barrel"]
    near = {i: leg_points(d, i, -1, t) for i in range(k)}
    away = {i: leg_points(d, i, 1, t) for i in range(k)}
    # a fixed frame, so the picture doesn't jump about while it walks
    every = [q for s_ in (-1, 1) for i in range(k) for j in range(8) for q in leg_points(d, i, s_, j / 8)]
    pad = max(d["foot"], d["thick"]) / 200 + 0.2
    xs, ys, zs = zip(*every)
    lo, hi, wide = min(0, min(xs)) - pad, max(L, max(xs)) + pad, max(abs(y) for y in ys) + pad
    high = max(top + 0.45 * (d["topmgs"] > 0) + (th * 1.3 if d["turrets"] else 0.1), max(zs) + pad)
    spots = [L * (0.5 if d["turrets"] == 1 else 0.22 + 0.56 * i / (d["turrets"] - 1)) for i in range(d["turrets"])]
    tr = min(size, L * 0.45 / max(1, d["turrets"]))

    side = lambda q: (q[0], q[2])
    s = [("frame", [(lo, 0), (hi, high)])]
    for i in range(k):
        s += draw_leg(d, away[i], side, far, shade(joint, 0.8))
    if d["shape"] == "Box":
        hull = [(L * 0.02, C + H * 0.12), (0, C + H * 0.55), (L * 0.05, top), (L * 0.80, top), (L * 0.98, C + H * 0.62), (L, C + H * 0.35), (L * 0.94, C), (L * 0.08, C)]
    elif d["shape"] == "Wedge":
        hull = [(0, C + H * 0.25), (0, top * 1.0 - H * 0.05), (L * 0.12, top), (L * 0.55, top), (L, C + H * 0.22), (L * 0.95, C), (L * 0.06, C)]
    else:
        hull = [(L / 2 - L / 2 * math.cos(a), C + H * 0.30 + (H * 0.70 if a <= math.pi else H * 0.30) * math.sin(a)) for a in (math.pi * 2 * j / 40 for j in range(40))]
    s.append(poly(hull, body))
    if d["shape"] == "Beetle (rounded)":
        for u in (0.32, 0.68):
            x = L * u
            z = H * 0.30 + H * 0.70 * math.sqrt(max(0, 1 - (2 * u - 1) ** 2))
            s.append(line([(x, C + z), (x + L * 0.02, C + H * 0.30)], dark, 1))
        s.append(line([(L * 0.01, C + H * 0.32), (L * 0.99, C + H * 0.32)], dark, 1))
    else:
        s += [oval(L * 0.1 + j * 0.45, C + H * 0.30, 0.03, 0.03, dark) for j in range(int(L * 0.8 / 0.45))]
    ex = L * (0.86 if d["shape"] != "Wedge" else 0.74)
    s += [rect(ex - 0.16, C + H * 0.56, ex + 0.16, C + H * 0.68, ink)]
    if d["shape"] == "Beetle (rounded)":
        s += [oval(L * 0.945, C + H * 0.45, 0.10, 0.10, "#C9DCE6")]
    minis = [L * 0.80, L * 0.20, L * 0.74, L * 0.14][: d["minit"]]
    curve = lambda x: C + H * 0.30 + H * 0.70 * math.sqrt(max(0, 1 - (2 * x / L - 1) ** 2)) if d["shape"] == "Beetle (rounded)" else top - (max(0, x / L - 0.55) / 0.45 * H * 0.78 if d["shape"] == "Wedge" else 0)
    for x in minis:
        s += turrets.mini_side(x, curve(x) - 0.03, d, light, ink, 1 if x > L / 2 else -1)
    for x in spots:
        s += turret_side(d, r, x, top, tr, th, barrel, body, light, ink, nat)
    for i in range(d["topmgs"]):
        x = L * (0.5 + (i - (d["topmgs"] - 1) / 2) * min(0.14, 0.7 / d["topmgs"]))
        z = top + (th * (1.0 if d["opentop"] else 1.25) if any(abs(x - q) < tr * 0.6 for q in spots) else -0.02)
        g_ = 0.02 + d["mgcal"] * 0.003
        s += [line([(x, z), (x, z + 0.32)], dark, 3), ("thick", [(x - 0.28, z + 0.33), (x + 0.12, z + 0.36)], dark, g_ * 2.4), ("thick", [(x + 0.1, z + 0.355), (x + 0.6 + d["mgcal"] * 0.012, z + 0.40)], ink, g_)]
    if d["mgs"] and not d["turrets"]:
        s += [oval(L * 0.72, top - H * 0.08, 0.22, 0.22, light), line([(L * 0.74, top - H * 0.05), (L * 0.74 + 0.9, top - H * 0.02)], ink, 3)]
    fw = min(L * 0.17, H * 0.60)
    s += flag(L * 0.30 + fw / 2, C + H * 0.88, fw, d["nation"], "army", True)
    if d["mgs"] > 2:
        s.append(line([(L * 0.96, C + H * 0.38), (L * 0.96 + 0.6, C + H * 0.36)], ink, 3))
    if d["flame"]:
        y = C + H * 0.18
        s += [line([(L * 0.93, y), (L + 0.5, y)], ink, 4), poly([(L + 0.5, y), (L + 0.9, y + 0.2), (L + 0.8, y + 0.04), (L + 1.2, y - 0.06), (L + 0.75, y - 0.14)], "#E07B2E", "#B5472F")]
    if d["arms"]:
        s += limb((L * 0.92, C + H * 0.2), (L + 0.7, C + H * 0.55), 0.22, 0.18, light) + limb((L + 0.7, C + H * 0.55), (L + 1.35, C + H * 0.1), 0.18, 0.12, light)
        s += [poly([(L + 1.3, C + H * 0.14), (L + 1.75, C + H * 0.12), (L + 1.4, C - 0.02)], joint), poly([(L + 1.25, C + H * 0.05), (L + 1.55, C - 0.25), (L + 1.2, C - 0.12)], joint)]
    if d["radio"]:
        s.append(line([(L * 0.08, C + H * 0.6), (L * 0.05, top + 1.0)], dark, 2))
    if d["smoke"]:
        s += [line([(L * 0.10 + j * 0.16, top - H * 0.12), (L * 0.08 + j * 0.16, top + 0.22)], "#4B4F54", 4) for j in range(3)]
    if d["sealed"]:
        s += [rect(L * 0.12, top - H * 0.10, L * 0.12 + 0.5, top + 0.16, "#4B4F54")]
    if d["light"]:
        s.append(oval(L * 0.80, C + H * 0.80, 0.15, 0.17, "#F2E6A8"))
    for i in range(k):
        s += draw_leg(d, near[i], side, light if i % 2 else body, joint)
    s += person(lo - 0.6, 0)

    front = lambda q: (q[1], q[2])
    f = [("frame", [(-wide, 0), (wide, high)])]
    order = sorted(range(k), key=lambda i: i)
    for i in order[:-1]:
        for set_ in (near, away):
            f += draw_leg(d, set_[i], front, far, shade(joint, 0.8))
    hw = W / 2
    if d["shape"] == "Beetle (rounded)":
        f.append(poly([(hw * math.cos(a), C + H * 0.30 + (H * 0.70 if a <= math.pi else H * 0.30) * math.sin(a)) for a in (math.pi * 2 * j / 40 for j in range(40))], body))
        f += [oval(sg * hw * x, C + H * z, 0.10, 0.10, "#C9DCE6") for sg in (-1, 1) for x, z in ((0.22, 0.50), (0.48, 0.46))]
    else:
        f.append(poly([(-hw, C + H * 0.5), (-hw * 0.86, top), (hw * 0.86, top), (hw, C + H * 0.5), (hw * 0.86, C), (-hw * 0.86, C)], body))
        f.append(rect(-hw * 0.4, C + H * 0.62, hw * 0.1, C + H * 0.72, ink))
    if d["turrets"]:
        a = min(size, hw * 1.02)
        f += turrets.front(d, 0, top - 0.03, a, th, light, body, d["opentop"])
        for j in range(d["guns"] if d["gun"] else 0):
            u = (j - (d["guns"] - 1) / 2) * a * 0.55
            up = d["tline"] == turrets.STACK
            f.append(oval(0 if up else u, top + th * 0.5 + (u * 0.5 if up else 0), 0.06 + d["gun"] * 0.006, 0.06 + d["gun"] * 0.006, ink))
    if d["mgs"] > 2:
        f.append(oval(hw * 0.5, C + H * 0.30, 0.06, 0.06, ink))
    if d["flame"]:
        f.append(oval(0, C + H * 0.18, 0.09, 0.09, "#E07B2E"))
    for set_ in (near, away):
        f += draw_leg(d, set_[order[-1]], front, body, joint)

    above = lambda q: (q[0], q[1])
    v = [("frame", [(lo, -wide), (hi, wide)])]
    for i in range(k):
        for set_ in (near, away):
            v += draw_leg(d, set_[i], above, light if i % 2 else body, joint)
    if d["shape"] == "Beetle (rounded)":
        v.append(oval(L / 2, 0, L / 2, hw, body))
        v.append(line([(L * 0.03, 0), (L * 0.66, 0)], dark, 1))
        v.append(line([(L * 0.68, -hw * 0.92), (L * 0.74, 0), (L * 0.68, hw * 0.92)], dark, 1))
    elif d["shape"] == "Wedge":
        v.append(poly([(0, -hw * 0.85), (L * 0.55, -hw), (L, -hw * 0.35), (L, hw * 0.35), (L * 0.55, hw), (0, hw * 0.85)], body))
    else:
        v.append(poly([(0, -hw * 0.85), (L * 0.06, -hw), (L * 0.86, -hw), (L, -hw * 0.62), (L, hw * 0.62), (L * 0.86, hw), (L * 0.06, hw), (0, hw * 0.85)], body))
    for x in minis:
        v += [("thick", [(x, 0), (x + (0.8 if x > L / 2 else -0.8), 0)], ink, 0.05), oval(x, 0, 0.34, 0.34, light)]
    for x in spots:
        n = turrets.columns(d, d["guns"]) if d["gun"] else 0
        for j in range(n):
            y = (j - (n - 1) / 2) * tr * 0.55
            v.append(("thick", [(x, y), (x + tr * 0.9 + barrel * math.cos(math.radians(d["telev"] * 0.6)), y)], ink, d["gun"] * 0.018))
        v += turrets.top(d, x, 0, tr, min(tr, hw * 0.98), 1, light, body) + roundel(x - tr * 0.25, 0, tr * 0.42, nat["roundel"])
    return [("Side", s, False), ("Front", f, False), ("From above", v, False)]


def turret_side(d, r, x, top, tr, th, barrel, body, light, ink, nat):
    s, y = [], top - 0.05
    tilt = d["telev"] * 0.6 if d["telev"] > 30 else 3
    if d["opentop"]:
        s += [oval(x - tr * k, y + th + 0.12, 0.13, 0.17, "#5A4632") for k in (0.5, 0.05)]
    if d["gun"] and d["guns"]:
        s += turrets.barrels_side(d, d["guns"], x + tr * 0.4, y + th * 0.52, tr * 0.5 + barrel, d["gun"] * 0.018, tilt, 1, ink)
    if d["mgs"]:
        s.append(line([(x + tr * 0.6, y + th * 0.84), (x + tr * 0.85 + 0.55, y + th * 0.84)], ink, 3))
    s += turrets.side(d, x, y, tr, th, 1, light, body, d["opentop"])
    if d["gun"] and d["guns"]:
        s.append(rect(x + tr * 0.74, y + th * 0.30, x + tr * 1.02, y + th * 0.76, body))
    return s + roundel(x - tr * 0.1, y + th * 0.46, min(th * 0.28, tr * 0.4), nat["roundel"])
