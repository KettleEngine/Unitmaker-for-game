"""Tanks and armoured cars: maths and drawing. Tuned against the FT, Medium Mark II, Mark V and A1E1."""
import math

import munitions as ammo
import parts as kit
import turrets
from aircraft import person, roundel
from ballistics import CANNON, GUN_TYPES, HOWITZER, aim, blast, punch, shot_range, speed
from nations import NATIONS, flag
from ship_draw import line, oval, poly, rect
from ship_model import mage_time

LAYOUTS = ["Turret on top", "Guns in the sides", "Armoured car (wheels)", "Gun carrier (tracks)", "Gun carrier (wheels)"]
DEFAULT = dict(turrets.DEFAULTS, tpos=46, shell=ammo.STD_SHELL, shell2=ammo.NONE, bullets=ammo.BALL, minit=0, kind="Tank", name="New tank", nation="Union", layout="Turret on top", length=5.6, width=2.7, height=2.6, track=38, front=16, side=12, hp=110, sprung=True, fuel=350,
    gun=4.7, guns=1, mgs=3, flame=False, crew=5, alloy=False, sloped=False, diesel=False, stab=False, night=False, nbc=False, amphib=False, sealed=False, radio=False, smoke=False, mineroller=False, bundle=False, light=False, wheels=4, wheelsize=90, guntype=CANNON, barrel=30, mgcal=7.9, topmgs=0, opentop=False,
    m_engine=False, m_guns=False, m_armour=False, mages=6)
PRESETS = {
    "Light tank": dict(DEFAULT, length=4.6, width=1.9, height=2.2, track=32, front=20, side=14, hp=60, fuel=130, gun=3.7, mgs=1, crew=2),
    "Medium tank": dict(DEFAULT),
    "Trench tank": dict(DEFAULT, layout="Guns in the sides", length=8.1, width=3.4, height=2.7, track=60, front=16, side=12, hp=190, sprung=False, fuel=420, gun=5.7, guns=2, mgs=5, crew=8, bundle=True),
    "Heavy tank (experimental)": dict(DEFAULT, length=8.2, width=3.1, height=2.9, track=65, front=35, side=25, hp=420, fuel=900, gun=7.5, mgs=2, minit=4, crew=9, tpos=44, radio=True),
    "NOD assault tank": dict(DEFAULT, length=6.4, width=2.9, track=50, front=22, side=16, hp=170, gun=5.7, mgs=3, crew=5, sealed=True, flame=True, smoke=True),
    "Armoured car": dict(DEFAULT, tpos=40, layout="Armoured car (wheels)", length=5.0, width=1.95, height=2.5, track=22, front=9, side=8, hp=85, fuel=120, gun=0, guns=0, mgs=2, crew=3, radio=True),
    "Six-wheeled armoured car": dict(DEFAULT, tpos=40, layout="Armoured car (wheels)", length=5.8, width=2.2, height=2.5, track=26, front=12, side=9, hp=120, fuel=170, gun=3.7, mgs=2, crew=4, radio=True, wheels=6, wheelsize=95),
    "Self-propelled howitzer": dict(DEFAULT, layout="Gun carrier (tracks)", length=6.0, width=2.8, height=2.4, track=45, front=14, side=10, hp=180, fuel=380, gun=15, barrel=17, guntype=HOWITZER, telev=55, mgs=0, topmgs=1, crew=6, opentop=True),
    "Tank hunter": dict(DEFAULT, layout="Gun carrier (tracks)", length=5.4, width=2.5, height=2.1, track=40, front=25, side=12, hp=160, fuel=300, gun=7.5, barrel=42, telev=20, shell="Armour-piercing shell", shell2="High explosive shell", mgs=1, crew=4, opentop=True),
    "Gun truck": dict(DEFAULT, layout="Gun carrier (wheels)", length=6.6, width=2.3, height=2.4, track=28, front=8, side=7, hp=130, fuel=220, gun=7.7, barrel=27, telev=22, mgs=0, topmgs=2, crew=5, opentop=True, wheels=6, wheelsize=100),
    "Eight-wheeled heavy car": dict(DEFAULT, tpos=40, layout="Armoured car (wheels)", length=7.2, width=2.5, height=2.6, track=32, front=18, side=12, hp=220, fuel=300, gun=5.7, mgs=3, crew=5, radio=True, wheels=8, wheelsize=110),
    "Sloped medium tank": dict(DEFAULT, length=6.2, width=3.0, height=2.6, track=52, front=48, side=40, hp=500, fuel=650, gun=7.6, barrel=41, tslope=30, mgs=2, crew=5, radio=True, diesel=True, alloy=True, sloped=True),
    "Main battle tank": dict(DEFAULT, length=7.0, width=3.4, height=2.6, track=62, front=110, side=50, hp=850, fuel=900, gun=10, barrel=55, tslope=35, tshape="Dome", tturn=turrets.HYDRAULIC, mgs=2, topmgs=1, crew=4, radio=True, diesel=True, alloy=True, sloped=True, trange=True, tarm=130),
}
TABS = {
    "Hull": [("layout", "Layout", LAYOUTS), ("length", "Length", 3, 12, 0.1, "m"), ("width", "Width", 1.4, 5, 0.05, "m"), ("height", "Height", 1.5, 4, 0.05, "m"), ("opentop", "Open top"), ("track", "Track or tyre width", 15, 100, 1, "cm"), ("wheels", "Wheels (cars only)", 4, 20, 2, ""), ("wheelsize", "Wheel height (cars only)", 40, 220, 5, "cm"), ("crew", "Crew", 1, 14, 1, "")],
    "Engine": [("hp", "Engine power", 20, 1500, 5, "hp"), ("fuel", "Fuel", 30, 2500, 10, "kg"), ("sprung", "Sprung wheels (faster, smoother)"), ("diesel", "Diesel engine (goes further, burns less easily)")],
    "Armour": [("front", "Front", 5, 250, 1, "mm"), ("side", "Sides", 5, 80, 1, "mm"), ("alloy", "Welded alloy steel (tougher for its weight)"), ("sloped", "Sloped hull armour (shots bounce off)")],
    "Weapons": [("gun", "Gun calibre (0 for none)", 0, 24, 0.1, "cm"), ("guntype", "Gun type", GUN_TYPES), ("barrel", "Barrel length, in calibres", 8, 70, 1, "cal"), ("guns", "Number of guns", 0, 4, 1, ""), ("mgs", "Machine guns in the hull and turret", 0, 8, 1, ""), ("topmgs", "Extra machine gun mounts on top", 0, 6, 1, ""), ("mgcal", "Machine gun calibre", 6, 20, 0.1, "mm"), ("flame", "Flamethrower")],
    "Turrets": [("tpos", "Turret position, back to front", 25, 62, 1, "%"), *turrets.rows()[:7], ("tline", "How the guns sit", turrets.LINES), ("minit", "Extra small machine gun turrets", 0, 4, 1, ""), *turrets.EXTRAS],
    "Ammo": [*ammo.SHELL_ROWS, ammo.BULLET_ROW],
    "Tech": [("sealed", "Sealed against spice gas (for NOD)"), ("radio", "Radio set"), ("smoke", "Smoke launchers"), ("mineroller", "Mine roller on the front"), ("bundle", "Trench-filling bundle"), ("light", "Searchlight"), ("stab", "Steadied gun (fires on the move)"), ("night", "Night vision"), ("nbc", "Filtered air under pressure (nuclear, gas)"), ("amphib", "Floats (swims across rivers)")],
}


@kit.install
def calc(d):
    fit = d["fit"]
    mill, gun, gear = fit.mill, fit.gun, fit.gear
    L, W, H = d["length"], d["width"], d["height"]
    car = d["layout"] in (LAYOUTS[2], LAYOUTS[4])
    carrier = d["layout"] in LAYOUTS[3:]
    how = d["guntype"] == HOWITZER
    box = d["layout"] == LAYOUTS[1]
    cannons = d["guns"] if d["gun"] else 0
    nw, big = d["wheels"], d["wheelsize"] / 100
    d8 = 7.85 / 1000
    plates = 2 * W * H * 0.65 * d["front"] * d8 + 2 * L * H * 0.55 * d["side"] * d8 + L * W * 1.05 * max(6, d["side"] * 0.5) * d8
    size = (0.55 + 0.10 * d["gun"]) * d["tsize"] / 100
    tur = turrets.calc(d, (size * 2) ** 2 * d["front"] * d8)
    fx = ammo.shells(d)
    if d["sloped"]:
        plates *= 1.05
    if d["opentop"]:
        plates -= L * W * 0.45 * max(6, d["side"] * 0.5) * d8
    turret = 0 if box else (size * 2) ** 2 * 1.05 * d["front"] * d8 * 0.9 + 0.35
    if box and cannons:
        turret = cannons * size**2 * 2.2 * d["side"] * d8
    if carrier:  # a gun shield instead of a turret
        turret = 1.7 * W * d["front"] * d8 + 0.2
    elif d["opentop"]:
        turret *= 0.72
    fixed = box or carrier
    plates, turret = plates * fit.plate.weight, turret * fit.plate.weight
    turret *= d["tarm"] / 100 * (1 if fixed else tur.weight)
    if not fixed:
        turret = kit.turret(d, turret) * (0.72 if d["opentop"] and fit.turret else 1)
    frame = (0.20 if car else 0.36) * L * W * (1 + d["track"] / 260) * (1.08 if d["sprung"] else 1)
    if car:
        frame += nw * 0.22 * big**2 * d["track"] / 100 * 2.2 + 0.07 * nw
    frame *= gear.weight
    eng = kit.engine(d, d["hp"] * (0.0062 if d["hp"] <= 300 or not d["diesel"] else 0.0045) * (1.12 if d["diesel"] else 1) + 0.15, 0.0022)
    rounds = 70 * min(1, (7 / max(1, d["gun"])) ** 1.6)
    mg = 0.11 * (d["mgcal"] / 7.9) ** 1.8
    gunw = cannons * (0.006 * d["gun"] ** 2 * (0.4 + 0.6 * d["barrel"] / 30) * (1.7 if carrier else 1) * gun.weight + 0.05 + 0.0159 * d["gun"] ** 3 * 1.6 * fx.weight * rounds / 1000) + (d["mgs"] + d["topmgs"]) * mg + d["minit"] * (mg + 0.16 + 0.9 * d["side"] * d8) + 0.35 * d["flame"]
    tech = (0.35 + 0.05 * L * W) * d["sealed"] + 0.12 * d["radio"] + 0.08 * d["smoke"] + (0.16 * W * L) * d["mineroller"] + 0.7 * d["bundle"] + 0.06 * d["light"] + 0.18 * d["stab"] + 0.05 * d["night"] + 0.25 * d["nbc"] + 0.06 * L * W * d["amphib"]
    parts = {"Hull and tracks": frame, "Engines": eng, "Fuel": d["fuel"] / 1000, "Armour": plates + turret, "Weapons": gunw, "Crew and tech": 0.11 * d["crew"] + tech}
    total = sum(parts.values())
    area = (nw * 0.36 * big * d["track"] / 100) if car else 2 * L * 0.62 * d["track"] / 100
    capacity = area * (32 if car else 11) * gear.spread  # tonnes before it bogs down
    pressure = total / area / 10 / gear.spread
    own = hasattr(gear, "name")  # a suspension of your own already knows how fast it can go
    smooth = d["sprung"] or own
    hp = d["hp"] * (2 if d["m_engine"] else 1)
    kmh = min((95 if car else 55 if smooth else 16) * gear.top, hp / total * (4.6 if car else 3.1 if smooth else 1.5) * gear.pull * min(1, gear.ride / 0.9) ** 0.4)
    rough = kmh * (min(0.5, 0.16 + 0.10 * big + 0.03 * (nw - 4)) if car else 0.55 if smooth else 0.7) * min(1.6, gear.ride**0.4 * gear.grip) * min(1, 0.75 / pressure) ** 0.5
    trench = (0.55 * big + (0.17 * L * min(1, (nw - 4) / 4) if nw > 4 else 0) if car else L * (0.39 if box else 0.36)) + (0.9 if d["bundle"] else 0)
    reach = d["fuel"] / (d["hp"] * (mill.burn * 1.35 if mill else 0.21 if d["diesel"] else 0.33)) * kmh * 0.62
    v0 = speed(d["barrel"], 0.6 if how else 1.05)
    shell = 0.0159 * d["gun"] ** 3 * fx.weight
    pen = punch(d["gun"], v0) * (0.8 if how else 1) * (1.6 if d["m_guns"] else 1) * fx.pen * gun.pen if cannons else 0.9 * d["mgcal"]
    tilt = d["telev"]
    far = shot_range(d["gun"], v0, tilt) * fx.reach * gun.reach if cannons else 0
    kick = shell * v0 * fx.speed / (total * 1000) * gun.kick
    tough = (1.4 if d["m_armour"] else 1) * (1.15 if d["alloy"] else 1) * (1.45 if d["sloped"] else 1) * fit.plate.strong
    f, sd = d["front"] * tough, d["side"] * tough
    proof = "Nothing" if sd < 7 else "Rifles" if sd < 13 else "Heavy MGs" if f < 24 else "Light cannon" if f < 36 else "Field guns" if f < 60 else "Nearly anything" if f < 160 else "Most big guns"
    n = d["m_engine"] + d["m_guns"] + d["m_armour"]
    power = (min(1, cannons * d["gun"] ** 1.4 * ammo.score(fx) * gun.fire * (1 if fixed else tur.loading * tur.aim) / 26) * 32 * (1 + 0.25 * d["stab"] + 0.1 * d["night"]) + min(1, (d["mgs"] + d["topmgs"] + 1.4 * d["minit"]) * ammo.BULLETS[d["bullets"]] * (d["mgcal"] / 7.9) ** 0.7 / 6) * 12 + min(1.6, (f + sd) / 90 * (1 if fixed else 0.8 + 0.2 * min(2, d["tarm"] / 100 * tur.prot))) * 32 + min(1, kmh / 40) * 12 + min(1, trench / 3.5) * 8 + 6 * d["flame"] + min(1, far / 12) * 8) * 3 ** (n / 3) * (0.94 if d["opentop"] else 1) * (1 + 0.08 * d["radio"] + 0.04 * d["smoke"])
    hours = (gunw * 2600 * d["m_guns"] + eng * 5200 * d["m_engine"] + (plates + turret) * 1300 * d["m_armour"])
    bad, warn = [], []
    if total > capacity:
        bad.append(f"Too heavy by {total - capacity:,.1f} tonnes: it would sink into the mud. Use wider {'tyres' if car else 'tracks'} or cut weight.")
    if hp / total < 3:
        bad.append("The engine is too weak to move it. Add power or cut weight.")
    room = L * W * H * (0.42 + 0.10 * d["opentop"]) - (mill.m3 * d["mills"] * 1.6 if mill else eng * 1.4) - d["fuel"] / 900 - (L * W * H * 0.05) * d["sloped"] - cannons * d["gun"] * (0.10 if not carrier else 0.06) - 0.8 * d["sealed"]
    if room < d["crew"] * 0.62:
        bad.append(f"Not enough room inside for {d['crew']} crew.")
    need = 1 + (cannons > 0) + max(0, cannons - 1) + (d["mgs"] > 1) + d["flame"] + (d["topmgs"] + 1) // 2 + d["minit"] + (cannons > 0 and d["gun"] > 10)
    if d["crew"] < need:
        warn.append(f"Too few crew to drive and use every weapon. It needs at least {need}.")
    if cannons:
        ammo.shell_faults(d, bad)
        if not fixed:
            turrets.faults(tur, bad, warn)
    if not fixed and d["tarm"] / 100 * tur.prot < 0.7:
        warn.append("The turret is the weak spot. Give it more armour.")
    if not fixed and L * d["tpos"] / 100 + size > L * 0.86:
        warn.append("The turret sits so far forward that it blocks the driver's view.")
    if d["minit"] > (2 if carrier else 4) or d["minit"] * 1.3 + (0 if box or carrier else size * size * 3) > L * W * 0.75:
        bad.append("There's no space for that many small turrets.")
    if d["nbc"] and d["opentop"]:
        bad.append("An open top can't hold filtered air. Close the roof.")
    if d["amphib"] and total > L * W * H * 0.62:
        bad.append(f"It would sink. To float, it must weigh under {L * W * H * 0.62:.1f} tonnes.")
    if d["stab"] and (not cannons or fixed):
        warn.append("Only a gun in a turret can be steadied.")
    if d["opentop"] and d["sealed"]:
        bad.append("An open top can't be sealed against spice gas.")
    if carrier and cannons > 1:
        bad.append("A gun carrier has room for one gun.")
    if carrier and not cannons:
        bad.append("A gun carrier needs a gun. Set the calibre and number of guns.")
    if carrier and d["gun"] * 0.115 > W:
        bad.append("The gun is too big for this carrier. Make it wider.")
    if cannons and kick > (1.9 if carrier else 1.1):
        bad.append("The recoil would knock it over. Use a smaller gun or a heavier vehicle.")
    elif cannons and kick > (1.1 if carrier else 0.6):
        warn.append("Big recoil: it rocks hard and must aim again after every shot.")
    if d["gun"] and d["gun"] / 100 * d["barrel"] > L * 0.95:
        warn.append("The barrel is so long that it digs into the ground on slopes.")
    if d["topmgs"] > L * W / 2.6:
        bad.append("There's no space for that many machine guns on top.")
    if d["opentop"]:
        warn.append("Open top: great view, but shell splinters, grenades and rain all get in.")
    if not box and not carrier and (fit.turret.d["wide"] if fit.turret else size * 2) > W * 0.98:
        bad.append("The cannon needs a turret wider than the tank.")
    if not box and not carrier and cannons > 2:
        bad.append("No more than two cannons fit in one turret.")
    if box and cannons == 1:
        warn.append("With one side gun, it can only shoot one way.")
    if 2 * d["track"] / 100 > W * 0.6:
        bad.append("The tracks take up most of the width, leaving no room for the hull.")
    if car and nw / 2 * big > L * 0.97:
        bad.append("The wheels don't fit along the side. Use fewer or smaller ones, or a longer car.")
    if car and big > H * 0.75:
        bad.append("The wheels are too tall for this car.")
    if car and nw >= 12:
        warn.append("With this many wheels, tyres and steering need constant repair.")
    if L / W > 3.4:
        warn.append("Long and narrow, so it's hard to steer.")
    if H / W > 1.35:
        warn.append("Tall and narrow: it could tip over in a shell crater.")
    if not cannons and not d["mgs"] and not d["topmgs"] and not d["minit"] and not d["flame"]:
        warn.append("It has no weapons.")
    if total > 30:
        warn.append("Too heavy for most bridges and railway wagons.")
    if car and trench < 1:
        warn.append("Fast on roads, but it can't cross a trench. More wheels would help.")
    if d["sealed"] and not d["nbc"]:
        warn.append("Sealed inside, the crew have a few hours of air. The filters still turn radioactive.")
    kind = ("Heavy armoured car" if total > 11 else "Armoured car") if car else "Trench tank" if box else "Light tank" if total < 8.5 else "Medium tank" if total < (38 if d["sloped"] else 22) else "Heavy tank"
    if carrier:
        kind = "Self-propelled howitzer" if how else "Tank hunter" if d["barrel"] >= 36 else "Self-propelled gun"
    if not fixed and not car and total >= 28 and kmh >= 38 and d["gun"] >= 9 and d["barrel"] >= 45 and d["sloped"]:
        kind = "Main battle tank"
    elif not carrier and not car and total >= 75:
        kind = "Super-heavy tank"
    if d["flame"] and not cannons:
        kind = "Flame tank" if not car else kind
    return dict(ok=not bad, bad=bad, warn=warn, parts=parts, capacity=capacity, total=total, spare=capacity - total, type=kind, pressure=pressure, kmh=kmh, rough=rough, trench=trench,
        reach=reach, pen=pen, tur=tur, hints={"Turrets": ("This layout has no main turret, so only the armour, gun angle and small turrets count here." if fixed else turrets.note(tur, d["front"] * d["tarm"] / 100, far if cannons else None)), "Ammo": ammo.shell_note(fx) if cannons else "No big gun to load."}, far=far, shell=shell, tilt=tilt, proof=proof, cannons=cannons, power=power, hours=hours, years=mage_time(hours, d["mages"]), months=0.8 + total / 14, cost=(frame * 1.2 + eng * 6 + (plates + turret) * 1.9 + gunw * 5 + tech * 4) * 1.1)


def stats(d, r, money, imbue):
    return [("Weight", f"{r['total']:,.1f} t"), ("Crew", f"{d['crew']}"), ("Speed on roads", f"{r['kmh']:.0f} km/h"), ("Speed in mud", f"{r['rough']:.0f} km/h"),
            ("Crosses trenches up to", f"{r['trench']:.1f} m"), ("Range", f"{r['reach']:,.0f} km"), ("Safe against", r["proof"]), ("Armour beaten at 500 m", f"{r['pen']:.0f} mm" if r["cannons"] else f"{r['pen']:.0f} mm (MG)"),
            ("Shells reach", f"{r['far']:.1f} km" if r["cannons"] else "No big gun"), ("Build time and cost", f"{max(1, r['months'] * 4.3):.0f} weeks, {money(r['cost'])}"), ("Imbuing time", imbue(r)), ("Combat rating", f"{r['power']:.0f}")]


def card(d, r):
    word = "howitzer" if d["guntype"] == HOWITZER else "cannon"
    mg = d["mgs"] + d["topmgs"] + d["minit"]
    gun = f"{r['cannons']} × {d['gun']:g} cm {word} (L/{d['barrel']}, {r['shell']:.1f} kg shells), " if r["cannons"] else ""
    wheels = [f"**Wheels:** {d['wheels']}  "] if d["layout"] in (LAYOUTS[2], LAYOUTS[4]) else []
    return wheels + [f"**Weapons:** {gun}{mg} × {d['mgcal']:g} mm machine gun{'' if mg == 1 else 's'}{', flamethrower' if d['flame'] else ''}  ", f"**Armour:** front {d['front']} mm, sides {d['side']} mm  ", f"**Engine:** {d['hp']} hp  ", f"**Ground pressure:** {r['pressure']:.2f} kg/cm²  "] + (["**Top:** open  "] if d["opentop"] else []) + ([f"**Turret:** {d['tshape'].lower()}, {d['tturn'].split(' (')[0].lower()}{', plus ' + str(d['minit']) + ' small ones' if d['minit'] else ''}  "] if d["layout"] in (LAYOUTS[0], LAYOUTS[2]) else []) + (ammo.loaded(d, "shell", "shell2") if r["cannons"] else [])


def views(d, r):
    nat = NATIONS[d["nation"]]
    body, dark = nat["army"], "#2F3128"
    L, W, H = d["length"], d["width"], d["height"]
    light = "#%02X%02X%02X" % tuple(min(255, int(int(body[i : i + 2], 16) * 1.18)) for i in (1, 3, 5))
    car, box, carrier = d["layout"] in (LAYOUTS[2], LAYOUTS[4]), d["layout"] == LAYOUTS[1], d["layout"] in LAYOUTS[3:]
    how = d["guntype"] == HOWITZER
    size = (0.55 + 0.10 * d["gun"]) * d["tsize"] / 100
    tilt = d["telev"] * 0.6 if d["telev"] > 30 else 3
    s, f = [], []
    tw = d["track"] / 100
    barrel = d["gun"] / 100 * d["barrel"]
    if box:
        ring = [(0, H * 0.42), (L * 0.05, H * 0.74), (L * 0.2, H * 0.90), (L * 0.62, H * 0.90), (L * 0.93, H * 0.78), (L, H * 0.62), (L * 0.97, H * 0.46), (L * 0.72, 0.02), (L * 0.18, 0.0), (L * 0.05, H * 0.16)]
        s += [rect(L * 0.56, H * 0.86, L * 0.75, H, light), rect(L * 0.71, H * 0.90, L * 0.745, H * 0.95, "#14181B"), poly(ring, dark, w=2)]
        mid = (L * 0.48, H * 0.45)
        s.append(poly([(mid[0] + (x - mid[0]) * 0.94, mid[1] + (y - mid[1]) * 0.86) for x, y in ring], body))
        for i in range(int(L / 0.32)):
            x = L * 0.22 + i * 0.32
            if x < L * 0.62:
                s.append(line([(x, H * 0.87), (x, H * 0.93)], "#14160F", 2))
            if x < L * 0.72:
                s.append(line([(x, -0.03), (x, H * 0.045)], "#14160F", 2))
        s.append(poly([(L * 0.36, H * 0.22), (L * 0.60, H * 0.22), (L * 0.66, H * 0.36), (L * 0.66, H * 0.62), (L * 0.36, H * 0.62)], light))
        if r["cannons"]:
            s += [("thick", [(L * 0.62, H * 0.45), aim(L * 0.62, H * 0.45, barrel, tilt)], "#14160F", d["gun"] * 0.019), oval(L * 0.625, H * 0.45, 0.17, H * 0.12, body)]
        s += [oval(L * 0.17, H * 0.50, 0.20, 0.20, light)]
        if d["mgs"]:
            s.append(line([(L * 0.735, H * 0.93), (L * 0.735 + 0.55, H * 0.93)], "#14160F", 3))
        deck, tx = H * 0.90, L * 0.44
        s += flag(L * 0.42 - 0.02, H * 0.80, L * 0.105, d["nation"], "army", True) if L > 6 else []
    else:
        th = H * 0.30
        deck = H - th
        base = H * (0.20 if not car else 0.17)
        if car:
            wr = d["wheelsize"] / 200
            base = min(deck * 0.5, wr * 0.95)
            s.append(poly([(L * 0.02, base), (L * 0.0, deck * 0.86), (L * 0.10, deck), (L * 0.64, deck), (L * 0.70, max(base * 1.25, deck * 0.74)), (L * 0.96, max(base * 1.2, deck * 0.66)), (L, base * 1.1), (L * 0.98, base)], body))
            k = d["wheels"] // 2
            a, b = max(L * 0.13, wr * 1.02), min(L * 0.87, L - wr * 1.02)
            spots = [a + (b - a) * i / (k - 1) for i in range(k)]
            if k == 3 and (b - a) > wr * 7:
                spots[1] = a + max(wr * 2.15, (b - a) * 0.30)  # two axles together at the back
            for x in spots:
                s.append(poly([(x + wr * 1.12 * math.cos(q * math.pi / 10), wr + wr * 1.12 * math.sin(q * math.pi / 10)) for q in range(11)], dark))
            for x in spots:
                s += [oval(x, wr, wr, wr, "#22231F"), oval(x, wr, wr * 0.55, wr * 0.55, light), oval(x, wr, wr * 0.16, wr * 0.16, dark)]
            s.append(rect(L * 0.60, deck * 0.80, L * 0.655, deck * 0.90, "#14181B"))
        else:
            top = H * 0.46
            s.append(poly([(L * 0.05, H * 0.28), (L * 0.03, deck * 0.92), (L * 0.16, deck), (L * 0.70, deck), (L * 0.80, deck * 0.80), (L * 0.985, deck * 0.66), (L * 0.97, H * 0.28)] if not d["sloped"] else [(L * 0.05, H * 0.28), (L * -0.01, deck * 0.70), (L * 0.08, deck), (L * 0.68, deck), (L * 1.0, deck * 0.52), (L * 0.95, H * 0.24)], body))
            if not d["sloped"]:
                s.append(rect(L * 0.735, deck * 0.84, L * 0.775, deck * 0.93, "#14181B"))
            ring = [(L * 0.02, top * 0.78), (L * 0.06, top), (L * 0.93, top), (L, top * 0.74), (L * 0.985, top * 0.42), (L * 0.86, 0), (L * 0.14, 0), (L * 0.02, top * 0.36)]
            s.append(poly(ring, "#22231F", w=2))
            nw = max(4, int(L / (0.62 if d["sprung"] else 0.42)))
            for i in range(nw):
                x = L * (0.17 + 0.66 * i / (nw - 1))
                rr = min(top * 0.36, L * 0.66 / nw * 0.55)
                s.append(oval(x, rr * 1.05, rr, rr, light))
            for x in (L * 0.075, L * 0.925):
                s.append(oval(x, top * 0.62, top * 0.24, top * 0.24, light))
            s.append(rect(L * 0.13, top * 0.62, L * 0.87, top * 1.12, body))
            for i in range(int(L * 0.6 / 0.45)):
                s.append(oval(L * 0.18 + i * 0.45, top * 0.95, 0.03, 0.03, dark))
        tx = L * d["tpos"] / 100
        t0 = H * 0.255 * d["theight"] / 100 * (0.94 if d["tcup"] and not d["opentop"] else 1.05)  # turret height without its hatch
        for i in range(d["minit"]):
            f_ = i < 2
            s += turrets.mini_side(L * (0.655 if f_ else 0.10) + (i % 2) * 0.16 - 0.08 + (0 if f_ or not car else L * 0.03), deck, d, body if i % 2 else light, "#14160F", 1 if f_ else -1)
        tr = min(size, L * 0.24)
        g = d["gun"]
        if carrier:
            y = deck + th * 0.55
            tx = L * 0.44
            wall = deck + th * (0.55 if d["opentop"] else 1.0)
            if d["opentop"]:
                for x in (0.10, 0.20):
                    s += [oval(L * x, wall + 0.02, 0.13, 0.17, "#5A4632"), poly([(L * x - 0.17, wall - 0.12), (L * x + 0.17, wall - 0.12), (L * x + 0.17, wall - 0.30), (L * x - 0.17, wall - 0.30)], "#5A4632")]
            if r["cannons"]:
                tip = aim(tx, y, barrel, tilt)
                back = aim(tx, y, -0.35 - g * 0.045, tilt)
                low, high = aim(tx, y - g * 0.022, 0, 0), aim(tx, y - g * 0.022, barrel * 0.55, tilt)
                s += [("thick", [back, aim(tx, y, 0.2, tilt)], dark, g * 0.036), ("thick", [low, high], dark, g * 0.014), ("thick", [(tx, y), tip], "#14160F", g * 0.018)]
            s.append(poly([(L * 0.02, deck * 0.98), (L * 0.60, deck * 0.98), (L * 0.60 - th * 0.10, wall), (L * 0.03, wall)], light))
            s.append(poly([(L * 0.585, deck * 0.96), (L * 0.63, deck * 0.96), (L * 0.56, deck + th * 1.0), (L * 0.535, deck + th * 1.0)], body))
            if not d["opentop"]:
                s.append(rect(L * 0.20, deck + th, L * 0.20 + 0.5, deck + th + 0.10, body))
        else:
            if d["opentop"]:
                for k in range(2):
                    x = tx - tr * (0.55 - 0.55 * k)
                    s += [oval(x, deck + t0 + 0.13, 0.13, 0.17, "#5A4632"), rect(x - 0.17, deck + t0 * 0.6, x + 0.17, deck + t0 + 0.0, "#5A4632", "#5A4632")]
            if r["cannons"]:
                s += turrets.barrels_side(d, r["cannons"], tx + tr * 0.5, deck + t0 * 0.52, tr * 0.4 + barrel, g * 0.018, tilt, 1)
            s += turrets.side(d, tx, deck, tr, t0, 1, light, body, d["opentop"])
            if r["cannons"]:
                s.append(rect(tx + tr * 0.72, deck + t0 * 0.30, tx + tr * 1.02, deck + t0 * 0.74, body))
            if d["mgs"]:
                y = deck + t0 * (0.84 if r["cannons"] else 0.55)
                a = tr * (0.62 if r["cannons"] else 0.85)
                s.append(("thick", [(tx + a, y), (tx + a + 0.6 + d["mgcal"] * 0.012, y)], "#14160F", 0.02 + d["mgcal"] * 0.003))
        s += roundel(tx if not carrier else L * 0.30, deck + (t0 * 0.46 if not carrier else th * 0.26), (min(t0 * 0.28, tr * 0.4) if not carrier else th * 0.20), nat["roundel"])
        w = min(L * 0.11, deck * 0.42)
        s += flag(L * 0.17 + w, deck * 0.95, w, d["nation"], "army", True)
    if d["flame"]:
        y = H * (0.45 if box else 0.40)
        s += [line([(L * 0.94, y), (L * 0.94 + 0.7, y + 0.06)], "#14160F", 4), poly([(L * 0.94 + 0.7, y + 0.06), (L + 1.1, y + 0.28), (L + 0.95, y + 0.08), (L + 1.35, y - 0.02), (L + 0.9, y - 0.10)], "#E07B2E", "#B5472F", 1)]
    if d["mineroller"]:
        s += [line([(L * 0.93, H * 0.3), (L + 0.95, 0.42)], dark, 5), oval(L + 0.95, 0.40, 0.40, 0.40, "#4B4F54"), oval(L + 0.95, 0.40, 0.12, 0.12, dark)]
    if d["bundle"]:
        x, y = (L * 0.82, H * 1.0 + 0.12) if box else (L * 0.88, deck * 0.82 + 0.28)
        s += [oval(x, y, 0.42, 0.42, "#8B6B43"), oval(x, y, 0.27, 0.27, "#A5835A"), oval(x, y, 0.12, 0.12, "#8B6B43")]
    if d["smoke"]:
        s += [line([(L * 0.12 + i * 0.16, deck), (L * 0.10 + i * 0.16, deck + 0.28)], "#4B4F54", 4) for i in range(3)]
    if d["radio"]:
        s.append(line([(L * 0.08, deck * 0.95), (L * 0.05, H + 1.0)], dark, 2))
    if d["light"]:
        s.append(oval(L * 0.72, deck + 0.18, 0.15, 0.17, "#F2E6A8"))
    if d["night"]:
        s.append(oval(L * 0.66, deck + 0.14, 0.13, 0.13, "#7A2323"))
    if d["sealed"] or d["nbc"]:
        s += [rect(L * 0.24, deck, L * 0.24 + 0.5, deck + 0.26, "#4B4F54"), line([(L * 0.24 + 0.5, deck + 0.13), (L * 0.24 + 0.75, deck + 0.13), (L * 0.24 + 0.75, deck)], "#4B4F54", 4)]
    roof = H if box else deck + t0 * (1.2 if d["tcup"] and not d["opentop"] else 1.0)
    if carrier and not box:
        roof = deck + th * (0.55 if d["opentop"] else 1.0)
    if box:
        for i in range(d["minit"]):
            s += turrets.mini_side(L * (0.30 - 0.09 * (i // 2)) + (i % 2) * 0.16, H * 0.90, d, body if i % 2 else light, "#14160F", -1)
    for i in range(d["topmgs"]):
        x = (L * 0.62 if box else L * 0.33 if carrier else tx) + (i - (d["topmgs"] - 1) / 2) * min(0.75, L * 0.5 / max(1, d["topmgs"]))
        w = 0.02 + d["mgcal"] * 0.003
        s += [line([(x, roof - 0.02), (x, roof + 0.32)], dark, 3), ("thick", [(x - 0.28, roof + 0.33), (x + 0.12, roof + 0.36)], dark, w * 2.4), ("thick", [(x + 0.1, roof + 0.355), (x + 0.60 + d["mgcal"] * 0.012, roof + 0.40)], "#14160F", w)]
    s += person(-0.9, 0)
    # front view
    hw = W / 2
    th = 0 if box else H * 0.30
    deck = H * 0.90 if box else H - th
    if car:
        big = d["wheelsize"] / 100
        low = min(deck * 0.5, big * 0.48)
        f += [rect(-hw, 0, -hw + tw, big, "#22231F"), rect(hw - tw, 0, hw, big, "#22231F")]
        f.append(poly([(-hw * 0.86, low), (hw * 0.86, low), (hw * 0.80, deck), (-hw * 0.80, deck)], body))
    else:
        t_top = H * (0.90 if box else 0.46)
        f.append(poly([(-hw + tw * 0.7, H * 0.18), (hw - tw * 0.7, H * 0.18), (hw - tw * 0.7, deck), (-hw + tw * 0.7, deck)], body))
        for sg in (-1, 1):
            f.append(rect(min(sg * hw, sg * (hw - tw)), 0, max(sg * hw, sg * (hw - tw)), t_top, "#22231F"))
            for i in range(int(t_top / 0.2)):
                f.append(line([(sg * hw, 0.1 + i * 0.2), (sg * (hw - tw), 0.1 + i * 0.2)], "#55574C", 1))
    f.append(rect(-hw * 0.42, deck * 0.84, hw * 0.05, deck * 0.92, "#14181B"))
    if box:
        f += [rect(-hw * 0.5, H * 0.88, hw * 0.5, H, light), rect(-hw * 0.36, H * 0.92, hw * 0.36, H * 0.96, "#14181B")]
        for sg in (-1, 1):
            f.append(rect(min(sg * hw, sg * (hw + 0.45)), H * 0.24, max(sg * hw, sg * (hw + 0.45)), H * 0.60, light))
            if r["cannons"] > (0 if sg == 1 else 1):
                f.append(oval(sg * (hw + 0.24), H * 0.44, 0.12, 0.12, "#14160F"))
    elif carrier:
        top = deck + th
        g = d["gun"]
        f.append(poly([(-hw * 0.92, deck * 0.97), (hw * 0.92, deck * 0.97), (hw * 0.80, top), (-hw * 0.80, top)], light))
        if r["cannons"]:
            y = deck + th * 0.55 + (barrel * 0.35 if how else 0)
            f += [rect(-g * 0.03 - 0.10, deck, g * 0.03 + 0.10, deck + th * 0.9, dark), ("thick", [(0, deck + th * 0.55), (0, y)], "#14160F", g * 0.018), oval(0, y, g * 0.012 + 0.02, g * 0.012 + 0.02, "#14160F"), oval(0, y, g * 0.0055, g * 0.0055, "#55574C")]
    else:
        tr = min(size, hw * 1.1)
        t0 = H * 0.255 * d["theight"] / 100 * (0.94 if d["tcup"] and not d["opentop"] else 1.05)
        f += turrets.front(d, 0, deck, tr, t0, light, body, d["opentop"])
        for i in range(r["cannons"]):
            u = (i - (r["cannons"] - 1) / 2) * max(0.3, d["gun"] * 0.035)
            up = d["tline"] == turrets.STACK
            f.append(oval(0 if up else u, deck + t0 * 0.5 + (u * 0.7 if up else 0), 0.02 + d["gun"] * 0.011, 0.02 + d["gun"] * 0.011, "#14160F"))
        if d["mgs"]:
            f.append(oval(tr * 0.55, deck + t0 * 0.45, 0.05, 0.05, "#14160F"))
    for i in range(min(2, d["minit"])):
        x = (-1 if i else 1) * hw * 0.62
        f += [poly([(x - 0.34, deck - 0.03), (x + 0.34, deck - 0.03), (x + 0.32, deck + 0.36), (x + 0.2, deck + 0.42), (x - 0.2, deck + 0.42), (x - 0.32, deck + 0.36)], body), oval(x, deck + 0.22, 0.05, 0.05, "#14160F")]
    if d["mgs"] > 1:
        f.append(oval(hw * 0.36, deck * 0.72, 0.07, 0.07, "#14160F"))
    if d["flame"]:
        f.append(oval(0, H * 0.40, 0.08, 0.08, "#E07B2E"))
    if d["mineroller"]:
        f.append(rect(-hw * 1.02, 0.02, hw * 1.02, 0.8, "#4B4F54"))
    if d["bundle"]:
        y = H + 0.12 if box else deck * 0.82 + 0.28
        f.append(rect(-hw * 0.7, y - 0.4, hw * 0.7, y + 0.4, "#8B6B43"))
    return [("Side", s, False), ("Front", f, False)]
