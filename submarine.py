"""U-boats: maths and drawing. Tuned against UB III, U-139 and Type VII boats."""
import math

import munitions as ammo
import parts as kit
import turrets
from ballistics import shot_range, speed
from nations import NATIONS, flag
from ship_draw import line, oval, poly, rect
from ship_model import gun_weight, mage_time

MOUNTS = {"Open gun": (1.0, 0.0), "Gun with a shield": (1.12, 0.02), "Watertight turret": (1.7, 0.05)}  # weight, drag underwater
TOWERS = {"Low and small": (0.82, 0.8), "Normal": (1.0, 1.0), "Tall": (1.0, 1.35), "Long, with gun platforms": (1.45, 1.0)}  # length, height
DEFAULT = dict(tshape="Round drum", tsize=100, theight=100, tslope=10, telev=40, tback=False, trange=False, tcup=False, tline=turrets.SIDE, tturn=turrets.HAND, tarm=100, mount="Open gun", nguns=1, per=1, barrel=45, tower="Normal", shell=ammo.STD_SHELL, shell2=ammo.NONE, torp=ammo.STD_TORP, kind="U-boat", name="New boat", nation="Union", length=58, width=5.8, depth=60, speed=14, subspeed=8, fuel=60, battery=48,
    bow=4, stern=1, torps=10, gun=8.8, aa=1, mines=0, hydro=True, radio=True, periscope=True, net=False, snorkel=False, nuclear=False,
    m_engine=False, m_guns=False, m_armour=False, mages=15)
PRESETS = {
    "Coastal U-boat": dict(DEFAULT, length=36, width=4.4, depth=50, speed=9, subspeed=6, fuel=12, battery=18, bow=2, stern=0, torps=4, gun=0, aa=1),
    "Attack U-boat": dict(DEFAULT),
    "Cruiser U-boat": dict(DEFAULT, length=92, width=8.8, depth=75, speed=16, subspeed=8, fuel=260, battery=110, bow=4, stern=2, torps=19, gun=15, aa=2, nguns=2, mount="Gun with a shield"),
    "Minelaying U-boat": dict(DEFAULT, length=66, width=6.6, speed=12, subspeed=7, fuel=95, battery=55, bow=2, stern=0, torps=4, mines=36, gun=10.5),
    "Snorkel U-boat": dict(DEFAULT, length=76, width=6.8, depth=120, speed=15, subspeed=10, fuel=70, battery=85, bow=6, stern=0, torps=18, gun=0, snorkel=True),
    "Nuclear U-boat": dict(DEFAULT, length=104, width=9.8, depth=150, speed=16, subspeed=22, fuel=20, battery=60, bow=6, stern=2, torps=22, gun=0, aa=0, nuclear=True),
}
TABS = {
    "Hull": [("length", "Length", 25, 125, 1, "m"), ("width", "Width", 3, 11, 0.1, "m"), ("depth", "Safe diving depth", 30, 150, 5, "m")],
    "Engines": [("speed", "Speed on the surface", 6, 24, 0.5, "knots"), ("subspeed", "Speed underwater", 3, 32, 0.5, "knots"), ("fuel", "Diesel fuel", 2, 400, 1, "t"), ("battery", "Batteries", 5, 250, 1, "t")],
    "Weapons": [("bow", "Torpedo tubes in front", 0, 6, 1, ""), ("stern", "Torpedo tubes at the back", 0, 4, 1, ""), ("torps", "Torpedoes", 0, 30, 1, ""),
                ("mines", "Mines", 0, 90, 1, ""), ("gun", "Deck gun calibre (0 for none)", 0, 30, 0.1, "cm"), ("aa", "Anti-aircraft guns", 0, 6, 1, "")],
    "Deck guns": [("mount", "Mount", list(MOUNTS)), ("nguns", "Deck guns (the second goes behind)", 1, 2, 1, ""), ("per", "Barrels on each", 1, 2, 1, ""), ("barrel", "Barrel length, in calibres", 15, 60, 1, "cal"), ("telev", "Highest gun angle", 5, 85, 1, "°"), ("tshape", "Turret shape (watertight turret)", list(turrets.SHAPES)),
                  ("tsize", "Turret size", 70, 180, 1, "%"), ("theight", "Turret height", 60, 180, 1, "%"), ("tower", "Conning tower", list(TOWERS))],
    "Ammo": [("torp", "Torpedo", ammo.TORPS), *ammo.SHELL_ROWS],
    "Tech": [("hydro", "Hydrophones (hear ships while hidden)"), ("radio", "Long-range radio"), ("periscope", "Attack periscope"), ("net", "Net cutters on the bow"), ("snorkel", "Air mast (runs the diesels underwater)"), ("nuclear", "Uranium reactor (never needs air)")],
}


@kit.install
def calc(d):
    fit, bad = d["fit"], []
    mill, piece = fit.mill, fit.gun
    L, W = d["length"], d["width"]
    D = 0.284 * L * W**2
    Ds = D * 1.2
    T = 0.72 * W
    fr = d["speed"] * 0.5144 / math.sqrt(9.81 * L)
    hp = D ** (2 / 3) * d["speed"] ** 3 / max(40, 160 - 260 * max(0, fr - 0.36))
    fx, tp = ammo.shells(d), ammo.torpedo(d)
    nguns = d["nguns"] if d["gun"] else 0
    mw, drag = MOUNTS[d["mount"]]
    tur = turrets.calc(d, 6)
    tl, thigh = TOWERS[d["tower"]]
    drag = 1 + nguns * drag * d["tsize"] / 100 + 0.06 * (tl * thigh - 1)
    ehp = Ds ** (2 / 3) * d["subspeed"] ** 3 / 50 * drag
    f = 0.5 if d["m_engine"] else 1
    hull = 0.36 * D * (0.7 + 0.3 * d["depth"] / 100)
    fittings = 0.25 * D + 6
    engines = f * (0.034 * hp + 0.030 * ehp)
    if d["nuclear"]:  # one plant drives her above and below
        engines = f * (0.011 * max(hp, ehp) + 180)
    if mill:
        engines = kit.count_engines(d, f * (max(hp, ehp) if d["nuclear"] else hp), bad, 4) * mill.t * (0.75 if d["nuclear"] else 1.25) + (20 if d["nuclear"] else f * 0.030 * ehp)
    tubes = d["bow"] + d["stern"]
    big = d["mount"] == "Watertight turret"
    gun = nguns * d["per"] * (gun_weight(d["gun"], 1) * 0.7 * (0.4 + 0.6 * d["barrel"] / 45) * piece.weight * (1.1 if fit.turret else mw * (tur.weight * tur.size**2 if big else 1)) + 200 * 0.0159 * d["gun"] ** 3 * 1.6 * fx.weight / 1000)
    gun += nguns * kit.turret(d, 0)
    far = shot_range(d["gun"], speed(d["barrel"], 1.63), d["telev"]) * 0.75 * fx.reach * piece.reach if nguns else 0
    weapons = tubes * 4 * (tp.dia / 53) ** 2 + d["torps"] * tp.kg / 1000 + d["mines"] * 0.95 + gun + d["aa"] * 0.6
    tech = 2.0 * d["hydro"] + 1.2 * d["radio"] + 0.8 * d["periscope"] + 0.5 * d["net"] + 3 * d["snorkel"]
    parts = {"Hull and fittings": hull + fittings, "Engines": engines, "Fuel": 0 if d["nuclear"] else d["fuel"], "Batteries": d["battery"], "Weapons": weapons, "Tech": tech}
    total = sum(parts.values())
    spare = D - total
    kwh = d["battery"] * 27
    slow = 4.0
    draw4 = (Ds ** (2 / 3) * slow**3 / 50 * drag + 6 + D / 60) * 0.746 / 0.8
    drawtop = (ehp + 6 + D / 60) * 0.746 / 0.8
    under = kwh / draw4 * slow
    sprint = 0.55 * kwh / drawtop
    if d["nuclear"]:
        under, sprint = 60000, 24 * 60
    cruise = 8.0
    reach = d["fuel"] / ((D ** (2 / 3) * cruise**3 / 160 * 1.15 + D * 0.03) * (mill.burn * 0.0013 if mill and mill.burn else 0.00023)) * cruise
    if d["nuclear"]:
        reach = 60000
    crew = 0.115 * D**0.90 + 4 if D < 900 else 8 + D * 0.0445
    dive = 22 + D / 55
    n = d["m_engine"] + d["m_guns"] + d["m_armour"]
    boost = 3 ** (n / 3)
    power = ((min(1, tubes / 8) * 30 + min(1, d["torps"] / 20) * 20) * min(1.8, tp.use) + min(1, d["mines"] / 40) * 15 + min(1, under / 150) * 12
             + min(1, d["depth"] / 120) * 10 + min(1, d["speed"] / 20) * 8 + min(1, nguns * d["per"] * d["gun"] / 15) * 5 * ammo.score(fx) * piece.fire) * boost * (1 + 0.08 * d["hydro"] + 0.05 * d["radio"] + 0.06 * d["snorkel"] + 0.5 * d["nuclear"]) * (1 + max(0, d["subspeed"] - 10) * 0.03)
    if not d["periscope"]:
        power *= 0.6
    hours = weapons * 700 * d["m_guns"] + engines * 900 * d["m_engine"] + hull * 220 * d["m_armour"]
    warn = []
    if spare < 0:
        bad.append(f"Too heavy by {-spare:,.0f} tonnes: she would sink and stay down.")
    elif spare > 0.12 * D:
        warn.append(f"{spare:,.0f} tonnes unused. Add fuel, batteries or torpedoes.")
    if L / W < 6.5:
        warn.append("Short and fat, so she's slow and noisy underwater.")
    if L / W > 14:
        bad.append("Too long and thin: the hull would snap in a crash dive.")
    if tubes and d["torps"] < tubes:
        warn.append("Fewer torpedoes than tubes.")
    if d["torps"] and not tubes:
        bad.append("Torpedoes, but no tubes to fire them.")
    if tubes * 4.5 * (tp.dia / 53) ** 2 > W * 5.2 + 6:
        bad.append("Too many torpedo tubes to fit in this hull.")
    if tubes and tp.long * 1.9 > L * 0.42:
        bad.append(f"The torpedoes are {tp.long:g} m long, which is too long to load in this boat.")
    if tubes:
        ammo.torp_faults(tp, bad)
    if nguns:
        ammo.shell_faults(d, bad)
        if big:
            turrets.faults(tur, bad, warn)
            if turret_half(d) * 2 > W * 0.8:
                bad.append("The gun turret is too wide for the deck.")
    if d["mines"] > D / 12:
        bad.append(f"No room for {d['mines']} mines. This boat holds about {int(D / 12)}.")
    if d["gun"] * d["per"] ** 0.4 > 1.95 * W:
        bad.append("The deck gun is too big: firing it would roll her over.")
    if d["depth"] > 100 and not d["snorkel"] and not d["nuclear"]:
        warn.append("Deeper than any 1920s boat has safely gone.")
    if dive > 50:
        warn.append(f"Slow to dive: {dive:.0f} seconds with aircraft overhead is a long time.")
    if sprint < 0.7:
        warn.append("The batteries go flat in under 45 minutes at top speed.")
    if not d["periscope"]:
        warn.append("No periscope: she has to surface to aim.")
    if d["snorkel"]:
        warn.append("Waves can shut the air mast and suck the air out of the crew's lungs.")
    if d["nuclear"] and d["snorkel"]:
        warn.append("A reactor needs no air, so the air mast is dead weight.")
    kind = "Nuclear U-boat" if d["nuclear"] else "Minelaying U-boat" if d["mines"] >= 12 and d["mines"] > d["torps"] else "Coastal U-boat" if D < 350 else "Cruiser U-boat" if D > 1300 else "Attack U-boat"
    return dict(ok=not bad, bad=bad, warn=warn, parts=parts, capacity=D, total=total, spare=spare, type=kind, submerged=Ds, draught=T, hp=hp, ehp=ehp,
        under=under, sprint=sprint, reach=reach, crew=round(crew), dive=dive, tubes=tubes, power=power, nguns=nguns, far=far,
        hints={"Deck guns": (f"{nguns * d['per']} × {d['gun']:g} cm, reaching {far:.1f} km. " if nguns else "No deck gun. Set a calibre in the Weapons tab. ") + f"Drag underwater: {(drag - 1) * 100:+.0f}%.", "Ammo": tp.note + (" Deck gun: " + ammo.shell_note(fx) if nguns else "")}, hours=hours, years=mage_time(hours, d["mages"]),
        months=5 + 0.35 * math.sqrt(D), cost=hull * 1.6 + fittings * 2 + engines * 6 + weapons * 5 + tech * 8)


def turret_half(d):
    return (0.75 + 0.075 * d["gun"]) * d["tsize"] / 100 * (1 + 0.15 * (d["per"] - 1))


def stats(d, r, money, imbue):
    return [("Surfaced / submerged", f"{r['capacity']:,.0f} / {r['submerged']:,.0f} t"), ("Crew", f"{r['crew']}"), ("Surface / underwater", f"{d['speed']:g} / {d['subspeed']:g} knots"),
            ("Range on the surface", "Years" if d["nuclear"] else f"{r['reach'] * 1.852:,.0f} km"), ("Range underwater", "Months" if d["nuclear"] else f"{r['under'] * 1.852:,.0f} km"), ("Flat out underwater", "As long as you like" if d["nuclear"] else f"{r['sprint'] * 60:.0f} minutes"),
            ("Crash dive", f"{r['dive']:.0f} seconds"), ("Safe depth", f"{d['depth']} m"), ("Torpedoes", f"{d['torps']} from {r['tubes']} tubes"),
            ("Build time and cost", f"{r['months']:.0f} months, {money(r['cost'])}"), ("Imbuing time", imbue(r)), ("Combat rating", f"{r['power']:.0f}")]


def card(d, r):
    out = [f"**Deck guns:** {r['nguns'] * d['per']} × {d['gun']:g} cm, {d['mount'].lower()}  " if r["nguns"] else "**Deck gun:** none  "]
    out += ammo.loaded(d, *(["torp"] if r["tubes"] else []), *(["shell", "shell2"] if r["nguns"] else []))
    if d["mines"]:
        out.append(f"**Mines:** {d['mines']}  ")
    return out + [f"**Engines:** {max(r['hp'], r['ehp']):,.0f} hp from a uranium reactor  " if d["nuclear"] else f"**Engines:** {r['hp']:,.0f} hp diesel, {r['ehp']:,.0f} hp electric  "]


def views(d, r):
    L, W, T = d["length"], d["width"], r["draught"]
    n = NATIONS[d["nation"]]
    hullc, up, dark = n["hull"], n["upper"], n["dark"]
    top = W * 0.30  # deck above the water
    s = []
    s.append(poly([(0, top * 0.35), (L * 0.10, top * 0.9), (L * 0.35, top), (L * 0.75, top), (L * 0.93, top * 1.35), (L * 0.985, top * 1.5), (L, top * 0.7), (L * 0.985, -T * 0.25),
                   (L * 0.95, -T * 0.6), (L * 0.88, -T * 0.92), (L * 0.78, -T), (L * 0.28, -T), (L * 0.15, -T * 0.8), (L * 0.05, -T * 0.35)], hullc))
    s.append(poly([(L * 0.012, 0), (L * 0.993, 0), (L * 0.985, -T * 0.25), (L * 0.95, -T * 0.6), (L * 0.88, -T * 0.92), (L * 0.78, -T), (L * 0.28, -T), (L * 0.15, -T * 0.8), (L * 0.05, -T * 0.35)], "#5B2C25"))
    s.append(poly([(L * 0.2, -T * 0.02), (L * 0.8, -T * 0.02), (L * 0.77, -T * 0.42), (L * 0.23, -T * 0.42)], hullc))  # ballast tank
    for i in range(int(L * 0.5 / 1.6)):
        x = L * 0.24 + i * 1.6
        s.append(line([(x, top * 0.55), (x + 0.7, top * 0.55)], dark, 2))
    s += [oval(L * 0.055, -T * 0.55, 0.22, W * 0.14, "#B08A3C"), poly([(L * 0.0, -T * 0.2), (L * 0.03, -T * 0.3), (L * 0.03, -T * 0.85), (L * 0.005, -T * 0.85)], dark)]
    s += [poly([(L * 0.075, -T * 0.5), (L * 0.12, -T * 0.45), (L * 0.12, -T * 0.55), (L * 0.075, -T * 0.6)], dark), poly([(L * 0.89, -T * 0.45), (L * 0.935, -T * 0.4), (L * 0.935, -T * 0.5), (L * 0.89, -T * 0.55)], dark)]
    for i in range(min(3, (d["bow"] + 1) // 2)):
        s.append(oval(L * 0.968, -T * (0.12 + 0.17 * i), 0.5, 0.3, "#14181B"))
    for i in range(min(2, (d["stern"] + 1) // 2)):
        s.append(oval(L * 0.045, -T * (0.08 + 0.15 * i), 0.5, 0.25, "#14181B"))
    u = 3.4 + L * 0.03
    tl, hi = TOWERS[d["tower"]]
    u0, u1 = u * tl, u * hi  # length and height of the tower
    cx = L * 0.56
    long = tl > 1.2
    s.append(poly([(cx - u0 * 0.75, top), (cx + u0 * 0.55, top), (cx + u0 * 0.42, top + u1 * 0.42), (cx - u0 * 0.42, top + u1 * 0.42), (cx - u0 * 0.45, top + u1 * 0.22), (cx - u0 * 0.8, top + u1 * 0.2)], up))
    roof = top + u1 * 0.42
    if d["periscope"]:
        s.append(line([(cx + u * 0.1, roof), (cx + u * 0.1, roof + u * 0.58)], dark, 3))
    s.append(line([(cx - u * 0.12, roof), (cx - u * 0.12, roof + u * 0.43)], dark, 2))
    if d["snorkel"]:
        s += [line([(cx - u * 0.3, roof), (cx - u * 0.3, roof + u * 0.63)], up, 5), rect(cx - u * 0.38, roof + u * 0.56, cx - u * 0.22, roof + u * 0.70, dark)]
    if d["radio"]:
        s.append(line([(L * 0.97, top * 1.4), (cx, roof + u * 0.08), (L * 0.06, top * 0.8)], dark, 1))
    if d["aa"]:
        for i in range(min(4 if long else 2, d["aa"])):
            x = cx - u0 * 0.60 - u * 0.12 * i if i < 2 or not long else cx + u0 * 0.30 - u * 0.12 * (i - 2)
            y = top + u1 * 0.22 if i < 2 or not long else roof
            s.append(line([(x, y), (x, y + u * 0.14), (x - u * 0.13 - 0.5, y + u * 0.33)], dark, 2))
    ahead, behind = cx + u0 * 0.55 + u * 0.35, cx - u0 * 0.8 - u * 0.30
    if d["gun"]:
        g = d["gun"]
        barrel = g / 100 * d["barrel"] * 0.9
        half, tall = turret_half(d), (0.9 + 0.05 * g) * d["theight"] / 100
        for x, f in ((ahead + half * 0.6, 1), (behind - half * 0.6, -1))[: r["nguns"]]:
            if d["mount"] == "Watertight turret":
                s += turrets.barrels_side(d, 1, x + f * half * 0.6, top + tall * 0.5, barrel, max(0.12, g * 0.02), 3, f, dark) + turrets.side(d, x, top, half, tall, f, up, hullc)
            else:
                s += turrets.barrels_side(d, 1, x, top + 1.25, barrel, max(0.12, g * 0.02), 5, f, dark)
                s += [rect(x - 0.45, top, x + 0.45, top + 1.0, dark), rect(x - 0.6, top + 0.95, x + 0.5, top + 1.45, up)]
                if d["mount"] == "Gun with a shield":
                    s.append(poly([(x + f * 0.65, top + 0.6), (x + f * 0.85, top + 0.6), (x + f * 0.55, top + 2.2), (x - f * 0.5, top + 2.3), (x - f * 0.5, top + 2.15), (x + f * 0.40, top + 2.05)], up))
    if d["net"]:
        s.append(poly([(L * 0.955, top * 1.45), (L * 0.985, top * 1.5), (L * 0.98, top * 1.5 + 1.1), (L * 0.97, top * 1.5 + 0.6), (L * 0.962, top * 1.5 + 0.9)], dark))
    if d["hydro"]:
        s.append(oval(L * 0.94, -T * 0.72, 0.7, 0.35, "#D9A441"))
    s += flag(cx - u0 * 0.45, roof + u * 0.53, u * 0.6, d["nation"], "navy", True) + [line([(cx - u0 * 0.45, top + u1 * 0.2), (cx - u0 * 0.45, roof + u * 0.53)], dark, 2)]
    if d["mines"]:
        for i in range(min(8, 1 + d["mines"] // 5)):
            x = min(L * 0.30, behind - 2 - 4 * (r["nguns"] > 1)) - i * 1.7
            s.append(oval(x, top + 0.55, 0.55, 0.55, "#2B2B2B"))
    # from above
    t = []
    half = W / 2
    out = [(L * i / 50, half * (1 - abs(2 * i / 50 - 1) ** 2.6) ** 0.8) for i in range(51)]
    t.append(poly(out + [(x, -y) for x, y in reversed(out)], hullc))
    deck = [(x, y * 0.45) for x, y in out]
    t.append(poly(deck + [(x, -y) for x, y in reversed(deck)], dark))
    t += [poly([(L * 0.86, -half * 1.15), (L * 0.89, -half * 1.15), (L * 0.89, half * 1.15), (L * 0.86, half * 1.15)], up), poly([(L * 0.07, -half * 0.95), (L * 0.10, -half * 0.95), (L * 0.10, half * 0.95), (L * 0.07, half * 0.95)], up)]
    t += [oval(cx - u0 * 0.1, 0, u0 * 0.62, half * 0.55, up), oval(cx + u0 * 0.05, 0, u0 * 0.3, half * 0.3, dark)]
    if d["gun"]:
        g = d["gun"]
        size = turret_half(d)
        for x, f in ((ahead + size * 0.6, 1), (behind - size * 0.6, -1))[: r["nguns"]]:
            for k in ((-0.2, 0.2) if d["per"] > 1 else (0,)):
                t.append(("thick", [(x, k * size), (x + f * (size * 0.6 + g / 100 * d["barrel"] * 0.9), k * size)], up, max(0.14, g * 0.02)))
            if d["mount"] == "Watertight turret":
                t += turrets.top(d, x, 0, size, size * 0.85, f, up, hullc)
            else:
                t.append(oval(x, 0, 0.9, 0.8, up))
    if d["mines"]:
        for i in range(min(8, 1 + d["mines"] // 5)):
            t += [oval(L * 0.30 - i * 1.7, sg * half * 0.22, 0.5, 0.5, "#8A8270") for sg in (-1, 1)]
    return [("Side", s, True), ("From above", t, False)]
