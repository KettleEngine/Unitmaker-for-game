"""Forts on land and on the coast: pillboxes, artillery forts, coastal batteries, sea forts. Rules of thumb tuned against real ones of 1860 to 1945.

What limits a fort is room, not weight, so its "capacity" is the floor space inside, in square metres.
"""
import math

import munitions as ammo
import parts as kit
import turrets
from ballistics import blast, mage_time, punch, shot_range, speed
from fort_draw import views  # noqa: F401 (kinds.py takes it from here)
from ship_model import fire_rate, gun_weight, penetration

LAND_FORT, COAST_FORT = FORTS = ("Fort", "Coastal fort")
MATERIALS = {  # steel as strong as 1 m of it (mm), tonnes a cubic metre, price of a tonne
    "Earth and logs": (14, 1.7, 0.008), "Brick": (35, 1.9, 0.02), "Stone": (45, 2.5, 0.03), "Concrete": (75, 2.35, 0.035), "Reinforced concrete": (110, 2.5, 0.05)}
LOGS, BRICK, STONE, CONCRETE, STRONG = MATERIALS
OPEN, CASEMATE, TURRET, SINKS = "Open pits", "Casemates (behind a slit in the wall)", "Armoured turrets", "Disappearing guns (sink to reload)"
MOUNTS = {  # how wide they aim, room inside, rate of fire, how often they get hit
    OPEN: (150, 0.25, 1.0, 1.0), CASEMATE: (60, 1.0, 0.85, 1.0), TURRET: (360, 1.25, 1.0, 1.0), SINKS: (130, 1.2, 0.55, 0.6)}
ONE, ROW, RING, STAR, SPREAD = "One building", "In a row", "In a ring", "Star walls (old style)", "Scattered bunkers"
PLANS = {  # share of the plot that's built on, share of the guns that can aim at one target, how well it takes a beating, share it gets hit
    ONE: (1.0, 1.0, 1.0, 1.0), ROW: (0.5, 1.0, 1.1, 0.85), RING: (0.45, 0.6, 1.2, 0.85), STAR: (0.55, 0.5, 1.05, 1.0), SPREAD: (0.22, 0.8, 1.35, 0.6)}
TOWN, HILL, ROCK = "In a town", "Hilltop", "Mountainside (tunnels in the rock)"
LAND_SITES = {"Open ground": 3, "River bank": 4, TOWN: 8, HILL: 45, ROCK: 130}  # metres above what it looks out over
BEACH, CLIFF, HARBOUR, ISLAND, LEGS = "Beach", "Cliff top", "Harbour mouth", "Small island", "In the sea, on legs"
SEA_SITES = {BEACH: 4, CLIFF: 45, HARBOUR: 8, ISLAND: 12, LEGS: 18}
SITES = {**LAND_SITES, **SEA_SITES}
WET = ("River bank", BEACH, HARBOUR, ISLAND)
FLOOR = 3.2  # metres from one level to the next
ROOF_BOMBS = (50, 100, 250, 500, 1000, 2000, 3500, 5000, 7500, 10000)

BASE = dict({k: v for k, v in turrets.DEFAULTS.items() if k != "tarm"}, shell=ammo.STD_SHELL, shell2=ammo.NONE, secshell=ammo.STD_SHELL, bullets=ammo.BALL, nation="Union", plan=ONE, long=14, wide=10, up=1, down=0, tunnel=0,
    wall=STRONG, thick=1.5, roof=1.5, earth=0, doors=True, double=False, gun=7.5, barrel=35, per=1, mounts=0, mount=CASEMATE, dome=150, sec=0, seccal=7.5, aa=0, rounds=100, pose=10,
    mgs=2, mortars=0, flame=0, trench=0, wire=3, ditch=0, mines=0, teeth=False, garrison=10, days=14, hp=0, fuel=0, hospital=False, well=False, railway=False,
    radio=True, plot=False, radar=False, night=False, camo=False, gas=False, lifts=False, scope=False, m_guns=False, m_engine=False, m_armour=False, mages=4)
BASE["telev"], BASE["tshape"], BASE["tturn"] = 20, "Dome", turrets.ELECTRIC
LAND = dict(BASE, kind=LAND_FORT, name="New fort", site="Open ground")
COAST = dict(BASE, kind=COAST_FORT, name="New battery", site=CLIFF, torp=ammo.STD_TORP, lights=1, seamines=0, tubes=0, boom=False, hydro=False)
LAND_PRESETS = {
    "Pillbox": dict(LAND, long=9, wide=8, thick=1.0, roof=1.0, mgs=2, garrison=2, days=5, wire=3, camo=True, scope=True),
    "Bunker": dict(LAND, long=20, wide=15, thick=2, roof=2, down=1, gun=4.7, barrel=50, mounts=1, mgs=5, garrison=20, hp=20, fuel=3, teeth=True, wire=4, scope=True, gas=True),
    "Trench strongpoint": dict(LAND, site=HILL, plan=SPREAD, long=80, wide=45, wall=LOGS, thick=3, roof=2.5, earth=1, up=0, down=1, doors=False, mgs=10, mortars=4, trench=1200, wire=6, mines=300, garrison=140, days=10),
    "Artillery fort": dict(LAND, site=HILL, plan=ROW, long=120, wide=36, up=1, down=2, thick=2.5, roof=2.5, earth=2, gun=15, barrel=30, telev=40, per=1, mounts=4, mount=TURRET, dome=250, sec=4, seccal=7.5, aa=4, rounds=250, mgs=14, mortars=2, ditch=8, wire=6, teeth=True, mines=400,
                           garrison=160, days=60, hp=450, fuel=70, hospital=True, well=True, radio=True, plot=True, lifts=True, gas=True, scope=True),
    "Mountain fortress": dict(LAND, site=ROCK, plan=RING, long=160, wide=100, up=1, down=4, tunnel=1500, thick=3.5, roof=3.5, earth=4, gun=21, barrel=35, telev=45, per=2, mounts=4, mount=TURRET, dome=350, sec=10, seccal=7.5, aa=12, rounds=350, mgs=30, mortars=8, ditch=10, wire=8, mines=1500,
                              garrison=700, days=180, hp=1500, fuel=560, hospital=True, well=True, railway=True, plot=True, lifts=True, gas=True, scope=True, double=True),
    "Star fort (old)": dict(LAND, plan=STAR, long=150, wide=150, wall=BRICK, thick=5, roof=1, earth=4, up=1, down=1, gun=12, barrel=24, telev=30, mounts=10, mount=OPEN, rounds=100, mgs=6, ditch=18, wire=0, garrison=350, days=60, well=True, radio=False, tturn=turrets.HAND),
    "Flak tower": dict(LAND, site=TOWN, long=46, wide=42, up=6, thick=2.5, roof=3, gun=10.5, barrel=60, telev=80, per=2, mounts=4, mount=OPEN, aa=24, rounds=400, mgs=0, wire=0, garrison=60, days=20, hp=600, fuel=40, plot=True, lifts=True, hospital=True, gas=True),
    "Command bunker": dict(LAND, site=TOWN, long=32, wide=24, up=0, down=3, thick=3, roof=4, earth=3, double=True, mgs=2, wire=2, garrison=90, days=40, hp=160, fuel=20, plot=True, hospital=True, well=True, gas=True, camo=True),
}
COAST_PRESETS = {
    "Light battery": dict(COAST, site=HARBOUR, plan=ROW, long=52, wide=14, wall=CONCRETE, thick=1, roof=1, gun=7.5, barrel=45, telev=20, mounts=3, mount=OPEN, rounds=150, mgs=2, garrison=10, days=10, hp=70, fuel=5, lights=2, wire=2),
    "Medium battery": dict(COAST, plan=ROW, long=130, wide=26, thick=2, roof=2, down=1, gun=15, barrel=45, telev=30, mounts=4, mount=CASEMATE, aa=4, rounds=150, mgs=8, garrison=40, days=21, hp=180, fuel=25, lights=3, plot=True, wire=4, mines=200, scope=True),
    "Heavy fortress battery": dict(COAST, plan=RING, long=130, wide=85, up=1, down=2, tunnel=600, thick=3.5, roof=3.5, earth=2, gun=38, barrel=47, telev=45, per=2, mounts=2, mount=TURRET, dome=360, tshape="Angular", sec=6, seccal=15, aa=16, rounds=120, mgs=20, garrison=180, days=60,
                                   hp=2200, fuel=420, lights=6, plot=True, lifts=True, gas=True, hospital=True, well=True, railway=True, wire=6, mines=600, seamines=200, hydro=True, scope=True, trange=True),
    "Disappearing battery": dict(COAST, site=HARBOUR, plan=ROW, long=100, wide=28, down=1, wall=CONCRETE, thick=3, roof=2, earth=3, gun=25.4, barrel=35, telev=15, mounts=3, mount=SINKS, rounds=100, mgs=2, garrison=10, days=15, hp=150, fuel=12, lights=3, plot=True, lifts=True, camo=True),
    "Sea fort": dict(COAST, site=LEGS, plan=ONE, long=34, wide=18, up=2, thick=0.5, roof=0.5, gun=9.4, barrel=45, telev=75, mounts=2, mount=OPEN, aa=8, rounds=200, mgs=2, garrison=10, days=30, hp=120, fuel=18, lights=2, wire=0, plot=True),
    "Harbour defence": dict(COAST, site=HARBOUR, plan=SPREAD, long=100, wide=60, thick=1.5, roof=1.5, down=1, gun=10.5, barrel=45, telev=30, mounts=2, mount=CASEMATE, sec=4, seccal=5.7, aa=6, mgs=8, garrison=40, hp=260, fuel=30, lights=6, seamines=300, tubes=3, boom=True, hydro=True, plot=True),
    "Torpedo battery": dict(COAST, site=HARBOUR, long=36, wide=22, thick=2, roof=2, up=1, down=1, mgs=4, tubes=6, garrison=10, days=20, hp=80, fuel=8, lights=2, hydro=True, camo=True, wire=3),
    "Beach strongpoint": dict(COAST, site=BEACH, plan=SPREAD, long=90, wide=55, thick=2, roof=2, gun=8.8, barrel=56, telev=20, mounts=1, mount=CASEMATE, sec=2, seccal=5, mgs=12, mortars=4, flame=4, trench=500, wire=8, mines=2500, teeth=True, garrison=70, days=10, hp=50, fuel=3, lights=1),
    "Round tower (old)": dict(COAST, site=BEACH, long=14, wide=14, up=3, wall=BRICK, thick=2.5, roof=2, gun=12, barrel=20, telev=20, mounts=1, mount=OPEN, rounds=60, mgs=0, wire=0, lights=0, garrison=18, days=30, radio=False, tturn=turrets.HAND),
}


def tabs(coast):
    out = {
        "Site": [("site", "Where it stands", list(SEA_SITES if coast else LAND_SITES)), ("plan", "Layout", list(PLANS)), ("long", "Length of the plot", 4, 500, 1, "m"), ("wide", "Depth of the plot", 4, 300, 1, "m"), ("up", "Storeys above the ground", 0, 8, 1, ""),
                 ("down", "Levels under the ground", 0, 12, 1, ""), ("tunnel", "Extra tunnels", 0, 5000, 10, "m")],
        "Walls": [("wall", "Built from", list(MATERIALS)), ("thick", "Walls", 0.2, 12, 0.1, "m"), ("roof", "Roof", 0, 12, 0.1, "m"), ("earth", "Earth heaped on top", 0, 15, 0.5, "m"), ("dome", "Steel on the gun turrets", 0, 600, 5, "mm"), ("doors", "Armoured doors and shutters"), ("double", "Second roof on top (sets bombs off early)")],
        "Guns": [("gun", "Main gun calibre", 2, 60, 0.1, "cm"), ("barrel", "Barrel length, in calibres", 10, 80, 1, "cal"), ("telev", "Highest gun angle", 5, 85, 1, "°"), ("pose", "Gun angle in the picture", 0, 80, 1, "°"), ("mounts", "Gun positions", 0, 16, 1, ""), ("per", "Guns in each", 1, 4, 1, ""), ("mount", "How they stand", list(MOUNTS)),
                 ("rounds", "Shells for each gun", 20, 1000, 10, ""), ("sec", "Smaller guns", 0, 24, 1, ""), ("seccal", "Smaller gun calibre", 3, 17, 0.1, "cm"), ("aa", "Anti-aircraft guns", 0, 60, 1, "")],
        "Turrets": [r for r in turrets.rows("tarm", "telev") + turrets.EXTRAS],
        "Defences": [("mgs", "Machine guns", 0, 80, 1, ""), ("mortars", "Mortars", 0, 24, 1, ""), ("flame", "Flamethrowers", 0, 16, 1, ""), ("trench", "Trenches", 0, 5000, 50, "m"), ("wire", "Rows of barbed wire", 0, 12, 1, ""), ("ditch", "Width of the ditch", 0, 30, 1, "m"), ("mines", "Landmines", 0, 10000, 50, ""),
                     ("teeth", "Concrete teeth (stop tanks)")]}
    if coast:
        out["Coast"] = [("lights", "Searchlights", 0, 16, 1, ""), ("seamines", "Sea mines, set off from the shore", 0, 1000, 10, ""), ("tubes", "Torpedo tubes", 0, 16, 1, ""), ("torp", "Torpedo", ammo.TORPS), ("boom", "Boom and nets across the harbour"), ("hydro", "Hydrophones (hear U-boats)")]
    out["Garrison"] = [("garrison", "Soldiers, besides the gun crews", 0, 3000, 1, ""), ("days", "Food and water for", 2, 730, 1, "days"), ("hp", "Generators", 0, 8000, 10, "hp"), ("fuel", "Fuel", 0, 3000, 1, "t"), ("hospital", "Hospital"), ("well", "A well of its own (stores take less room)"), ("railway", "Small railway inside")]
    out["Ammo"] = [*ammo.SHELL_ROWS, ("secshell", "Shell for the smaller guns", ammo.SHELLS), ammo.BULLET_ROW]
    out["Tech"] = [("radio", "Telephones and radio"), ("plot", "Plotting room (guns aim together)"), ("scope", "Periscopes and armoured lookouts"), ("lifts", "Powered shell lifts"), ("gas", "Sealed, with filtered air (for NOD)"), ("camo", "Camouflage"), ("night", "Night vision"), ("radar", "Radar")]
    return out


LAND_TABS, COAST_TABS = tabs(False), tabs(True)


def hidden(d):
    """Controls that do nothing until something else is chosen."""
    out = set()
    if not d["mounts"]:
        out |= {"gun", "barrel", "telev", "pose", "per", "mount", "rounds", "shell", "shell2"}
    if d["mount"] != TURRET or not d["mounts"]:
        out |= {"dome", *(r[0] for r in LAND_TABS["Turrets"])}
    if not d["sec"]:
        out |= {"seccal", "secshell"}
    if not d.get("tubes"):
        out.add("torp")
    if not d["mgs"]:
        out.add("bullets")
    return out


def through_concrete(steel):
    """Metres of good concrete that a bomb goes through, if it beats this many mm of steel."""
    return 0.5 * math.sqrt(max(0.0, steel))


def bombs_kept_out(metres):
    """The heaviest ordinary bomb that a roof this thick stops, in kg."""
    return max((kg for kg in ROOF_BOMBS if through_concrete(4 * (kg / 50) ** 0.4) <= metres), default=0)


def shells_kept_out(mm):
    """The biggest naval shell that a wall this strong stops from 10 km, in cm."""
    best = 0
    for cal in range(4, 61):
        if penetration(cal, 10) <= mm:
            best = cal
    return best


def blocks(d):
    """(how many buildings, metres along each side of one)"""
    area = d["long"] * d["wide"] * PLANS[d["plan"]][0]
    n = {ONE: 1, STAR: 1, ROW: max(2, d["mounts"]), RING: max(4, d["mounts"]), SPREAD: max(4, d["mounts"] + 2)}[d["plan"]]
    return n, math.sqrt(area / n)


@kit.install
def calc(d):
    fit, coast = d["fit"], d["kind"] == COAST_FORT
    gun, side = fit.gun, fit.side
    bad, warn = [], []
    site, H = d["site"], SITES[d["site"]]
    strong, heavy, price = MATERIALS[d["wall"]]
    t, n_up, n_down = d["thick"], d["up"], d["down"]
    built, bears, tough, seen = PLANS[d["plan"]]
    k, s = blocks(d)
    rock = 5.0 if site == ROCK else 0.0

    # room inside, and what it's built from
    area = d["long"] * d["wide"] * built
    w = s if d["plan"] not in (ONE, STAR) else min(d["long"], d["wide"])
    ell = s if d["plan"] not in (ONE, STAR) else area / w
    across, along = w - 1.5 * t, ell - 1.5 * t  # the back wall is half as thick as the front
    inner = k * max(0, across) * max(0, along)
    deep = k * max(0, w - 1) * max(0, ell - 1) * 0.92
    capacity = inner * 0.9 * n_up + deep * n_down + 1.6 * d["tunnel"]
    skin = k * (w * ell - max(0, across) * max(0, along)) * n_up * FLOOR
    top = k * w * ell * d["roof"] * (1.25 if d["double"] else 1)
    lining = n_down * k * ((w + ell) * 2 * 0.5 * FLOOR + w * ell * 0.35) * (0.5 if rock else 1) + d["tunnel"] * 2.2
    slabs = k * w * ell * (0.8 + 0.25 * max(0, n_up - 1)) if n_up or n_down else 0
    walls = (skin + top + lining + slabs) * heavy
    steel = 0.0

    # guns
    guns, c = d["mounts"] * d["per"], d["gun"]
    arc, room, quick, dodge = MOUNTS[d["mount"]]
    fx = ammo.shells(d)
    fx2 = ammo.shells(d, "secshell", None)
    tube = gun_weight(c, d["per"]) * (0.4 + 0.6 * d["barrel"] / 45) * gun.weight if guns else 0
    tur = turrets.calc(d, tube * 2)
    armour = 0.0
    if guns and d["mount"] == TURRET:
        half = turret_half(d) * tur.size
        armour = d["mounts"] * (math.pi * half * half + 2 * math.pi * half * (1.5 + 0.06 * c) * tur.high) * d["dome"] / 1000 * 7.85 * tur.weight * fit.plate.weight
        tube *= 0.7 + 0.3 * tur.size**2 * tur.weight
    v = speed(d["barrel"], charge(d["barrel"])) * fx.speed
    far = shot_range(c, v, d["telev"]) * (0.6 + 0.4 * min(1, c / 38)) * fx.reach * gun.reach * (1.19 if d["m_guns"] else 1) if guns else 0
    vs = speed(40, 1.63)
    far2 = shot_range(d["seccal"], vs, 20) * fx2.reach * side.reach if d["sec"] else 0
    pen10 = penetration(c, 10) * (v / 760) ** 1.3 * fx.pen * gun.pen * (1.4 if d["m_guns"] else 1) if guns else 0
    pen = punch(c, v) * fx.pen * gun.pen * (1.4 if d["m_guns"] else 1) if guns else 0
    shell = 0.0159 * c**3 * fx.weight
    hurt = blast(0.0159 * c**3) * fx.blast if guns else 0
    rof = fire_rate(c) * quick * gun.rate * (1.0 if d["lifts"] or c < 12 else 0.7) * (min(1.1, tur.loading) if d["mount"] == TURRET else 1)
    flak = guns if guns and d["telev"] >= 60 and c <= 15 else 0
    broadside = guns * bears * (1 if arc > 100 else 0.9) * shell
    small = 0.0159 * d["seccal"] ** 3 * fx2.weight

    # people and power
    gunners = guns * (3 + 0.9 * c * (0.65 if d["lifts"] else 1)) + d["sec"] * (3 + 0.6 * d["seccal"]) + 4 * d["aa"] + 3 * d["mgs"] + 3 * d["mortars"] + 2 * d["flame"]
    tubes, lights, seamines = (d["tubes"], d["lights"], d["seamines"]) if coast else (0, 0, 0)
    hands = 1 + d["hp"] / 200 * (d["hp"] > 0) + 2 * lights + 4 * tubes + 4 * (seamines > 0) + 12 * d["plot"] + 4 * d["radar"] + 2 * d["radio"] + 8 * d["hospital"]
    crew = round(gunners + hands + d["garrison"])
    motor = {turrets.HAND: 0, turrets.ELECTRIC: 1.0, turrets.HYDRAULIC: 1.5}[d["tturn"]] if d["mount"] == TURRET and guns else 0
    need = 0.08 * crew + motor * (tube + armour / max(1, d["mounts"])) * 0.55 * d["mounts"] + 25 * lights + 60 * d["radar"] + (0.15 * crew + 5) * d["gas"] + d["lifts"] * (0.35 * c * guns + 2 * d["sec"]) + 15 * d["hospital"] + 10 * d["plot"] + 0.02 * deep * n_down * (site in WET) * 0.5
    must = bool(motor or lights or d["radar"] or d["gas"] or d["lifts"])
    hp = d["hp"] * (2 if d["m_engine"] and d["hp"] else 1)
    burn = fit.mill.burn if fit.mill else 0.25
    # nobody runs everything all day, so the fuel lasts longer than the full load suggests
    endless = bool(fit.mill) and not fit.mill.burn
    lasts = 1e6 if endless else d["fuel"] * 1000 / max(0.01, need * 0.4 * 24 * burn) / (0.8 if d["m_engine"] else 1)
    holds = min(d["days"], lasts) if must and hp else d["days"]

    # how the room is used
    tonnes_shell = guns * d["rounds"] * shell * 1.6 / 1000 + d["sec"] * 200 * small * 1.6 / 1000 + d["aa"] * 2.5 + d["mgs"] * 0.25 + d["mortars"] * 1.2
    machines = (fit.mill.m3 * d.get("mills", 1) / 1.6 + 6 if fit.mill else 6 + 0.08 * d["hp"]) if d["hp"] else 0
    parts = {"Guns": d["mounts"] * (6 + 0.16 * c * c * (0.6 + 0.4 * d["per"])) * room * (tur.size if d["mount"] == TURRET else 1), "Small guns": d["sec"] * (8 + 0.14 * d["seccal"] ** 2) + 3.5 * d["mgs"] + 3 * d["mortars"] + 4 * d["flame"] + 14 * tubes + 1.5 * d["aa"],
             "Shells": tonnes_shell * (0.8 if d["railway"] else 1) + 7 * tubes, "Quarters": (2.4 if d["days"] > 7 else 1.5) * crew + (30 + 0.12 * crew) * d["hospital"], "Stores": crew * d["days"] * (0.003 if d["well"] else 0.008) * (0.8 if d["railway"] else 1),
             "Power": machines + (0 if endless else d["fuel"] * 1.0), "Command": 45 * d["plot"] + 6 * d["radio"] + 30 * d["radar"] + 4 * d["scope"] + (0.1 * crew + 6) * d["gas"] + 12 * bool(seamines)}
    total = sum(parts.values())
    steel = armour + guns * 0 + d["mounts"] * tube + d["sec"] * gun_weight(d["seccal"], 1) * side.weight + d["aa"] * 2.2
    cover = k * w * ell * d["earth"] * 1.5 * 1.7
    weight = walls + steel + total * 0.5

    # what it keeps out
    plate = fit.plate.strong if hasattr(fit.plate, "strong") else 1
    wall = t * strong + 4 * d["earth"] + 60 * rock
    wall *= 1 if d["doors"] else 0.85
    front = wall
    if guns:
        weak = 0.0 if d["mount"] == OPEN else d["dome"] * plate * tur.prot if d["mount"] == TURRET else wall * 0.8
        front = wall if weak >= wall else 0.65 * wall + 0.35 * weak if d["mount"] != OPEN else 0.5 * wall
    lid = d["roof"] * strong / 110 * (1.3 if d["double"] else 1) + 0.12 * d["earth"] + 1.2 * rock
    if guns and d["mount"] in (OPEN, SINKS):
        lid *= 0.8
    if d["m_armour"]:
        wall, front, lid = wall * 1.4, front * 1.4, lid * 1.4
    sees = 3.6 * (math.sqrt(H + (n_up * FLOOR + 2) * (site != LEGS) + 5) + (math.sqrt(20) if coast else 1))
    sees = max(sees, 45) if d["radar"] else sees
    hide = (0.75 if d["camo"] else 1) * (1.15 if n_up > 3 else 0.85 if not n_up else 1)
    dodge = seen * hide * (dodge if guns else 1)

    # does it work?
    ammo.shell_faults(d, bad)
    if d["sec"]:
        ammo.shell_faults(d, bad, "secshell", None)
    tp = ammo.torpedo(d) if tubes else None
    if tp:
        ammo.torp_faults(tp, bad)
    if not n_up and not n_down:
        bad.append("It has no rooms at all. Give it a storey, or a level under the ground.")
    elif n_up and (across < 1.8 or along < 1.8):
        bad.append("The walls are so thick that there's no room left between them. Make the plot bigger, or the walls thinner.")
    elif total > capacity:
        bad.append(f"It needs {total - capacity:,.0f} m² more room inside. Add a level, or make the plot bigger.")
    if site == LEGS:
        wrong = [x for x, on in (("levels under the ground", n_down), ("tunnels", d["tunnel"]), ("trenches", d["trench"]), ("a ditch", d["ditch"]), ("landmines", d["mines"]), ("earth on top", d["earth"]), ("concrete teeth", d["teeth"])) if on]
        if wrong:
            bad.append(f"It stands in the sea, so it can't have {' or '.join(wrong[:2])}.")
        most = d["long"] * d["wide"] * 9
        if weight > most:
            bad.append(f"Too heavy for its legs by {weight - most:,.0f} t. Use thinner walls or smaller guns.")
    if d["wall"] == LOGS:
        if n_up > 1:
            bad.append("Earth and logs can't hold up more than one storey.")
        if n_down > 2:
            bad.append("Earth and logs cave in below two levels. Use concrete.")
        if d["roof"] > 4:
            bad.append("Logs can't hold up a roof that heavy. Stay under 4 m.")
    if guns and d["mount"] == TURRET and d["wall"] == LOGS:
        bad.append("An armoured turret needs something firmer than earth and logs under it.")
    if guns and d["mount"] != OPEN and c / 100 * 12 > w + 2:
        bad.append(f"The building is too small for {c:g} cm guns. They need about {c / 100 * 12:.0f} m across.")
    if d["mounts"] and d["plan"] == ONE and d["mount"] != CASEMATE and d["mounts"] * (c / 100 * (9 + 3 * d["per"])) ** 2 > area * 1.1:
        bad.append("There's no room on the roof for that many guns. Make the plot bigger.")
    if must and hp < need:
        bad.append(f"It needs about {need:,.0f} hp of electric power, and the generators make {hp:,.0f}.")
    elif must and lasts < 2:
        bad.append("The generators run out of fuel within two days. Add some fuel.")
    elif must and lasts < d["days"] * 0.7:
        warn.append(f"The fuel runs out after {lasts:.0f} days, long before the food.")
    elif not d["hp"] and n_down > 1:
        warn.append("With no generators, the lower levels are dark and stuffy.")
    if site in WET and n_down > 2:
        warn.append("This close to the water, the lower levels flood unless the pumps never stop.")
    if guns and d["mount"] == TURRET and d["tturn"] == turrets.HAND and tube + armour / d["mounts"] > 70:
        warn.append("Turrets this heavy take minutes to turn by hand.")
    if guns and d["mount"] == TURRET:
        turrets.faults(tur, bad, warn)
    if guns and far > sees * 1.15 and coast:
        warn.append(f"The guns reach {far:.0f} km, but it can only see {sees:.0f} km. Somewhere higher, or radar, would help.")
    if guns and far > 12 and not d["plot"]:
        warn.append("Without a plotting room, the guns rarely hit anything far away.")
    if d["gas"] and not d["doors"]:
        bad.append("It can't be sealed without proper doors.")
    if guns and d["mount"] == CASEMATE and d["telev"] > 50:
        warn.append("The slit in the wall keeps the guns from pointing that high.")
    if not coast and not guns and not d["mgs"] and not d["sec"] and not d["plot"]:
        warn.append("It can't shoot back at all.")
    if coast and d["boom"] and site != HARBOUR:
        warn.append("A boom only helps at a harbour mouth.")
    if coast and tubes and site == CLIFF:
        bad.append("Torpedoes can't be launched from a cliff top. Put them lower down.")
    if crew > 40 and not d["roof"]:
        warn.append("With no roof, one bomb could kill everyone.")
    if d["trench"] and d["garrison"] * 12 < d["trench"]:
        warn.append("Too few soldiers to hold that much trench.")

    bombs, stops = bombs_kept_out(lid), shells_kept_out(front)
    conc = walls / heavy
    kind = sort(d, guns, weight, conc, tubes)
    aim = gun.aim * (1.35 if d["plot"] else 1) * (1.5 if d["radar"] else 1) * (1.1 if d["scope"] else 1) * (1 + 0.05 * d["trange"] * (d["mount"] == TURRET)) * (1.2 if d["m_guns"] else 1)
    fire = guns * bears * shell * rof * gun.fire + d["sec"] * bears * small * 6 * side.fire
    hold = d["garrison"] + 25 * d["mgs"] + 20 * d["mortars"] + 15 * d["flame"] + 0.05 * d["mines"] + 10 * d["wire"] + 4 * d["ditch"] + 30 * d["teeth"] + 0.05 * d["trench"]
    power = (22 * (1 - math.exp(-fire / 2600)) * min(1.25, aim**0.4) + 16 * min(1.2, far / 30) + 18 * (1 - math.exp(-front / 230)) + 12 * (1 - math.exp(-lid / 2.4)) + 8 * (1 - math.exp(-(d["aa"] + 3 * flak) / 14)) + 12 * (1 - math.exp(-hold / 700)) + 5 * min(1, holds / 90) + 3 * d["gas"]
             + 4 * (1 - math.exp(-seamines / 150)) + 4 * (1 - math.exp(-tubes / 4)) + 2 * (1 - math.exp(-lights / 3)) + 2 * (coast and d["boom"] and site == HARBOUR) + 2 * (coast and d["hydro"])) * (1.1 if d["plan"] in (RING, SPREAD) else 1)
    power *= (1 + 0.44 * d["m_guns"]) * (1 + 0.3 * d["m_armour"]) * (0.9 if total > capacity else 1)
    hours = (weight * 0.12 * d["m_armour"] + steel * 5 * d["m_guns"] + 1.5 * d["hp"] * d["m_engine"])
    cost = walls * price * (1.5 if site in (ROCK, LEGS) else 1.15 if site in (HILL, CLIFF, ISLAND) else 1) + cover * 0.002 + steel * 2.2 + 0.05 * d["hp"] + 60 * d["radar"] + 12 * d["plot"] + 5 * lights + 1.0 * seamines + 9 * tubes + 0.01 * d["mines"] + 0.02 * d["trench"] + 0.05 * crew + 1
    months = 0.5 + 0.11 * (walls + cover * 0.3) ** 0.5 * (1.5 if site in (ROCK, LEGS) else 1)
    hints = {"Site": f"Room inside: {capacity:,.0f} m², of which {total:,.0f} m² is used. " + ("It looks out from " + f"{H} m up." if H > 15 else "It sits low, so it can't see far."),
             "Walls": f"Shells it keeps out: {f'up to {stops} cm' if stops else 'none'}. Bombs: {f'up to {bombs:,} kg' if bombs else 'none'}. {conc:,.0f} m³ of {d['wall'].lower()}.",
             "Guns": (f"Each gun fires {rof:.1f} shells a minute. " + ("They aim all the way round." if arc == 360 else f"Each aims across {arc}°.") + (" About " + f"{guns * bears:.0f} of {guns} can aim at the same target." if bears < 1 and guns > 1 else "")) if guns else "No main guns yet.",
             "Turrets": turrets.note(tur, d["dome"] * plate), "Garrison": f"{crew:,} people in all. Power needed: {need:,.0f} hp." + (f" The fuel lasts {'for ever' if lasts > 9e5 else f'{lasts:,.0f} days'}." if d["hp"] else ""), "Ammo": ammo.shell_note(fx)}
    if coast:
        hints["Coast"] = f"It sees ships up to {sees:.0f} km away." + (f" At night, the searchlights reach {3 + 1.2 * lights**0.5:.0f} km." if lights else " At night it's blind without searchlights." if not d["radar"] else "") + (" " + tp.note if tp else "")
    return dict(ok=not bad, bad=bad, warn=warn, parts=parts, capacity=capacity, total=total, spare=capacity - total, type=kind, tonnes=weight + cover * 0, steel=armour, crew=crew, guns=guns, cannons=guns, tur=tur, far=far, far2=far2, pen10=pen10, pen=pen, shell=shell, blast=hurt, rof=rof, flak=flak, broadside=broadside,
        wallmm=wall, front=front, lid=lid, stops=stops, bombs=bombs, sees=sees, dodge=dodge, tough=tough, bears=bears, aim=aim, holds=holds, need=need, conc=conc, hours=hours, years=mage_time(hours, d["mages"]), months=months, cost=cost, power=power, hints=hints, batteries=sheet_size(d, guns, conc * min(1, strong / 75) ** 0.7), error=max(8, far * 1000 * 0.006 / aim))


def charge(barrel):
    """Short howitzers fire weak charges, and long guns the strong ones that ships use."""
    return 1 + 0.63 * min(1, max(0, (barrel - 22) / 18))


def turret_half(d):
    """Half the length of a gun turret, in metres, before its size setting."""
    return 1.3 + 0.085 * d["gun"] * (0.75 + 0.25 * d["per"])


def sort(d, guns, weight, conc, tubes):
    """What to call it."""
    c = d["gun"] if guns else 0
    if d["kind"] == COAST_FORT:
        if d["site"] == LEGS:
            return "Sea fort"
        if not guns:
            return "Torpedo battery" if tubes else "Coastal lookout" if not d["sec"] else "Light coastal battery"
        if d["wall"] in (BRICK, STONE):
            return "Coastal tower" if d["plan"] == ONE and d["up"] >= 2 else "Old coastal fort"
        if c >= 28:
            return "Coastal fortress" if conc > 15000 or guns >= 6 else "Heavy coastal battery"
        if d["site"] == BEACH and d["garrison"] + d["mgs"] * 3 > 60:
            return "Beach strongpoint"
        return "Medium coastal battery" if c >= 14 else "Harbour defence" if d["seamines"] or d["boom"] or tubes else "Light coastal battery"
    if d["plan"] == STAR:
        return "Star fort"
    if d["aa"] >= 8 and d["up"] >= 3 or guns and d["telev"] >= 60 and c <= 15 and d["up"] >= 2:
        return "Flak tower"
    if d["wall"] == LOGS:
        return "Trench strongpoint" if d["trench"] else "Dugout"
    if guns and c >= 10 or guns >= 4:
        return ("Mountain fortress" if d["site"] == ROCK else "Fortress") if conc > 20000 else "Artillery fort"
    if d["plot"] and not guns:
        return "Command bunker"
    if not guns and not d["mgs"] and not d["sec"]:
        return "Shelter"
    return "Pillbox" if d["long"] * d["wide"] < 120 and not d["down"] else "Strongpoint" if d["plan"] in (SPREAD, ROW, RING) else "Bunker"


def sheet_size(d, guns, conc):
    """(line of the worker sheet, how many of it this is worth). The sheet's batteries are taken to have about four guns."""
    c = d["gun"] if guns else 0
    if d["kind"] == COAST_FORT:
        name = "coast-heavy" if c >= 28 or conc > 25000 else "coast-medium" if c >= 14 or conc > 4500 or d["site"] == LEGS and conc > 1500 else "coast-light"
        most, each = {"coast-heavy": (60000, 4), "coast-medium": (12000, 5), "coast-light": (3500, 6)}[name]
    else:
        name = "fort-big" if conc > 20000 or c >= 28 else "fort-guns" if guns and c >= 10 or conc > 9000 else "fort-trench" if d["wall"] == LOGS else "fort-pillbox" if conc < 350 and not guns else "fort-bunker"
        most, each = {"fort-big": (60000, 8), "fort-guns": (20000, 10), "fort-trench": (1e9, 8), "fort-pillbox": (1e9, 9), "fort-bunker": (4500, 4)}[name]
        if name == "fort-trench":
            return name, max(1, math.ceil(max(d["garrison"] / 200, d["trench"] / 1800)))
    return name, max(1, math.ceil(max(conc / most, guns / each)))


def stats(d, r, money, imbue):
    coast = d["kind"] == COAST_FORT
    armed = f"{r['guns']} × {d['gun']:g} cm" if r["guns"] else f"{d['sec']} × {d['seccal']:g} cm" if d["sec"] else "None"
    reach = max(r["far"], r["far2"])
    hit = ("Armour beaten at 10 km", f"{r['pen10']:.0f} mm" if r["guns"] else "None") if coast else ("Danger area across", f"{r['blast'] * 2:.0f} m" if r["guns"] else "None")
    return [("Weight", f"{r['tonnes']:,.0f} t"), ("Crew", f"{r['crew']:,}"), ("Main guns", armed), ("Range", f"{reach:.1f} km" if reach else "0.8 km"), hit, ("Walls keep out", f"{r['stops']} cm shells" if r["stops"] else "Bullets"),
            ("Roof keeps out", f"{r['bombs']:,} kg bombs" if r["bombs"] else "Nothing"), ("Sees as far as", f"{r['sees']:.0f} km"), ("Holds out for", f"{r['holds']:,.0f} days"), ("Build time and cost", f"{r['months']:.0f} months, {money(r['cost'])}"), ("Imbuing time", imbue(r)), ("Combat rating", f"{r['power']:.0f}")]


def card(d, r):
    many = lambda n, word: f"{n:,} {word}{'s' * (n != 1)}"
    yes = lambda *rows: [t for t, on in rows if on]
    extra = yes((many(d['mgs'], 'machine gun'), d["mgs"]), (many(d['mortars'], 'mortar'), d["mortars"]), (many(d['flame'], 'flamethrower'), d["flame"]), (many(d['aa'], 'anti-aircraft gun'), d["aa"]), (f"{d['sec']} × {d['seccal']:g} cm guns", d["sec"]))
    block = yes((f"{d['trench']:,} m of trenches", d["trench"]), (f"{d['wire']} rows of wire", d["wire"]), (f"a {d['ditch']} m ditch", d["ditch"]), (many(d['mines'], 'landmine'), d["mines"]), ("concrete teeth", d["teeth"]))
    out = [f"**Where:** {d['site'].split(' (')[0].lower()}, {d['plan'].split(' (')[0].lower()}, {d['long']} × {d['wide']} m, {many(d['up'], 'storey')} up and {d['down']} down  ", f"**Walls:** {d['thick']:g} m of {d['wall'].lower()}, roof {d['roof']:g} m  "]
    if r["guns"]:
        out.append(f"**Gun positions:** {d['mounts']}, {d['mount'].split(' (')[0].lower()}" + (f" with {d['dome']} mm of steel" if d["mount"] == TURRET else "") + "  ")
    if extra:
        out.append(f"**Also has:** {', '.join(extra)}  ")
    if block:
        out.append(f"**In the way:** {', '.join(block)}  ")
    if d["kind"] == COAST_FORT:
        sea = yes((many(d['lights'], 'searchlight'), d["lights"]), (many(d['seamines'], 'sea mine'), d["seamines"]), (many(d['tubes'], 'torpedo tube'), d["tubes"]), ("a boom across the harbour", d["boom"]), ("hydrophones", d["hydro"]))
        if sea:
            out.append(f"**Facing the sea:** {', '.join(sea)}  ")
    return out + ammo.loaded(d, *(["shell", "shell2"] if r["guns"] else []), *(["secshell"] if d["sec"] else []), *(["torp"] if d.get("tubes") else []))
