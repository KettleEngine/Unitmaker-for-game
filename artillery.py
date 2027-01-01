"""Towed guns, howitzers, anti-tank guns and mortars. Rules of thumb tuned against 1910s to 1930s guns."""
import math

import munitions as ammo

from aircraft import person
from ballistics import aim, beaten, blast, punch, shot_range, speed
from nations import NATIONS
from ship_draw import line, oval, poly, rect
from ship_model import mage_time

CARRIAGES = ["Single trail", "Split trail (swings wide)", "Turning platform (all round)", "Base plate and legs (mortar)", "Railway wagon"]
TOWS = ["Soldiers", "Horses", "Truck", "Heavy tractor", "Train"]
PULL = {"Soldiers": 0.55, "Horses": 2.7, "Truck": 5.0, "Heavy tractor": 22, "Train": 400}
ROAD = {"Soldiers": 3, "Horses": 7, "Truck": 30, "Heavy tractor": 12, "Train": 45}
WHEELS = ["Wooden wheels", "Rubber tyres"]
DEFAULT = dict(shell=ammo.STD_SHELL, shell2=ammo.NONE, kind="Artillery", name="New gun", nation="Union", cal=7.7, barrel=27, charge=100, elev=40, aim=18, carriage=CARRIAGES[0], wheels=WHEELS[0], wheelsize=125, shield=4, crew=6, tow="Horses", ready=30,
    recoil=True, brake=False, sight=True, radio=False, camo=False, gas=False, radar=False, m_guns=False, m_engine=False, m_armour=False, mages=4)
PRESETS = {
    "Field gun": dict(DEFAULT),
    "Light howitzer": dict(DEFAULT, cal=10.5, barrel=22, charge=65, elev=45, aim=35, crew=7),
    "Heavy howitzer": dict(DEFAULT, cal=15, barrel=20, charge=72, elev=45, aim=35, wheelsize=135, wheels=WHEELS[1], crew=9, tow="Heavy tractor", ready=20),
    "Anti-tank gun": dict(DEFAULT, cal=3.7, barrel=45, charge=135, elev=25, aim=4, shell="Armour-piercing shell", carriage=CARRIAGES[1], wheels=WHEELS[1], wheelsize=85, shield=5, crew=4, tow="Truck", ready=80),
    "Infantry gun": dict(DEFAULT, cal=7.5, barrel=12, charge=40, elev=45, aim=15, wheelsize=90, crew=6, tow="Soldiers", ready=8),
    "Anti-aircraft gun": dict(DEFAULT, cal=7.6, barrel=45, charge=125, elev=80, aim=60, shell="Anti-aircraft shell", carriage=CARRIAGES[2], wheels=WHEELS[1], wheelsize=95, shield=0, crew=8, tow="Truck", ready=40),
    "Trench mortar": dict(DEFAULT, cal=8.1, barrel=14, charge=15, elev=80, aim=60, carriage=CARRIAGES[3], wheelsize=60, shield=0, crew=3, tow="Soldiers", ready=12, recoil=False),
    "Heavy mortar": dict(DEFAULT, cal=24, barrel=7, charge=13, elev=75, aim=58, carriage=CARRIAGES[3], wheelsize=100, shield=0, crew=11, tow="Horses", ready=5, recoil=False),
    "Siege howitzer": dict(DEFAULT, cal=30.5, barrel=14, charge=52, elev=65, aim=45, carriage=CARRIAGES[2], wheels=WHEELS[1], wheelsize=150, shield=0, crew=20, tow="Heavy tractor", ready=0),
    "Railway gun": dict(DEFAULT, cal=28, barrel=42, charge=150, elev=50, aim=35, carriage=CARRIAGES[4], shield=0, crew=40, tow="Train", ready=20),
}
TABS = {
    "Gun": [("cal", "Calibre", 2, 60, 0.1, "cm"), ("barrel", "Barrel length, in calibres", 5, 80, 1, "cal"), ("charge", "Strength of the charge", 8, 170, 1, "%"), ("elev", "Highest angle", 5, 88, 1, "°"), ("aim", "Angle in the picture", 0, 88, 1, "°"), ("crew", "Crew", 1, 60, 1, "")],
    "Carriage": [("carriage", "Carriage", CARRIAGES), ("wheels", "Wheels", WHEELS), ("wheelsize", "Wheel height", 40, 220, 5, "cm"), ("shield", "Shield", 0, 20, 1, "mm"), ("tow", "Pulled by", TOWS), ("ready", "Shells kept with the gun", 0, 200, 1, "")],
    "Ammo": [*ammo.SHELL_ROWS],
    "Tech": [("recoil", "Sliding recoil system"), ("brake", "Muzzle brake"), ("sight", "Precision sights"), ("radio", "Field telephone and radio"), ("camo", "Camouflage net"), ("gas", "Gas-proof covers (for NOD)"), ("radar", "Radar aiming")],
}


def calc(d):
    c, LB = d["cal"], d["barrel"]
    car = d["carriage"]
    mortar, rail = car == CARRIAGES[3], car == CARRIAGES[4]
    fx = ammo.shells(d)
    v = speed(LB, d["charge"] / 100)
    shell = 0.0159 * c**3 * fx.weight
    tube = 0.0062 * c * c * (0.22 + 0.78 * LB / 28) * (0.13 if mortar else 1) * (0.7 + 0.3 * d["charge"] / 100)
    momentum = shell * v * fx.speed / 1000
    mount = {CARRIAGES[0]: 1.75, CARRIAGES[1]: 1.95, CARRIAGES[2]: 2.4, CARRIAGES[3]: 1.2, CARRIAGES[4]: 4.5}[car] * tube + (18 if rail else 0)
    wd = d["wheelsize"] / 100
    wheels = 0 if rail else 0.035 * wd**2 * (1 + 0.25 * (d["wheels"] == WHEELS[1])) * (0.3 if mortar and c < 13 else 1 + tube * 0.6)
    shield = (0.9 + c * 0.06) * (0.9 + c * 0.03) * d["shield"] * 7.85 / 1000
    stock = d["ready"] * shell * (1.1 if mortar else 1.45) / 1000
    tech = (0.16 * tube + 0.01) * d["recoil"] + 0.03 * tube * d["brake"] + 0.012 * d["sight"] + 0.05 * d["radio"] + 0.03 * d["camo"] + 0.05 * d["gas"] + 0.6 * d["radar"]
    parts = {"Barrel": tube, "Carriage": mount + wheels, "Shield": shield, "Ammunition": stock, "Tech": tech}
    total = sum(parts.values())
    gun_t = total - stock
    capacity = PULL[d["tow"]]
    if d["tow"] == "Soldiers":
        capacity = 0.14 * d["crew"]
    boost = 1.19 if d["m_guns"] else 1
    reach = shot_range(c, v, d["elev"]) * boost * fx.reach
    high = d["elev"] > 60
    ceiling = v * v / 19.62 * math.sin(math.radians(d["elev"])) ** 2 * 0.55 * boost if high and not mortar and v > 420 else 0
    pen = beaten(punch(c, v) * fx.pen * boost**2 * (0.6 if mortar else 1))
    hurt = blast(0.0159 * c**3) * fx.blast * boost
    rate = min(30, (20 if mortar else 15) * (7.7 / c) ** 1.15) * (1 if d["recoil"] or mortar else 0.35)
    rate *= min(1, d["crew"] / (2.5 + shell / 11)) ** 0.7
    hop = momentum / gun_t * (0.72 if d["brake"] else 1) * (1 if d["recoil"] else 1.35) * (0.65 if car in CARRIAGES[2:] else 1)
    swing = {CARRIAGES[0]: 7, CARRIAGES[1]: 60, CARRIAGES[2]: 360, CARRIAGES[3]: 12, CARRIAGES[4]: 4}[car]
    setup = (1 + gun_t**0.8 * 2.2) * {CARRIAGES[0]: 1, CARRIAGES[1]: 1.1, CARRIAGES[2]: 2.2, CARRIAGES[3]: 0.9, CARRIAGES[4]: 1.6}[car]
    error = reach * 1000 * (0.007 if not mortar else 0.014) * (0.65 if d["sight"] else 1) * (0.8 if d["radio"] else 1) * (0.7 if d["radar"] else 1) * (0.7 if d["m_guns"] else 1)
    bad, warn = [], []
    ammo.shell_faults(d, bad)
    if total > capacity:
        better = next((t for t in TOWS[1:] if PULL[t] >= total), "Train")
        bad.append(f"Too heavy by {(total - capacity) * 1000:,.0f} kg to be pulled by {d['tow'].lower()}. Try: {better.lower()}." + (" Or add crew." if d["tow"] == "Soldiers" else ""))
    if not mortar and hop > 7.5:
        bad.append("The recoil would flip it over. Use a weaker charge, a muzzle brake or a heavier carriage.")
    elif not mortar and hop > 5.2:
        warn.append("It jumps with every shot, so it must be aimed again.")
    if mortar and d["charge"] > 35:
        bad.append("That charge is too strong for a mortar tube. Stay under 35%.")
    if mortar and LB > 25:
        warn.append("Very long for a mortar, so it's awkward to load from the top.")
    if not mortar and not rail and d["elev"] > 45 and car == CARRIAGES[0]:
        warn.append("On a single trail, the breech hits the ground at high angles unless the crew dig a pit.")
    if rail and d["tow"] != "Train":
        bad.append("A railway gun has to be pulled by a train.")
    if d["tow"] == "Train" and not rail:
        warn.append("A train can only take it where there are tracks.")
    if d["aim"] > d["elev"]:
        warn.append("The picture shows it higher than it can really point.")
    if c / 100 * LB > 14 and not rail:
        bad.append("The barrel is too long for the road. Put it on a railway wagon.")
    if not d["recoil"] and not mortar:
        warn.append("With no recoil system, it rolls back after every shot.")
    if d["crew"] < 2 + shell / 25:
        warn.append("Too few crew to keep up a good rate of fire.")
    if d["tow"] in ("Truck", "Heavy tractor") and d["wheels"] == WHEELS[0] and not rail and not mortar:
        warn.append("Wooden wheels shake apart when towed by an engine.")
    if d["radar"] and not ceiling:
        warn.append("Radar aiming only helps a gun that shoots at aircraft.")
    anti_tank = c <= 9 and LB >= 38 and d["elev"] <= 35
    kind = ("Railway gun" if rail else ("Heavy mortar" if c > 14 else "Mortar") if mortar else "Anti-aircraft gun" if high and v > 420 else "Anti-tank gun" if anti_tank else
            "Siege howitzer" if c > 25 and LB < 30 else "Heavy howitzer" if LB < 27 and c >= 14 else "Howitzer" if LB < 27 and c >= 9.5 else "Infantry gun" if LB < 20 else "Heavy gun" if c > 12 else "Field gun")
    power = (min(1, rate * shell / 220) * 26 + min(1, reach / 22) * 22 + min(1, hurt / 50) * 16 + min(1, pen / 140) * 16 + min(1, swing / 90) * 7 + min(1, ceiling / 9000) * 9 + min(1, d["shield"] / 8) * 4 + 3 * d["camo"] + 12 * d["radar"] * (ceiling > 0)) * (3 ** (1 / 3) if d["m_guns"] else 1)
    hours = (300 + gun_t * 900) * d["m_guns"]
    road = min(ROAD[d["tow"]], 12 if d["wheels"] == WHEELS[0] and not rail else 99)
    return dict(ok=not bad, bad=bad, warn=warn, parts=parts, capacity=capacity, total=total, spare=capacity - total, type=kind, v=v * fx.speed, shell=shell, hints={"Ammo": ammo.shell_note(fx)}, gun=gun_t, reach=reach, ceiling=ceiling, pen=pen, blast=hurt, rate=rate, swing=swing,
        setup=setup, error=error, road=road, power=power, hours=hours, years=mage_time(hours, d["mages"]), months=0.5 + gun_t / 6, cost=(tube * 14 + mount * 4 + shield * 3 + tech * 20 + 0.4))


def kilos(t):
    return f"{t * 1000:,.0f} kg" if t < 10 else f"{t:,.1f} t"


def stats(d, r, money, imbue):
    last = ("Reaches aircraft up to", f"{r['ceiling']:,.0f} m") if r["ceiling"] else ("Armour beaten at 500 m", f"{r['pen']:.0f} mm")
    return [("Weight ready to fire", kilos(r["gun"])), ("Crew", f"{d['crew']}"), ("Range", f"{r['reach']:.1f} km"), ("Shell", kilos(r["shell"] / 1000) if r["shell"] >= 10 else f"{r['shell']:.1f} kg"), ("Shells a minute", f"{r['rate']:.0f}" if r["rate"] >= 1.5 else f"{r['rate']:.1f}"),
            ("Danger area across", f"{r['blast'] * 2:.0f} m"), last, ("Swings without moving", "All round" if r["swing"] == 360 else f"{r['swing']}°"), ("Time to set up", ("1 minute" if r["setup"] < 1.5 else f"{r['setup']:.0f} minutes") if r["setup"] < 90 else f"{r['setup'] / 60:.0f} hours"),
            ("Build time and cost", f"{max(1, r['months'] * 4.3):.0f} weeks, {money(r['cost'])}"), ("Imbuing time", imbue(r)), ("Combat rating", f"{r['power']:.0f}")]


def card(d, r):
    return [f"**Calibre:** {d['cal']:g} cm, L/{d['barrel']}  ", f"**Shell speed:** {r['v']:.0f} m/s  ", f"**Usually lands within:** {r['error']:.0f} m at full range  ", f"**Carriage:** {d['carriage'].split(' (')[0].lower()}, pulled by {d['tow'].lower()} at {r['road']} km/h  ",
            ] + ([f"**Armour beaten at 500 m:** {r['pen']:.0f} mm  "] if r["ceiling"] else []) + ammo.loaded(d, "shell", "shell2")


def wheel(x, y, rad, d, col):
    if d["wheels"] == WHEELS[1]:
        return [oval(x, y, rad, rad, "#22231F"), oval(x, y, rad * 0.62, rad * 0.62, col), oval(x, y, rad * 0.16, rad * 0.16, "#2F3128")]
    s = [("thick", [(x - rad * 0.92 * math.cos(math.pi * q / 6), y - rad * 0.92 * math.sin(math.pi * q / 6)), (x + rad * 0.92 * math.cos(math.pi * q / 6), y + rad * 0.92 * math.sin(math.pi * q / 6))], "#8B6B43", rad * 0.08) for q in range(6)]
    return s + [("thick", [(x + rad * 0.94 * math.cos(q * math.pi / 20), y + rad * 0.94 * math.sin(q * math.pi / 20)) for q in range(41)], "#5E4527", rad * 0.12), oval(x, y, rad * 0.17, rad * 0.17, "#2F3128")]


def views(d, r):
    nat = NATIONS[d["nation"]]
    col, dark, ink = nat["army"], "#2F3128", "#14160F"
    light = "#%02X%02X%02X" % tuple(min(255, int(int(col[i : i + 2], 16) * 1.18)) for i in (1, 3, 5))
    c, a = d["cal"] / 100, d["aim"]
    long = c * d["barrel"]
    car = d["carriage"]
    mortar, rail, plat, split = (car == CARRIAGES[i] for i in (3, 4, 2, 1))
    rad = d["wheelsize"] / 200
    s, t = [], []

    def tube(px, py, back):
        out = []
        if d["recoil"] and not mortar:
            nx, ny = -math.sin(math.radians(a)), math.cos(math.radians(a))
            u = aim(px - nx * c * 1.5, py - ny * c * 1.5, -back * 0.5, a)
            w = aim(px - nx * c * 1.5, py - ny * c * 1.5, long * 0.42, a)
            out.append(("thick", [u, w], light, c * 0.9))
        out.append(("thick", [aim(px, py, -back, a), aim(px, py, long * 0.36 - back * 0.4, a)], dark, c * (2.3 if not mortar else 1.35)))
        out.append(("thick", [aim(px, py, 0, a), aim(px, py, long - back, a)], dark, c * (1.7 if not mortar else 1.3)))
        if not mortar:
            out.append(("thick", [aim(px, py, -back - c * 1.4, a), aim(px, py, -back + c * 0.6, a)], ink, c * 2.9))
        if d["brake"]:
            out += [("thick", [aim(px, py, long - back - c * 0.4, a), aim(px, py, long - back + c * 1.5, a)], dark, c * 2.3), ("thick", [aim(px, py, long - back + c * 0.3, a), aim(px, py, long - back + c * 0.6, a)], ink, c * 2.3)]
        return out

    if mortar:
        px, py = 0.0, c * 1.6
        tip = aim(px, py, long * 0.62, a)
        foot = tip[0] + long * 0.42
        s += [poly([(-c * 2.6, 0), (c * 2.4, 0), (c * 1.4, c * 0.8), (-c * 1.6, c * 1.1)], light), ("thick", [tip, (foot, 0)], dark, max(0.02, c * 0.3)), ("thick", [tip, (foot - long * 0.20, 0)], dark, max(0.02, c * 0.3))]
        s += [("thick", [aim(px, py, -c * 0.5, a), aim(px, py, long, a)], ink, c * 1.28), oval(px, py - c * 0.4, c * 0.72, c * 0.72, dark)]
        s += [("thick", [aim(px, py, long * 0.60, a), aim(px, py, long * 0.66, a)], light, c * 1.6)]
        x = foot + 0.35 + c
        for i in range(min(3, d["ready"])):
            q = x + i * c * 1.5
            s += [oval(q, c * 1.9, c * 0.48, c * 1.2, col), rect(q - c * 0.12, c * 0.3, q + c * 0.12, c * 0.9, dark), poly([(q - c * 0.4, 0), (q + c * 0.4, 0), (q + c * 0.12, c * 0.6), (q - c * 0.12, c * 0.6)], dark), rect(q - c * 0.14, c * 3.0, q + c * 0.14, c * 3.3, "#C49A3A")]
        far = -c * 2.6
        t += [oval(0, 0, c * 2.6, c * 2.6, light), ("thick", [(long * 0.4, 0), (foot, long * 0.34)], dark, max(0.02, c * 0.3)), ("thick", [(long * 0.4, 0), (foot, -long * 0.34)], dark, max(0.02, c * 0.3)), ("thick", [(0, 0), (max(c * 1.5, long * math.cos(math.radians(a))), 0)], ink, c * 1.28)]
        end = long * math.cos(math.radians(a))
        t.append(oval(max(c * 1.5, end), 0, c * 0.62, c * 0.62, "#55574C"))
    elif rail:
        W = max(9.0, long * 0.85)
        deck = 1.45
        far = -W * 0.52
        s += [("thick", [(-W * 0.62, 0.05), (W * 0.62, 0.05)], "#55483A", 0.12)]
        axles = max(4, int(W / 1.5))
        for i in range(axles):
            x = -W * 0.46 + W * 0.92 * i / (axles - 1)
            s += [oval(x, 0.55, 0.45, 0.45, "#22231F"), oval(x, 0.55, 0.18, 0.18, light)]
        s += [poly([(-W * 0.5, 0.75), (W * 0.5, 0.75), (W * 0.5, deck), (W * 0.24, deck), (W * 0.18, deck - 0.25), (-W * 0.18, deck - 0.25), (-W * 0.24, deck), (-W * 0.5, deck)], col)]
        px, py = -W * 0.04, deck + 0.8 + c * 2.2
        s += tube(px, py, long * 0.22)
        s += [poly([(px - 1.1 - c * 2, deck - 0.25), (px + 1.1 + c * 2, deck - 0.25), (px + c * 1.6, py + c), (px - c * 1.6, py + c)], light), oval(px, py, c * 0.9, c * 0.9, dark)]
        t += [rect(-W * 0.5, -1.4, W * 0.5, 1.4, col), rect(-W * 0.18, -1.15, W * 0.18, 1.15, light)]
        cs = max(0.15, math.cos(math.radians(a)))
        t += [("thick", [(px - long * 0.22 * cs - c * 1.4, 0), (px, 0)], ink, c * 2.8), ("thick", [(px - long * 0.1, 0), (px + long * 0.78 * cs, 0)], dark, c * 1.7)]
        far -= 0.6
    else:
        py = rad * (1.05 if not plat else 0.9) + c * 2.2 + (0.45 if plat else 0)
        px = 0.0
        back = long * 0.20 + c * 1.2
        trail = max(1.5, long * 0.55 + rad * 1.1 + c * 5)
        cs = max(0.12, math.cos(math.radians(a)))
        if plat:
            arm = max(1.3, long * 0.42)
            s += [("thick", [(-arm, 0.22), (arm, 0.22)], col, 0.16 + c * 0.4)]
            for x in (-arm, arm):
                s += [rect(x - 0.18, 0, x + 0.18, 0.12, dark)]
            for x in (-arm * 0.72, arm * 0.72):
                s += wheel(x, rad, rad, d, light)
            s += tube(px, py, back) + [poly([(-0.42 - c, 0.28), (0.42 + c, 0.28), (c * 1.5, py + c * 0.6), (-c * 1.5, py + c * 0.6)], light), oval(px, py, c * 0.8 + 0.04, c * 0.8 + 0.04, dark)]
            t += [("thick", [(-arm, 0), (arm, 0)], col, 0.3 + c * 0.6), ("thick", [(0, -arm), (0, arm)], col, 0.3 + c * 0.6), oval(0, 0, 0.55 + c, 0.55 + c, light)]
            far = -arm
        else:
            s += [("thick", [(0.1, py - c * 1.9), (-trail, 0.10)], col, 0.10 + c * 0.7), poly([(-trail - 0.20, 0.0), (-trail + 0.12, 0.0), (-trail + 0.10, 0.24), (-trail - 0.05, 0.24)], dark)]
            s += tube(px, py, back)
            if d["shield"]:
                x = 0.16 + c
                hi = py + 0.35 + c * 2.0
                s.append(poly([(x, rad * 0.45), (x + 0.04 + d["shield"] * 0.003, rad * 0.45), (x + 0.0 + d["shield"] * 0.003, hi * 0.86), (x - 0.16, hi), (x - 0.21, hi), (x - 0.04, hi * 0.86)], light))
            s += wheel(0.05, rad, rad, d, light)
            gap = 0.55 + c * 2.2 + rad * 0.25
            w = 0.09 if d["wheels"] == WHEELS[0] else 0.17
            if split:
                for sg in (-1, 1):
                    t.append(("thick", [(0, sg * 0.18), (-trail * 0.90, sg * trail * 0.42)], col, 0.10 + c * 0.6))
                    t.append(oval(-trail * 0.90, sg * trail * 0.42, 0.13, 0.13, dark))
            else:
                t += [poly([(0, -0.24 - c), (0, 0.24 + c), (-trail, 0.09), (-trail, -0.09)], col), rect(-trail - 0.1, -0.22, -trail + 0.06, 0.22, dark)]
            t += [("thick", [(0.05, -gap), (0.05, gap)], dark, 0.08)] + [rect(0.05 - rad, sg * gap - w / 2, 0.05 + rad, sg * gap + w / 2, "#22231F" if d["wheels"] == WHEELS[1] else "#5E4527") for sg in (-1, 1)]
            if d["shield"]:
                x = 0.16 + c
                t.append(poly([(x - 0.12, -gap * 0.92), (x, -gap * 0.45), (x, gap * 0.45), (x - 0.12, gap * 0.92), (x - 0.18, gap * 0.92), (x - 0.06, gap * 0.45), (x - 0.06, -gap * 0.45), (x - 0.18, -gap * 0.92)], light))
            far = -trail - 0.2
        t += [("thick", [(-back * cs - c * 1.4, 0), (-back * cs + c * 0.6, 0)], ink, c * 2.9), ("thick", [(-back * cs, 0), (long * 0.36 * cs, 0)], dark, c * 2.3), ("thick", [(0, 0), ((long - back) * cs, 0)], dark, c * 1.7)]
        if d["brake"]:
            t.append(("thick", [((long - back) * cs - c * 0.4, 0), ((long - back) * cs + c * 1.5, 0)], ink, c * 2.3))
        for i in range(min(4, d["ready"])):  # a few shells stacked by the trail
            q = far + 0.55 + i * c * 1.35
            if not plat and q < -rad - 0.3:
                s += [rect(q - c * 0.5, 0, q + c * 0.5, c * 2.4, "#C49A3A"), poly([(q - c * 0.5, c * 2.4), (q + c * 0.5, c * 2.4), (q + c * 0.3, c * 3.6), (q, c * 4.4), (q - c * 0.3, c * 3.6)], dark)]
    if d["camo"]:
        for i in range(9):
            x = far * 0.5 + i * abs(far) * 0.17
            s.append(oval(x, 0.10 + 0.10 * (i % 3), 0.17, 0.08, ("#5E6B3A", "#4C5A30", "#77804C")[i % 3], w=0))
    s += person(far - 0.7, 0)
    return [("Side", s, False), ("From above", t, False)]
