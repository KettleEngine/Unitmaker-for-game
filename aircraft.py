"""Aeroplanes: maths and drawing. Tuned against the Camel, Grebe, Horsley and O/400."""
import math

import munitions as ammo
import parts as kit
import turrets
from nations import NATIONS, flag
from ship_draw import line, oval, person, poly, rect
from ballistics import mage_time

WINGS = ["One wing", "Two wings", "Three wings"]
FRAMES = {"Wood and fabric": (1.0, 1.0, 102), "Metal (smooth, all one piece)": (1.12, 0.52, 150)}  # weight, drag, landing speed it can take
WOOD, METAL = FRAMES
PISTON, SUPER, JET, BURNER = "Piston", "Piston with a supercharger", "Turbojet", "Turbojet with afterburner"
POWERS = {PISTON: 1.25, SUPER: 0.85, JET: 0.25, BURNER: 0.24}  # kg for each horsepower
DEFAULT = dict(turrets.AIR_DEFAULTS, bomb=ammo.STD_BOMB, torp=ammo.STD_TORP, bullets=ammo.BALL, kind="Aircraft", name="New plane", nation="Union", span=9.2, chord=1.45, wings="Two wings", length=6.8, crew=1, hp=300, engines=1,
    fuel=130, floats=False, closed=False, mgs=2, bombs=0, torpedo=False, armour=0, radio=False, chutes=False, camera=False, sync=True, hook=False, frame=WOOD, power=PISTON, swept=False, droptanks=False, radar=False, dive=False,
    m_engine=False, m_guns=False, m_armour=False, mages=6)
PRESETS = {
    "Fighter": dict(DEFAULT),
    "Scout": dict(DEFAULT, span=12.5, chord=1.7, length=8.8, crew=2, hp=380, fuel=340, mgs=3, radio=True, camera=True),
    "Torpedo seaplane": dict(DEFAULT, span=17, chord=2.3, length=11.5, crew=2, hp=650, fuel=420, floats=True, mgs=1, torpedo=True, sync=False),
    "Dive bomber": dict(DEFAULT, span=12, chord=1.8, length=9, crew=2, hp=520, fuel=300, mgs=3, bombs=250, hook=True),
    "Heavy bomber": dict(DEFAULT, span=27, chord=3.4, length=16.5, crew=5, hp=560, engines=2, fuel=1400, mgs=5, bombs=1100, sync=False, radio=True),
    "Giant bomber": dict(DEFAULT, span=38, chord=4.2, length=22, crew=8, hp=520, engines=4, fuel=2900, mgs=3, tnose=True, ttop=1, tbelly=1, tper=1, bombs=2200, sync=False, radio=True, closed=True),
    "Carrier fighter": dict(DEFAULT, span=9.6, length=7.0, hp=420, fuel=190, hook=True, radio=True),
    "Carrier torpedo plane": dict(DEFAULT, span=15, chord=2.2, length=10.8, crew=2, hp=620, fuel=380, mgs=2, torpedo=True, hook=True, radio=True),
    "Metal monoplane fighter": dict(DEFAULT, frame=METAL, wings="One wing", power=SUPER, span=10.5, chord=1.9, length=9, hp=1150, fuel=320, mgs=6, closed=True, radio=True),
    "Metal dive bomber": dict(DEFAULT, frame=METAL, wings="One wing", span=14, chord=2.3, length=11, crew=2, hp=1100, fuel=450, mgs=3, bombs=500, dive=True, closed=True, radio=True),
    "Four-engined bomber": dict(DEFAULT, frame=METAL, wings="One wing", power=SUPER, span=32, chord=4, length=22, crew=9, engines=4, hp=1300, fuel=6500, mgs=4, tnose=True, ttail=True, ttop=1, tper=2, bombs=4000, closed=True, radio=True, sync=False),
    "Jet fighter": dict(DEFAULT, frame=METAL, wings="One wing", power=JET, span=11.5, chord=2.3, length=11, hp=4600, engines=1, fuel=1300, mgs=4, closed=True, radio=True, sync=False),
    "Swept-wing jet fighter": dict(DEFAULT, frame=METAL, wings="One wing", power=JET, swept=True, span=11.3, chord=2.7, length=11.5, hp=9000, engines=1, fuel=1500, mgs=6, closed=True, radio=True, radar=True, sync=False),
    "Supersonic fighter": dict(DEFAULT, frame=METAL, wings="One wing", power=BURNER, swept=True, span=10.6, chord=3.4, length=12.5, hp=15500, engines=1, fuel=3000, mgs=4, closed=True, radio=True, radar=True, sync=False),
    "Carrier monoplane fighter": dict(DEFAULT, frame=METAL, wings="One wing", power=SUPER, span=12.4, chord=2.4, length=9.8, hp=1700, fuel=600, mgs=6, closed=True, radio=True, hook=True),
    "Carrier jet fighter": dict(DEFAULT, frame=METAL, wings="One wing", power=JET, swept=True, span=12, chord=3.2, length=11.8, hp=9000, engines=1, fuel=1900, mgs=4, bombs=400, closed=True, radio=True, radar=True, sync=False, hook=True),
    "Strategic jet bomber": dict(DEFAULT, frame=METAL, wings="One wing", power=JET, swept=True, span=38, chord=5.5, length=36, crew=5, engines=6, hp=9500, fuel=34000, mgs=2, bombs=9000, closed=True, radio=True, radar=True, sync=False),
}
TABS = {
    "Wings": [("frame", "Built from", list(FRAMES)), ("wings", "Wings", WINGS), ("span", "Wingspan", 6, 60, 0.1, "m"), ("chord", "Wing depth, front to back", 0.8, 6, 0.05, "m"), ("length", "Body length", 4.5, 50, 0.1, "m"),
              ("crew", "Crew", 1, 10, 1, ""), ("floats", "Floats (lands on water)"), ("closed", "Closed cabin"), ("swept", "Swept-back wings (for near the speed of sound)")],
    "Engines": [("power", "Engine type", list(POWERS)), ("engines", "Engines", 1, 8, 1, ""), ("hp", "Power of each engine", 60, 16000, 10, "hp"), ("fuel", "Fuel", 20, 60000, 10, "kg"), ("droptanks", "Drop tanks (half as much fuel again)")],
    "Weapons": [("mgs", "Machine guns", 0, 10, 1, ""), ("bombs", "Bombs", 0, 12000, 10, "kg"), ("torpedo", "Torpedo"), ("armour", "Armour around the crew", 0, 12, 1, "mm")],
    "Turrets": turrets.air_rows(3),
    "Ammo": [("bomb", "Bomb", ammo.BOMBS), ("torp", "Torpedo", ammo.TORPS), ammo.BULLET_ROW],
    "Tech": [("sync", "Guns that fire through the propeller"), ("hook", "Folding wings and hook (for carriers)"), ("radio", "Radio set"), ("camera", "Spy camera"), ("chutes", "Parachutes"), ("dive", "Dive brakes (for dive bombing)"), ("radar", "Radar in the nose")],
}


@kit.install
def calc(d):
    mill = d["fit"].mill
    n = WINGS.index(d["wings"]) + 1
    S = d["span"] * d["chord"] * (0.94 if n == 1 else n * 0.90)
    hp = d["hp"] * d["engines"]
    wing_hp = hp * (2 if d["m_engine"] else 1)
    heavy, slip, land = FRAMES[d["frame"]]
    jet = d["power"] in (JET, BURNER)
    if jet:
        land = 230
    fuel = d["fuel"] * (1.5 if d["droptanks"] else 1)
    structure = S * (9.2 + 0.20 * d["span"]) * (1.30 if n == 1 else 1.0) * heavy * (1.12 if d["swept"] else 1) + 13 * d["length"] + 0.55 * d["length"] ** 2
    engines = mill.t * 1000 * d["engines"] + 45 * d["engines"] if mill else hp * POWERS[d["power"]] + 45 * d["engines"]
    gear = (0.075 if d["floats"] else 0.035) * (structure + engines) + (60 if d["floats"] else 15)
    tur, bm, tp = turrets.air_calc(d), ammo.bomb_load(d, d["bombs"]), ammo.torpedo(d, True)
    guns = d["mgs"] * 27 + tur.kg
    load = bm.kg * 1.06 + (tp.kg + 30 if d["torpedo"] else 0)
    armour = d["armour"] / 1000 * 7850 * 1.1 * d["crew"]
    tech = 32 * d["radio"] + 9 * d["chutes"] * d["crew"] + 22 * d["camera"] + 6 * d["sync"] + (0.05 * structure + 12) * d["hook"] + 18 * d["closed"] + 25 * d["dive"] + 160 * d["radar"] + 30 * d["droptanks"]
    parts = {"Frame and wings": structure + gear, "Engines": engines, "Fuel": fuel, "Crew and armour": 88 * d["crew"] + armour, "Weapons": guns + load, "Tech": tech}
    total = sum(parts.values())
    cl = 1.35 if land < 120 else 1.8  # metal wings carry flaps
    limit_wing = S * 0.6125 * cl * (land / 3.6) ** 2 / 9.81  # must land slowly enough for its frame
    limit_power = wing_hp * (12.5 if land < 120 else 6.5 if not jet else 5.5)
    capacity = min(limit_wing, limit_power)
    cd = {1: 0.052, 2: 0.047, 3: 0.052}[n] + 0.013 * d["floats"] + 0.0015 * (d["engines"] - 1) + 0.0006 * d["mgs"] + tur.drag * 40 / max(40, S) + (0.004 if d["torpedo"] or d["bombs"] else 0) - 0.002 * d["closed"] + (0.003 if mill and mill.air else 0)
    cd = cd * slip * (0.72 if jet else 1) + 0.002 * d["droptanks"]
    watts = wing_hp * 746 * 0.72
    push = lambda v: watts * min(1.6, v / 150) * (1.35 if d["power"] == BURNER else 1) if jet else watts  # a jet pulls equally hard at any speed
    wall = 285 if d["swept"] else 235 if jet else 215  # m/s where the air starts to pile up in front
    wave = lambda v: 1 + (max(0, v - wall) / 32) ** 2 if d["power"] != BURNER or not d["swept"] else 1 + 0.10 * min(1, max(0, v - wall) / 50)
    ar = d["span"] / d["chord"] * (1 if n == 1 else 0.62)
    v = 60.0
    for _ in range(90):  # balance thrust against drag, with drag from lift included
        c = total * 9.81 / (0.6125 * S * v * v)
        v = 0.5 * v + 0.5 * (push(v) / (0.6125 * S * (cd * wave(v) + c * c / (math.pi * ar * 0.75)))) ** (1 / 3)
    stall = math.sqrt(total * 9.81 / (0.6125 * S * cl))
    vc = stall * (2.2 if jet else 1.3)
    c = total * 9.81 / (0.6125 * S * vc * vc)
    drag = 0.6125 * S * vc**3 * (cd + c * c / (math.pi * ar * 0.75))
    climb = (push(vc) * 0.80 - drag) / (total * 9.81)
    ceiling = min(20000, max(0, (3400 if jet or d["power"] == SUPER else 2600) * math.log(max(1, climb / 0.42))))
    reach = fuel / (hp * 0.62 * (mill.burn if mill else 0.22 if d["power"] == BURNER else 0.17 if jet else 0.235)) * v * 3.6 * 0.82
    turn = stall**2 * 2.2 / 9.81 / max(0.35, min(1, climb / 5)) ** 0.5
    k = d["m_engine"] + d["m_guns"] + d["m_armour"]
    power = (min(1.3, (d["mgs"] * (1 if d["sync"] or d["engines"] > 1 or d["crew"] > 1 else 0.5) + tur.fire * 1.3) * ammo.BULLETS[d["bullets"]] / 6) * 30 + (min(1, v * 3.6 / 300) + max(0, v * 3.6 / 300 - 1.1) * 0.6) * 25 + min(1, 50 / max(20, turn)) * 15
             + (min(1, bm.kg / 2500) * 25 * min(1.6, bm.use) * (1.3 if d["dive"] else 1) + 8 * min(1.8, tp.use) * d["torpedo"]) + min(1, ceiling / 7000) * 10) * 3 ** (k / 3) * (1 + 0.04 * d["radio"] + 0.15 * d["radar"])
    hours = (engines * 30 * d["m_engine"] + guns * 90 * d["m_guns"] + structure * 14 * d["m_armour"])
    bad, warn = [], []
    over = total - capacity
    if over > 0:
        why = "Bigger wings would help most." if limit_wing < limit_power else "It needs more engine power."
        bad.append(f"Too heavy by {over:,.0f} kg to fly safely. {why}")
    if climb < 0.8 and over <= 0:
        bad.append("It can barely climb. Add power or cut weight.")
    if d["span"] / d["chord"] > 12:
        bad.append("The wings are too long and thin, and would fold up.")
    if jet and d["frame"] == WOOD:
        bad.append("A jet would tear wood and fabric apart. Build it from metal.")
    if jet and n > 1:
        bad.append("Jets need a single wing.")
    if d["swept"] and n > 1:
        bad.append("Only a single wing can be swept back.")
    if d["swept"] and not jet:
        warn.append("Swept wings do nothing at propeller speeds, and make landing harder.")
    if v > wall + 12 and not (d["power"] == BURNER and d["swept"]):
        warn.append("It's pushing against the speed of sound, so it shakes and is hard to steer." + ("" if d["swept"] else " Swept wings would help."))
    if d["dive"] and not d["bombs"]:
        warn.append("Dive brakes, but no bombs to drop.")
    if n == 1 and d["span"] > 24 and d["frame"] == WOOD:
        warn.append("A single wing this long is beyond what most factories can build.")
    if d["span"] / d["length"] > 2.4:
        warn.append("The body is too short for those wings, so it will wobble.")
    if d["length"] > d["span"] * 1.15 and not jet:
        warn.append("The body is too long for those wings.")
    if d["crew"] * 1.5 + 2.6 > d["length"]:
        bad.append("The crew don't fit. Make the body longer.")
    if d["bombs"]:
        ammo.bomb_faults(bm, d["bombs"], bad)
        if bm.n and ammo.bomb_size(bm.design)[0] > d["length"] * 0.5:
            bad.append("Those bombs are too long to hang under this plane.")
    if d["torpedo"]:
        ammo.torp_faults(tp, bad)
        if not tp.air:
            warn.append("This torpedo isn't strengthened for dropping, so it may break when it hits the water.")
    if d["tnose"] and d["radar"]:
        bad.append("The radar and a nose turret can't share the nose.")
    if d["tnose"] and d["engines"] % 2:
        bad.append("The propeller is in the way of a nose turret. Use an even number of engines.")
    if tur.n and tur.n > d["crew"] - 1:
        bad.append(f"{tur.n} turret{'s need' if tur.n > 1 else ' needs'} {tur.n} gunner{'s' * (tur.n > 1)} besides the pilot. Add crew.")
    if d["ttop"] * 2.6 + 3 > d["length"] or d["tbelly"] * 2.6 + 3 > d["length"]:
        bad.append("There's no space for those turrets on this body.")
    if tur.n and d["tpower"]:
        warn.append("Powered turrets are ahead of their time, so expect jams.")
    if tur.n and d["tcal"] > 15 and d["span"] < 15:
        warn.append("Turret guns this big would shake a small plane to bits.")
    if d["torpedo"] and d["length"] < tp.long * 1.7:
        bad.append("The torpedo is too long for this plane.")
    if d["mgs"] and not d["sync"] and not jet and d["engines"] == 1 and d["crew"] == 1:
        warn.append("Without guns that fire through the propeller, the pilot can hardly aim.")
    if v * 3.6 > 330 and d["power"] == PISTON and d["frame"] == WOOD:
        warn.append("Faster than any warplane of the 1920s.")
    if d["hook"] and d["span"] > 18:
        warn.append("Probably too big for a carrier's lift.")
    if d["torpedo"]:
        kind = "Torpedo bomber"
    elif d["bombs"] >= 1500:
        kind = "Giant bomber" if d["engines"] > 2 else "Heavy bomber"
    elif d["bombs"] >= 600:
        kind = "Heavy bomber" if d["engines"] > 1 else "Bomber"
    elif d["bombs"] >= 100:
        kind = "Light bomber"
    elif d["crew"] > 1 or d["mgs"] == 0:
        kind = "Scout plane"
    else:
        kind = "Fighter"
    if d["dive"] and d["bombs"]:
        kind = "Dive bomber"
    if jet:
        kind = "Strategic jet bomber" if d["bombs"] >= 2000 else "Supersonic fighter" if v > 340 and d["mgs"] else "Jet " + kind[0].lower() + kind[1:]
    if not d["mgs"] and not d["bombs"] and not d["torpedo"] and not d["camera"] and not tur.n:
        kind = "Jet transport" if jet else "Transport plane"
    if d["floats"]:
        kind = kind.replace("Torpedo bomber", "Torpedo seaplane") if d["torpedo"] else f"{kind} seaplane"
    return dict(ok=not bad, bad=bad, warn=warn, parts=parts, capacity=capacity, total=total, spare=capacity - total, area=S, kmh=v * 3.6, stall=stall * 3.6, climb=climb,
        ceiling=ceiling, reach=reach, turn=turn, tur=tur, bombs=bm, torp=tp, hints={"Turrets": tur.note, "Ammo": (bm.note if d["bombs"] else "No bombs carried.") + (" " + tp.note if d["torpedo"] else "")}, power=power, hours=hours, years=mage_time(hours, d["mages"]), type=kind, load=load,
        months=0.6 + total / 2600, cost=(structure * 0.02 + engines * (0.12 if jet else 0.045) + guns * 0.05 + tech * 0.08) * 0.6)


def stats(d, r, money, imbue):
    return [("Weight in the air", f"{r['total']:,.0f} kg"), ("Top speed", f"{r['kmh']:.0f} km/h"), ("Landing speed", f"{r['stall']:.0f} km/h"), ("Range", f"{r['reach']:,.0f} km"),
            ("Climb", f"{max(0, r['climb']):.1f} m/s"), ("Ceiling", f"{r['ceiling']:,.0f} m"), ("Tightest turn", f"{r['turn']:.0f} m"), ("Bomb load", f"{r['load']:,.0f} kg" if r["load"] else "None"),
            ("Wing area", f"{r['area']:.0f} m²"), ("Build time and cost", f"{max(1, r['months'] * 4.3):.0f} weeks, {money(r['cost'])}"), ("Imbuing time", imbue(r)), ("Combat rating", f"{r['power']:.0f}")]


def card(d, r):
    return [f"**Crew:** {d['crew']}  ", f"**Engines:** {d['engines']} × {d['hp']:,} hp, {d['power'].lower()}  ", f"**Built from:** {d['frame'].split(' (')[0].lower()}  ", f"**Machine guns:** {d['mgs']}, firing {d['bullets'].split(' (')[0].lower()}  "] + ([f"**Gun turrets:** {r['tur'].n} with {r['tur'].guns} × {d['tcal']:g} mm guns, {d['tcover'].lower()}  "] if r["tur"].n else []) + ([f"**Bombs:** {r['bombs'].note}  "] if d["bombs"] else []) + ammo.loaded(d, *(["torp"] if d["torpedo"] else []))


def roundel(x, y, rad, cols, squash=1.0):
    return [oval(x, y, rad * f * squash, rad * f, c, c, 0) for f, c in zip((1, 0.68, 0.36), cols)]


def engine_spots(d):
    """(sideways position, on the nose?) for each engine."""
    n = d["engines"]
    out = [(0, True)] if n % 2 else []
    for i in range(n // 2):
        y = d["span"] * (0.15 + 0.13 * i)
        out += [(y, False), (-y, False)]
    return out


def views(d, r):
    nat = NATIONS[d["nation"]]
    skin, up, dark, cols = nat["skin"], nat["upper"], nat["dark"], nat["roundel"]
    L, sp, ch = d["length"], d["span"], d["chord"]
    n = WINGS.index(d["wings"]) + 1
    h = 0.55 + 0.085 * L  # body height
    nose = d["engines"] % 2 == 1
    gap = ch * 0.95 + 0.25
    wx = L * 0.70  # wing front edge
    wheel = 0.30 + 0.022 * L
    ground = -(h * 0.5 + wheel * 2 + 0.35)
    s = []
    jet = d["power"] in (JET, BURNER)
    spin = min(2.1, 0.95 + d["hp"] ** 0.5 * 0.028)  # propeller radius
    pod = min(0.95, 0.30 + d["hp"] ** 0.5 * 0.009)  # half the thickness of a jet engine
    lean = 0.55 if d["swept"] else 0
    levels = {1: [h * 0.28], 2: [-h * 0.36, -h * 0.36 + gap], 3: [-h * 0.40, -h * 0.40 + gap * 0.8, -h * 0.40 + gap * 1.6]}[n]
    # far side things first
    if d["floats"]:
        fy = ground + wheel
        s.append(poly([(L * 0.28, fy + 0.25), (L * 0.93, fy + 0.32), (L * 0.99, fy + 0.15), (L * 0.9, fy - 0.38), (L * 0.6, fy - 0.45), (L * 0.28, fy + 0.05)], up))
        for x in (0.46, 0.80):
            s.append(line([(L * x, fy + 0.3), (L * (x + 0.02), -h * 0.35)], dark, 3))
    else:
        for a, b in ((0.79, 0.74), (0.79, 0.84)):
            s.append(line([(L * a, ground + wheel), (L * b, -h * 0.4)], dark, 3))
        s += [oval(L * 0.79, ground + wheel, wheel, wheel, "#2B2B2B"), oval(L * 0.79, ground + wheel, wheel * 0.55, wheel * 0.55, up)]
        s.append(line([(L * 0.07, -h * 0.1), (L * 0.05, ground + 0.05)] if L < 12 else [(L * 0.08, -h * 0.12), (L * 0.06, ground * 0.55)], dark, 3))
    if d["torpedo"]:
        ty = -h * 0.62 - 0.28
        s += ammo.torp_side(dict(r["torp"].design, nation=d["nation"]), L * 0.60 - r["torp"].long / 2, ty)
    elif d["bombs"]:
        long, wide = ammo.bomb_size(r["bombs"].design)
        k = max(0, min(5, r["bombs"].n, int(L * 0.5 / (long * 1.35))))
        for i in range(k):
            s += ammo.bomb_side(r["bombs"].design, L * 0.60 - (i - (k - 1) / 2) * long * 1.35, -h * 0.5 - 0.08 - wide * 0.6, 1.0, True)
    # body
    tip = L * 0.94 if nose else L * 0.985
    s.append(poly([(0, h * 0.06), (L * 0.30, h * 0.34), (L * 0.55, h * 0.5), (L * 0.72, h * 0.52), (tip - L * 0.02, h * 0.42), (tip, h * 0.25), (tip, -h * 0.3), (tip - L * 0.03, -h * 0.45), (L * 0.5, -h * 0.5), (L * 0.2, -h * 0.24), (0, -h * 0.06)], skin))
    if nose and jet:
        s += [poly([(tip - L * 0.05, h * 0.40), (tip, h * 0.25), (tip, -h * 0.3), (tip - L * 0.05, -h * 0.43)], up), oval(tip, -h * 0.02, h * 0.07, h * 0.27, "#14181B"),
              poly([(-L * 0.04, h * 0.16), (L * 0.05, h * 0.2), (L * 0.05, -h * 0.16), (-L * 0.04, -h * 0.12)], dark)]
    elif nose:
        s += [poly([(L * 0.80, h * 0.48), (tip - L * 0.02, h * 0.42), (tip, h * 0.25), (tip, -h * 0.3), (tip - L * 0.03, -h * 0.45), (L * 0.80, -h * 0.47)], up),
              poly([(tip, h * 0.16), (tip + 0.28, h * 0.04), (tip + 0.28, -h * 0.04), (tip, -h * 0.16)], dark), oval(tip + 0.16, 0, 0.06, spin, "#7A5A34")]
        for i in range(3):
            s.append(line([(L * 0.83 + i * 0.22, h * 0.32), (L * 0.83 + i * 0.22, h * 0.05)], dark, 2))
    # tail with the national flag on the rudder
    th = 0.55 + L * 0.095
    s.append(poly([(-L * 0.045, 0), (-L * 0.055, th * 0.8), (-L * 0.02, th), (L * 0.045, th * 0.82), (L * 0.14, h * 0.2), (L * 0.02, -h * 0.06)], up))
    ratio = 0.667
    fw = min(th * 0.72 / ratio, L * 0.10)
    s += flag(-L * 0.045 + fw, th * 0.86, fw, d["nation"], "air", True)
    s.append(poly([(-L * 0.01, h * 0.10), (L * 0.11, h * 0.13), (L * 0.12, h * 0.04), (-L * 0.01, h * 0.03)], dark))
    s += roundel(L * 0.38, h * 0.02, h * 0.30, cols)
    # crew
    if d["closed"]:
        s.append(poly([(L * 0.60, h * 0.5), (L * 0.63, h * 0.5 + 0.55), (L * 0.76, h * 0.5 + 0.55), (L * 0.80, h * 0.48)], "#C9DCE6"))
    spots = [0.60, 0.50, 0.93 if not nose else 0.42, 0.34, 0.27]
    for i in range(min(len(spots), max(1, d["crew"] - r["tur"].n))):
        if d["closed"] and i == 0:
            continue
        x = L * spots[i]
        y = h * (0.5 if spots[i] > 0.5 else 0.30 + 0.4 * (spots[i] - 0.1))
        s += [oval(x, y + 0.20, 0.17, 0.20, "#5A4632")]
        if i == 1 and d["mgs"] > 2 or i == 2 and d["mgs"] > 4:
            f = 1 if spots[i] > 0.9 else -1
            s.append(line([(x + f * 0.2, y + 0.2), (x + f * 1.2, y + 0.65)], dark, 3))
    if d["mgs"] and nose and d["sync"]:
        s.append(line([(L * 0.70, h * 0.56), (L * 0.70 + 1.1, h * 0.56)], dark, 3))
    big = 0.36 + 0.012 * L
    for i in range(d["ttop"]):
        x = L * (0.44 - 0.13 * i)
        s += turrets.air_side(d, x, h * (0.30 + 0.4 * (x / L - 0.1)) + 0.02, 1, -1, big, up)
    for i in range(d["tbelly"]):
        x = L * (0.40 - 0.14 * i)
        s += turrets.air_side(d, x, -h * (0.24 + 0.26 * min(1, (x / L - 0.2) / 0.3)), -1, -1, big, up)
    if d["tnose"]:
        s += turrets.air_side(d, L * 0.975, h * 0.02, 0, 1, big, up)
    if d["ttail"]:
        s += turrets.air_side(d, -L * 0.05, h * 0.02, 0, -1, big, up)
    # wings seen end on, struts
    for i, y in enumerate(levels):
        x = wx + (i * 0.12 * ch if n > 1 else 0)
        s.append(poly([(x - ch, y), (x - ch * 0.35, y + ch * 0.085), (x - ch * 0.05, y + ch * 0.07), (x, y), (x - ch * 0.05, y - ch * 0.03)], up))
    if n > 1:
        for i in range(n - 1):
            a, b = levels[i], levels[i + 1]
            for f in (0.22, 0.75):
                s.append(line([(wx - ch * f + i * 0.12 * ch, a + ch * 0.06), (wx - ch * f + (i + 1) * 0.12 * ch, b)], dark, 2))
    for y0, on_nose in engine_spots(d):
        if y0 > 0:
            y = (levels[0] + levels[-1]) / 2 if n > 1 else levels[0]
            e = 0.35 + d["hp"] ** 0.5 * 0.012
            if jet:
                s += [poly([(wx - ch * 0.95, y - pod * 0.5), (wx - ch * 0.7, y + pod * 0.9 - pod), (wx + 0.5, y - pod * 0.1), (wx + 0.8, y - pod * 0.3), (wx + 0.8, y - pod * 1.7), (wx + 0.5, y - pod * 1.9), (wx - ch * 0.7, y - pod * 1.8), (wx - ch * 0.95, y - pod * 1.4)], up),
                      oval(wx + 0.8, y - pod, pod * 0.2, pod * 0.68, "#14181B")]
                break
            s += [poly([(wx - ch * 0.8, y), (wx - ch * 0.5, y + e), (wx + 0.35, y + e * 0.9), (wx + 0.5, y), (wx + 0.35, y - e * 0.9), (wx - ch * 0.5, y - e)], up), oval(wx + 0.6, y, 0.06, spin, "#7A5A34")]
            break
    if d["droptanks"]:
        s.append(oval(wx - ch * 0.45, levels[0] - 0.42, L * 0.11, 0.26, up))
    if d["radar"] and not nose:
        s.append(oval(L * 0.975, 0, L * 0.02, h * 0.26, dark))
    if d["radio"]:
        s.append(line([(L * 0.02, th * 0.9), (wx - ch * 0.4, levels[-1] + 0.12)], dark, 1))
    base = ground if not d["floats"] else ground + wheel - 0.45
    s += person(L * 1.10, base)
    # from above
    t = []
    def wing(back, wide, col, dx=0.0):
        a = wide / 2
        if lean:
            b = a * lean
            return poly([(wx - back * 0.55 - b + dx, -a), (wx - b * 0.96 + dx, -a), (wx + dx, 0), (wx - b * 0.96 + dx, a), (wx - back * 0.55 - b + dx, a), (wx - back + dx, 0)], col)
        return poly([(wx - back + dx, -a * 0.97), (wx - back * 0.6 + dx, -a), (wx - back * 0.12 + dx, -a * 0.985), (wx + dx, -a * 0.93), (wx + dx, a * 0.93), (wx - back * 0.12 + dx, a * 0.985), (wx - back * 0.6 + dx, a), (wx - back + dx, a * 0.97)], col)
    bw = h * 0.42
    if d["floats"]:
        for sg in (-1, 1):
            y = sg * sp * 0.13
            t.append(poly([(L * 0.28, y - 0.2), (L * 0.6, y - 0.36), (L * 0.93, y - 0.3), (L * 0.99, y), (L * 0.93, y + 0.3), (L * 0.6, y + 0.36), (L * 0.28, y + 0.2)], up))
    if n > 1:
        t.append(wing(ch, sp * 0.94, dark))
    t.append(poly([(0, -bw * 0.12), (L * 0.35, -bw * 0.62), (L * 0.7, -bw), (tip - 0.1, -bw * 0.85), (tip, 0), (tip - 0.1, bw * 0.85), (L * 0.7, bw), (L * 0.35, bw * 0.62), (0, bw * 0.12)], skin))
    ts = sp * 0.16 + 0.35
    t.append(poly([(-L * 0.01, -ts * 0.9), (L * 0.05, -ts), (L * 0.12, -ts * 0.55), (L * 0.13, 0), (L * 0.12, ts * 0.55), (L * 0.05, ts), (-L * 0.01, ts * 0.9)], up))
    for y0, on_nose in engine_spots(d):
        if on_nose and jet:
            t.append(oval(tip, 0, h * 0.08, bw * 0.62, "#14181B"))
        elif jet:
            x = wx - abs(y0) * lean
            t += [poly([(x - ch * 0.95, y0 - pod * 0.5), (x - ch * 0.6, y0 - pod * 0.9), (x + 0.5, y0 - pod * 0.9), (x + 0.8, y0 - pod * 0.7), (x + 0.8, y0 + pod * 0.7), (x + 0.5, y0 + pod * 0.9), (x - ch * 0.6, y0 + pod * 0.9), (x - ch * 0.95, y0 + pod * 0.5)], dark)]
        elif on_nose:
            t.append(oval(tip + 0.16, 0, 0.07, spin, "#7A5A34"))
        else:
            e = 0.35 + d["hp"] ** 0.5 * 0.010
            t += [poly([(wx - ch * 0.9, y0), (wx - ch * 0.5, y0 + e), (wx + 0.4, y0 + e * 0.8), (wx + 0.5, y0), (wx + 0.4, y0 - e * 0.8), (wx - ch * 0.5, y0 - e)], dark), oval(wx + 0.62, y0, 0.07, spin, "#7A5A34")]
    top = wing(ch, sp, up, (n - 1) * 0.12 * ch)
    t.append(top)
    if not (n > 1):
        t.append(poly([(L * 0.48, -bw * 0.75), (L * 0.72, -bw), (tip - 0.3, -bw * 0.88), (tip - 0.3, bw * 0.88), (L * 0.72, bw), (L * 0.48, bw * 0.75)], skin))
    dx = (n - 1) * 0.12 * ch
    for sg in (-1, 1):
        back = sp * 0.39 * lean
        t += roundel(wx - ch * (0.42 if lean else 0.5) + dx - back, sg * sp * 0.39, ch * (0.24 if lean else 0.34), cols)
        if not lean:
            t.append(line([(wx - ch * 0.78 + dx, sg * sp * 0.25), (wx - ch * 0.78 + dx, sg * sp * 0.46)], dark, 1))
    for i in range(min(len(spots), max(1, d["crew"] - r["tur"].n))):
        x = L * spots[i]
        if x < wx - ch or x > wx or n == 1:
            t.append(oval(x, 0, 0.24, 0.24, "#5A4632"))
    for i in range(d["ttop"]):
        t += turrets.air_top(d, L * (0.44 - 0.13 * i), 0, -1, big, up)
    if d["tnose"]:
        t += turrets.air_top(d, L * 0.965, 0, 1, big, up)
    if d["ttail"]:
        t += turrets.air_top(d, -L * 0.02, 0, -1, big, up)
    return [("Side", s, False), ("From above", t, False)]


kit.equip("Aircraft", DEFAULT, PRESETS, TABS)
ammo.register("Aircraft", DEFAULT, PRESETS, TABS)  # so ships can carry them
