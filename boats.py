"""Small boats: torpedo boats, gunboats, launches and the like, from 5 to 60 m long. Rules of thumb tuned against 1900s to 1950s types.

They aren't little warships. You choose the engines and see how fast she goes, and with enough power she climbs out of the water and skims over it.
"""
import math

import munitions as ammo
import parts as kit
from ballistics import beaten, mage_time
from nations import NATIONS, flag
from rockets import DARK, INK, STEEL, tint, weeks
from ship_draw import BOTTOM, half_beam, line, oval, poly, rect
from ship_model import fire_rate, gun_weight, penetration, shell_weight

SKIM, ROUND, STEP, FOIL = "Flat and wide (skims over the water)", "Round (good in rough seas)", "Stepped (fastest, rough ride)", "Hydrofoil (lifts right out of the water)"
HULLS = {SKIM: (0.40, 1.0, 1.0, 1.0), ROUND: (0.46, 1.25, 0.86, 1.25), STEP: (0.39, 0.84, 1.06, 0.85), FOIL: (0.40, 0.75, 1.1, 0.8)}  # fullness, push to skim, push to plough, seas
WOODS = {"Wood": (1.0, 1.0, 1.0), "Steel": (1.40, 0.9, 1.7), "Light alloy": (0.82, 1.9, 1.25), "Welded alloy steel": (1.12, 1.35, 1.9)}  # weight, work, toughness
PETROL, DIESEL, STEAM, GAS = "Petrol", "Diesel", "Steam", "Gas turbine"
ENGINES = {PETROL: (1.25, 0.24, "Light and strong, but the fumes can explode."), DIESEL: (2.5, 0.18, "Heavy, but safe, and it goes a long way on its fuel."), STEAM: (7.5, 0.62, "Old and heavy. Only worth it on the longest boats."), GAS: (0.65, 0.36, "Tiny for its power, and very thirsty.")}  # kg for each hp, kg of fuel for each hp each hour
LAUNCH = ["Tubes on deck", "Racks that roll them over the side", "Slides at the stern"]
DEFAULT = dict(kind="Small boat", name="New boat", nation="Union", length=22, beam=6, high=2.9, hull=SKIM, built="Wood",
    engine=PETROL, engines=3, hp=1200, fuel=6, guns=0, gun=4, barrel=50, cannon=1, mgs=4, shell=ammo.STD_SHELL, shell2=ammo.NONE, bullets=ammo.BALL,
    tubes=2, launch=LAUNCH[0], torp=ammo.STD_TORP, charges=4, mines=0, rockets=0, missiles=0, armour=0, belt=0,
    seats=0, cargo=0, radio=True, radar=False, hydro=False, sweep=False, smoke=True, lights=True, quiet=False, bunks=True, doctor=False, m_guns=False, m_engine=False, m_armour=False, mages=8)
PRESETS = {
    "Motor torpedo boat": dict(DEFAULT),
    "Large torpedo boat": dict(DEFAULT, length=35, beam=5.4, high=3.3, hull=ROUND, engine=DIESEL, engines=3, hp=2000, fuel=14, cannon=3, mgs=2, tubes=2, charges=6),
    "Steam torpedo boat": dict(DEFAULT, length=46, beam=5.2, high=3.3, hull=ROUND, built="Steel", engine=STEAM, engines=1, hp=2600, fuel=20, cannon=2, mgs=2, tubes=3, charges=0, smoke=False),
    "Motor gunboat": dict(DEFAULT, length=27, beam=6.4, high=3.1, hp=1300, fuel=7, guns=2, gun=4, cannon=2, mgs=4, tubes=0, charges=2, armour=6),
    "River gunboat": dict(DEFAULT, length=25, beam=4.4, high=1.9, built="Steel", engines=2, hp=250, fuel=2, guns=1, gun=7.5, barrel=35, cannon=0, mgs=4, tubes=0, charges=0, armour=12, belt=7, smoke=False),
    "Submarine chaser": dict(DEFAULT, length=34, beam=5.8, high=3.3, hull=ROUND, engine=DIESEL, engines=2, hp=650, fuel=9, guns=1, gun=4, cannon=2, mgs=2, tubes=0, charges=24, hydro=True),
    "Motor minesweeper": dict(DEFAULT, length=36, beam=6.6, high=3.6, hull=ROUND, engine=DIESEL, engines=2, hp=450, fuel=10, guns=0, cannon=2, mgs=2, tubes=0, charges=4, sweep=True),
    "Patrol launch": dict(DEFAULT, length=14, beam=3.7, high=1.9, engines=2, hp=180, fuel=1.2, cannon=0, mgs=2, tubes=0, charges=4, smoke=False),
    "Assault boat": dict(DEFAULT, length=7.5, beam=2.3, high=1.0, engines=1, hp=110, fuel=0.15, cannon=0, mgs=1, tubes=0, charges=0, seats=8, radio=False, smoke=False, lights=False, bunks=False),
    "Rescue launch": dict(DEFAULT, length=19, beam=4.9, high=2.5, engines=3, hp=500, fuel=4, cannon=0, mgs=2, tubes=0, charges=0, seats=12, doctor=True, smoke=False),
    "Hydrofoil torpedo boat": dict(DEFAULT, length=20, beam=4.6, high=2.5, hull=FOIL, built="Light alloy", engines=2, hp=1400, fuel=4, cannon=1, mgs=0, tubes=2, charges=0),
    "Missile boat": dict(DEFAULT, length=27, beam=6.4, high=3.1, built="Light alloy", engine=DIESEL, engines=4, hp=1200, fuel=9, cannon=2, mgs=0, tubes=0, charges=0, missiles=2, radar=True),
}
TABS = {
    "Hull": [("length", "Length", 5, 60, 0.5, "m"), ("beam", "Width", 1.5, 10, 0.1, "m"), ("high", "Height, from keel to deck", 0.6, 6, 0.1, "m"), ("hull", "Shape underneath", list(HULLS)), ("built", "Built from", list(WOODS))],
    "Engines": [("engine", "Engine type", list(ENGINES)), ("engines", "How many engines", 1, 6, 1, ""), ("hp", "Power of each engine", 10, 8000, 10, "hp"), ("fuel", "Fuel", 0.05, 60, 0.05, "t")],
    "Guns": [("guns", "Deck guns", 0, 4, 1, ""), ("gun", "Deck gun calibre", 2.5, 12, 0.1, "cm"), ("barrel", "Barrel length, in calibres", 15, 70, 1, "cal"), ("cannon", "Light cannon", 0, 10, 1, ""), ("mgs", "Machine guns", 0, 12, 1, "")],
    "Torpedoes": [("tubes", "Torpedoes", 0, 8, 1, ""), ("launch", "How they're launched", LAUNCH), ("charges", "Depth charges", 0, 60, 1, ""), ("mines", "Sea mines to lay", 0, 40, 1, ""), ("rockets", "Rockets", 0, 64, 2, ""), ("missiles", "Guided missiles", 0, 8, 1, "")],
    "Ammo": [*ammo.SHELL_ROWS, ("torp", "Torpedo", ammo.TORPS), ammo.BULLET_ROW],
    "Armour": [("armour", "Round the bridge and guns", 0, 40, 1, "mm"), ("belt", "Along the sides", 0, 60, 1, "mm")],
    "Inside": [("seats", "Passengers or soldiers", 0, 80, 1, ""), ("cargo", "Supplies", 0, 60, 0.5, "t"), ("bunks", "Bunks and a small kitchen"), ("doctor", "Stretchers and medical kit")],
    "Tech": [("radio", "Long-range radio"), ("radar", "Radar"), ("hydro", "Hydrophones (hear U-boats)"), ("sweep", "Minesweeping gear"), ("smoke", "Smoke screen"), ("lights", "Searchlight"), ("quiet", "Quiet exhausts (for sneaking up at night)")],
}


def push(d, D, v):
    """The horsepower it takes to move a boat of D tonnes at v knots, and whether she's skimming."""
    _, skim, plough, _ = HULLS[d["hull"]]
    own = 2.43 * math.sqrt(d["length"])  # knots, where her own bow wave starts to hold her back
    low = D ** (2 / 3) * v**3 / 165 * (1 + 6 * max(0, v / own - 0.9) ** 2) * plough
    good = 0.0185 * 190 * (d["length"] / 6) ** 0.15
    high = D * (v / good) ** 2 * skim
    return min(low, high), high < low and v > own


def top_speed(d, D, hp):
    lo, hi = 0.5, 90.0
    for _ in range(24):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if push(d, D, mid)[0] <= hp else (lo, mid)
    return lo


@kit.install
def calc(d):
    fit, bad, warn = d["fit"], [], []
    L, B, H = d["length"], d["beam"], d["high"]
    full, _, _, seas = HULLS[d["hull"]]
    heavy, dear, tough = WOODS[d["built"]]
    D = L * B * H * 0.45 * full * 1.025  # the most she can weigh and still keep half her sides above the water
    fx, tp = ammo.shells(d), ammo.torpedo(d)
    n_eng = d["engines"]
    hp = n_eng * d["hp"] * (2 if d["m_engine"] else 1)
    each, burn, _ = ENGINES[d["engine"]]
    engine = n_eng * (d["hp"] * each * (1000 / max(20, d["hp"])) ** 0.22) / 1000
    if fit.mill:
        engine, burn = n_eng * fit.mill.t * 1.2, fit.mill.burn
    hull = 0.050 * L * B * H * (max(8, L) / 24) ** 0.35 * heavy * (1.12 if d["hull"] == FOIL else 1.0)
    crew = math.ceil(1 + n_eng * (4 if d["engine"] == STEAM else 0.7 if d["hp"] > 200 else 0.2) + d["guns"] * (3 if d["gun"] > 5 else 2.4) + d["cannon"] * 1.4 + d["mgs"] * 0.5 + d["tubes"] * 0.5 + d["charges"] / 12 + d["missiles"] * 0.5 + 2 * d["sweep"] + (d["radio"] > 0) + d["radar"] + d["hydro"] + (L > 15) * 2)
    gun = d["guns"] * gun_weight(d["gun"], 1) * 0.75 * (0.4 + 0.6 * d["barrel"] / 50) * fit.gun.weight if d["guns"] else 0
    shells = d["guns"] * (400 if d["gun"] < 5 else 120) * shell_weight(d["gun"]) * fx.weight * 1.7 / 1000
    small = 0.35 * d["cannon"] + 0.07 * d["mgs"]
    fish = d["tubes"] * (tp.kg / 1000 + {LAUNCH[0]: 0.8, LAUNCH[1]: 0.2, LAUNCH[2]: 0.35}[d["launch"]])
    other = 0.19 * d["charges"] + 1.0 * d["mines"] + 0.05 * d["rockets"] + 2.6 * d["missiles"]
    bridge = (4 + 0.25 * L) * d["armour"] * 7.85 / 1000 * fit.plate.weight + (d["guns"] * 3 + d["cannon"] * 1.2) * d["armour"] * 7.85 / 1000 * fit.plate.weight
    sides = 2 * 0.55 * L * 0.7 * H * d["belt"] * 7.85 / 1000 * fit.plate.weight
    tech = 0.15 * d["radio"] + 0.5 * d["radar"] + 0.5 * d["hydro"] + 2.5 * d["sweep"] + 0.3 * d["smoke"] + 0.08 * d["lights"] + 0.25 * d["quiet"] * n_eng + (0.06 * crew + 0.3) * d["bunks"] + 0.2 * d["doctor"]
    people = 0.12 * crew + 0.11 * d["seats"] + d["cargo"]
    parts = {"Hull and fittings": hull * 1.1, "Engines": engine, "Fuel": d["fuel"], "Armour": bridge + sides, "Guns and ammo": gun + shells + small, "Torpedoes and mines": fish + other, "Crew and cargo": people, "Tech": tech}
    total = sum(parts.values())
    T = total / (L * B * full * 1.025)  # she sinks in until she floats
    v = top_speed(d, total, hp)
    skims = push(d, total, v)[1]
    own = 2.43 * math.sqrt(L)
    cruise = min(v * 0.9, 20 if skims else own * 0.85)
    use = push(d, total, cruise)[0] / (2 if d["m_engine"] else 1) * burn + 1.5
    reach = d["fuel"] * 1000 / use * cruise * 1.852 * 0.9
    free = H - T
    waves = max(0.1, 0.064 * L * seas * min(1.3, max(0.1, free / (0.35 + 0.045 * L))) ** 0.5)

    # will she stay upright?
    top = H + 0.9
    lift = (hull * 1.1 * 0.55 * H + engine * 0.35 * H + d["fuel"] * 0.25 * H + (gun + small + bridge) * top + shells * 0.4 * H + sides * 0.6 * H + (fish + other) * (H + 0.4) + people * 0.7 * H + tech * (H + 0.6)) / max(0.1, total)
    steady = (0.6 * T + 0.032 * B * B / max(0.05, T * full) - lift) / B

    # is there room on deck?
    deck = L * B * 0.68
    taken = (4 + 0.10 * deck if L > 9 else 1.5) + d["guns"] * (2.5 + 0.9 * d["gun"]) + d["cannon"] * 3 + d["mgs"] * 0.7 + d["tubes"] * tp.long * (0.75 if d["launch"] != LAUNCH[2] else 0.5) + d["charges"] * 0.3 + d["mines"] * 0.8 + d["rockets"] * 0.15 + d["missiles"] * 6 + 5 * d["sweep"]
    inside = L * B * (0.55)
    need = (crew + d["seats"]) * (1.1 if d["bunks"] else 0.45) + d["cargo"] * 1.1 + (d["hp"] * n_eng) ** 0.5 * (0.25 if d["engine"] != STEAM else 0.9)

    if total > D:
        bad.append(f"Too heavy by {total - D:,.1f} tonnes, so waves would wash right over her. Take something off, or make her longer, wider or higher.")
    elif total < 0.3 * D and L > 9:
        warn.append("She's nearly empty for her size. A smaller hull would be cheaper.")
    if steady < 0.05:
        bad.append("Top-heavy: she would roll over. Make her wider, or take guns and armour off.")
    elif steady < 0.10:
        warn.append("Tender: she leans a long way in fast turns.")
    if taken > deck:
        bad.append("It doesn't all fit on her deck. Carry fewer weapons, or make her longer or wider.")
    if need > inside:
        bad.append("Not enough room below for the crew, passengers and engines. Make her bigger, or carry fewer.")
    if d["tubes"] and tp.long > 0.45 * L:
        bad.append(f"The torpedoes are too long for her ({tp.long:.1f} m). Make her at least {tp.long / 0.45:.0f} m long, or load shorter ones.")
    if d["tubes"]:
        if not tp.ok:
            bad.append(f"The torpedo “{tp.name}” doesn't work yet. Open it and fix it, or load another.")
        if d["launch"] == LAUNCH[1] and v > 38:
            warn.append("She has to slow down to roll torpedoes over the side.")
        if d["launch"] == LAUNCH[2]:
            warn.append("Torpedoes that slide off the stern chase her, so she must turn away fast.")
    if d["guns"]:
        ammo.shell_faults(d, bad)
        kick = shell_weight(d["gun"]) * d["guns"] / total
        if kick > 1.1:
            bad.append("Firing those guns would shake her apart. Use smaller ones, or a heavier boat.")
        elif kick > 0.45:
            warn.append("The guns kick hard for such a light boat, so they shoot less straight.")
    if L / B > 10:
        bad.append("Far too narrow for her length. Make her wider.")
    elif L / B < 2.3:
        warn.append("Short and fat, so she slams into every wave.")
    if d["hull"] in (SKIM, STEP) and not skims:
        warn.append(f"Not enough power to skim, so she ploughs through the water. About {push(d, total, own * 1.75)[0]:,.0f} hp would lift her.")
    if d["hull"] == FOIL:
        if not skims or v < 24:
            bad.append(f"Too slow to lift off on her foils. She needs about {push(d, total, max(24, own * 1.9))[0]:,.0f} hp, or less weight.")
        if total > 120:
            bad.append("Too heavy for foils. Keep her under 120 tonnes.")
    if d["engine"] == PETROL and d["fuel"] > 2 and not fit.mill:
        warn.append("Petrol fumes: one hit in the tanks could blow her apart. Diesel is safer.")
    if d["engine"] == STEAM and L < 20:
        bad.append("Too small for a boiler. Use petrol or diesel engines.")
    if d["charges"] and not d["hydro"] and d["charges"] >= 8:
        warn.append("Depth charges but no hydrophones: she can't hear what to drop them on.")
    if d["charges"] and v < 10:
        warn.append("Too slow to get clear of her own depth charges.")
    if d["missiles"] and not d["radar"]:
        warn.append("Missiles but no radar, so she can't guide them.")
    if d["sweep"] and v > 30:
        warn.append("She'll have to go slowly while she sweeps for mines.")
    if reach > 1500 and not d["bunks"] and L > 15:
        warn.append("Nowhere to sleep or eat on a long trip.")
    if d["sweep"] and d["built"] in ("Steel", "Welded alloy steel"):
        warn.append("A steel hull sets off magnetic mines. Wood or light alloy is safer.")

    far = min(18, 6 + 0.9 * d["gun"]) * fx.reach * fit.gun.reach if d["guns"] else 0
    pen = beaten(penetration(d["gun"], 1) * fx.pen * fit.gun.pen * (d["barrel"] / 45) ** 0.55 * (2**0.7 if d["m_guns"] else 1)) if d["guns"] else 0
    kind = ("Missile boat" if d["missiles"] else "Motor minesweeper" if d["sweep"] else "Hydrofoil torpedo boat" if d["hull"] == FOIL and d["tubes"] else "Steam torpedo boat" if d["tubes"] and d["engine"] == STEAM else ("Large torpedo boat" if total >= 75 else "Motor torpedo boat") if d["tubes"]
            else "Submarine chaser" if d["charges"] >= 10 else "Small minelayer" if d["mines"] >= 4 else "Rescue launch" if d["doctor"] else "River gunboat" if d["guns"] and T < 1.1 and d["belt"] else "Motor gunboat" if d["guns"] or d["cannon"] >= 3 or d["rockets"] >= 12
            else "Assault boat" if d["seats"] >= 6 else "Supply boat" if d["cargo"] >= 2 else "Patrol launch" if d["mgs"] or d["cannon"] else "Motor boat")
    fire = d["guns"] * shell_weight(d["gun"]) * fire_rate(d["gun"]) * ammo.score(fx) * fit.gun.fire if d["guns"] else 0
    power = (min(1.3, v / 40) * 7 + min(18, fire * 0.09) + d["cannon"] * 1.1 + d["mgs"] * 0.4 * ammo.BULLETS[d["bullets"]] + min(8, d["tubes"]) ** 0.8 * 2.6 * min(2.5, tp.use) + min(5, d["charges"] * 0.12 * (1 if d["hydro"] else 0.4)) + d["mines"] * 0.12 + d["rockets"] * 0.1 + d["missiles"] * 5
             + min(4, (d["armour"] + d["belt"]) * fit.plate.strong * 0.1) + min(3, waves * 0.8) + 1.5 * d["sweep"])
    power *= 0.6 + 0.02 * d["radio"] + 0.03 * d["smoke"] + 0.10 * d["radar"] + 0.03 * d["hydro"] + 0.04 * d["quiet"] + 0.01 * d["lights"]
    power *= 3 ** ((d["m_engine"] + d["m_guns"] + d["m_armour"]) / 3)
    hours = (gun + small + fish) * 2000 * d["m_guns"] + engine * 2600 * d["m_engine"] + (bridge + sides + hull * 0.4) * 900 * d["m_armour"]
    left = D - total
    hints = {"Hull": f"She weighs {total:,.1f} tonnes loaded and sits {T:.1f} m deep." + (f" She could carry {left:,.1f} tonnes more, but every tonne slows her down." if left > 0 else ""),
             "Engines": f"{hp:,.0f} hp moves her at {v:.0f} knots. " + ("She skims over the water." if skims else f"She ploughs through the water, which holds her back above {own:.0f} knots.") + ("" if fit.mill else " " + d["engine"] + ": " + ENGINES[d["engine"]][2][0].lower() + ENGINES[d["engine"]][2][1:]),
             "Guns": f"Her weapons, cabin and gear use {min(999, taken / deck * 100):.0f}% of the deck.", "Torpedoes": tp.note if d["tubes"] else f"Her weapons, cabin and gear use {min(999, taken / deck * 100):.0f}% of the deck.",
             "Ammo": ammo.shell_note(fx) if d["guns"] else "No deck guns to load.", "Armour": "Most small boats have none. Speed protects them better, and armour only stops bullets and splinters.",
             "Inside": f"She needs a crew of {crew}."}
    return dict(ok=not bad, bad=bad, warn=warn, parts=parts, capacity=D, total=total, spare=left, type=kind, hp=hp, knots=v, reach=reach, draught=T, freeboard=free, waves=waves, steady=steady, crew=crew, cannons=d["guns"], far=far, pen=pen, skims=skims, tough=tough,
        power=power, hours=hours, years=mage_time(hours, d["mages"]), months=0.7 + total**0.5 / 6, hints=hints,
        cost=1.0 + hull * 1.1 * dear + engine * 6 * (1.3 if d["engine"] == GAS else 0.35 if d["engine"] == STEAM else 1) + (bridge + sides) * 1.8 + (gun + small) * 7 + shells * 2 + d["tubes"] * 2.2 + d["charges"] * 0.12 + d["mines"] * 0.5 + d["rockets"] * 0.1 + d["missiles"] * 9 + tech * 2.5 + 6 * d["radar"] + 3 * d["hydro"])


def stats(d, r, money, imbue):
    arms = [f"{d['guns']} × {d['gun']:g} cm"] * bool(d["guns"]) + [f"{d['cannon']} cannon"] * bool(d["cannon"]) + [f"{d['mgs']} MGs"] * bool(d["mgs"])
    return [("Weight, loaded", f"{r['total']:,.1f} t"), ("Crew", f"{r['crew']}" + (f" + {d['seats']}" if d["seats"] else "")), ("Top speed", f"{r['knots']:.0f} knots"), ("Range", f"{r['reach']:,.0f} km"),
            ("Guns", ", ".join(arms[:2]) or "None"), ("Torpedoes", f"{d['tubes']}" if d["tubes"] else "None"), ("Depth in water", f"{r['draught']:.1f} m"), ("Safe in waves up to", f"{r['waves']:.1f} m"),
            ("Armour beaten at 1 km", f"{r['pen']:.0f} mm" if r["pen"] else "None"), ("Build time and cost", f"{weeks(r) if r['months'] < 12 else str(round(r['months'])) + ' months'}, {money(r['cost'])}"), ("Imbuing time", imbue(r)), ("Combat rating", f"{r['power']:.0f}")]


def card(d, r):
    also = [f"{d[k]} {word}" for k, word in (("charges", "depth charges"), ("mines", "sea mines"), ("rockets", "rockets"), ("missiles", "guided missiles"), ("seats", "passengers")) if d[k]] + [f"{d['cargo']:g} t of supplies"] * bool(d["cargo"])
    return [f"**Hull:** {d['built'].lower()}, {d['hull'].split(' (')[0].lower()}  ", f"**Engines:** {d['engines']} × {d['engine'].lower()}, {r['hp']:,.0f} hp in all  ", f"**Guns:** " + (f"{d['guns']} × {d['gun']:g} cm, " if d["guns"] else "") + f"{d['cannon']} light cannon, {d['mgs']} machine guns  "] + (
        [f"**Also carries:** {', '.join(also)}  "] if also else []) + ([f"**Armour:** bridge {d['armour']} mm, sides {d['belt']} mm  "] if d["armour"] or d["belt"] else []) + ammo.loaded(d, *(["shell", "shell2"] if d["guns"] else []), *(["torp"] if d["tubes"] else []))


# --- drawing -----------------------------------------------------------------------------------------------------
def layout(d):
    """Where things stand along the boat, from 0 at the stern to her length at the bow."""
    L = d["length"]
    guns = [L * x for x in (0.78, 0.17, 0.66, 0.29)][:d["guns"]]
    spots = [L * x for x in (0.13, 0.78, 0.30, 0.67, 0.22, 0.38, 0.72, 0.26, 0.62, 0.34)]
    cannon = [x for x in spots if all(abs(x - g) > L * 0.07 for g in guns)][:d["cannon"]]
    return guns, (cannon + spots)[:d["cannon"]], (L * 0.42, L * 0.60)


def views(d, r):
    nat = NATIONS[d["nation"]]
    hullc, up, dark = nat["hull"], nat["upper"], nat["dark"]
    deckc = nat["deck"] if d["built"] == "Wood" else tint(up, 0.86)
    L, B, H, T = d["length"], d["beam"], d["high"], min(r["draught"], d["high"] * 0.95)
    F = max(0.1, H - T)
    k = min(1.0, max(0.35, L / 20))  # size of the fittings
    guns, cannon, (c0, c1) = layout(d)
    tp = ammo.torpedo(d)
    small = L < 10
    flat = lambda x: F * (1 + 0.22 * max(0, x / L - 0.55) ** 1.5 * 3)  # the deck rises to the bow
    s, t = [], []

    # from the side
    if d["hull"] == FOIL:
        for x in (L * 0.16, L * 0.70):
            s += [line([(x, -T * 0.5), (x - 0.2, -T - 1.3 * k)], STEEL, 4), line([(x - 0.8 * k, -T - 1.3 * k), (x + 0.6 * k, -T - 1.3 * k)], STEEL, 4)]
    s.append(poly([(L * 0.02, -T * 0.9), (L * 0.55, -T), (L * 0.80, -T * 0.72), (L * 0.95, 0), (0, 0)], BOTTOM))
    s.append(line([(L * 0.05, -T * 0.9), (L * 0.01, -T - 0.25 * k)], DARK, 2))
    s.append(oval(-0.12 * k, -T * 0.95, 0.07 * k, 0.30 * k, "#B08A3C"))
    bow = [(x, flat(x)) for x in (L * 0.55, L * 0.7, L * 0.85, L * 0.95, L)]
    s.append(poly([(0, 0), (0, F), *bow, (L * 0.95, 0)], hullc))
    s.append(line([(0, F * 0.45), (L * 0.6, F * 0.42), (L * 0.975, F * 0.95)], tint(hullc, 0.7), 1))
    if d["belt"]:
        s.append(rect(L * 0.20, 0.05 * F, L * 0.75, F * 0.85, tint(hullc, 0.8)))
    if not small:
        for i in range(int(L / 4)):
            s.append(oval(L * 0.50 + i * L * 0.34 / max(1, int(L / 4)), F * 0.68, 0.12 * k, 0.12 * k, "#14181B", "#14181B"))
    cab = (1.15 if L < 16 else 1.5) * k
    if not small:
        s += [poly([(c0 - L * 0.10, F), (c0 - L * 0.10, F + cab * 0.55), (c1 + L * 0.05, F + cab * 0.55), (c1 + L * 0.09, F)], up), poly([(c0, F + cab * 0.55), (c0, F + cab * 1.25), (c1 - L * 0.05, F + cab * 1.25), (c1, F + cab * 0.55)], up if not d["armour"] else tint(up, 0.8)),
              poly([(c1 - L * 0.045, F + cab * 1.2), (c1 - L * 0.10, F + cab * 1.2), (c1 - L * 0.10, F + cab * 0.8), (c1 - L * 0.016, F + cab * 0.8)], "#C9DCE6")]
    else:
        s += [poly([(L * 0.55, F), (L * 0.55, F + 0.55), (L * 0.60, F + 0.55), (L * 0.66, F)], "#C9DCE6"), rect(L * 0.44, F, L * 0.53, F + 0.3, up)]
    if d["engine"] == STEAM and not r["fit"].mill:
        for i in range(1 + (d["hp"] * d["engines"] > 2000)):
            s.append(poly([(L * (0.37 - 0.07 * i), F), (L * (0.37 - 0.07 * i), F + cab * 1.9), (L * (0.37 - 0.07 * i) + 0.9 * k, F + cab * 1.9), (L * (0.37 - 0.07 * i) + 0.9 * k, F)], dark))
    mx, mh = (c0 + L * 0.03, F + cab * 1.25) if not small else (L * 0.06, F)
    tall = max(1.1, 2.6 * k)
    s.append(line([(mx, mh), (mx - 0.1, mh + tall)], dark, 3))
    if d["radio"]:
        s.append(line([(mx - 0.1, mh + tall), (L * 0.97, flat(L) * 1.05)], dark, 1))
    if d["radar"]:
        s.append(oval(mx + 0.1, mh + tall * 0.72, 0.75 * k, 0.26 * k, "#E8E4D8"))
    if d["lights"]:
        s.append(oval(c1 - L * 0.06, F + cab * 1.25 + 0.22 * k, 0.24 * k, 0.24 * k, "#F2D98A"))
    s += flag(mx - 0.1, mh + tall, max(0.5, 0.95 * k), d["nation"], "navy", True)
    for i in range(min(2, (d["tubes"] + 1) // 2) if d["launch"] != LAUNCH[2] else 0):
        x = L * (0.44 - 0.27 * i) if d["tubes"] > 2 else L * 0.40
        long, thick = tp.long, max(0.16, tp.dia / 200) * (1.35 if d["launch"] == LAUNCH[0] else 1)
        tilt = 0.05 * long
        a = x - long * 0.35
        s.append(poly([(a, F + 0.25), (a + long, F + 0.25 + tilt), (a + long, F + 0.25 + tilt + 2 * thick), (a, F + 0.25 + 2 * thick)], STEEL if d["launch"] == LAUNCH[0] else "#4E5A50"))
        if d["launch"] == LAUNCH[1]:
            s.append(oval(a + long, F + 0.25 + tilt + thick, thick * 1.3, thick, "#B5472F"))
    if d["tubes"] and d["launch"] == LAUNCH[2]:
        s.append(poly([(-0.3, F * 0.7), (tp.long * 0.9, F + 0.35), (tp.long * 0.9, F + 0.85), (-0.3, F * 0.7 + 0.5)], "#4E5A50"))
    for i in range(d["missiles"] and min(2, (d["missiles"] + 1) // 2)):
        x = L * (0.20 - 0.14 * i) + 0.5
        s.append(poly([(x - 1.6, F + 0.2), (x + 2.2, F + 1.1), (x + 1.9, F + 2.1), (x - 1.9, F + 1.2)], tint(up, 0.9)))
    for x in guns:
        z, back = 0.22 * d["gun"] ** 0.75 * 0.9, -1 if x < L * 0.5 else 1
        y = flat(x)
        s += [rect(x - z * 0.5, y, x + z * 0.5, y + z * 0.9, dark), line([(x, y + z * 0.9), (x + back * (d["gun"] * d["barrel"] / 100 + 0.2), y + z * 1.25)], INK, 3 if d["gun"] < 6 else 5)]
        if d["armour"]:
            s.append(poly([(x - back * z * 0.5, y + z * 0.4), (x + back * z * 0.6, y + z * 0.4), (x + back * z * 0.45, y + z * 1.7), (x - back * z * 0.4, y + z * 1.7)], tint(up, 0.85)))
    for x in cannon:
        y, back = flat(x), -1 if x < L * 0.5 else 1
        s += [poly([(x - 0.35, y), (x + 0.35, y), (x + 0.15, y + 0.8), (x - 0.15, y + 0.8)], dark), line([(x - back * 0.3, y + 0.75), (x + back * 1.5, y + 1.35)], INK, 2)]
    for i in range(min(4, (d["mgs"] + 1) // 2)):
        x = (c0 - L * 0.05 + i * L * 0.05) if not small else L * 0.74
        y = F + (cab * 0.55 if not small else 0.1)
        s += [line([(x, y), (x, y + 0.55)], dark, 2), line([(x - 0.25, y + 0.5), (x + 0.85, y + 0.75)], INK, 2)]
    for i in range(min(10, (d["charges"] + 1) // 2)):
        s.append(oval(0.35 + i * 0.5 * k, F + 0.24 * k, 0.22 * k, 0.22 * k, "#35444F"))
    for i in range(min(8, (d["mines"] + 1) // 2)):
        s.append(oval(0.6 + i * 1.0, F + 0.45, 0.42, 0.42, "#22231F"))
    if d["rockets"]:
        for i in range(3):
            s.append(line([(L * 0.69, flat(L * 0.69) + 0.3 + i * 0.22), (L * 0.69 + 1.5 * k, flat(L * 0.69) + 0.85 + i * 0.22)], "#B5472F", 3))
    if d["sweep"]:
        s += [oval(L * 0.10, F + 0.55, 0.55, 0.55, STEEL), line([(L * 0.03, F), (-0.6, F + 1.8)], dark, 3)]
    for i in range(min(10, d["seats"])):
        if small:
            s.append(oval(L * 0.10 + i * L * 0.34 / 10, F + 0.16, 0.14, 0.16, "#5E6B3A"))

    # from above
    w, blunt = B / 2, 0.1
    us = [i / 40 for i in range(41)]
    edge = [(u * L, half_beam(u, w, blunt) if u > 0.25 else w * (0.90 + 0.4 * u)) for u in us]
    t.append(poly(edge + [(x, -y) for x, y in reversed(edge)], hullc))
    inner = [(0.15 + x * (1 - 0.25 / L), y * 0.90) for x, y in edge]
    t.append(poly(inner + [(x, -y) for x, y in reversed(inner)], deckc))
    if not small:
        t += [poly([(c0 - L * 0.10, -w * 0.50), (c1 + L * 0.05, -w * 0.50), (c1 + L * 0.09, 0), (c1 + L * 0.05, w * 0.50), (c0 - L * 0.10, w * 0.50)], up), rect(c0, -w * 0.38, c1 - L * 0.05, w * 0.38, tint(up, 1.08)), poly([(c1 - L * 0.05, -w * 0.38), (c1, -w * 0.30), (c1, w * 0.30), (c1 - L * 0.05, w * 0.38)], "#C9DCE6")]
    else:
        t += [rect(L * 0.08, -w * 0.72, L * 0.54, w * 0.72, "#8A7B5C"), rect(L * 0.56, -w * 0.62, L * 0.60, w * 0.62, "#C9DCE6")]
        for i in range(min(12, d["seats"])):
            t.append(oval(L * 0.13 + (i // 2) * L * 0.07, (i % 2 - 0.5) * w * 0.9, 0.2, 0.2, "#5E6B3A"))
    if d["engine"] == STEAM and not r["fit"].mill:
        for i in range(1 + (d["hp"] * d["engines"] > 2000)):
            t.append(oval(L * (0.37 - 0.07 * i) + 0.45 * k, 0, 0.5 * k, 0.5 * k, dark))
    for i in range(d["tubes"]):
        if d["launch"] == LAUNCH[2]:
            y = (i - (d["tubes"] - 1) / 2) * 0.75
            t.append(rect(-0.3, y - tp.dia / 200, tp.long * 0.9, y + tp.dia / 200, "#4E5A50"))
            continue
        sg, row = (1 if i % 2 else -1), i // 2
        x = (L * (0.44 - 0.27 * row) if d["tubes"] > 2 else L * 0.40) - tp.long * 0.35
        th, out_ = max(0.16, tp.dia / 200) * (1.3 if d["launch"] == LAUNCH[0] else 1), (0.10 * tp.long if d["launch"] == LAUNCH[0] else 0)
        y = sg * w * 0.66
        t.append(poly([(x, y - th), (x + tp.long, y - th + sg * out_), (x + tp.long, y + th + sg * out_), (x, y + th)], STEEL if d["launch"] == LAUNCH[0] else "#4E5A50"))
    for i in range(d["missiles"]):
        sg, x = (1 if i % 2 else -1), L * (0.20 - 0.14 * (i // 2 % 2)) + 0.5
        t.append(rect(x - 1.8, sg * w * 0.55 - 0.6, x + 2.2, sg * w * 0.55 + 0.6, tint(up, 0.9)))
    for x in guns:
        z, back = 0.22 * d["gun"] ** 0.75 * 0.9, -1 if x < L * 0.5 else 1
        t += [oval(x, 0, z * 0.95, z * 0.95, dark), line([(x, 0), (x + back * (d["gun"] * d["barrel"] / 100 + 0.3), 0)], INK, 3 if d["gun"] < 6 else 5)]
    for x in cannon:
        back = -1 if x < L * 0.5 else 1
        t += [oval(x, 0, 0.55, 0.55, dark), line([(x, 0), (x + back * 1.7, 0)], INK, 2)]
    for i in range(min(8, d["mgs"])):
        sg, x = (1 if i % 2 else -1), (c0 - L * 0.05 + (i // 2) * L * 0.05 if not small else L * 0.74)
        y = sg * w * (0.40 if not small else 0.25 * (d["mgs"] > 1))
        t += [oval(x, y, 0.25, 0.25, dark), line([(x, y), (x + 0.9, y + sg * 0.2)], INK, 2)]
    for i in range(min(40, d["charges"])):
        t.append(oval(0.5 * k + (i // 2 % 10) * 0.5 * k, (1 if i % 2 else -1) * (w * 0.72 - (i // 20) * 0.5 * k), 0.2 * k, 0.28 * k, "#35444F"))
    for i in range(min(32, d["mines"])):
        t.append(oval(0.7 + (i // 2 % 8) * 1.0, (1 if i % 2 else -1) * (w * 0.60 - (i // 16) * 0.95), 0.42, 0.42, "#22231F"))
    if d["rockets"]:
        for sg in (-1, 1):
            t.append(rect(L * 0.69, sg * w * 0.45 - 0.35 * k, L * 0.69 + 1.5 * k, sg * w * 0.45 + 0.35 * k, "#B5472F"))
    if d["sweep"]:
        t.append(rect(L * 0.07, -w * 0.45, L * 0.13, w * 0.45, STEEL))
    return [("Side", s, True), ("From above", t, False)]
