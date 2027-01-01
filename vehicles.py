"""Helicopters, troop carriers (half-tracks and the like) and landing craft. Rules of thumb tuned against 1940s and 1950s types."""
import math

import parts as kit
from ballistics import mage_time
from nations import NATIONS, flag
from rockets import DARK, INK, STEEL, tint, tonnes, tracks, weeks, wheel
from ship_draw import BOTTOM, line, oval, person, poly, rect

MAGIC = dict(m_guns=False, m_engine=False, m_armour=False)

# --- helicopters -------------------------------------------------------------------------------------------------
ROTORS = ["One, with a tail rotor", "Two, front and back", "Two, on the same shaft"]
ENGINES = {"Piston": (0.72, 0.31), "Gas turbine": (0.32, 0.42)}  # kg for each hp, kg of fuel for each hp each hour
HELI = dict(kind="Helicopter", name="New helicopter", nation="Union", rotors=ROTORS[0], rotor=16.2, blades=3, engine="Piston", hp=650, long=12.8, wide=1.8, fuel=450, crew=2, seats=10, armour=0, mgs=0, rockets=0, winch=False, floats=False, radio=True, night=False, closed=True, doctor=False, mages=6, **MAGIC)
HELI_PRESETS = {
    "Transport helicopter": dict(HELI),
    "Light scout helicopter": dict(HELI, rotor=10.7, blades=2, hp=200, long=9.2, wide=1.4, fuel=100, crew=1, seats=2),
    "Rescue helicopter": dict(HELI, rotor=17.0, blades=4, hp=1100, long=14.0, fuel=700, seats=8, winch=True, floats=True, doctor=True),
    "Heavy-lift helicopter": dict(HELI, rotors=ROTORS[1], rotor=13.4, blades=3, hp=2300, long=16.0, wide=2.1, fuel=1100, seats=22),
    "Armed helicopter": dict(HELI, rotor=13.5, blades=2, engine="Gas turbine", hp=1100, long=12.5, fuel=650, seats=4, armour=5, mgs=2, rockets=14),
}
HELI_TABS = {
    "Body": [("long", "Body length", 6, 32, 0.1, "m"), ("wide", "Body width", 1, 4, 0.1, "m"), ("crew", "Crew", 1, 6, 1, ""), ("seats", "Seats for passengers", 0, 50, 1, ""), ("closed", "Closed cabin"), ("floats", "Floats (lands on water)")],
    "Rotors": [("rotors", "Main rotors", ROTORS), ("rotor", "Rotor width", 7, 34, 0.1, "m"), ("blades", "Blades on each", 2, 7, 1, "")],
    "Engine": [("engine", "Engine", list(ENGINES)), ("hp", "Engine power", 80, 6000, 10, "hp"), ("fuel", "Fuel", 30, 4000, 10, "kg")],
    "Weapons": [("mgs", "Machine guns", 0, 6, 1, ""), ("rockets", "Rockets", 0, 76, 1, ""), ("armour", "Armour under the crew", 0, 16, 1, "mm")],
    "Tech": [("winch", "Rescue winch"), ("doctor", "Stretchers and medical kit"), ("radio", "Radio set"), ("night", "Night flying instruments")],
}


@kit.install
def heli_calc(d):
    mill = d["fit"].mill
    L, W, R = d["long"], d["wide"], d["rotor"] / 2
    per, thirst = ENGINES[d["engine"]]
    if mill:
        thirst = mill.burn * 1.3
    two = d["rotors"] != ROTORS[0]
    disc = math.pi * R * R * (1.75 if d["rotors"] == ROTORS[1] else 1.15 if two else 1)
    hp = d["hp"] * (2 if d["m_engine"] else 1)
    frame = 11.5 * L * W**1.1 * (1 if d["closed"] else 0.8) + 40
    rotor = (1.05 * d["rotor"] ** 1.55 * (0.7 + 0.1 * d["blades"])) * (1.85 if two else 1.12) + d["hp"] * 0.24
    engine = mill.t * 1000 * d["mills"] * 1.05 + 40 if mill else d["hp"] * per + 40
    plate = (W * 2.2) * d["armour"] * 7.85
    guns = 28 * d["mgs"] + 11 * d["rockets"]
    tech = 55 * d["winch"] + 60 * d["doctor"] + 30 * d["radio"] + 45 * d["night"] + (0.05 * L * 220) * d["floats"]
    people = 90 * (d["crew"] + d["seats"])
    parts = {"Frame and skin": frame, "Engines": engine + rotor, "Fuel": d["fuel"], "Crew and armour": people + plate, "Weapons": guns, "Tech": tech}
    total = sum(parts.values())
    lift = (hp * 746 * (0.62 if not two else 0.68) * math.sqrt(2 * 1.2 * disc)) ** (2 / 3) / 9.81 / 1.06
    need = (total * 9.81 * 1.06) ** 1.5 / math.sqrt(2 * 1.2 * disc) / (0.62 if not two else 0.68) / 746
    spare_hp = max(0, hp - need * 0.45)
    area = 0.75 * W * (1.35 if d["floats"] else 1) * (1 if d["closed"] else 1.2) + 0.02 * d["rotor"]
    kmh = min(315, 3.6 * (spare_hp * 746 * 0.72 / (0.6 * area)) ** (1 / 3))
    sling = max(0, lift - (total - 90 * d["seats"]))
    hours = d["fuel"] / (d["hp"] * thirst * 0.72)
    reach = hours * kmh * 0.8
    ceiling = max(0, min(6500, 9000 * (1 - (total / max(1, lift)) ** 1.5)))
    climb = max(0, (hp - need) * 746 * 0.7 / (total * 9.81))
    bad, warn = [], []
    if total > lift:
        bad.append(f"Too heavy to lift off by {total - lift:,.0f} kg. Use a wider rotor, more power, or carry less.")
    elif total > lift * 0.94:
        warn.append("Only just takes off. On a hot day or a mountain, it won't.")
    load = total / disc
    if load > 60:
        bad.append("The rotor is far too small for its weight. Make it wider.")
    if d["blades"] * d["rotor"] * 0.38 < total / 420:
        warn.append("The blades are overworked and will shake. Add blades or widen the rotor.")
    if d["rotors"] == ROTORS[1] and d["rotor"] > L * 1.05:
        bad.append("The two rotors would hit each other. Make the body longer or the rotors smaller.")
    if d["rotors"] == ROTORS[0] and d["rotor"] > L * 1.55:
        bad.append("The main rotor would chop off the tail. Make the body longer.")
    room = L * 0.42 * W * 1.6
    if (d["crew"] + d["seats"]) * 0.62 > room:
        bad.append(f"Not enough room inside for {d['crew'] + d['seats']} people.")
    if d["winch"] and d["crew"] < 2:
        warn.append("Someone besides the pilot has to work the winch.")
    if d["rockets"] and d["rockets"] % 2:
        warn.append("Carry an even number of rockets, or it flies lopsided.")
    if not d["armour"] and (d["mgs"] or d["rockets"]):
        warn.append("With no armour, rifle fire from the ground can bring it down.")
    if kmh < 90:
        warn.append("Very slow. A strong wind would stop it.")
    if d["m_engine"] and lift > total * 2:
        warn.append("It has twice the lift it needs. A smaller engine would do.")
    kind = "Armed helicopter" if d["rockets"] or d["mgs"] >= 2 else "Rescue helicopter" if d["winch"] or d["doctor"] else "Heavy-lift helicopter" if lift > 5200 and d["seats"] >= 12 else "Scout helicopter" if d["seats"] <= 3 else "Transport helicopter"
    power = min(1.3, d["seats"] / 14) * 18 + min(1.5, sling / 1500) * 14 + min(1.2, kmh / 200) * 18 + min(1, reach / 500) * 10 + min(1.5, d["mgs"] / 3) * 10 + min(1.6, d["rockets"] / 24) * 20 + min(1, d["armour"] / 8) * 8 + 4 * d["winch"] + 3 * d["doctor"] + 5 * d["night"]
    n = 3 ** ((d["m_engine"] + d["m_guns"] + d["m_armour"]) / 3)
    mage = guns * 3 * d["m_guns"] + (engine + rotor) * 4 * d["m_engine"] + (frame + plate) * 2 * d["m_armour"]
    return dict(ok=not bad, bad=bad, warn=warn, parts=parts, capacity=lift, total=total, spare=lift - total, type=kind, kmh=kmh, reach=reach, ceiling=ceiling, climb=climb, sling=sling, hours_up=hours, load=load, power=power * n, hours=mage, years=mage_time(mage, d["mages"]),
        months=1.5 + total / 2600, cost=8 + frame * 0.018 + rotor * 0.045 + engine * (0.05 if d["engine"] == "Piston" else 0.17) + guns * 0.02 + tech * 0.06 + plate * 0.01,
        hints={"Rotors": f"Wide rotors lift more for the same power. Hovering takes {need:,.0f} of its {hp:,.0f} hp.", "Body": "Passengers can be swapped for a load hung underneath."})


def heli_stats(d, r, money, imbue):
    return [("Weight in the air", f"{r['total']:,.0f} kg"), ("Crew and passengers", f"{d['crew']} + {d['seats']}"), ("Top speed", f"{r['kmh']:.0f} km/h"), ("Range", f"{r['reach']:,.0f} km"),
            ("Climb", f"{r['climb']:.1f} m/s"), ("Ceiling", f"{r['ceiling']:,.0f} m"), ("Load on a hook", f"{r['sling']:,.0f} kg"), ("Time in the air", f"{r['hours_up']:.1f} hours"),
            ("Weapons", (f"{d['mgs']} MG{'s' * (d['mgs'] > 1)}" if d["mgs"] else "") + (", " if d["mgs"] and d["rockets"] else "") + (f"{d['rockets']} rockets" if d["rockets"] else "") or "None"), ("Build time and cost", f"{weeks(r)}, {money(r['cost'])}"), ("Imbuing time", imbue(r)), ("Combat rating", f"{r['power']:.0f}")]


def heli_card(d, r):
    return [f"**Rotors:** {d['rotors'].lower()}, {d['rotor']:g} m across, {d['blades']} blades  ", f"**Engine:** {d['hp']} hp {d['engine'].lower()}  "] + ([f"**Armour:** {d['armour']} mm under the crew  "] if d["armour"] else [])


def heli_views(d, r):
    nat = NATIONS[d["nation"]]
    skin, up, dark = nat["skin"], nat["upper"], nat["dark"]
    L, W, R = d["long"], d["wide"], d["rotor"] / 2
    H = W * 1.05
    pair = d["rotors"] == ROTORS[1]
    s, t = [], []
    base = 0.55
    y0, y1 = base, base + H
    if d["floats"]:
        s.append(poly([(L * 0.42, 0.32), (L * 0.98, 0.32), (L * 1.02, 0.18), (L * 0.95, 0), (L * 0.45, 0), (L * 0.40, 0.18)], up))
        s += [line([(L * x, 0.3), (L * x, y0 + 0.1)], dark, 3) for x in (0.55, 0.85)]
    elif L < 10.5:
        s += [line([(L * 0.50, 0.03), (L * 0.95, 0.03), (L * 0.98, 0.12)], dark, 4)] + [line([(L * x, 0.03), (L * x, y0 + 0.1)], dark, 3) for x in (0.6, 0.85)]
    else:
        s += [line([(L * 0.86, 0.3), (L * 0.84, y0 + 0.1)], dark, 4), line([(L * (0.10 if pair else 0.50), 0.3), (L * (0.12 if pair else 0.52), y0 + 0.2)], dark, 4), oval(L * 0.86, 0.26, 0.26, 0.26, "#2B2B2B"), oval(L * (0.10 if pair else 0.50), 0.26, 0.26, 0.26, "#2B2B2B")]
    if pair:
        shell = [(L * 0.02, y0 + H * 0.35), (0, y1 + H * 0.35), (L * 0.05, y1 + H * 0.55), (L * 0.20, y1 + H * 0.55), (L * 0.27, y1), (L * 0.70, y1), (L * 0.78, y1 + H * 0.16), (L * 0.88, y1 + H * 0.16), (L * 0.97, y0 + H * 0.70), (L, y0 + H * 0.35), (L * 0.95, y0), (L * 0.10, y0)]
        masts = [(L * 0.12, y1 + H * 0.55), (L * 0.83, y1 + H * 0.16)]
    else:
        shell = [(L * 0.0, y1 - H * 0.12), (L * 0.40, y1 + H * 0.02), (L * 0.55, y1 + H * 0.14), (L * 0.76, y1 + H * 0.12), (L * 0.90, y1 - H * 0.12), (L * 0.985, y0 + H * 0.5), (L, y0 + H * 0.28), (L * 0.95, y0), (L * 0.50, y0), (L * 0.40, y0 + H * 0.45), (L * 0.0, y1 - H * 0.28)]
        masts = [(L * 0.66, y1 + H * 0.13)]
    s.append(poly(shell, skin))
    if not pair:
        s.append(poly([(-L * 0.045, y1 + H * 0.55), (L * 0.0, y1 + H * 0.58), (L * 0.06, y1 - H * 0.12), (L * 0.0, y1 - H * 0.3)], up))
        if d["rotors"] == ROTORS[0]:
            s += [oval(-L * 0.02, y1 + H * 0.45, 0.07, 0.07, dark), line([(-L * 0.02 - R * 0.05, y1 + H * 0.45 - R * 0.15), (-L * 0.02 + R * 0.05, y1 + H * 0.45 + R * 0.15)], dark, 3)]
    glass = [(L * 0.84, y1 - H * 0.06), (L * 0.90, y1 - H * 0.14), (L * 0.98, y0 + H * 0.52), (L * 0.985, y0 + H * 0.42), (L * 0.84, y0 + H * 0.42)]
    s.append(poly(glass, "#C9DCE6"))
    for i in range(min(6, max(0, (d["seats"] + 2) // 3))):
        x = L * (0.77 if not pair else 0.72) - i * L * (0.055 if not pair else 0.085)
        if x > L * (0.50 if not pair else 0.18):
            s.append(rect(x - L * 0.017, y0 + H * 0.55, x + L * 0.017, y0 + H * 0.80, "#C9DCE6"))
    s.append(rect(L * 0.60, y0 + H * 0.08, L * 0.60 + min(1.2, L * 0.09), y0 + H * 0.50, tint(skin, 0.88)))
    fw = min(L * 0.10, H * 0.7)
    s += flag(L * (0.26 if not pair else 0.44) + fw, (y1 - H * 0.02) if pair else y1 - H * 0.02, fw * (0.62 if not pair else 0.9), d["nation"], "air", True)
    if d["doctor"]:
        x, y, q = L * 0.72, y0 + H * 0.28, H * 0.16
        s += [rect(x - q, y - q, x + q, y + q, "#FFFFFF"), rect(x - q * 0.7, y - q * 0.2, x + q * 0.7, y + q * 0.2, "#DB0000", "#DB0000", 0), rect(x - q * 0.2, y - q * 0.7, x + q * 0.2, y + q * 0.7, "#DB0000", "#DB0000", 0)]
    if d["winch"]:
        s += [line([(L * 0.62, y1 + 0.02), (L * 0.70, y1 + 0.10), (L * 0.70, y1 - 0.1)], dark, 3), line([(L * 0.70, y1 - 0.1), (L * 0.70, y0 + H * 0.5)], dark, 1)]
    if d["rockets"]:
        s += [rect(L * 0.60, y0 - 0.12, L * 0.60 + 1.5, y0 + 0.16, dark)]
        s += [oval(L * 0.60 + 1.5, y0 + 0.02, 0.05, 0.12, "#B5472F")]
    if d["mgs"]:
        s += [line([(L * 0.93, y0 + 0.05), (L * 0.93 + 1.0, y0 + 0.02)], INK, 4)]
    levels = [0.38, 0.95] if d["rotors"] == ROTORS[2] else [0.38]
    for mx, my in masts:
        s.append(rect(mx - 0.10, my, mx + 0.10, my + levels[-1], dark))
        for q in levels:
            s += [("thick", [(mx - R, my + q - R * 0.035), (mx - R * 0.5, my + q), (mx, my + q + 0.04), (mx + R * 0.5, my + q), (mx + R, my + q - R * 0.035)], dark, max(0.05, R * 0.012)), oval(mx, my + q + 0.03, 0.24, 0.10, up)]
    s += person(-R * 0.25 - 1.0, 0)
    w = W / 2
    if pair:
        t.append(poly([(0, -w * 0.7), (L * 0.1, -w), (L * 0.88, -w), (L, -w * 0.4), (L, w * 0.4), (L * 0.88, w), (L * 0.1, w), (0, w * 0.7)], skin))
    else:
        t += [poly([(0, -w * 0.12), (L * 0.40, -w * 0.45), (L * 0.52, -w), (L * 0.88, -w), (L, -w * 0.3), (L, w * 0.3), (L * 0.88, w), (L * 0.52, w), (L * 0.40, w * 0.45), (0, w * 0.12)], skin), rect(L * 0.02, -w * 0.9, L * 0.07, w * 0.9, up)]
    t.append(poly([(L * 0.88, -w * 0.75), (L * 0.97, -w * 0.3), (L * 0.97, w * 0.3), (L * 0.88, w * 0.75)], "#C9DCE6"))
    for j, (mx, _) in enumerate(masts):
        for lv in range(len(levels)):
            for i in range(d["blades"]):
                a = 2 * math.pi * i / d["blades"] + 0.35 + j * math.pi / d["blades"] + lv * math.pi / d["blades"]
                t.append(("thick", [(mx, 0), (mx + R * math.cos(a), R * math.sin(a))], dark, max(0.12, R * 0.045)))
        t.append(oval(mx, 0, 0.30, 0.30, up))
    return [("Side", s, False), ("From above", t, False)]


# --- troop carriers ----------------------------------------------------------------------------------------------
DRIVES = {"Half-track": (0.50, 52, 0.62, 0.17), "Wheels": (0.30, 80, 0.35, 0.10), "Full tracks": (0.62, 58, 0.72, 0.24)}  # frame weight, top speed, share of speed kept in mud, ground touched
JOBS = ["Troops", "Ambulance", "Command radios", "Supplies", "Pulls a gun"]
TROOP = dict(kind="Troop carrier", name="New carrier", nation="Union", drive="Half-track", job=JOBS[0], long=5.8, wide=2.1, high=1.75, track=28, hp=100, fuel=160, diesel=False, crew=2, seats=10, front=14, side=8, roof=False, alloy=False, mgs=2, gun=0, tow=0, radio=True, amphib=False, sealed=False, nbc=False, night=False, winch=False, smoke=False, mages=6, **MAGIC)
TROOP_PRESETS = {
    "Half-track troop carrier": dict(TROOP),
    "Half-track gun tractor": dict(TROOP, job=JOBS[4], long=6.6, wide=2.3, high=1.9, hp=140, track=36, front=0, side=0, mgs=0, seats=8, tow=8, winch=True, fuel=220),
    "Armoured ambulance": dict(TROOP, job=JOBS[1], roof=True, mgs=0, seats=6),
    "Armoured truck": dict(TROOP, drive="Wheels", long=5.7, wide=2.3, high=2.0, track=26, hp=120, front=8, side=7, mgs=1),
    "Tracked amphibious carrier": dict(TROOP, drive="Full tracks", long=5.2, wide=2.7, high=1.95, track=38, hp=215, front=16, side=12, roof=True, alloy=True, amphib=True, mgs=1, seats=11, fuel=280),
}
TROOP_TABS = {
    "Hull": [("drive", "Moves on", list(DRIVES)), ("job", "Job", JOBS), ("long", "Length", 3, 11, 0.1, "m"), ("wide", "Width", 1.5, 3.8, 0.05, "m"), ("high", "Height", 1.2, 3.2, 0.05, "m"), ("track", "Track or tyre width", 15, 70, 1, "cm"), ("roof", "Armoured roof")],
    "Engine": [("hp", "Engine power", 30, 700, 5, "hp"), ("fuel", "Fuel", 40, 900, 10, "kg"), ("diesel", "Diesel engine (goes further, burns less easily)"), ("tow", "Can pull", 0, 30, 0.5, "t")],
    "People": [("crew", "Crew", 1, 5, 1, ""), ("seats", "Seats for soldiers", 0, 30, 1, "")],
    "Armour": [("front", "Front", 0, 60, 1, "mm"), ("side", "Sides", 0, 40, 1, "mm"), ("alloy", "Welded alloy steel (tougher for its weight)")],
    "Weapons": [("mgs", "Machine guns", 0, 5, 1, ""), ("gun", "Small cannon (0 for none)", 0, 5, 0.1, "cm")],
    "Tech": [("radio", "Radio set"), ("winch", "Winch"), ("smoke", "Smoke launchers"), ("amphib", "Floats (swims across rivers)"), ("sealed", "Sealed against spice gas (for NOD)"), ("nbc", "Filtered air under pressure (nuclear, gas)"), ("night", "Night vision")],
}


@kit.install
def troop_calc(d):
    fit = d["fit"]
    mill, gear = fit.mill, fit.gear
    L, W, H = d["long"], d["wide"], d["high"]
    frame_w, top, mud, touch = DRIVES[d["drive"]]
    d8 = 7.85 / 1000
    frame = frame_w * L * W * (1 + d["track"] / 200) * 0.62 * gear.weight
    plate = (W * H * 1.1 * d["front"] + (2 * L * H * 0.62 + W * H * 0.8) * d["side"] + L * W * 0.75 * d["side"] * 0.6 * d["roof"] + L * W * 0.8 * d["side"] * 0.5) * d8 * fit.plate.weight
    engine = kit.engine(d, d["hp"] * (0.0066 if d["diesel"] else 0.0056) + 0.15, 0.0020)
    guns = 0.09 * d["mgs"] + (0.10 + 0.035 * d["gun"] ** 2) * bool(d["gun"])
    tech = 0.10 * d["radio"] + 0.25 * d["winch"] + 0.06 * d["smoke"] + 0.05 * L * W * d["amphib"] + 0.35 * d["sealed"] + 0.25 * d["nbc"] + 0.05 * d["night"] + 0.4 * (d["job"] == JOBS[2]) + 0.15 * (d["job"] == JOBS[1])
    people = 0.105 * (d["crew"] + d["seats"])
    parts = {"Hull and tracks": frame, "Engines": engine, "Fuel": d["fuel"] / 1000, "Armour": plate, "Weapons": guns, "Crew and tech": people + tech}
    total = sum(parts.values())
    area = L * touch * 4 * d["track"] / 100
    capacity = area * (13 if d["drive"] != "Wheels" else 30) * gear.spread
    hp = d["hp"] * (2 if d["m_engine"] else 1)
    pull = max(0, hp * 0.085 * gear.pull - total * 0.12)
    kmh = min(top * gear.top, hp / total * 4.2 * gear.pull * min(1, gear.ride / 0.9) ** 0.4)
    rough = kmh * min(0.95, mud * gear.ride**0.4 * gear.grip) * min(1, 0.55 / (total / area / 10)) ** 0.4
    reach = d["fuel"] / (d["hp"] * (mill.burn * 1.35 if mill else 0.21 if d["diesel"] else 0.33)) * kmh * 0.62
    tough = fit.plate.strong * (1.15 if d["alloy"] else 1) * (1.4 if d["m_armour"] else 1)
    f, sd = d["front"] * tough, d["side"] * tough
    proof = "Nothing" if sd < 7 else "Rifles" if sd < 13 else "Heavy MGs" if f < 36 else "Light cannon"
    pen = 9 * d["gun"] if d["gun"] else 7 if d["mgs"] else 0
    bad, warn = [], []
    if total > capacity:
        bad.append(f"Too heavy by {tonnes(total - capacity)}: it would sink into the mud. Use wider tracks or cut weight.")
    if hp / total < 6:
        bad.append("The engine is too weak to keep up with tanks. Add power or cut weight.")
    room = L * W * H * 0.40 - engine * 0.9 - 0.7 * bool(d["gun"])
    if room < (d["crew"] + d["seats"]) * 0.42:
        bad.append(f"Not enough room inside for {d['crew'] + d['seats']} people.")
    if d["tow"] > pull:
        bad.append(f"It can only pull {pull:.1f} tonnes. Add engine power.")
    if d["amphib"] and total > L * W * H * 0.55:
        bad.append(f"It would sink. To float, it must weigh under {L * W * H * 0.55:.1f} tonnes.")
    if d["amphib"] and d["drive"] == "Half-track":
        warn.append("Half-tracks make poor swimmers. Full tracks push better in water.")
    if (d["sealed"] or d["nbc"]) and not d["roof"]:
        bad.append("It needs a roof before it can be sealed.")
    if d["mgs"] + bool(d["gun"]) > L * W / 2.4:
        bad.append("There's no space for that many weapons.")
    if d["gun"] and d["job"] == JOBS[1]:
        warn.append("An armed ambulance isn't protected as one.")
    if not d["roof"] and d["side"]:
        warn.append("Open top: easy to jump out of, but grenades and shell splinters get in.")
    if H / W > 1.15:
        warn.append("Tall and narrow: it could tip over in a shell crater.")
    if 2 * d["track"] / 100 > W * 0.55:
        bad.append("The tracks take up most of the width. Make them narrower.")
    if d["job"] == JOBS[4] and not d["tow"]:
        warn.append("It's meant to pull a gun, but it isn't set to pull anything.")
    word = {"Half-track": "half-track", "Wheels": "truck", "Full tracks": "tracked carrier"}[d["drive"]]
    armoured = d["front"] >= 5 or d["side"] >= 5
    kind = {JOBS[0]: f"{'Armoured ' if armoured else ''}{word}", JOBS[1]: "Armoured ambulance" if armoured else "Ambulance", JOBS[2]: f"Command {word}", JOBS[3]: f"Supply {word}", JOBS[4]: "Gun tractor"}[d["job"]]
    if d["amphib"] and d["drive"] == "Full tracks":
        kind = "Amphibious carrier"
    kind = kind[0].upper() + kind[1:]
    power = min(1.4, d["seats"] / 10) * 16 + min(1.4, (f + sd) / 40) * 16 + min(1, kmh / 55) * 10 + min(1, rough / 32) * 8 + min(1.5, d["mgs"] / 3) * 10 + min(1.2, d["gun"] / 3) * 14 + 4 * d["radio"] + 6 * d["amphib"] + min(1, d["tow"] / 10) * 6 + 4 * d["nbc"] + 4 * d["night"]
    n = 3 ** ((d["m_engine"] + d["m_guns"] + d["m_armour"]) / 3)
    hours = guns * 2600 * d["m_guns"] + engine * 5200 * d["m_engine"] + plate * 1300 * d["m_armour"]
    return dict(ok=not bad, bad=bad, warn=warn, parts=parts, capacity=capacity, total=total, spare=capacity - total, type=kind, kmh=kmh, rough=rough, reach=reach, pull=pull, proof=proof, pen=pen, power=power * n, hours=hours, years=mage_time(hours, d["mages"]), months=0.7 + total / 14,
        cost=2 + frame * 1.1 + plate * (2.6 if d["alloy"] else 1.8) + engine * 5 + guns * 7 + tech * 6, hints={"People": "Each soldier needs a seat, and the crew stay with the vehicle.", "Engine": f"With this engine it could pull up to {pull:.1f} tonnes."})


def troop_stats(d, r, money, imbue):
    return [("Weight", tonnes(r["total"])), ("Crew and soldiers", f"{d['crew']} + {d['seats']}"), ("Speed on roads", f"{r['kmh']:.0f} km/h"), ("Speed in mud", f"{r['rough']:.0f} km/h"), ("Range", f"{r['reach']:,.0f} km"), ("Safe against", r["proof"]),
            ("Pulls", f"{d['tow']:g} t" if d["tow"] else "Nothing"), ("Weapons", (f"{d['mgs']} MG{'s' * (d['mgs'] > 1)}" if d["mgs"] else "") + (", " if d["mgs"] and d["gun"] else "") + (f"{d['gun']:g} cm cannon" if d["gun"] else "") or "None"), ("Crosses rivers", "Swims" if d["amphib"] else "By bridge"),
            ("Build time and cost", f"{weeks(r)}, {money(r['cost'])}"), ("Imbuing time", imbue(r)), ("Combat rating", f"{r['power']:.0f}")]


def troop_card(d, r):
    return [f"**Job:** {d['job'].lower()}  ", f"**Armour:** front {d['front']} mm, sides {d['side']} mm, {'closed roof' if d['roof'] else 'open top'}  ", f"**Engine:** {d['hp']} hp {'diesel' if d['diesel'] else 'petrol'}, {d['drive'].lower()}  "]


def troop_views(d, r):
    nat = NATIONS[d["nation"]]
    col, light = nat["army"], tint(nat["army"], 1.18)
    L, W, H = d["long"], d["wide"], d["high"]
    armoured = d["front"] >= 5 or d["side"] >= 5
    s, t = [], []
    rad = min(0.52, H * 0.27)
    low = rad * 1.25
    drive = d["drive"]
    top = H
    if drive == "Full tracks":
        s.append(poly([(0, low), (0, top), (L * 0.72, top), (L * 0.98, top * 0.62), (L, low), (L * 0.94, low * 0.7), (L * 0.05, low * 0.7)], col))
        s += tracks(L * 0.02, L * 0.98, rad * 1.7, light)
        s.append(rect(L * 0.05, rad * 1.55, L * 0.95, rad * 1.85, tint(col, 0.85)))
        cab = L * 0.66
    else:
        front = L * 0.84
        if armoured:
            s.append(poly([(0, low), (-L * 0.01, top), (L * 0.46, top), (L * 0.52, top * 1.02), (L * 0.62, top * 0.76), (L * 0.97, top * 0.66), (L, low), (L * 0.9, low * 0.8), (L * 0.05, low * 0.8)], col))
            s.append(rect(L * 0.53, top * 0.84, L * 0.57, top * 0.92, "#14181B"))
        else:
            s += [poly([(L * 0.60, low), (L * 0.60, top * 0.80), (L * 0.97, top * 0.74), (L, low)], col), rect(0, low, L * 0.60, top * 0.72, tint(col, 0.9)), line([(L * 0.60, top * 0.8), (L * 0.58, top * 1.15)], DARK, 3), rect(L * 0.40, top * 0.72, L * 0.46, top * 0.98, "#5A4632")]
        s += wheel(front, rad, light)
        if drive == "Half-track":
            s += tracks(L * 0.02, L * 0.62, rad * 1.75, light)
        else:
            s += wheel(L * 0.14, rad, light) + (wheel(L * 0.14 + rad * 2.2, rad, light) if L > 5.4 else [])
        cab = L * 0.36
    if not d["roof"]:
        for i in range(min(6, d["seats"] // 2 + d["seats"] % 2)):
            x = L * 0.07 + i * L * 0.062
            y = top if armoured or drive == "Full tracks" else top * 0.72
            s += [oval(x, y + 0.10, 0.12, 0.13, "#5E6B3A")]
    fw = min(L * 0.11, H * 0.34)
    s += flag(L * 0.10 + fw, top * 0.94, fw, d["nation"], "army", True)
    if d["job"] == JOBS[1]:
        x, y, q = L * 0.34, top * 0.78, H * 0.14
        s += [rect(x - q, y - q, x + q, y + q, "#FFFFFF"), rect(x - q * 0.7, y - q * 0.2, x + q * 0.7, y + q * 0.2, "#DB0000", "#DB0000", 0), rect(x - q * 0.2, y - q * 0.7, x + q * 0.2, y + q * 0.7, "#DB0000", "#DB0000", 0)]
    for i in range(d["mgs"]):
        x = cab + 0.1 - i * L * 0.16
        s += [line([(x, top), (x, top + 0.34)], DARK, 3), line([(x - 0.25, top + 0.36), (x + 0.75, top + 0.42)], INK, 4)]
    if d["gun"]:
        x = L * 0.30
        s += [poly([(x - 0.45, top), (x + 0.45, top), (x + 0.30, top + 0.45), (x - 0.35, top + 0.45)], light), ("thick", [(x + 0.2, top + 0.25), (x + 0.4 + d["gun"] * 0.5, top + 0.30)], INK, d["gun"] * 0.02 + 0.02)]
    if d["radio"]:
        s += [line([(L * 0.06, top * 0.95), (L * 0.02, top + 1.1)], DARK, 2)] + ([line([(L * 0.02, top + 0.35), (L * 0.42, top + 0.35)], DARK, 2), line([(L * 0.42, top), (L * 0.42, top + 0.35)], DARK, 2)] if d["job"] == JOBS[2] else [])
    if d["winch"]:
        s.append(rect(L, low * 0.9, L + 0.18, low * 1.3, DARK))
    if d["smoke"]:
        s += [line([(cab + 0.35 + i * 0.12, top), (cab + 0.45 + i * 0.12, top + 0.22)], "#4B4F54", 4) for i in range(3)]
    if d["tow"]:
        s += [line([(-0.35, low), (0, low)], DARK, 4)]
    s += person(-1.1, 0)
    w, tw = W / 2, d["track"] / 100
    for sg in (-1, 1):
        t.append(rect(min(sg * w, sg * (w - tw)), 0, max(sg * w, sg * (w - tw)), rad * 1.8, "#22231F"))
    t += [poly([(-w * 0.72, low * 0.7), (w * 0.72, low * 0.7), (w * 0.98, H * 0.55), (w * 0.80, H), (-w * 0.80, H), (-w * 0.98, H * 0.55)], col), rect(-w * 0.55, H * 0.80, -w * 0.12, H * 0.88, "#14181B"), rect(w * 0.12, H * 0.80, w * 0.55, H * 0.88, "#14181B"),
          oval(-w * 0.7, H * 0.50, 0.09, 0.09, "#F2E6A8"), oval(w * 0.7, H * 0.50, 0.09, 0.09, "#F2E6A8")]
    if d["mgs"]:
        t += [line([(0, H), (0, H + 0.32)], DARK, 3), oval(0, H + 0.38, 0.05, 0.05, INK)]
    if d["gun"]:
        t += [poly([(-0.4, H), (0.4, H), (0.3, H + 0.45), (-0.3, H + 0.45)], light), oval(0, H + 0.26, 0.04 + d["gun"] * 0.01, 0.04 + d["gun"] * 0.01, INK)]
    return [("Side", s, False), ("Front", t, False)]


# --- landing craft -----------------------------------------------------------------------------------------------
BOWS = {"Ramp at the front": (1.0, 0.045), "Big doors and a ramp": (1.35, 0.03), "Climb over the side": (3.0, 0.0)}  # unloading time, extra hull weight
CRAFT = dict(kind="Landing craft", name="New landing craft", nation="Union", long=11, wide=3.3, draught=0.9, speed=9, bow=list(BOWS)[0], troops=36, tanks=0, tankt=30, cargo=0, armour=6, mgs=2, cannon=0, rockets=0, fuel=0.6, crew=4, radio=False, smoke=False, kitchen=False, mages=8, **MAGIC)
CRAFT_PRESETS = {
    "Small landing craft": dict(CRAFT),
    "Vehicle landing craft": dict(CRAFT, long=15.2, wide=4.3, draught=1.2, troops=6, tanks=1, tankt=27, mgs=2, fuel=1.5),
    "Tank landing craft": dict(CRAFT, long=38, wide=9.8, draught=1.4, speed=8, troops=10, tanks=5, tankt=30, armour=12, mgs=2, cannon=2, fuel=10, crew=13, radio=True),
    "Tank landing ship": dict(CRAFT, long=100, wide=15.2, draught=3.6, speed=12, bow=list(BOWS)[1], troops=160, tanks=20, tankt=33, cargo=300, armour=10, mgs=6, cannon=8, fuel=500, crew=110, radio=True, smoke=True, kitchen=True),
    "Rocket landing craft": dict(CRAFT, long=48, wide=10, draught=1.4, speed=9, troops=0, armour=12, mgs=4, cannon=2, rockets=400, fuel=20, crew=18, radio=True),
}
CRAFT_TABS = {
    "Hull": [("long", "Length", 7, 160, 0.5, "m"), ("wide", "Width", 2, 26, 0.1, "m"), ("draught", "Depth in water", 0.4, 6, 0.1, "m"), ("bow", "How it unloads", list(BOWS)), ("speed", "Top speed", 4, 24, 0.5, "knots"), ("fuel", "Fuel", 0.1, 1500, 0.1, "t"), ("crew", "Crew", 1, 250, 1, "")],
    "Cargo": [("troops", "Soldiers", 0, 800, 1, ""), ("tanks", "Tanks", 0, 40, 1, ""), ("tankt", "Weight of each tank", 5, 80, 1, "t"), ("cargo", "Other supplies", 0, 4000, 1, "t")],
    "Weapons": [("armour", "Armour on the sides and bridge", 0, 50, 1, "mm"), ("mgs", "Machine guns", 0, 16, 1, ""), ("cannon", "Light cannon", 0, 16, 1, ""), ("rockets", "Rockets for the beach", 0, 1200, 10, "")],
    "Tech": [("radio", "Long-range radio"), ("smoke", "Smoke screen"), ("kitchen", "Bunks and kitchen (for long trips)")],
}


@kit.install
def craft_calc(d):
    fit, bad = d["fit"], []
    L, W, T = d["long"], d["wide"], d["draught"]
    D = L * W * T * 0.70 * 1.025
    high = max(1.5, W * 0.30) if L < 60 else W * 0.55
    slow, extra = BOWS[d["bow"]]
    hull = 0.040 * L**0.71 * L * W * (1 + extra) * (0.75 + 0.25 * min(2, T / (0.5 + L / 32)))
    v = d["speed"] * 0.5144
    froude = v / math.sqrt(9.81 * L)
    hp = (0.0105 * D ** (2 / 3) * d["speed"] ** 3 * (1 + 7 * max(0, froude - 0.30) ** 1.5) + 12)
    engine = hp * 0.0085 / (2 if d["m_engine"] else 1) + 0.2
    if fit.mill:
        engine = kit.count_engines(d, hp / (2 if d["m_engine"] else 1), bad, 6) * fit.mill.t * 1.3 + 0.2
    plate = (2 * L * 0.45 * 1.5 + 6) * d["armour"] * 7.85 / 1000 * fit.plate.weight
    guns = 0.12 * d["mgs"] + 0.9 * d["cannon"] + 0.045 * d["rockets"]
    load = 0.11 * d["troops"] + d["tanks"] * d["tankt"] + d["cargo"]
    tech = 0.3 * d["radio"] + 0.4 * d["smoke"] + (0.12 * (d["crew"] + d["troops"]) + 1) * d["kitchen"] + 0.12 * d["crew"]
    parts = {"Hull and fittings": hull, "Engines": engine, "Fuel": d["fuel"], "Armour": plate, "Guns and ammo": guns, "Cargo": load, "Tech": tech}
    total = sum(parts.values())
    reach = d["fuel"] * 1000 / max(1, hp * (fit.mill.burn * 1.1 if fit.mill else 0.19)) * d["speed"] * 1.852 * 0.9
    beach = T * 0.42
    unload = ((d["troops"] / 40) * 0.7 + d["tanks"] * 1.1 + d["cargo"] / 12) * slow + 1
    warn = []
    if total > D:
        bad.append(f"Too heavy by {total - D:,.1f} tonnes: she sinks. Carry less, or make her bigger or deeper.")
    floor = L * W * 0.62
    use = d["troops"] * 0.42 + d["tanks"] * (12 + d["tankt"] * 0.42) + d["cargo"] * 0.7 + d["rockets"] * 0.35
    if use > floor * (1 if L < 60 else 1.9):
        bad.append("The load doesn't fit on her deck. Carry less, or make her longer or wider.")
    if d["tanks"] and d["bow"] == list(BOWS)[2]:
        bad.append("Tanks can't climb over the side. Give her a ramp.")
    if d["tanks"] and W < 3.6:
        bad.append("Too narrow for a tank to drive off.")
    if froude > 0.62 and L > 18:
        bad.append("Far too fast for that hull. Make her longer or slower.")
    if L / W > 9:
        warn.append("Long and thin, so she rolls over easily on the beach.")
    if beach > 1.25:
        warn.append(f"She runs aground in {beach:.1f} m of water, so soldiers must swim or wade.")
    if not d["armour"] and d["troops"]:
        warn.append("No armour, so machine guns on the beach would go straight through.")
    if d["troops"] > 60 and not d["kitchen"] and reach > 600:
        warn.append("Her passengers have nowhere to sleep or eat on a long trip.")
    if d["bow"] == list(BOWS)[1] and L < 45:
        bad.append("Too short for big bow doors. Use a ramp.")
    if not load and not d["rockets"]:
        warn.append("She carries nothing to land.")
    kind = "Rocket landing craft" if d["rockets"] >= 100 else "Tank landing ship" if L >= 70 and d["tanks"] else "Tank landing craft" if d["tanks"] >= 2 else "Vehicle landing craft" if d["tanks"] else "Assault ship" if L >= 70 else "Supply landing craft" if d["cargo"] > d["troops"] * 0.11 else "Landing craft"
    power = min(1.6, (load / 90) ** 0.5) * 26 + min(1, d["speed"] / 14) * 10 + min(1.2, d["armour"] * fit.plate.strong / 12) * 10 + min(1.6, d["cannon"] / 5) * 10 + min(1.3, d["mgs"] / 5) * 5 + min(1.5, d["rockets"] / 300) * 22 + min(1, 9 / unload) * 8 + min(1, 0.8 / max(0.3, beach)) * 6
    n = 3 ** ((d["m_engine"] + d["m_guns"] + d["m_armour"]) / 3)
    hours = guns * 2600 * d["m_guns"] + engine * 2600 * d["m_engine"] + (plate + hull * 0.4) * 900 * d["m_armour"]
    return dict(ok=not bad, bad=bad, warn=warn, parts=parts, capacity=D, total=total, spare=D - total, type=kind, hp=hp, reach=reach, beach=beach, unload=unload, load=load, high=high, power=power * n, hours=hours, years=mage_time(hours, d["mages"]), months=0.5 + D**0.55 / 7,
        cost=4 + hull * 0.9 + engine * 5 + plate * 1.4 + guns * 7 + tech * 2, hints={"Cargo": f"She's carrying {load:,.1f} tonnes to the beach, and could take {max(0, D - total):,.1f} more.", "Hull": f"She grounds in {beach:.1f} m of water. Flat, shallow hulls get closer to the beach."})


def craft_stats(d, r, money, imbue):
    many = [f"{d['troops']} soldiers"] * bool(d["troops"]) + [f"{d['tanks']} tank{'s' * (d['tanks'] > 1)}"] * bool(d["tanks"])
    return [("Weight, loaded", f"{r['total']:,.0f} t"), ("Crew", f"{d['crew']}"), ("Top speed", f"{d['speed']:g} knots"), ("Range", f"{r['reach']:,.0f} km"), ("Carries", ", ".join(many) or (f"{d['cargo']} t" if d["cargo"] else f"{d['rockets']} rockets" if d["rockets"] else "Nothing")), ("Total load", f"{r['load']:,.0f} t"),
            ("Grounds in", f"{r['beach']:.1f} m of water"), ("Time to unload", f"{r['unload']:.0f} minute{'' if r['unload'] < 1.5 else 's'}" if r["unload"] < 90 else f"{r['unload'] / 60:.1f} hours"), ("Guns", f"{d['cannon']} cannon, {d['mgs']} MGs"),
            ("Build time and cost", f"{weeks(r) if r['months'] < 12 else str(round(r['months'])) + ' months'}, {money(r['cost'])}"), ("Imbuing time", imbue(r)), ("Combat rating", f"{r['power']:.0f}")]


def craft_card(d, r):
    return [f"**Unloads:** {d['bow'].lower()}  ", f"**Engines:** {r['hp']:,.0f} hp  ", f"**Armour:** {d['armour']} mm  "] + ([f"**Also carries:** {d['cargo']} t of supplies  "] if d["cargo"] else []) + ([f"**Rockets:** {d['rockets']}  "] if d["rockets"] else [])


def craft_views(d, r):
    nat = NATIONS[d["nation"]]
    hullc, up, dark = nat["hull"], nat["upper"], nat["dark"]
    L, W, T = d["long"], d["wide"], d["draught"]
    F = r["high"]
    ship = L >= 60
    doors = d["bow"] == list(BOWS)[1]
    s, t = [], []
    nose = L if not doors else L * 0.985
    s.append(poly([(0, F), (0, 0), (nose, 0), (L, F * 0.9 if not doors else F * 1.15), (L * 0.97, F * 1.05 if not doors else F * 1.15), (L * 0.9, F)], hullc))
    s.append(poly([(L * 0.01, 0), (nose, 0), (L * 0.90, -T * 0.5), (L * 0.80, -T), (L * 0.06, -T), (L * 0.01, -T * 0.5)], BOTTOM))
    if d["bow"] == list(BOWS)[0]:
        s.append(line([(L * 0.985, F * 0.05), (L * 1.0, F * 1.25)], dark, 4))
    if doors:
        s.append(line([(L * 0.93, F * 1.1), (L * 0.945, 0)], "#1B1B1B", 2))
    hh = max(1.7, F * 0.8) if not ship else F * 0.6
    bx = L * 0.03
    bw = min(L * 0.2, 14)
    s.append(rect(bx, F, bx + bw, F + hh, up))
    if L > 20:
        s.append(rect(bx + bw * 0.3, F + hh, bx + bw * 0.9, F + hh * 1.8, up))
        s.append(rect(bx + bw * 0.55, F + hh * 1.35, bx + bw * 0.9, F + hh * 1.6, "#C9DCE6"))
        s += [rect(bx + bw * 0.05, F + hh, bx + bw * 0.22, F + hh * 1.6, dark)]
    else:
        s.append(rect(bx + bw * 0.55, F + hh * 0.6, bx + bw, F + hh * 0.85, "#C9DCE6"))
    mx, my = bx + bw * 0.4, F + hh * (1.8 if L > 20 else 1)
    s.append(line([(mx, my), (mx, my + hh * 1.3)], dark, 2))
    s += flag(mx, my + hh * 1.3, max(0.9, min(6, hh * 0.9)), d["nation"], "navy", True)
    n = min(d["tanks"], 8)
    if n and not ship:
        room = L * 0.62
        for i in range(n):
            x = L * 0.30 + room * (i + 0.5) / n
            z = min(6, room / n * 0.8)
            s += [rect(x - z * 0.5, F * 0.98, x + z * 0.5, F + z * 0.16, nat["army"]), rect(x - z * 0.2, F + z * 0.16, x + z * 0.22, F + z * 0.32, nat["army"]), line([(x + z * 0.2, F + z * 0.24), (x + z * 0.62, F + z * 0.26)], INK, 2)]
    elif d["troops"] and not ship:
        for i in range(min(16, d["troops"])):
            s.append(oval(L * 0.28 + i * L * 0.62 / 16, F + 0.10, 0.13, 0.15, "#5E6B3A"))
    k = min(5, d["cannon"])
    for i in range(k):
        x = L * (0.30 + 0.58 * i / max(1, k - 1)) if ship else bx + bw + 0.6 + i * 2.4
        s += [rect(x - 0.8, F, x + 0.8, F + 1.0, dark), line([(x, F + 0.9), (x + 2.2, F + 2.1)], dark, 3)]
    if d["rockets"]:
        for i in range(min(14, 3 + d["rockets"] // 40)):
            x = L * 0.30 + i * L * 0.60 / 14
            s += [("thick", [(x, F + 0.1), (x + L * 0.025, F + 1.3)], "#B5472F", 0.28)]
    w = W / 2
    t.append(poly([(0, -w), (L * 0.88, -w), (L, -w * (0.75 if not doors else 0.15)), (L, w * (0.75 if not doors else 0.15)), (L * 0.88, w), (0, w)], hullc))
    t.append(rect(L * 0.24, -w * 0.80, L * (0.98 if not doors else 0.88), w * 0.80, nat["deck"] if ship else "#B9AF97"))
    t.append(rect(bx, -w * 0.7, bx + bw, w * 0.7, up))
    lanes = max(1, int(W * 0.8 / 3.6))
    z = 6.2 if d["tankt"] > 20 else 4.8
    per = math.ceil(d["tanks"] / lanes) if d["tanks"] else 0
    gap = min(z * 1.15, L * 0.64 / per) if per else 0
    for i in range(d["tanks"]):
        x, y = L * 0.90 - z - (i // lanes) * gap, (i % lanes - (lanes - 1) / 2) * 3.6
        q = min(z, gap * 0.9)
        t += [rect(x, y - 1.4, x + q, y + 1.4, "#22231F"), rect(x + q * 0.04, y - 0.95, x + q * 0.96, y + 0.95, nat["army"]), oval(x + q * 0.5, y, 0.85, 0.85, tint(nat["army"], 1.18)), line([(x + q * 0.6, y), (x + q * 1.02, y)], INK, 2)]
    if d["troops"] and not d["tanks"]:
        rows = max(2, int(W * 0.7 / 0.7))
        for i in range(min(d["troops"], 60)):
            t.append(oval(L * 0.28 + (i // rows) * 0.75, (i % rows - (rows - 1) / 2) * 0.7, 0.2, 0.2, "#5E6B3A"))
    for i in range(k):
        x = L * (0.30 + 0.58 * i / max(1, k - 1)) if ship else bx + bw + 0.6 + i * 2.4
        for sg in (-1, 1):
            t.append(oval(x, sg * w * 0.86, 0.9, 0.9, dark))
    if d["rockets"]:
        for i in range(min(14, 3 + d["rockets"] // 40)):
            x = L * 0.30 + i * L * 0.60 / 14
            t += [rect(x, -w * 0.7, x + L * 0.022, w * 0.7, "#B5472F")]
    return [("Side", s, True), ("From above", t, False)]
