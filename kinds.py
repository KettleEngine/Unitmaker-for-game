"""The list of things you can design, and how a finished design is laid out on a sheet."""
import random
from types import SimpleNamespace
from xml.sax.saxutils import escape

import air_group
import aircraft
import artillery
import boats
import ship_draw
import industry
import forts
import munitions
import parts
import research
import rockets
import ship_model as ship
import small_arms as arms
import strider
import submarine
import tank
import turrets
import vehicles
import walker
from nations import NATIONS, flag, random_name

PAPER, INK, SOFT = "#EFE7D3", "#1B1B1B", "#5A5344"

SHIP_TABS = {
    "Hull": [("length", "Length", 40, 340, 1, "m"), ("beam", "Width", 5, 44, 0.5, "m"), ("draught", "Depth in water", 1.5, 12, 0.1, "m"),
             ("fullness", "Hull fullness (slim is fast)", 45, 72, 1, "%"), ("bulge", "Torpedo bulges"), ("welded", "Welded alloy steel hull (lighter, tougher)")],
    "Engines": [("engine", "Engine type", list(ship.ENGINES)), ("speed", "Top speed", 10, 42, 0.5, "knots"), ("fuel", "Fuel", 20, 7000, 10, "t")],
    "Armour": [("belt", "Side belt", 0, 450, 5, "mm"), ("deck", "Deck", 0, 200, 5, "mm"), ("turret", "Turrets", 0, 450, 5, "mm")],
    "Guns": [("gun", "Main gun calibre", 7.5, 60, 0.1, "cm"), ("barrel", "Barrel length, in calibres", 20, 70, 1, "cal"), ("telev", "Highest gun angle", 5, 85, 1, "°"), ("per", "Guns per turret", 1, 4, 1, ""), ("fore", "Turrets in front", 0, 3, 1, ""),
             ("mid", "Turrets in the middle", 0, 2, 1, ""), ("aft", "Turrets at the back", 0, 3, 1, ""), ("sec", "Smaller guns", 0, 24, 1, ""),
             ("seccal", "Smaller gun calibre", 4, 16, 0.1, "cm"), ("secmount", "Smaller gun mounts", list(ship.SEC_MOUNTS)), ("aa", "Anti-aircraft guns", 0, 40, 1, "")],
    "Turrets": [("tshape", "Shape", list(turrets.SHAPES)), ("tsize", "Turret size", 60, 200, 1, "%"), ("theight", "Turret height", 50, 200, 1, "%"), ("tslope", "Slope of the front", 0, 60, 1, "°"), ("perb", "Guns in each back turret (0 = same)", 0, 4, 1, ""),
                ("tline", "How the guns sit", turrets.LINES), ("tturn", "How it turns", list(turrets.TURNS)), ("traise", "Raise the second turrets to fire over the first"), ("trange", "Rangefinder (sticks out both sides)"), ("tcup", "Lookout hatch on top"), ("tback", "Ammunition box at the back")],
    "Ammo": [("shell", "Main shell", munitions.SHELLS), ("shell2", "Second type (carried as well)", munitions.SHELLS2), ("secshell", "Shell for the smaller guns", munitions.SHELLS), ("torp", "Torpedo", munitions.TORPS), ("rounds", "Shells carried", 30, 300, 5, "%")],
    "Extras": [("tubes", "Torpedo tubes", 0, 16, 1, ""), ("mines", "Mines to lay", 0, 500, 5, ""), ("charges", "Depth charges", 0, 120, 1, ""),
               ("flightdeck", "Flight deck (carrier)")],
    "Tech": [("director", "Fire control (guns aim together)"), ("hydro", "Hydrophones (hear U-boats)"), ("sweep", "Minesweeping gear"), ("radio", "Long-range radio"),
             ("smoke", "Smoke screen"), ("lights", "Searchlights"), ("radar", "Radar"), ("fcradar", "Radar gun control"),
             ("missiles", "Guided missiles", 0, 80, 1, "")],
}
AIR_TABS = {
    "Hull": [("length", "Length", 40, 280, 1, "m"), ("width", "Width", 8, 48, 0.5, "m"), ("rigid", "Rigid frame (zeppelin, not blimp)"), ("gas", "Lifting gas", list(ship.GASES))],
    "Engines": [("speed", "Top speed", 20, 90, 1, "knots"), ("fuel", "Fuel", 0.5, 90, 0.5, "t"), ("armour", "Armour on the gondola", 0, 20, 1, "mm")],
    "Weapons": [("bombs", "Bombs", 0, 80, 1, "t"), ("seamines", "Sea mines", 0, 60, 1, ""), ("mgs", "Machine guns", 0, 24, 1, ""), ("cannon", "Light cannon", 0, 4, 1, ""), ("fighters", "Fighters on hooks", 0, 6, 1, "")],
    "Turrets": turrets.air_rows(5),
    "Ammo": [("bomb", "Bomb", munitions.BOMBS), munitions.BULLET_ROW],
    "Tech": [("radio", "Long-range radio"), ("basket", "Spy basket (hangs below the clouds)"), ("lights", "Searchlights")],
}
MAGIC = [("m_engine", "Enchanted engines (twice the power)"), ("m_guns", "Enchanted weapons (hit twice as hard)"), ("m_armour", "Enchanted hull and armour (much tougher)")]


def tons(t):
    return f"{t:,.1f} t" if t >= 1 else f"{t * 1000:,.0f} kg"


def ship_stats(d, r, money, imbue):
    steady = r["steady"]
    bal = "Capsizes" if steady < 0.006 else "Tender" if steady < 0.03 else "Good" if steady < 0.11 else "Very steady" if steady < 0.15 else "Too stiff"
    proof = "No main guns" if not r["guns"] else "No belt" if r["proof"] is None else "At any range" if r["proof"] <= 0 else f"Beyond {r['proof']:.0f} km"
    return [("Displacement", f"{r['capacity']:,.0f} t"), ("Crew", f"{r['crew']:,}"), ("Top speed", f"{d['speed']:g} knots"),
            ("Range at 14 knots", "Unlimited" if r["reach"] is None else f"{r['reach'] * 1.852:,.0f} km"),
            ("Main guns", f"{r['guns']} × {d['gun']:g} cm" if r["guns"] else "None"), ("Broadside, and its range", f"{tons(r['broadside'] / 1000)}, {r['far']:.0f} km" if r["guns"] else tons(r["broadside"] / 1000)),
            ("Armour beaten at 10 km", f"{r['pen10']:.0f} mm" if r["guns"] else "None"), ("Belt stops own shells", proof),
            ("Balance", bal), ("Build time and cost", f"{r['months']:.0f} months, {money(r['cost'])}"), ("Imbuing time", imbue(r)), ("Combat rating", f"{r['power']:.0f}")]


def air_stats(d, r, money, imbue):
    return [("Total lift", f"{r['capacity']:,.1f} t"), ("Crew", f"{r['crew']:,}"), ("Top speed", f"{d['speed'] * 1.852:.0f} km/h"), ("Range, cruising", f"{r['reach'] * 1.852:,.0f} km"),
            ("Gas volume", f"{r['volume']:,.0f} m³"), ("Ceiling", f"{r['ceiling']:,.0f} m"), ("Engine power", f"{r['hp']:,.0f} hp"), ("Bombs", f"{r['bombs'].n:,}, {r['bombs'].kg / 1000:.1f} t" if r["bombs"].n else "None"),
            ("Fighters", str(d["fighters"])), ("Build time and cost", f"{r['months']:.0f} months, {money(r['cost'])}"), ("Imbuing time", imbue(r)), ("Combat rating", f"{r['power']:.0f}")]


def ship_card(d, r):
    return [f"**Armour:** belt {d['belt']} mm, deck {d['deck']} mm, turrets {d['turret']} mm  ", f"**Engines:** {d['engine']}, {r['shp']:,.0f} hp  ",
            f"**Also carries:** {d['sec']} × {d['seccal']:g} cm guns, {d['aa']} anti-aircraft guns, {d['tubes']} torpedo tubes, {d['mines']} mines, {d['charges']} depth charges, {r['air'].n} aircraft  "] + air_group.card(d, r) + (turret_line(d, r["each"]) if r["guns"] else []) + munitions.loaded(d, *(["shell", "shell2"] if r["guns"] else []), *(["secshell"] if d["sec"] else []), *(["torp"] if d["tubes"] else []))


def turret_line(d, each):
    return [f"**Turrets:** {len(each)}, {d['tshape'].lower()}, {' + '.join(str(n) for n in each)} guns, L/{d['barrel']}, raised to {d['telev']}°  "]


def air_card(d, r):
    return [f"**Gas:** {d['gas']}  ", f"**Weapons:** {d['mgs']} machine guns, {d['cannon']} light cannon, {d['seamines']} sea mines  "] + ([f"**Gun turrets:** {r['tur'].n} with {r['tur'].guns} × {d['tcal']:g} mm guns  "] if r["tur"].n else []) + (munitions.loaded(d, "bomb") if r["bombs"].n else [])


pick = lambda kind: {k: v for k, v in ship.PRESETS.items() if v["kind"] == kind}
for _k, _v in {"Warship": (ship.WARSHIP, pick("Warship"), SHIP_TABS), "Airship": (ship.AIRSHIP, pick("Airship"), AIR_TABS), "U-boat": (submarine.DEFAULT, submarine.PRESETS, submarine.TABS), "Helicopter": (vehicles.HELI, vehicles.HELI_PRESETS, vehicles.HELI_TABS),
               "Tank": (tank.DEFAULT, tank.PRESETS, tank.TABS), "Walker": (walker.DEFAULT, walker.PRESETS, walker.TABS), "Strider": (strider.DEFAULT, strider.PRESETS, strider.TABS), "Troop carrier": (vehicles.TROOP, vehicles.TROOP_PRESETS, vehicles.TROOP_TABS),
               "Small boat": (boats.DEFAULT, boats.PRESETS, boats.TABS), "Landing craft": (vehicles.CRAFT, vehicles.CRAFT_PRESETS, vehicles.CRAFT_TABS), "Rocket launcher": (rockets.LAUNCHER, rockets.LAUNCHER_PRESETS, rockets.LAUNCHER_TABS),
               "Fort": (forts.LAND, forts.LAND_PRESETS, forts.LAND_TABS), "Coastal fort": (forts.COAST, forts.COAST_PRESETS, forts.COAST_TABS)}.items():
    parts.equip(_k, *_v)
industry.parts_of = parts.prices
industry.big_gun_work = parts.comp.gun_work


def plain(d, r):
    """A design's results with standard parts, no magic and no atomic warhead. Work starts from these, so own parts and magic never count twice."""
    e = dict(d)
    if r.get("fit"):
        parts.settle(e, r["fit"])
    e.update({k: False for k in ("m_guns", "m_engine", "m_armour") if k in d}, **{k: parts.STANDARD[v] for k, v in parts.KEYS.items() if k in d})
    if d["kind"] in ("Missile", "Rocket launcher") and d["fill"] in ("Nuclear", "Hydrogen"):
        e["fill"] = "High explosive"
    return r if e == d else KINDS[d["kind"]].calc(e)


industry.plain = plain
with_parts = lambda card: lambda d, r: card(d, r) + parts.lines(d, r)  # names the engine, gun and so on that are fitted
KINDS = {
    "Warship": SimpleNamespace(DEFAULT=ship.WARSHIP, PRESETS=pick("Warship"), TABS={**SHIP_TABS, **air_group.TABS}, calc=ship.warship, stats=ship_stats, card=ship_card, service="navy", stack=True, good="She floats",
        views=lambda d, r: [("Side", ship_draw.warship_side(d, r), True), ("From above", ship_draw.warship_top(d, r), False)]),
    "Small boat": SimpleNamespace(DEFAULT=boats.DEFAULT, PRESETS=boats.PRESETS, TABS=boats.TABS, calc=boats.calc, stats=boats.stats, card=boats.card, views=boats.views, service="navy", stack=True, good="She floats"),
    "U-boat": SimpleNamespace(DEFAULT=submarine.DEFAULT, PRESETS=submarine.PRESETS, TABS=submarine.TABS, calc=submarine.calc, stats=submarine.stats, card=submarine.card, views=submarine.views,
        service="navy", stack=True, good="She dives, and comes back up"),
    "Airship": SimpleNamespace(DEFAULT=ship.AIRSHIP, PRESETS=pick("Airship"), TABS=AIR_TABS, calc=ship.airship, stats=air_stats, card=air_card, service="air", stack=False, good="It flies",
        views=lambda d, r: [("Side", ship_draw.airship_side(d, r), False), ("Front", ship_draw.airship_front(d, r), False)]),
    "Aircraft": SimpleNamespace(DEFAULT=aircraft.DEFAULT, PRESETS=aircraft.PRESETS, TABS=aircraft.TABS, calc=aircraft.calc, stats=aircraft.stats, card=aircraft.card, views=aircraft.views,
        service="air", stack=False, good="It flies"),
    "Helicopter": SimpleNamespace(DEFAULT=vehicles.HELI, PRESETS=vehicles.HELI_PRESETS, TABS=vehicles.HELI_TABS, calc=vehicles.heli_calc, stats=vehicles.heli_stats, card=vehicles.heli_card, views=vehicles.heli_views, service="air", stack=False, good="It flies"),
    "Tank": SimpleNamespace(DEFAULT=tank.DEFAULT, PRESETS=tank.PRESETS, TABS=tank.TABS, calc=tank.calc, stats=tank.stats, card=tank.card, views=tank.views, service="army", stack=False, good="It drives"),
    "Walker": SimpleNamespace(DEFAULT=walker.DEFAULT, PRESETS=walker.PRESETS, TABS=walker.TABS, calc=walker.calc, stats=walker.stats, card=walker.card, views=walker.views,
        service="army", stack=False, good="It walks"),
    "Strider": SimpleNamespace(DEFAULT=strider.DEFAULT, PRESETS=strider.PRESETS, TABS=strider.TABS, calc=strider.calc, stats=strider.stats, card=strider.card, views=strider.views, service="army", stack=False, good="It strides"),
    "Troop carrier": SimpleNamespace(DEFAULT=vehicles.TROOP, PRESETS=vehicles.TROOP_PRESETS, TABS=vehicles.TROOP_TABS, calc=vehicles.troop_calc, stats=vehicles.troop_stats, card=vehicles.troop_card, views=vehicles.troop_views, service="army", stack=False, good="It drives"),
    "Landing craft": SimpleNamespace(DEFAULT=vehicles.CRAFT, PRESETS=vehicles.CRAFT_PRESETS, TABS=vehicles.CRAFT_TABS, calc=vehicles.craft_calc, stats=vehicles.craft_stats, card=vehicles.craft_card, views=vehicles.craft_views, service="navy", stack=True, good="She floats"),
    "Rocket launcher": SimpleNamespace(DEFAULT=rockets.LAUNCHER, PRESETS=rockets.LAUNCHER_PRESETS, TABS=rockets.LAUNCHER_TABS, calc=rockets.launcher_calc, stats=rockets.launcher_stats, card=rockets.launcher_card, views=rockets.launcher_views, service="army", stack=False, good="Ready to fire"),
    "Missile": SimpleNamespace(DEFAULT=rockets.MISSILE, PRESETS=rockets.MISSILE_PRESETS, TABS=rockets.MISSILE_TABS, calc=rockets.missile_calc, stats=rockets.missile_stats, card=rockets.missile_card, views=rockets.missile_views, service="army", stack=False, good="Ready to launch"),
    "Artillery": SimpleNamespace(DEFAULT=artillery.DEFAULT, PRESETS=artillery.PRESETS, TABS=artillery.TABS, calc=artillery.calc, stats=artillery.stats, card=artillery.card, views=artillery.views,
        service="army", stack=False, good="Ready to fire"),
    "Fort": SimpleNamespace(DEFAULT=forts.LAND, PRESETS=forts.LAND_PRESETS, TABS=forts.LAND_TABS, calc=forts.calc, stats=forts.stats, card=forts.card, views=forts.views, service="army", stack=False, good="It stands"),
    "Coastal fort": SimpleNamespace(DEFAULT=forts.COAST, PRESETS=forts.COAST_PRESETS, TABS=forts.COAST_TABS, calc=forts.calc, stats=forts.stats, card=forts.card, views=forts.views, service="army", stack=False, good="It stands"),
    "Small arm": SimpleNamespace(DEFAULT=arms.GUN, PRESETS=arms.GUN_PRESETS, TABS=arms.GUN_TABS, calc=arms.gun_calc, stats=arms.gun_stats, card=arms.gun_card, views=arms.gun_views, service="army", stack=False, good="It works"),
    "Grenade": SimpleNamespace(DEFAULT=arms.GRENADE, PRESETS=arms.GRENADE_PRESETS, TABS=arms.GRENADE_TABS, calc=arms.grenade_calc, stats=arms.grenade_stats, card=arms.grenade_card, views=arms.grenade_views, service="army", stack=False, good="It works"),
    "Flamethrower": SimpleNamespace(DEFAULT=arms.FLAME, PRESETS=arms.FLAME_PRESETS, TABS=arms.FLAME_TABS, calc=arms.flame_calc, stats=arms.flame_stats, card=arms.flame_card, views=arms.flame_views, service="army", stack=False, good="It works"),
    "Anti-tank launcher": SimpleNamespace(DEFAULT=rockets.AT, PRESETS=rockets.AT_PRESETS, TABS=rockets.AT_TABS, calc=rockets.at_calc, stats=rockets.at_stats, card=rockets.at_card, views=rockets.at_views, service="army", stack=False, good="It works"),
    "Shell": SimpleNamespace(DEFAULT=munitions.SHELL, PRESETS=munitions.SHELL_PRESETS, TABS=munitions.SHELL_TABS, calc=munitions.shell_calc, stats=munitions.shell_stats, card=munitions.shell_card, views=munitions.shell_views, service="army", stack=True, good="It works"),
    "Bomb": SimpleNamespace(DEFAULT=munitions.BOMB, PRESETS=munitions.BOMB_PRESETS, TABS=munitions.BOMB_TABS, calc=munitions.bomb_calc, stats=munitions.bomb_stats, card=munitions.bomb_card, views=munitions.bomb_views, service="air", stack=False, good="It works"),
    "Torpedo": SimpleNamespace(DEFAULT=munitions.TORP, PRESETS=munitions.TORP_PRESETS, TABS=munitions.TORP_TABS, calc=munitions.torp_calc, stats=munitions.torp_stats, card=munitions.torp_card, views=munitions.torp_views, service="navy", stack=True, good="It runs"),
}
for _k in KINDS:
    KINDS[_k].card = with_parts(KINDS[_k].card)
for _k, (_d, _p, _t, _c, _s, _l, _w, _g) in parts.SPECS.items():
    KINDS[_k] = SimpleNamespace(DEFAULT=_d, PRESETS=_p, TABS=_t, calc=_c, stats=_s, card=_l, views=_w, service="army", stack=_k == "Suspension", good=_g)
WEAPONS = ("Artillery", "Small arm", "Grenade", "Flamethrower", "Anti-tank launcher", "Shell", "Bomb", "Torpedo")  # named like "Olive 98", and only the weapon itself can be enchanted
MAGIC_WEAPON = [("m_guns", "Enchanted (flies straighter, hits twice as hard)")]
MAGIC_FORT = [("m_engine", "Enchanted generators (twice the power)"), ("m_guns", "Enchanted guns (hit twice as hard)"), ("m_armour", "Enchanted walls (much tougher)")]
MAGIC_TORP = [("m_guns", "Enchanted warhead (steers itself, hits harder)"), ("m_engine", "Enchanted engine (half the weight)")]
CONTROLS = {k: dict(v.TABS) if k in parts.PARTS else {**v.TABS, "Magic": MAGIC_TORP if k == "Torpedo" else MAGIC_FORT if k in parts.FORTS else MAGIC_WEAPON if k in WEAPONS else MAGIC} for k, v in KINDS.items()}


PREFIXED = ("Warship", "Small boat", "U-boat", "Airship", "Landing craft")  # ships get their navy's prefix, like UNS


def make_name(kind, nation):
    if kind in WEAPONS + parts.PARTS or kind in ("Rocket launcher", "Missile"):
        return f"{random.choice(NATIONS[nation]['first'])} {random.choice([84, 88, 91, 95, 96, 98, 99, '00', '01'])}"
    if kind in parts.FORTS:
        return f"Fort {random_name(nation)}"
    return random_name(nation)


def calculate(d):
    r = KINDS[d["kind"]].calc(d)
    if r.get("fit") and d["kind"] not in parts.PARTS:
        parts.settle(d, r["fit"])  # shows the power, calibre and so on that its parts give it
    r["worth"] = r["cost"]  # how much a side minds losing it, for the battle tester
    industry.rate(d, r, [k for k, *_ in CONTROLS[d["kind"]].get("Magic", [])])
    r["needs"] = research.needs(d, r)
    r["missing"] = research.missing(d["nation"], r["needs"])
    if r["missing"] and research.STATE["strict"]:
        r["bad"].append(f"{d['nation']} hasn't researched {r['missing'][0]}" + (f" and {len(r['missing']) - 1} more." if len(r["missing"]) > 1 else "."))
        r["ok"] = False
    return r


def bounds(shapes):
    xs, ys = [], []
    for k, p, *_ in shapes:
        if k == "oval":
            xs += [p[0], p[2]]
            ys += [p[1], p[3]]
        else:
            xs += [a for a, _ in p]
            ys += [b for _, b in p]
    return min(xs), min(ys), max(xs), max(ys)


def layout(d, r, width, height, vs=None, zoom=lambda k: k, pad=22):
    """Places the views on a sheet: [(x, y, scale, shapes, water)], with y growing downward.

    zoom gets the scale that just fits and returns the one to use."""
    kind = KINDS[d["kind"]]
    vs = vs or kind.views(d, r)
    bs = [bounds(s) for _, s, _ in vs]
    out = []
    if kind.stack:
        w = max(b[2] - b[0] for b in bs)
        h = sum(b[3] - b[1] for b in bs)
        k = zoom(min((width - 2 * pad) / w, (height - (2 + len(vs)) * pad) / h))
        gap = max(0, (height - 2 * pad - k * h) / 3 / max(1, len(vs) - 1))
        y = pad + gap * 0.6
        for (_, s, wat), b in zip(vs, bs):
            out.append(((width - k * (b[0] + b[2])) / 2, y + k * b[3], k, s, wat))
            y += k * (b[3] - b[1]) + gap + pad / 2
        return out
    w = sum(b[2] - b[0] for b in bs)
    h = max(b[3] - b[1] for b in bs)
    gaps = 2 * pad * (len(vs) - 1)
    k = zoom(min((width - 2 * pad - gaps) / w, (height - 3 * pad) / h))
    left = (width - k * w - gaps) / 2
    for (_, s, wat), b in zip(vs, bs):
        out.append((left - k * b[0], height / 2 + k * (b[1] + b[3]) / 2, k, s, wat))
        left += k * (b[2] - b[0]) + 2 * pad
    return out


def corner_flag(d, width, size):
    """The full flag for the top right corner, already in sheet pixels (y pointing up from the top)."""
    return flag(width - size - 16, -14, size, d["nation"], KINDS[d["kind"]].service)


def to_svg(d, r, width=1600, height=900, vs=None, key=()):
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">', f'<rect width="{width}" height="{height}" fill="{PAPER}"/>',
           f'<text x="30" y="56" font-family="Georgia, serif" font-size="38" fill="{INK}">{escape(d["name"])}</text>',
           f'<text x="30" y="90" font-family="Georgia, serif" font-size="21" fill="{SOFT}">{escape(r["type"])}, {escape(d["nation"])}</text>']

    def put(shapes, tx, ty, k):
        for kind, p, *st in shapes:
            if kind == "frame":  # only sets the size of the picture
                continue
            if kind == "oval":
                x0, y0, x1, y1 = p
                edge = f' stroke="{st[1]}" stroke-width="{st[2]}"' if st[2] else ""
                out.append(f'<ellipse cx="{tx + k * (x0 + x1) / 2:.1f}" cy="{ty - k * (y0 + y1) / 2:.1f}" rx="{k * (x1 - x0) / 2:.1f}" ry="{k * (y1 - y0) / 2:.1f}" fill="{st[0]}"{edge}/>')
                continue
            pts = " ".join(f"{tx + k * x:.1f},{ty - k * y:.1f}" for x, y in p)
            if kind == "poly":
                edge = f' stroke="{st[1]}" stroke-width="{st[2]}" stroke-linejoin="round"' if st[2] else ' fill-rule="evenodd"'
                out.append(f'<polygon points="{pts}" fill="{st[0]}"{edge}/>')
            else:
                out.append(f'<polyline points="{pts}" fill="none" stroke="{st[0]}" stroke-width="{st[1] * (k if kind == "thick" else 1):.2f}"/>')

    top = 140
    for i, (colour, text) in enumerate(key):
        out.append(f'<rect x="{30 + 400 * i}" y="{height - 34}" width="20" height="20" fill="{colour}" stroke="{INK}"/><text x="{58 + 400 * i}" y="{height - 17}" font-family="Georgia, serif" font-size="20" fill="{INK}">{escape(text)}</text>')
    placed = layout(d, r, width, height - top - (30 if key else 0), vs)
    for (title, _, _), (tx, ty, k, shapes, _) in zip(vs or [], placed):
        out.append(f'<text x="30" y="{ty + top - k * bounds(shapes)[3] - 6:.0f}" font-family="Georgia, serif" font-size="18" fill="{SOFT}">{escape(title)}</text>')
    for tx, ty, k, shapes, water in placed:
        if water:
            out.append(f'<line x1="0" y1="{ty + top:.1f}" x2="{width}" y2="{ty + top:.1f}" stroke="#4F86A6" stroke-width="2"/>')
        put(shapes, tx, ty + top, k)
    put(corner_flag(d, width, 190), 0, 0, 1)
    return "\n".join(out + ["</svg>"])
