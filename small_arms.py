"""Weapons soldiers carry: firearms, grenades and flamethrowers. Game-style estimates tuned to look like 1920s figures, not blueprints."""
import math

import munitions as ammo

from nations import NATIONS
from ship_draw import line, oval, poly, rect, ruler
from ship_model import mage_time

ACTIONS = ["Bolt action (one shot at a time)", "Lever or pump", "Semi-automatic", "Fully automatic"]
FEEDS = ["Inside the gun", "Box magazine", "Drum", "Belt"]
STOCKS = ["None (pistol grip only)", "Wooden stock", "Folding metal stock", "Spade grips"]
STANDS = ["None", "Bipod", "Tripod", "Wheeled mount"]
COOLING = ["Plain barrel", "Finned barrel", "Water jacket"]
WOOD, STEEL, BLACK, BRASS = "#8B5E34", "#4B4F54", "#25282B", "#C49A3A"

BULLETS = [ammo.BALL, "Tracer", "Armour-piercing", "Fire bullets", "Exploding bullets", "Rubber (for riots)"]
BULLET_TIP = {ammo.BALL: "#A9683B", "Tracer": "#B5472F", "Armour-piercing": BLACK, "Fire bullets": "#E07B2E", "Exploding bullets": "#D9A441", "Rubber (for riots)": "#5A5344"}
GUN = dict(kind="Small arm", name="New weapon", nation="Union", cal=7.9, power=100, barrel=62, action=ACTIONS[0], cyclic=500, feed=FEEDS[0], rounds=5, carried=60,
    stock=STOCKS[1], stand=STANDS[0], cooling=COOLING[0], scope=False, night=False, bayonet=True, bullets=ammo.BALL, quiet=False, shield=False, crew=1,
    m_guns=False, m_engine=False, m_armour=False, mages=1)
GUN_PRESETS = {
    "Service rifle": dict(GUN),
    "Cavalry carbine": dict(GUN, barrel=45, bayonet=False),
    "Sniper rifle": dict(GUN, barrel=74, scope=True, bayonet=False),
    "Semi-automatic rifle": dict(GUN, action=ACTIONS[2], feed=FEEDS[1], rounds=10, carried=80),
    "Assault rifle": dict(GUN, power=52, barrel=42, action=ACTIONS[3], cyclic=550, feed=FEEDS[1], rounds=30, carried=180, bayonet=False),
    "Service pistol": dict(GUN, cal=9, power=16, barrel=11, action=ACTIONS[2], feed=FEEDS[1], rounds=8, carried=24, stock=STOCKS[0], bayonet=False),
    "Trench shotgun": dict(GUN, cal=18, power=14, barrel=51, action=ACTIONS[1], rounds=6, carried=30),
    "Submachine gun": dict(GUN, cal=9, power=16, barrel=20, action=ACTIONS[3], cyclic=500, feed=FEEDS[1], rounds=32, carried=192, bayonet=False),
    "Light machine gun": dict(GUN, barrel=60, action=ACTIONS[3], cyclic=500, feed=FEEDS[2], rounds=47, carried=500, stand=STANDS[1], cooling=COOLING[1], bayonet=False, crew=2),
    "Heavy machine gun": dict(GUN, barrel=72, action=ACTIONS[3], cyclic=500, feed=FEEDS[3], rounds=250, carried=1500, stock=STOCKS[3], stand=STANDS[2], cooling=COOLING[2], bayonet=False, crew=6),
    "Anti-tank rifle": dict(GUN, cal=13.2, power=95, barrel=98, action=ACTIONS[0], rounds=1, carried=40, stand=STANDS[1], bullets="Armour-piercing", bayonet=False, crew=2),
}
GUN_TABS = {
    "Barrel": [("cal", "Calibre", 5, 25, 0.1, "mm"), ("power", "Cartridge strength", 8, 130, 1, "%"), ("barrel", "Barrel length", 5, 160, 1, "cm"), ("cooling", "Barrel cooling", COOLING)],
    "Action": [("action", "How it fires", ACTIONS), ("cyclic", "Automatic speed", 250, 1300, 10, "/min"), ("feed", "Ammunition feed", FEEDS), ("rounds", "Shots before reloading", 1, 500, 1, ""), ("carried", "Ammunition carried", 5, 3000, 5, "")],
    "Ammo": [("bullets", "Bullets", BULLETS)],
    "Handling": [("stock", "Stock", STOCKS), ("stand", "Stand", STANDS), ("crew", "Crew", 1, 8, 1, "")],
    "Tech": [("scope", "Telescopic sight"), ("night", "Night vision sight"), ("bayonet", "Bayonet"), ("quiet", "Silencer"), ("shield", "Gun shield")],
}


def gun_calc(d):
    c, p, bl = d["cal"], d["power"] / 100, d["barrel"]
    auto, semi = d["action"] == ACTIONS[3], d["action"] == ACTIONS[2]
    shot = c >= 15 and d["power"] < 40
    m = 0.0235 * c**3 * (0.45 + 0.55 * min(p, 1.2)) / 1000 * (0.42 if shot else 1)
    best = 70 * (0.2 + 0.8 * p)
    v = 870 * (0.3 + 0.7 * min(p, 1.05)) * (max(3, bl) / best) ** (0.2 if bl < best else 0.05) * (0.8 if d["quiet"] else 1)
    energy = 0.5 * m * v * v * (2 if d["m_guns"] else 1)
    raw = 0.5 * m * v * v
    parts = {
        "Barrel": bl * 0.017 * (c / 7.9) ** 1.1 * {COOLING[0]: 1.0, COOLING[1]: 1.6, COOLING[2]: 1.3}[d["cooling"]] + (12 if d["cooling"] == COOLING[2] else 0) * bl / 72,
        "Action": 0.55 + raw / 4500 * (0.8 + 3.2 * auto + 1.2 * semi),
        "Stock": {STOCKS[0]: 0.12, STOCKS[1]: 0.45 + 0.45 * min(1.5, bl / 60), STOCKS[2]: 0.55, STOCKS[3]: 0.8}[d["stock"]],
        "Stand": {STANDS[0]: 0, STANDS[1]: 1.0 + raw / 9000, STANDS[2]: 11 + raw / 420, STANDS[3]: 24 + raw / 300}[d["stand"]],
    }
    round_g = (m * 1000 * 1.9 + c**2 * 0.12 * (0.25 + 0.75 * p)) / 1000
    parts["Ammunition"] = d["carried"] * round_g + {FEEDS[0]: 0, FEEDS[1]: 0.15 + d["rounds"] * 0.008, FEEDS[2]: 0.8 + d["rounds"] * 0.012, FEEDS[3]: 1.2}[d["feed"]]
    parts["Extras"] = 0.45 * d["scope"] + 1.6 * d["night"] + 0.4 * d["bayonet"] + 0.5 * d["quiet"] + 9 * d["shield"]
    weapon = sum(v_ for k, v_ in parts.items() if k != "Ammunition")
    hold = weapon - parts["Stand"] * (d["stand"] in STANDS[2:])
    total = sum(parts.values())
    capacity = 17.0 * d["crew"] + (45 if d["stand"] == STANDS[3] else 0)
    fixed = d["stand"] in STANDS[2:]
    recoil = (m * v * 1.45) ** 2 / (2 * hold) * (0.48 if d["stand"] == STANDS[1] else 0.08 if fixed else 1)
    shot_len = {STOCKS[0]: 0.38, STOCKS[1]: 1.0, STOCKS[2]: 0.85, STOCKS[3]: 0.9}[d["stock"]]
    reach = 7.5 * math.sqrt(raw) * shot_len * {STANDS[0]: 1, STANDS[1]: 1.25, STANDS[2]: 2.3, STANDS[3]: 2.3}[d["stand"]] * (1.6 if d["scope"] else 1) * (1.35 if d["m_guns"] else 1)
    if shot:
        reach = min(reach, 55)
    reach = min(reach, 3200 if fixed else 1100)
    reload_ = {FEEDS[0]: 2 + d["rounds"] * 0.5, FEEDS[1]: 4, FEEDS[2]: 7, FEEDS[3]: 10}[d["feed"]]
    pace = {ACTIONS[0]: 22, ACTIONS[1]: 45, ACTIONS[2]: 70}.get(d["action"], d["cyclic"] * 0.75) / (1 + max(0, recoil - 12) / 40)
    rpm = 60 * d["rounds"] / (d["rounds"] / pace * 60 + reload_)
    rpm = min(rpm, {COOLING[0]: 110, COOLING[1]: 170, COOLING[2]: 420}[d["cooling"]] * (7.9 / c) ** 0.5)
    pen = energy / (c * c) * 0.115 * {"Armour-piercing": 2.1, "Fire bullets": 0.6, "Exploding bullets": 0.5, "Rubber (for riots)": 0.02}.get(d["bullets"], 1) * (0.2 if shot else 1)
    length = bl / 100 + {STOCKS[0]: 0.10, STOCKS[1]: 0.48, STOCKS[2]: 0.42, STOCKS[3]: 0.32}[d["stock"]]
    bad, warn = [], []
    if total > capacity:
        bad.append(f"Too heavy by {total - capacity:,.1f} kg for {d['crew']} {'person' if d['crew'] == 1 else 'people'} to carry. Add crew or take less ammunition.")
    if recoil > 95:
        bad.append("The kick would injure whoever fires it. Make it heavier, weaker, or put it on a stand.")
    elif recoil > 28:
        warn.append("Kicks very hard, so aiming again takes time.")
    if d["bullets"] == "Exploding bullets" and c < 11:
        warn.append("Exploding bullets this small barely work, and most nations have banned them.")
    if d["bullets"] == "Tracer":
        warn.append("Tracer helps you aim, but it also shows the enemy where you are.")
    if d["feed"] == FEEDS[0] and d["rounds"] > 12:
        bad.append("No more than 12 shots fit inside the gun. Use a magazine, drum or belt.")
    if d["feed"] == FEEDS[1] and d["rounds"] > (50 if c < 10 else 20 if c < 15 else 10):
        bad.append("The magazine is too long. Use a drum or belt.")
    if d["feed"] == FEEDS[2] and not 20 <= d["rounds"] <= 120:
        bad.append("Drums hold between 20 and 120 shots.")
    if d["feed"] == FEEDS[3] and d["rounds"] < 50:
        warn.append("Such a short belt runs out in seconds.")
    if d["feed"] == FEEDS[3] and not auto:
        bad.append("Belts only work on automatic weapons.")
    if d["stock"] == STOCKS[3] and not fixed:
        bad.append("Spade grips need a tripod or wheels.")
    if d["cooling"] == COOLING[2] and not auto:
        warn.append("A water jacket is dead weight on a slow-firing gun.")
    if d["cooling"] == COOLING[2] and not fixed:
        warn.append("Water-cooled guns are too heavy to fire from the hip.")
    if not fixed and hold > 13.5:
        bad.append(f"At {hold:.1f} kg, it's too heavy to hold. Give it a tripod.")
    elif not fixed and d["stand"] == STANDS[0] and hold > 7:
        warn.append("Very heavy to aim standing up.")
    if d["stock"] == STOCKS[0] and hold > 3.5 and not fixed:
        warn.append("Far too heavy to use without a stock.")
    if d["carried"] < d["rounds"]:
        warn.append("Not enough ammunition to fill it once.")
    if d["bayonet"] and (bl < 28 or fixed):
        warn.append("A bayonet is little use on this.")
    if d["quiet"] and auto:
        warn.append("The silencer burns out quickly on automatic fire.")
    if d["scope"] and reach < 150:
        warn.append("A telescopic sight won't help at such short range.")
    if auto and d["cyclic"] > 900:
        warn.append("So fast that it jams and empties itself in moments.")
    kind = ("Shotgun" if shot else "Anti-tank rifle" if c >= 11 and not auto else "Heavy machine gun" if auto and fixed else "Light machine gun" if auto and raw > 1500 and (d["stand"] != STANDS[0] or hold > 6)
            else "Assault rifle" if auto and 900 < raw <= 2600 and c <= 9 and d["feed"] == FEEDS[1] and d["stock"] != STOCKS[0] else "Automatic rifle" if auto and raw > 1500 else "Machine pistol" if auto and d["stock"] == STOCKS[0] else "Submachine gun" if auto else "Pistol" if d["stock"] == STOCKS[0]
            else "Sniper rifle" if d["scope"] else "Semi-automatic rifle" if semi else "Carbine" if bl < 52 else "Rifle")
    n = 3 ** (1 / 3) if d["m_guns"] else 1
    power = (min(1, rpm / 350) * 34 + min(1, reach / 1200) * 26 + min(1, energy / 9000) * 14 + min(1, pen / 22) * 14 + max(0, 1 - weapon / 12) * 12 + 2 * d["bayonet"] + 3 * d["shield"] + 3 * d["quiet"] + 6 * d["night"]) * n * (0.35 if d["bullets"].startswith("Rubber") else ammo.BULLETS.get(d["bullets"], 1))
    hours = (180 + weapon * 55) * d["m_guns"]
    return dict(ok=not bad, bad=bad, warn=warn, parts=parts, capacity=capacity, total=total, spare=capacity - total, type=kind, v=v, energy=energy, weapon=weapon, recoil=recoil, reach=reach, rpm=rpm, pen=pen, size=length,
        shot=shot, fixed=fixed, bullet=m * 1000, power=power, hours=hours, years=mage_time(hours, d["mages"]), months=0, cost=(0.02 + weapon * 0.007 * (1 + auto + 0.4 * semi)) * (1 + 0.5 * d["scope"]))


def small_money(v):
    return f"{v * 1000:,.0f} each"


def gun_stats(d, r, money, imbue):
    kick = "None" if r["recoil"] < 2 else "Soft" if r["recoil"] < 9 else "Normal" if r["recoil"] < 22 else "Hard" if r["recoil"] < 40 else "Brutal"
    return [("Weapon weight", f"{r['weapon']:.1f} kg"), ("With ammunition", f"{r['total']:.1f} kg"), ("Length", f"{r['size'] * 100:.0f} cm"), ("Useful range", f"{round(r['reach'], -1):,.0f} m"),
            ("Shots a minute, aimed", f"{r['rpm']:.0f}"), ("Shots before reloading", f"{d['rounds']}"), ("Bullet speed", f"{r['v']:.0f} m/s"), ("Steel beaten at 100 m", f"{r['pen']:.0f} mm" if r["pen"] >= 1 else "Under 1 mm"),
            ("Kick", kick), ("Cost", small_money(r["cost"])), ("Imbuing time", imbue(r)), ("Combat rating", f"{r['power']:.0f}")]


def gun_card(d, r):
    return [f"**Calibre:** {d['cal']:g} mm  ", f"**Action:** {d['action'].split(' (')[0].lower()}, {d['feed'].lower()}  ", f"**Bullets:** {d['bullets'].split(' (')[0].lower()}  ", f"**Stand:** {d['stand'].lower()}  ", f"**Crew:** {d['crew']}, carrying {d['carried']} rounds  "]


def gun_views(d, r):
    nat = NATIONS[d["nation"]]
    cloth = nat["army"]
    bl, c = d["barrel"] / 100, d["cal"] / 1000
    auto = d["action"] == ACTIONS[3]
    big = max(0.8, min(1.9, (r["energy"] / (2 if d["m_guns"] else 1) / 4000) ** 0.28))
    h = 0.030 * big
    act = 0.20 * big if d["stock"] != STOCKS[0] or auto else 0.11 * big
    w = max(0.014, c * 1.55)
    s = []
    fixed = r["fixed"]
    base = 0.0
    if fixed:
        low = -0.42
        if d["stand"] == STANDS[2]:
            s += [("thick", [(-act * 0.4, -h * 0.4), (-0.52, low)], STEEL, 0.026), ("thick", [(-act * 0.4, -h * 0.4), (0.30, low)], STEEL, 0.026), ("thick", [(-act * 0.4, -h * 0.4), (0.12, low)], BLACK, 0.022)]
            s += [rect(-act * 0.4 - 0.05, -h * 1.8, -act * 0.4 + 0.05, -h * 0.3, STEEL), oval(-0.52, low, 0.045, 0.012, BLACK), oval(0.30, low, 0.045, 0.012, BLACK)]
        else:
            s += [("thick", [(-act * 0.3, -h * 0.4), (-0.75, low + 0.02)], WOOD, 0.05), rect(-act * 0.3 - 0.06, -0.20, -act * 0.3 + 0.06, -h * 0.3, STEEL)]
            for q in range(8):
                a = math.pi * q / 8
                s.append(("thick", [(-act * 0.3 - 0.22 * math.cos(a), low + 0.23 - 0.22 * math.sin(a)), (-act * 0.3 + 0.22 * math.cos(a), low + 0.23 + 0.22 * math.sin(a))], WOOD, 0.014))
            cx, cy = -act * 0.3, low + 0.23
            pts = [(cx + 0.22 * math.cos(q * math.pi / 18), cy + 0.22 * math.sin(q * math.pi / 18)) for q in range(37)]
            s += [("thick", pts, BLACK, 0.024), oval(cx, cy, 0.035, 0.035, STEEL)]
        base = low
    # barrel first, then the furniture over it
    s.append(("thick", [(-0.01, h * 0.25), (bl, h * 0.25)], STEEL, w))
    if d["cooling"] == COOLING[2]:
        s += [rect(0.02, h * 0.25 - 0.05, bl * 0.90, h * 0.25 + 0.05, cloth), rect(0.02, h * 0.25 - 0.055, 0.045, h * 0.25 + 0.055, STEEL), rect(bl * 0.90, h * 0.25 - 0.055, bl * 0.92, h * 0.25 + 0.055, STEEL)]
    elif d["cooling"] == COOLING[1]:
        for i in range(int(bl * 0.6 / 0.018)):
            s.append(rect(0.03 + i * 0.018, h * 0.25 - w * 1.1, 0.038 + i * 0.018, h * 0.25 + w * 1.1, BLACK))
    if d["quiet"]:
        s.append(rect(bl - 0.02, h * 0.25 - 0.022 * big, bl + 0.17, h * 0.25 + 0.022 * big, BLACK))
    if d["stock"] == STOCKS[1]:
        fore = bl * (0.80 if not auto and not r["shot"] else 0.42) if d["cooling"] == COOLING[0] else 0.0
        s.append(poly([(-act - 0.34, -0.115 * 1.0), (-act - 0.355, 0.004), (-act - 0.12, h * 0.55), (-act, h * 0.35), (0.0, h * 0.05), (fore, h * 0.02), (fore + 0.012, -h * 0.35), (fore, -h * 0.75), (0.0, -h * 1.05), (-act - 0.05, -h * 1.15), (-act - 0.15, -0.062)], WOOD))
        s.append(poly([(-act - 0.34, -0.115), (-act - 0.355, 0.004), (-act - 0.366, 0.003), (-act - 0.352, -0.117)], STEEL))
        if fore:
            s += [rect(fore * q, -h * 0.8, fore * q + 0.014, h * 0.45, BLACK) for q in (0.5, 0.92)]
    elif d["stock"] == STOCKS[2]:
        s += [("thick", [(-act, h * 0.3), (-act - 0.27, h * 0.1)], STEEL, 0.011), ("thick", [(-act, -h * 0.5), (-act - 0.25, -0.085)], STEEL, 0.011), ("thick", [(-act - 0.275, h * 0.5), (-act - 0.245, -0.11)], STEEL, 0.016)]
    if d["stock"] in (STOCKS[0], STOCKS[2]) or (auto and d["stock"] != STOCKS[3] and d["stand"] != STANDS[0]):
        s.append(poly([(-act * 0.98, -h * 0.4), (-act * 0.98 + 0.036, -h * 0.4), (-act * 0.98 + 0.018, -0.105), (-act * 0.98 - 0.022, -0.105)], WOOD))
    if d["stock"] == STOCKS[3]:
        s += [("thick", [(-act, h * 0.9), (-act - 0.055, h * 0.9), (-act - 0.055, -h * 1.0), (-act, -h * 1.0)], STEEL, 0.012), oval(-act - 0.055, 0, 0.016, 0.034, WOOD)]
    # the magazine
    rd = d["rounds"]
    mx = -act * 0.34
    if d["feed"] == FEEDS[1]:
        if d["stock"] == STOCKS[0] and not auto:
            pass  # it sits inside the grip
        else:
            long = min(0.34, 0.035 + rd * max(0.0045, c * 0.62))
            s.append(poly([(mx - 0.024 * big, -h * 0.6), (mx + 0.024 * big, -h * 0.6), (mx + 0.024 * big + long * 0.12, -h * 0.6 - long), (mx - 0.024 * big + long * 0.12, -h * 0.6 - long)], BLACK))
    elif d["feed"] == FEEDS[2]:
        rad = 0.035 + rd**0.5 * max(0.0055, c * 0.7)
        y = h * 0.75 + rad * 0.32 if d["stand"] == STANDS[1] else -h * 0.8 - rad
        s += [oval(mx, y, rad, rad * (0.32 if d["stand"] == STANDS[1] else 1), BLACK)] + ([oval(mx, y, rad * 0.35, rad * 0.35, STEEL)] if d["stand"] != STANDS[1] else [])
    elif d["feed"] == FEEDS[3]:
        s.append(rect(mx - 0.07, -0.30, mx + 0.09, -0.16, cloth))
        for i in range(7):
            s.append(rect(mx - 0.022, -0.155 + i * 0.021, mx + 0.022 + c, -0.155 + i * 0.021 + 0.011, BRASS))
    s.append(poly([(-act, -h * 0.85), (0.02, -h * 0.85), (0.035, -h * 0.2), (0.035, h * 0.55), (0.0, h * 0.95), (-act * 0.92, h * 0.95), (-act, h * 0.5)], STEEL))
    if d["stock"] != STOCKS[3]:
        gx = -act * 0.72
        s += [("thick", [(gx - 0.032, -h * 0.85), (gx - 0.025, -h * 0.85 - 0.03), (gx + 0.02, -h * 0.85 - 0.03), (gx + 0.034, -h * 0.85)], BLACK, 0.005), ("thick", [(gx, -h * 0.85), (gx + 0.004, -h * 0.85 - 0.02)], BLACK, 0.005)]
    if d["action"] == ACTIONS[0]:
        s += [("thick", [(-act * 0.55, h * 0.35), (-act * 0.62, -h * 0.55)], BLACK, 0.010), oval(-act * 0.62, -h * 0.65, 0.011, 0.011, BLACK)]
    elif d["action"] == ACTIONS[1]:
        s.append(rect(bl * 0.38, -h * 0.85, bl * 0.38 + 0.13, h * 0.0, WOOD))
    else:
        s.append(rect(-act * 0.6, h * 0.1, -act * 0.18, h * 0.5, BLACK))
    if d["scope"]:
        y = h * 0.95 + 0.030
        s += [rect(-act * 0.75, h * 0.9, -act * 0.70, y, BLACK), rect(-act * 0.15, h * 0.9, -act * 0.10, y, BLACK), ("thick", [(-act * 0.95, y), (0.03, y)], BLACK, 0.024), ("thick", [(0.0, y), (0.06, y)], BLACK, 0.036)]
    else:
        s += [rect(-act * 0.30, h * 0.95, -act * 0.16, h * 1.25, BLACK)]
    s.append(poly([(bl - 0.025, h * 0.25 + w * 0.5), (bl - 0.012, h * 0.25 + w * 0.5 + 0.018), (bl - 0.005, h * 0.25 + w * 0.5)], BLACK))
    if d["bayonet"]:
        s += [poly([(bl - 0.06, h * 0.25 - w * 0.5 - 0.004), (bl + 0.005, h * 0.25 - w * 0.5 - 0.004), (bl + 0.30, h * 0.25 - w * 0.5 - 0.010), (bl + 0.005, h * 0.25 - w * 0.5 - 0.028), (bl - 0.06, h * 0.25 - w * 0.5 - 0.024)], "#C9CED2")]
    if d["stand"] == STANDS[1]:
        x = bl * 0.72
        s += [("thick", [(x, h * 0.1), (x - 0.09, -0.27)], STEEL, 0.013), ("thick", [(x, h * 0.1), (x + 0.09, -0.27)], STEEL, 0.013), oval(x - 0.09, -0.27, 0.022, 0.007, BLACK), oval(x + 0.09, -0.27, 0.022, 0.007, BLACK)]
        base = -0.27
    if d["shield"]:
        x = 0.055
        s.append(poly([(x, -0.30), (x + 0.02, -0.30), (x + 0.02, 0.25), (x - 0.01, 0.33), (x - 0.03, 0.33), (x, 0.25)], cloth))
    # the cartridge, shown three times life size
    tall = (0.018 + 0.040 * d["power"] / 100 * (d["cal"] / 7.9) ** 0.6) * 3
    if r["shot"]:
        tall = 0.058 * 3
    cw = d["cal"] / 1000 * 3
    case = cw * (1.0 if d["power"] < 40 else 1.45)
    x, y = bl + (0.34 if d["bayonet"] else 0.20 if d["quiet"] else 0.06) + 0.10 + case / 2, (-0.12 if base > -0.2 else base + 0.02)
    s += [rect(x - case / 2, y, x + case / 2, y + tall * 0.12, "#A9812C"), rect(x - case / 2, y + tall * 0.05, x + case / 2, y + tall * 0.75, "#9C3B2E" if r["shot"] else BRASS)]
    if r["shot"]:
        s.append(rect(x - case / 2, y + tall * 0.75, x + case / 2, y + tall * 0.95, "#9C3B2E"))
    else:
        neck = tall * 0.75
        if d["power"] >= 40:
            s.append(poly([(x - case / 2, y + neck), (x + case / 2, y + neck), (x + cw / 2, y + neck + tall * 0.12), (x - cw / 2, y + neck + tall * 0.12)], BRASS))
            neck += tall * 0.12
        tip = cw * (1.0 if d["power"] < 40 else 2.5)
        s.append(poly([(x - cw / 2, y + neck), (x + cw / 2, y + neck), (x + cw * 0.40, y + neck + tip * 0.45), (x, y + neck + tip), (x - cw * 0.40, y + neck + tip * 0.45)], BULLET_TIP[d["bullets"]]))
    s += ruler(-act - 0.30, min(base, -0.14 - (0.18 if d["feed"] == FEEDS[1] and rd > 20 else 0)) - 0.10, 1.0 if bl > 0.4 else 0.5)
    return [("Side", s, False)]


# --- grenades --------------------------------------------------------------------------------------------------
SHAPES = ["Stick", "Egg", "Disc", "Rifle grenade", "Bundle"]
FILLS = ["Blast", "Splinters", "Anti-tank", "Smoke", "Flare", "Fire"]
GRENADE = dict(kind="Grenade", name="New grenade", nation="Union", shape="Stick", fill="Blast", weight=600, share=35, fuse=5, impact=False, number=5, grip=True, sticky=False, wire=False,
    m_guns=False, m_engine=False, m_armour=False, mages=1)
GRENADE_PRESETS = {
    "Stick grenade": dict(GRENADE), "Splinter grenade": dict(GRENADE, shape="Egg", fill="Splinters", weight=650, share=12, fuse=4.5), "Disc grenade": dict(GRENADE, shape="Disc", weight=400, share=30, impact=True),
    "Rifle grenade": dict(GRENADE, shape="Rifle grenade", fill="Splinters", weight=480, share=14, impact=True, number=4), "Anti-tank bundle": dict(GRENADE, shape="Bundle", fill="Anti-tank", weight=2400, share=55, number=1),
    "Smoke grenade": dict(GRENADE, shape="Egg", fill="Smoke", weight=700, share=60, fuse=2, number=3), "Fire grenade": dict(GRENADE, shape="Egg", fill="Fire", weight=800, share=60, impact=True, number=2),
}
GRENADE_TABS = {
    "Design": [("shape", "Shape", SHAPES), ("fill", "Type", FILLS), ("weight", "Weight", 100, 4000, 10, "g"), ("share", "Filling (the rest is casing)", 5, 75, 1, "%"), ("number", "Carried by each soldier", 1, 12, 1, "")],
    "Fuse": [("impact", "Goes off when it hits"), ("fuse", "Delay, if not on impact", 1, 12, 0.5, "s")],
    "Tech": [("grip", "Ridged grip"), ("sticky", "Sticky coating (clings to tanks)"), ("wire", "Tripwire kit")],
}


def grenade_calc(d):
    kg, fill = d["weight"] / 1000, d["weight"] * d["share"] / 100
    rifle, f = d["shape"] == SHAPES[3], d["fill"]
    throw = min(60, 36 * (0.6 / max(0.25, kg)) ** 0.55 * {"Stick": 1.15, "Egg": 1.0, "Disc": 1.05, "Rifle grenade": 1, "Bundle": 0.8}[d["shape"]] * (1.04 if d["grip"] else 1))
    if rifle:
        throw = 190 * (0.48 / max(0.2, kg)) ** 0.7
    boost = 1.26 if d["m_guns"] else 1
    case = d["weight"] - fill
    radius = {"Blast": 1.05 * fill ** (1 / 3), "Splinters": 3.2 * (fill * case) ** 0.17, "Anti-tank": 0.8 * fill ** (1 / 3), "Smoke": 0.85 * fill**0.42, "Flare": 5.5 * fill**0.5, "Fire": 0.19 * fill**0.5}[f] * boost
    pen = (0.55 * fill**0.55 * (1.15 if d["sticky"] else 1) if f == "Anti-tank" else 0.05 * fill**0.6 if f == "Blast" else 1) * boost
    lasts = {"Smoke": 25 + fill * 0.15, "Flare": 10 + fill * 0.12, "Fire": 15 + fill * 0.08}.get(f, 0)
    parts = {"Casing": case / 1000 * d["number"], "Filling": fill / 1000 * d["number"], "Extras": (0.02 * d["grip"] + 0.03 * d["sticky"] + 0.05 * d["wire"]) * d["number"]}
    total, capacity = sum(parts.values()), 6.0
    bad, warn = [], []
    if total > capacity:
        bad.append(f"Too heavy by {total - capacity:.1f} kg for one soldier. Carry fewer, or make them lighter.")
    if kg > 1.6 and rifle:
        bad.append("Far too heavy to launch from a rifle.")
    if rifle and d["sticky"]:
        bad.append("A sticky rifle grenade would never leave the rifle.")
    hurts = f in ("Blast", "Splinters", "Fire")
    if hurts and radius > throw * 0.9:
        warn.append("The danger area is bigger than the throw, so the thrower must dive for cover.")
    if d["impact"] and not rifle:
        warn.append("It goes off if dropped.")
    elif d["fuse"] < 3 and hurts:
        warn.append("A very short delay is risky for the thrower.")
    elif d["fuse"] > 7:
        warn.append("Such a long delay gives the enemy time to throw it back.")
    if f == "Splinters" and case < 200:
        warn.append("Too little casing to make many splinters.")
    if f == "Anti-tank" and not d["sticky"] and not d["impact"] and d["shape"] != "Bundle":
        warn.append("It may roll off the tank before it goes off.")
    kind = {"Blast": "Blast grenade", "Splinters": "Splinter grenade", "Anti-tank": "Anti-tank grenade", "Smoke": "Smoke grenade", "Flare": "Signal flare", "Fire": "Fire grenade"}[f]
    if rifle:
        kind = "Rifle-launched " + kind.lower()
    power = (min(1, radius / 20) * 35 * hurts + min(1, throw / 60) * 20 + min(1, pen / 50) * 35 + min(1, d["number"] / 6) * 10 + (15 if f == "Smoke" else 8 if f == "Flare" else 0)) * (3 ** (1 / 3) if d["m_guns"] else 1)
    hours = (30 + d["weight"] * 0.05) * d["m_guns"]
    return dict(ok=not bad, bad=bad, warn=warn, parts=parts, capacity=capacity, total=total, spare=capacity - total, type=kind, throw=throw, radius=radius, pen=pen, lasts=lasts, power=power, hours=hours,
        years=mage_time(hours, d["mages"]), months=0, cost=0.002 + kg * 0.004 + 0.002 * d["impact"])


def grenade_stats(d, r, money, imbue):
    area = {"Smoke": "Smoke cloud across", "Flare": "Lights up an area across"}.get(d["fill"], "Danger area across")
    return [("Weight", f"{d['weight']:,} g"), ("Carried", f"{d['number']}"), ("Launched" if d["shape"] == SHAPES[3] else "Thrown", f"{r['throw']:.0f} m"), (area, f"{r['radius'] * 2:.0f} m"),
            ("Fuse", "On impact" if d["impact"] else f"{d['fuse']:g} seconds"), ("Lasts for", f"{r['lasts']:.0f} seconds" if r["lasts"] else "An instant"), ("Armour beaten", f"{r['pen']:.0f} mm" if r["pen"] >= 2 else "None"), ("Total carried", f"{r['total']:.1f} kg"),
            ("Goes off if dropped", "Yes" if d["impact"] and d["shape"] != SHAPES[3] else "No"), ("Cost", small_money(r["cost"])), ("Imbuing time", imbue(r)), ("Combat rating", f"{r['power']:.0f}")]


def grenade_card(d, r):
    return [f"**Shape:** {d['shape'].lower()}  "]


def grenade_views(d, r):
    col = {"Blast": NATIONS[d["nation"]]["army"], "Splinters": NATIONS[d["nation"]]["army"], "Anti-tank": "#4B4F54", "Smoke": "#8E9499", "Flare": "#B8BFC4", "Fire": "#8C3B2A"}[d["fill"]]
    band = {"Smoke": "#F3E6C8", "Flare": "#D9A441", "Fire": "#E07B2E", "Anti-tank": "#D9A441"}.get(d["fill"], NATIONS[d["nation"]]["roundel"][0])
    k = (d["weight"] / 600) ** (1 / 3)
    s, sh = [], d["shape"]

    def can(x, y, a, b):
        out = [rect(x - a, y, x + a, y + b, col), rect(x - a * 1.04, y + b * 0.44, x + a * 1.04, y + b * 0.56, band)]
        if d["fill"] == "Splinters":
            out += [line([(x - a + 2 * a * i / 5, y), (x - a + 2 * a * i / 5, y + b)], BLACK, 1) for i in range(1, 5)] + [line([(x - a, y + b * i / 5), (x + a, y + b * i / 5)], BLACK, 1) for i in range(1, 5)]
        return out

    if sh in ("Stick", "Bundle"):
        k2 = k if sh == "Stick" else (d["weight"] / 2400) ** (1 / 3) * 1.05
        a, b, hl = 0.035 * k2, 0.10 * k2, 0.24
        if sh == "Bundle":
            for x in (-1.75, 1.75, -0.9, 0.9):
                s += can(x * a, 0.0 if abs(x) > 1 else -0.006, a * 0.92, b)
        s += [rect(-0.013, -hl, 0.013, 0.0, WOOD), rect(-0.016, -hl - 0.018, 0.016, -hl + 0.008, STEEL)] + can(0, -0.01, a, b)
        if d["grip"]:
            s += [line([(-0.013, -hl * q), (0.013, -hl * q)], "#5E3D20", 2) for q in (0.45, 0.52, 0.59, 0.66, 0.73)]
        if sh == "Bundle":
            s += [rect(-a * 2.7, b * 0.18, a * 2.7, b * 0.25, "#6B5B2E"), rect(-a * 2.7, b * 0.74, a * 2.7, b * 0.81, "#6B5B2E")]
        s += [("thick", [(0, -hl - 0.018), (0.012, -hl - 0.05)], "#D8D2C0", 0.003), oval(0.012, -hl - 0.056, 0.007, 0.007, "#D8D2C0")]
        low = -hl - 0.07
    elif sh == "Egg":
        a, b = 0.032 * k, 0.047 * k
        s.append(oval(0, 0, a, b, col))
        if d["fill"] == "Splinters":
            for q in (-0.6, -0.25, 0.1, 0.45):
                e = a * math.sqrt(1 - q * q)
                s.append(line([(-e, b * q), (e, b * q)], BLACK, 2))
            s += [line([(a * q, -b * 0.8 * (1 - abs(q) * 0.3)), (a * q, b * 0.8 * (1 - abs(q) * 0.3))], BLACK, 2) for q in (-0.55, -0.18, 0.18, 0.55)]
        else:
            s.append(poly([(-a, -b * 0.08), (a, -b * 0.08), (a, b * 0.10), (-a, b * 0.10)], band))
        s += [rect(-0.010, b * 0.92, 0.010, b + 0.018, STEEL), ("thick", [(0.0, b + 0.018), (a * 0.9, b + 0.010), (a * 1.14, b * 0.35)], STEEL, 0.006), ("thick", [(-0.022 + 0.011 * math.cos(q * 0.7), b + 0.012 + 0.011 * math.sin(q * 0.7)) for q in range(10)], BRASS, 0.0025)]
        low = -b - 0.02
    elif sh == "Disc":
        a, b = 0.055 * k, 0.017 * k
        s += [oval(0, 0, a, b, col), rect(-a * 1.05, -b * 0.15, a * 1.05, b * 0.15, band), rect(a * 0.95, -b * 0.4, a * 1.25, b * 0.4, STEEL)]
        x = a * 3
        s += [oval(x, 0, a, a, col), oval(x, 0, a * 0.55, a * 0.55, band), oval(x, 0, a * 0.25, a * 0.25, col), rect(x + a * 0.95, -b * 0.4, x + a * 1.25, b * 0.4, STEEL)]
        low = -a - 0.02
    else:
        a, b = 0.024 * k, 0.10 * k
        s += can(0, 0, a, b) + [poly([(-a, b), (a, b), (a * 0.3, b + a * 1.6), (-a * 0.3, b + a * 1.6)], BRASS), rect(-0.006, -0.20, 0.006, 0.0, STEEL)]
        s += [poly([(0, -0.20), (0, -0.14), (sg * a * 1.25, -0.165), (sg * a * 1.25, -0.215)], STEEL) for sg in (-1, 1)]
        low = -0.24
    if d["sticky"]:
        s += [oval(q * 0.02, 0.03 + (i % 2) * 0.02, 0.006, 0.006, "#C9B458") for i, q in enumerate((-1.3, -0.5, 0.4, 1.2))]
    if d["wire"]:
        s += [("thick", [(0.09 + 0.016 * math.cos(q * 0.4), -0.05 + 0.016 * math.sin(q * 0.4)) for q in range(17)], "#8A8270", 0.004)]
    xs = 0.16 if sh != "Disc" else 0.055 * k * 4.6
    s += [oval(xs + 0.045, 0.08, 0.0225, 0.0225, BRASS), oval(xs + 0.045, 0.08, 0.017, 0.017, "#D8B65A")]  # a coin for size
    s += ruler(-0.10, low - 0.02, 0.3)
    return [("Side", s, False)]


# --- flamethrowers ---------------------------------------------------------------------------------------------
FLAME = dict(kind="Flamethrower", name="New flamethrower", nation="Union", fuel=11, tanks=1, press=20, nozzle=8, hose=1.2, crew=1, shield=False, sealed=False, igniter=True, harness=True, m_guns=False, m_engine=False, m_armour=False, mages=1)
FLAME_PRESETS = {"Backpack flamethrower": dict(FLAME), "Light assault flamethrower": dict(FLAME, fuel=7, press=16, nozzle=7), "Heavy flamethrower team": dict(FLAME, fuel=26, tanks=2, press=26, nozzle=10, hose=6, crew=3),
                 "NOD clearance flamethrower": dict(FLAME, fuel=14, tanks=2, crew=2, sealed=True, shield=True)}
FLAME_TABS = {
    "Design": [("fuel", "Fuel", 2, 80, 1, "l"), ("tanks", "Tanks", 1, 4, 1, ""), ("press", "Pressure", 5, 40, 1, "bar"), ("nozzle", "Nozzle width", 3, 20, 1, "mm"), ("hose", "Hose length", 0.5, 15, 0.1, "m"), ("crew", "Crew", 1, 5, 1, "")],
    "Tech": [("igniter", "Repeating igniter"), ("harness", "Padded harness"), ("shield", "Small gun shield"), ("sealed", "Sealed suits (for NOD)")],
}


def flame_calc(d):
    flow = 0.19 * (d["nozzle"] / 8) ** 2 * math.sqrt(d["press"] / 20) * 5
    reach = min(75, 22 * (d["press"] / 20) ** 0.55 * (d["nozzle"] / 8) ** 0.45) * (1.3 if d["m_guns"] else 1)
    burn = d["fuel"] / flow
    parts = {"Tanks": 3.2 + 1.5 * d["tanks"] + d["fuel"] * (0.42 + d["press"] * 0.012), "Fuel": d["fuel"] * 0.85, "Hose and nozzle": 1.6 + d["hose"] * 0.75, "Extras": 0.6 * d["igniter"] + 1.0 * d["harness"] + 6 * d["shield"] + 5 * d["sealed"] * d["crew"]}
    total = sum(parts.values())
    capacity = (24 + 4 * d["harness"]) * d["crew"]
    bad, warn = [], []
    if total > capacity:
        bad.append(f"Too heavy by {total - capacity:.1f} kg for a crew of {d['crew']}.")
    if d["fuel"] / d["tanks"] > 24:
        bad.append("Each tank is too big to carry. Use more tanks.")
    if burn < 5:
        warn.append("Empty in under five seconds.")
    if d["press"] > 30:
        warn.append("At this pressure, one bullet through the tank is a disaster.")
    if reach < 15:
        warn.append("Short range: the crew must get dangerously close.")
    if d["hose"] > 8:
        warn.append("Such a long hose gets caught on everything.")
    if not d["igniter"]:
        warn.append("Without a repeating igniter, it may only light once.")
    if d["sealed"]:
        warn.append("Fire and spice gas don't mix well. Nobody is sure what happens.")
    power = (min(1, reach / 45) * 45 + min(1, burn / 25) * 25 + 10 * d["igniter"] + 6 * d["shield"] + max(0, 1 - total / 60) * 14) * (3 ** (1 / 3) if d["m_guns"] else 1)
    hours = (200 + total * 25) * d["m_guns"]
    return dict(ok=not bad, bad=bad, warn=warn, parts=parts, capacity=capacity, total=total, spare=capacity - total, type="Flamethrower" if total < 34 else "Heavy flamethrower", reach=reach, burn=burn, power=power, hours=hours, years=mage_time(hours, d["mages"]), months=0, cost=0.05 + total * 0.004)


def flame_stats(d, r, money, imbue):
    return [("Weight", f"{r['total']:.1f} kg"), ("Crew", f"{d['crew']}"), ("Range", f"{r['reach']:.0f} m"), ("Total burning time", f"{r['burn']:.0f} seconds"), ("Two-second bursts", f"{int(r['burn'] / 2)}"), ("Fuel", f"{d['fuel']} litres"), ("Pressure", f"{d['press']} bar"),
            ("Weight per person", f"{r['total'] / d['crew']:.1f} kg"), ("Moving speed", "Slow" if r["total"] / d["crew"] > 20 else "Normal"), ("Cost", small_money(r["cost"])), ("Imbuing time", imbue(r)), ("Combat rating", f"{r['power']:.0f}")]


def flame_card(d, r):
    return [f"**Hose:** {d['hose']:g} m  "]


def flame_views(d, r):
    col = NATIONS[d["nation"]]["army"]
    n = d["tanks"]
    each = d["fuel"] / n
    rad = 0.075 * (each / 8) ** (1 / 3)
    tall = max(rad * 2.4, each / 1000 / (math.pi * rad * rad))
    s = []
    wide = n * rad * 2.1
    for i in range(n):
        x = i * rad * 2.1
        s += [oval(x, tall, rad, rad * 0.55, col), oval(x, 0, rad, rad * 0.55, col), rect(x - rad, 0, x + rad, tall, col), rect(x - rad * 1.02, tall * 0.42, x + rad * 1.02, tall * 0.56, "#B5472F")]
        s += [rect(x - 0.012, tall + rad * 0.4, x + 0.012, tall + rad * 0.75, STEEL)]
    s += [oval(wide - rad * 0.4, tall * 0.55, rad * 0.45, rad * 0.45, STEEL), oval(wide - rad * 0.4, tall * 0.55, rad * 0.34, rad * 0.34, "#F3E6C8"), line([(wide - rad * 0.4, tall * 0.55), (wide - rad * 0.2, tall * 0.66)], BLACK, 2)]
    if d["harness"]:
        s += [("thick", [(-rad, tall * 0.95), (-rad * 2.3, tall * 0.7), (-rad * 2.4, tall * 0.35), (-rad, tall * 0.08)], "#6B4A2B", 0.028)]
    x0 = wide - rad
    lx = x0 + 0.28 + min(0.5, d["hose"] * 0.10)
    loops = max(1, min(5, int(d["hose"] / 1.6) + 1))
    pts = []
    for i in range(61):
        q = i / 60
        pts.append((x0 + (lx - x0) * q + 0.05 * math.sin(q * loops * 2 * math.pi), tall * 0.1 * (1 - q) + tall * 0.55 * q - 0.10 * math.sin(math.pi * q) + 0.06 * (1 - math.cos(q * loops * 2 * math.pi)) / 2))
    s.append(("thick", pts, "#1E1E1E", 0.022))
    y, w = tall * 0.55, 0.018 + d["nozzle"] * 0.0012
    long = 0.75
    s += [("thick", [(lx, y), (lx + long, y + 0.03)], STEEL, w), poly([(lx + 0.12, y - 0.005), (lx + 0.155, y - 0.005), (lx + 0.14, y - 0.10), (lx + 0.105, y - 0.10)], WOOD), rect(lx + 0.34, y - 0.012, lx + 0.50, y + 0.045, WOOD), rect(lx + 0.05, y + 0.01, lx + 0.09, y + 0.05, "#B5472F")]
    if d["shield"]:
        s.append(rect(lx + 0.54, y - 0.16, lx + 0.56, y + 0.22, col))
    if d["igniter"]:
        s.append(rect(lx + long - 0.05, y + 0.03, lx + long + 0.01, y + 0.062, BRASS))
    fx, fy = lx + long, y + 0.032
    q = 0.30 + r["reach"] * 0.009
    s += [poly([(fx, fy), (fx + q * 0.45, fy + 0.055), (fx + q * 0.8, fy + 0.13), (fx + q * 0.95, fy + 0.09), (fx + q * 1.1, fy + 0.10), (fx + q, fy + 0.02), (fx + q * 1.08, fy - 0.03), (fx + q * 0.8, fy - 0.05), (fx + q * 0.4, fy - 0.03)], "#E07B2E", "#B5472F"),
          poly([(fx, fy), (fx + q * 0.4, fy + 0.03), (fx + q * 0.75, fy + 0.05), (fx + q * 0.4, fy - 0.008)], "#F6D66B", "#F6D66B", 0)]
    s += ruler(-rad, -rad - 0.06, 1.0)
    return [("Side", s, False)]
