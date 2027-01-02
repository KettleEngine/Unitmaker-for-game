"""Builder for gun turrets: the guns in one, its armour, how it turns and how the crew load it.

One turret fits tanks, walkers, ships, U-boats and forts. Its sizes are real metres, and parts.py turns them into each vehicle's own settings.
"""
import math
from types import SimpleNamespace

import components as comp
import munitions as ammo
import turrets
from nations import NATIONS
from ship_draw import line, oval, person, poly, rect, ruler

INK, DARK, STEEL, FLOOR, BRASS, CLOTH, GLASS = "#1B1B1B", "#35383B", "#7C838B", "#E3DAC2", "#C49A3A", "#5A4632", "#C9DCE6"
GUN = "Vehicle gun"
MAKES = {"Riveted plates": (1.0, 1.0, 1.0), "Bolted plates": (1.03, 0.94, 0.84), "Welded plates": (0.94, 1.05, 1.12), "Cast in one piece": (1.05, 1.09, 0.95)}  # weight, protection, work
BY_HAND, RAMMER, AUTO = "By hand", "Powered rammer", "Automatic loader"
MOTORS = {turrets.HAND: (0.015, 0.6), turrets.ELECTRIC: (0.05, 1.0), turrets.HYDRAULIC: (0.07, 1.3)}  # weight, work
BIG = 13  # cm. Shells for guns above this need machinery to lift them
COUNT = {0: "", 1: "Single", 2: "Twin", 3: "Triple", 4: "Four"}

DEFAULT = dict(kind="Turret", name="New turret", nation="Union", maingun="Standard gun", gun=4.7, barrel=30, guns=1, tline=turrets.SIDE, telev=15, tlow=5, tshape="Angular", long=2.05, wide=2.05, tall=0.65, tslope=12,
    front=16, side=12, roof=7, make="Riveted plates", mantlet=False, tturn=turrets.HAND, motor=100, steady=False, basket=False, load=BY_HAND, tback=False, blow=False, vent=False, tcup=True, trange=False, scopes=False, **ammo.MAGIC)
SHIP = dict(DEFAULT, tslope=12, tcup=False, tturn=turrets.HYDRAULIC, load=RAMMER, trange=True, telev=30, barrel=45, side=200, roof=120)
PRESETS = {
    "Medium tank turret": dict(DEFAULT),
    "Light tank turret": dict(DEFAULT, gun=3.7, barrel=40, long=1.8, wide=1.75, tall=0.55, front=20, side=14),
    "Machine gun turret": dict(DEFAULT, gun=0, guns=0, tshape="Round drum", long=1.1, wide=1.1, tall=0.5, front=10, side=8, roof=6),
    "Heavy tank turret": dict(DEFAULT, gun=7.5, barrel=40, long=2.7, wide=2.6, tall=0.8, front=50, side=35, roof=15, tturn=turrets.ELECTRIC, mantlet=True),
    "Twin light cannon turret": dict(DEFAULT, gun=3.7, barrel=60, guns=2, telev=80, long=2.3, wide=2.2, tall=0.75, tturn=turrets.HYDRAULIC, basket=True),
    "Sloped tank turret": dict(DEFAULT, gun=7.6, barrel=41, tshape="Sloped wedge", tslope=35, long=2.8, wide=2.6, tall=0.85, front=65, side=50, roof=20, make="Cast in one piece", tturn=turrets.ELECTRIC, mantlet=True, basket=True),
    "Modern tank turret": dict(DEFAULT, gun=10, barrel=55, tshape="Dome", tslope=35, tlow=9, long=3.3, wide=3.1, tall=0.95, front=150, side=80, roof=30, make="Cast in one piece", tturn=turrets.HYDRAULIC, motor=130, steady=True, mantlet=True, basket=True, vent=True, trange=True, scopes=True),
    "Autoloading tank turret": dict(DEFAULT, gun=10, barrel=52, tshape="Sloped wedge", tslope=40, long=3.5, wide=3.0, tall=0.95, front=120, side=60, roof=25, make="Welded plates", tturn=turrets.HYDRAULIC, steady=True, mantlet=True, basket=True, load=AUTO, tback=True, blow=True, vent=True, scopes=True),
    "Destroyer gun turret": dict(SHIP, gun=12, long=3.6, wide=3.2, tall=1.4, front=12, side=10, roof=8, load=BY_HAND, tturn=turrets.ELECTRIC, trange=False),
    "Anti-aircraft twin turret": dict(SHIP, gun=10.5, guns=2, barrel=55, telev=85, long=4.2, wide=4.2, tall=1.9, front=20, side=15, roof=12, motor=150, basket=True),
    "Cruiser twin turret": dict(SHIP, gun=20.3, barrel=50, guns=2, long=6.4, wide=6.3, tall=2.0, front=120, side=75, roof=50),
    "Battleship twin turret": dict(SHIP, gun=38, guns=2, long=11.5, wide=11.7, tall=3.5, front=330, side=230, roof=130),
    "Battleship triple turret": dict(SHIP, gun=35.6, guns=3, tshape="Flat-sided box", long=12, wide=12.5, tall=3.4, front=350, side=240, roof=140, vent=True),
    "Fort dome": dict(SHIP, gun=15, barrel=40, tshape="Dome", tslope=0, telev=35, long=5.2, wide=5.2, tall=2.4, front=200, side=170, roof=180, make="Cast in one piece", trange=False),
    "U-boat deck turret": dict(SHIP, gun=10.5, tshape="Round drum", long=3.2, wide=2.7, tall=1.4, front=15, side=12, roof=10, load=BY_HAND, tturn=turrets.ELECTRIC, trange=False, make="Welded plates"),
}
TABS = {  # parts.py puts the gun menu in front
    "Guns": [("gun", "Gun calibre (0 for none)", 0, 60, 0.1, "cm"), ("barrel", "Barrel length, in calibres", 8, 70, 1, "cal"), ("guns", "Guns in the turret (0 = machine guns only)", 0, 4, 1, ""), ("tline", "How the guns sit", turrets.LINES),
             ("telev", "Highest gun angle", 5, 85, 1, "°"), ("tlow", "How far the guns point down", 0, 15, 1, "°")],
    "Shape": [("tshape", "Shape", list(turrets.SHAPES)), ("long", "Length", 0.8, 20, 0.05, "m"), ("wide", "Width", 0.8, 20, 0.05, "m"), ("tall", "Height", 0.3, 7, 0.05, "m"), ("tslope", "Slope of the front", 0, 60, 1, "°")],
    "Armour": [("front", "Front", 5, 500, 1, "mm"), ("side", "Sides and back", 5, 450, 1, "mm"), ("roof", "Roof", 3, 350, 1, "mm"), ("make", "How it's made", list(MAKES)), ("mantlet", "Extra shield around the guns")],
    "Turning": [("tturn", "How it turns", list(turrets.TURNS)), ("motor", "Strength of the motor", 50, 200, 5, "%"), ("steady", "Steadied guns (fire on the move)"), ("basket", "Floor that turns with it (crew load faster)")],
    "Loading": [("load", "How the guns are loaded", [BY_HAND, RAMMER, AUTO]), ("tback", "Ammunition box at the back"), ("blow", "Box lid that blows outwards (saves the crew)"), ("vent", "Fan that clears the gun smoke")],
    "Sights": [("tcup", "Lookout hatch on top"), ("trange", "Rangefinder (sticks out both sides)"), ("scopes", "Periscopes all round")],
}


def fitted(d):
    """The gun of your own inside this turret, if there is one."""
    return ammo.LIBRARY[GUN].get(d.get("maingun"))


def hidden(d):
    """Controls that do nothing until something else is chosen."""
    out = {"gun", "barrel"} if fitted(d) else set()
    if not d["guns"]:
        out |= {"barrel", "gun", "tline", "load"}
    if not d["tback"]:
        out.add("blow")
    if d["tturn"] == turrets.HAND:
        out |= {"motor", "steady"}
    return out


def usual(kind, c, n, line_=turrets.SIDE, hull=2.6):
    """(length, width, height) in metres of the turret that each vehicle gives a gun unless you change it."""
    k = n if line_ == turrets.SIDE else math.ceil(n / 2)
    if kind == "Warship":
        return 0.30 * c * (1 + 0.12 * (k - 2)), 0.30 * c * (0.75 + 0.14 * k), 0.09 * c * (1 + 0.12 * (k - 2))
    if kind in ("Fort", "Coastal fort"):
        h = 2.6 + 0.17 * c * (0.75 + 0.25 * n)
        return h, h, 1.5 + 0.06 * c
    if kind == "U-boat":
        h = (1.5 + 0.15 * c) * (1 + 0.15 * (n - 1))
        return h, h * 0.85, 0.9 + 0.05 * c
    s = 1.1 + 0.20 * c
    return s, s, 0.45 + 0.02 * c if kind == "Walker" else 0.255 * hull


def space_needed(c, n):
    """Cubic metres inside that the crew want, to load at the usual speed."""
    return 0.75 if not n else (1.45 + 0.087 * c**1.75 + 1.04e-4 * c**4) * max(1, n) ** 0.75


def plates(d):
    """Tonnes of armour in the walls and roof."""
    L, W, H = d["long"], d["wide"], d["tall"]
    k = 7.85 / 1000 * turrets.SHAPES[d["tshape"]][0]
    front = W * H / math.cos(math.radians(d["tslope"])) * d["front"] * (1.25 if d["mantlet"] else 1)
    sides = (2 * L + W) * H * d["side"] * (1.22 if d["tback"] else 1)
    return k * (front + sides + 0.95 * L * W * d["roof"] * (1.25 if d["tback"] else 1)) * MAKES[d["make"]][0]


def calc(d):
    bad, warn = [], []
    own = fitted(d)
    g = comp.gun_calc(own) if own else None
    gx = g["fx"] if g else dict(cal=d["gun"], barrel=d["barrel"], weight=1.0, rate=1.0)
    n = d["guns"] if gx["cal"] else 0
    c, b = (gx["cal"], gx["barrel"]) if n else (0, 0)
    L, W, H, a = d["long"], d["wide"], d["tall"], d["tslope"]
    _, prot, room = turrets.SHAPES[d["tshape"]]
    _, tough, effort = MAKES[d["make"]]
    push = d["motor"] / 100 if d["tturn"] != turrets.HAND else 1
    armour = plates(d)
    guns = n * 0.00184 * c**3 * (0.4 + 0.6 * b / 45) * gx["weight"] if n else 0.03
    loader = {BY_HAND: 0, RAMMER: 0.0006, AUTO: 0.0022}[d["load"]] * c**2.3 * n
    fittings = 0.05 * L * W * (0.6 + 0.4 * H) + 0.03 * L * W * d["basket"] + 0.04 * d["tcup"] * min(3, H) + 0.03 * W * W * d["trange"] * 0.5 + 0.01 * W * d["scopes"] + 0.006 * L * W * d["vent"]
    heavy, drive = MOTORS[d["tturn"]]
    motor = heavy * push * (armour + guns + loader + fittings) ** 0.85
    steady = d["steady"] and d["tturn"] != turrets.HAND
    parts = {"Armour": armour, "Guns": guns, "Loading gear": loader, "Motor and fittings": motor + fittings + 0.04 * guns * steady}
    total = sum(parts.values())

    # how fast it turns, and how well the crew can work
    over = c / 100 * b * 0.75 / L
    nose = over > 1.7 and not d["tback"]
    turn = turrets.TURNS[d["tturn"]][1] * push**0.6 / (1 + total / 14) ** 0.55 * (0.85 if nose else 1)
    size = L * W * H * room * (1 - a / 150) / 0.92 * (1.15 if d["tback"] else 1) * (1.06 if d["basket"] else 1)
    want = space_needed(c, n) * {BY_HAND: 1, RAMMER: 1.03, AUTO: 1.25}[d["load"]] * (0.95 if n > 1 and d["tline"] == turrets.STACK else 1) * (1 + max(0, d["telev"] - 45) / 150) * (1 + max(0, d["tlow"] - 5) / 60)
    spare = size / want
    by = {BY_HAND: 1 if c <= BIG else max(0.6, (BIG / c) ** 0.4), RAMMER: 1.1 if c <= BIG else 1.0, AUTO: 1.35}[d["load"]] if n else 1
    if gx["rate"] > 1.25:
        by = min(by, 1.05)  # the gun already loads itself
    loading = min(1.25, max(0.55, spare**0.35)) * by * (1.04 if d["basket"] else 1) * (1.03 if d["vent"] else 1)
    aim = (1 + 0.05 * d["trange"] + 0.03 * d["tcup"] + 0.02 * d["scopes"]) * (0.94 + 0.012 * min(10, turn)) * (1.04 if steady else 1) * (1 + 0.004 * (d["tlow"] - 5))
    prot = prot * tough / math.cos(math.radians(a)) ** 0.8 / 1.018 * (1.06 if d["mantlet"] else 1) * (0.7 + 0.3 * min(1.25, d["side"] / (0.75 * d["front"]))) * (1.03 if d["tback"] and d["blow"] else 1)

    if g and not g["ok"]:
        bad.append(f"The gun “{own['name']}” doesn't work yet. Open it and fix it, or fit another.")
    if spare < 0.42:
        bad.append("The turret is too cramped to load the guns. Make it bigger, or less sloped.")
    elif spare < 0.65:
        warn.append("Cramped turret: the crew load slowly.")
    rows = turrets.columns(d, n)
    if n and rows * (0.055 * c + 0.12) > W * 0.96:
        bad.append("The guns don't fit side by side. Make it wider, or use fewer or smaller ones.")
    if n > 1 and d["tline"] == turrets.STACK and 0.07 * c > H:
        bad.append("It's too low to put one gun above another. Make it taller.")
    if n and 0.1 * c > L * 0.9:
        bad.append("The gun would slide into the back wall when it fires. Make the turret longer.")
    if d["load"] == AUTO and c > 21:
        bad.append("Automatic loaders only work up to 21 cm. Use a powered rammer.")
    if n and d["load"] == BY_HAND and c > 20:
        warn.append("Shells this heavy are very slow to load by hand. A powered rammer would help.")
    if nose:
        warn.append("The long barrel makes it nose-heavy, so it turns slowly. An ammunition box at the back would balance it.")
    if d["tturn"] == turrets.HAND and total > 40:
        warn.append("Something this heavy takes minutes to turn by hand.")
    if d["tback"] and not d["blow"] and n:
        warn.append("If the ammunition box is hit, it burns into the turret. A lid that blows outwards saves the crew.")
    if d["front"] * 1.02 < d["side"]:
        warn.append("The front is thinner than the sides, and it gets hit the most.")
    if H > 1.1 * min(L, W):
        warn.append("Such a tall turret is an easy target.")

    plain = plates(dict(d, side=0.75 * d["front"], roof=0.4 * d["front"], make="Riveted plates", mantlet=False, tback=False))
    work = effort * (max(0.4, min(3, armour / plain)) ** 0.5) * {BY_HAND: 1 if c <= BIG else 0.94, RAMMER: 1.1 if c <= BIG else 1.0, AUTO: 1.5}[d["load"]] * (1 + 0.12 * (push - 1)) * (1.2 if steady else 1) * (1.04 if d["basket"] else 1) * (1.02 if d["vent"] else 1) * (1.03 if d["scopes"] else 1) * (1.05 if d["mantlet"] else 1) * (1.03 if d["tback"] and d["blow"] else 1)
    made = (armour * 24 + 7 * total**0.75 * drive + 12 * W * d["trange"] + 3) * work
    crew = max(1, round((1.2 + n * (0.55 + 0.055 * c ** 1.25)) * {BY_HAND: 1, RAMMER: 0.85, AUTO: 0.6}[d["load"]])) if n else 1
    sort = "Machine gun turret" if not n else f"{COUNT[n]}{'-gun' if n == 4 else ''} {'heavy ' if c >= 24 else 'light ' if c < 5 else ''}turret"
    fx = dict(steel=total - guns, prot=prot, room=spare, loading=loading, turn=turn, aim=aim, work=work, guns=n, cal=c, barrel=b, motor=push)
    return dict(ok=not bad, bad=bad, warn=warn, parts=parts, capacity=total, total=total, spare=0, type=sort[0] + sort[1:].lower(), kg=total * 1000, fx=fx, own=made, crew=crew, power=min(99, 45 * (loading * aim) ** 0.8 * prot**0.6 * (1.1 if steady else 1)), cost=made / 100, hours=0, years=0, months=0,
        hints={"Guns": turrets.note(SimpleNamespace(**fx), 0) if n else "Machine guns only. The vehicle decides how many.", "Shape": f"Room inside: {size:.1f} m³. The crew want about {want:.1f} m³." if want < 100 else f"Room inside: {size:,.0f} m³. The crew want about {want:,.0f} m³.",
               "Armour": f"The front stops hits like {d['front'] * prot:.0f} mm. It uses the kind of steel the vehicle is made from.", "Turning": f"A full turn takes {turn_text(turn)}.", "Loading": f"Loading: {ammo.percent(loading).lower()}." if n else "Nothing to load."})


def turn_text(turn):
    t = 360 / turn
    return f"{t:.0f} seconds" if t < 100 else f"{t / 60:.1f} minutes"


def weight_text(t):
    return f"{t:,.1f} t" if t < 100 else f"{t:,.0f} t"


def stats(d, r, money, imbue):
    fx = r["fx"]
    return [("Weight with guns", weight_text(r["total"])), ("Guns", f"{fx['guns']} × {fx['cal']:g} cm" if fx["guns"] else "Machine guns"), ("Size in metres", f"{d['long']:g} × {d['wide']:g} × {d['tall']:g}"), ("Crew inside", f"{r['crew']}"), ("Front stops", f"{d['front'] * fx['prot']:.0f} mm"), ("Full turn", turn_text(fx["turn"])),
            ("Loading speed", ammo.percent(fx["loading"])), ("Aim", ammo.percent(fx["aim"])), ("Guns move", f"{d['tlow']}° down, {d['telev']}° up"), ("Worker-weeks, no guns", f"{r['own']:,.0f}"), ("Cost", ""), ("Quality score", f"{r['power']:.0f}")]


def card(d, r):
    fx = r["fx"]
    extras = [t for t, on in (("steadied guns", d["steady"]), ("turning floor", d["basket"]), ("ammunition box", d["tback"]), ("smoke fan", d["vent"]), ("lookout hatch", d["tcup"]), ("rangefinder", d["trange"]), ("periscopes", d["scopes"])) if on]
    gun = f"{fx['guns']} × {fx['cal']:g} cm L/{fx['barrel']:g}{' (' + d['maingun'] + ')' if fitted(d) else ''}" if fx["guns"] else "machine guns"
    return [f"**Guns:** {gun}, {d['tlow']}° down to {d['telev']}° up  ", f"**Shape:** {d['tshape'].lower()}, {d['long']:g} × {d['wide']:g} × {d['tall']:g} m  ", f"**Armour:** front {d['front']} mm, sides {d['side']} mm, roof {d['roof']} mm, {d['make'].lower()}  ",
            f"**Turning:** {d['tturn'].split(' (')[0].lower()}, a full turn in {turn_text(fx['turn'])}  ", f"**Loading:** {d['load'].lower()}  "] + ([f"**Extras:** {', '.join(extras)}  "] if extras else [])


# --- pictures ----------------------------------------------------------------------------------------------------
def outline(shape, h, w):
    """The walls seen from above."""
    if shape in ("Round drum", "Dome"):
        return [(h * math.cos(math.pi * i / 16), w * math.sin(math.pi * i / 16)) for i in range(32)]
    return {"Flat-sided box": [(-h, -w), (h, -w), (h, w), (-h, w)], "Sloped wedge": [(-h, -w * 0.9), (h * 0.1, -w), (h, -w * 0.45), (h, w * 0.45), (h * 0.1, w), (-h, w * 0.9)]}.get(shape, [(-h, -w * 0.75), (h * 0.2, -w), (h, -w * 0.7), (h, w * 0.7), (h * 0.2, w), (-h, w * 0.75)])


def views(d, r):
    fx, body = r["fx"], NATIONS[d["nation"]]["army"]
    light = "#%02X%02X%02X" % tuple(min(255, int(int(body[i : i + 2], 16) * 1.18)) for i in (1, 3, 5))
    n, c = fx["guns"], fx["cal"] / 100
    L, W, H = d["long"], d["wide"], d["tall"]
    h, w = L / 2, W / 2
    bore = c if n else 0.02
    barrel = c * fx["barrel"] if n else 0.8
    thick, out = bore * 1.9, max(0.3, barrel * 0.9)
    under = -H * 0.10
    deep = H * 0.9 if d["basket"] else 0

    # side
    px, py = h * 0.45, H * 0.5
    ray = lambda deg, k: (px + k * math.cos(math.radians(deg)), py + k * math.sin(math.radians(deg)))
    reach = out + h * 0.55
    cut = min(reach, h * 1.25 + c)  # the barrels are cut short in the view from above, to leave room for the inside
    s = [line([ray(d["telev"], h * 0.7), ray(d["telev"], reach)], "#A39B83", 1), line([ray(-d["tlow"], h * 0.7), ray(-d["tlow"], reach)], "#A39B83", 1),
         line([ray(-d["tlow"] + (d["telev"] + d["tlow"]) * i / 12, reach) for i in range(13)], "#A39B83", 1)]
    if deep:
        s += [rect(-h * 0.68, under - deep, h * 0.68, under - deep + H * 0.06, DARK), *[line([(x, under), (x, under - deep)], DARK, 2) for x in (-h * 0.66, 0, h * 0.66)]]
    s += [rect(-h * 0.78, under, h * 0.78, 0, DARK), rect(-h * 1.6, under - 0.02 * H, h * 1.5, under, "#8A8270")]
    s += turrets.barrels_side(d, n, px, py, reach, thick, 2, 1, INK)
    if fitted(d) and fitted(d)["brake"]:
        x, y = ray(2, reach)
        s.append(rect(x - c, y - thick * 0.85, x + c, y + thick * 0.85, INK))
    s += turrets.side(d, 0, 0, h, H, 1, light, body)
    if n:
        s.append(rect(h * 0.72, py - H * 0.27, h * (1.16 if d["mantlet"] else 1.03), py + H * 0.27, body))
    if d["make"] == "Riveted plates":
        s += [oval(h * (-0.85 + 0.21 * i), H * 0.1, H * 0.018, H * 0.018, DARK, w=0) for i in range(8)]
    if d["scopes"]:
        s += [rect(h * x, H * 0.97, h * x + H * 0.16, H * 1.1, GLASS) for x in (-0.82, 0.12)]
    if d["vent"]:
        s.append(oval(h * 0.0, H * 1.0, H * 0.16, H * 0.07, DARK))
    if d["tback"] and d["blow"]:
        s.append(line([(-h * 1.48, H * 0.85), (-h * 0.95, H * 0.885)], "#B5472F", 3))
    big = L > 2.5
    s += person(-h * (2.1 if d["tback"] else 1.45) - 0.4, under)
    s += ruler(-h * 0.5, under - deep - H * 0.12, 1.0 if big else 0.5)

    # front
    f = [rect(-w * 0.78, under, w * 0.78, 0, DARK)] + turrets.front(d, 0, 0, w, H, light, body)
    many = turrets.columns(d, n) if n else 1
    gaps = lambda i, k: (i - (k - 1) / 2) * min(2 * w * 0.62 / max(1, k), max(0.3, c * 6))
    levels = (-c * 1.9, c * 1.9) if n > 1 and d["tline"] == turrets.STACK else (0,)
    spots = [(gaps(i, many), py + v) for v in levels for i in range(many)][: max(1, n)]
    if d["mantlet"]:
        wide = max(abs(x) for x, _ in spots) + thick * 1.5 + 0.08 * H
        f.append(rect(-wide, py - H * 0.3, wide, py + H * 0.3, body))
    for x, y in spots:
        f += [oval(x, y, thick * 0.95, thick * 0.95, body), oval(x, y, thick / 2, thick / 2, INK), oval(x, y, bore / 2, bore / 2, "#6A6C60", w=0)]

    # from above, with the roof off. Walls are drawn as thick as they are
    t, e = d["front"] / 1000, d["side"] / 1000
    walls = outline(d["tshape"], h, w)
    inner = [(-h + e + (x + h) * (L - t - e) / L, y * (w - e) / w) for x, y in walls]
    v = []
    if d["trange"]:
        v.append(rect(-h * 0.62, -w * 1.3, -h * 0.46, w * 1.3, body))
    if d["tback"]:
        v += [poly([(-h * 0.8, -w * 0.6), (-h * 1.5, -w * 0.5), (-h * 1.5, w * 0.5), (-h * 0.8, w * 0.6)], body), poly([(-h * 0.8, -w * 0.6 + e), (-h * 1.5 + e, -w * 0.5 + e), (-h * 1.5 + e, w * 0.5 - e), (-h * 0.8, w * 0.6 - e)], FLOOR)]
    v += [poly(walls, body), poly(inner, FLOOR, "#6B6351")]
    if d["basket"]:
        v.append(oval(0, 0, h * 0.74, w * 0.74, "#CFC4A6", "#8A8270"))
    lanes = [gaps(i, many) for i in range(many)]
    for y in lanes:
        v.append(("thick", [(h * 0.3, y), (h * 0.45 + cut, y)], INK, thick))
        if cut < reach:
            x = h * 0.45 + cut
            v.append(line([(x - thick * 0.3, y - thick * 1.3), (x + thick * 0.3, y - thick * 0.3), (x - thick * 0.3, y + thick * 0.3), (x + thick * 0.3, y + thick * 1.3)], INK, 2))
        if n:
            slab = min(c * 5, L * 0.3)
            v.append(rect(h * 0.3 - slab, y - c * 1.5, h * 0.3, y + c * 1.5, STEEL))
            if d["load"] != BY_HAND:
                v.append(rect(h * 0.3 - slab * 2.0, y - c * 0.7, h * 0.3 - slab, y + c * 0.7, "#B5472F"))
    if n and d["mantlet"]:
        v.append(rect(h * 0.94, min(lanes) - thick * 1.4, h * 1.14, max(lanes) + thick * 1.4, body))
    if n:  # shells ready to load
        x0 = -h * 1.38 if d["tback"] else -h + e + L * 0.07
        deep = w * (0.42 if d["tback"] else 0.5)
        k = max(3, min(9, int(2 * deep / (c * 1.5))))
        v += [rect(x0, -deep + 2 * deep * (i + 0.5) / k - c * 0.45, x0 + min(c * 4, L * 0.16), -deep + 2 * deep * (i + 0.5) / k + c * 0.45, BRASS) for i in range(k)]
    if n and d["load"] == AUTO:
        v.append(oval(-h * 0.42, 0, h * 0.26, w * 0.42, DARK))
    crowd = min(r["crew"], 8)
    wide = w * 0.72
    places = [(-h * (0.0 if i % 4 < 2 else 0.38), (1 if i % 2 else -1) * wide * (1 if i < 4 else 0.5)) for i in range(crowd)]
    for x, y in places:
        v += [oval(x, y, 0.15, 0.25, CLOTH), oval(x, y, 0.1, 0.1, "#D9B48A")]
    v += ruler(-h * 0.5, -w * 1.25, 1.0 if big else 0.5)
    return [("Side", s, False), ("From above, with the roof off", v, False), ("Front", f, False)]
