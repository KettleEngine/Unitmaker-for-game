"""The battle tester: turns designs into things that move, shoot and get hit, then fights the same battle many times over.

Rules of thumb, not a wargame. Distances are in km, time in minutes, and "life" is how much damage something takes before it's finished.
"""
import math
import random
from types import SimpleNamespace

import doctrine
import forts
import munitions as ammo
import strider
from common import facts
from kinds import calculate

FIGHTERS = ["Warship", "Small boat", "U-boat", "Airship", "Aircraft", "Helicopter", "Tank", "Walker", "Strider", "Troop carrier", "Landing craft", "Rocket launcher", "Missile", "Artillery", "Small arm", "Grenade", "Flamethrower", "Anti-tank launcher", "Fort", "Coastal fort"]
SEA, UNDER, AIR, LAND = "sea", "under", "air", "land"
SKIES = {"Clear day": (40, 6, 1.0, 1.0), "Rain": (14, 3, 0.85, 0.8), "Fog": (3, 0.4, 0.9, 0.3), "Night": (8, 0.8, 0.8, 0.4), "Storm": (14, 2, 0.55, 0.2)}  # how far you see at sea, on land, aim, planes
MAN = 0.012  # the life of one soldier
ALL = {SEA, UNDER, AIR, LAND}


def bang(kg):
    """Damage from a shell or bomb of this weight."""
    return 0.3 * max(0.001, kg) ** 0.7


def weapon(label, how, hits, reach, rate, dmg, **more):
    w = dict(label=label, how=how, hits=hits, reach=reach, rate=rate, dmg=dmg, pen=0, blast=0, err=None, rounds=None, heat=False, chance=1.0, first=0, many=label.endswith("s"))
    w.update(more)
    return SimpleNamespace(**w)


def mgs(n, cal=7.9, label="machine guns", reach=0.8, bullets=1.0, hits=(LAND, AIR, SEA)):
    return weapon(label if n > 1 else label.rstrip("s"), "bullets", set(hits), reach, 150 * n, 0.0136 * (cal / 7.9) ** 1.5 * bullets, pen=7.1 * (cal / 7.9) ** 1.6, spread=0.19)


def naval_guns(n, cal, label, reach, pen, fx, aim, hits=(SEA, LAND)):
    kg = 0.0159 * cal**3 * fx.weight
    return weapon(label, "naval", set(hits), reach, n * 14 / (1 + 0.03 * cal**1.5), bang(kg) * min(1.6, fx.blast) ** 0.5, pen=pen, blast=ammo.blast(kg) * fx.blast, aim=aim)


def turret_helps(r, guns, armour=1.0):
    """A turret of your own design changes how fast its guns fire and hit. Returns how much tougher its front is than the hull's."""
    t = r["fit"].turret
    if not t:
        return 1.0
    guns.rate *= t.loading * t.aim / 1.03
    return min(1.1, armour * t.prot)  # a thin turret is a weak spot, but a thick one can only help so much


def tank_gun(n, cal, pen, reach, fx, stab, how="direct", label=None):
    kg = 0.0159 * cal**3 * fx.weight
    return weapon(label or f"{cal:g} cm gun{'s' * (n > 1)}", how, {LAND, SEA}, max(0.5, reach), n * 13 / (1 + 0.04 * cal**1.5), bang(kg) * min(1.6, fx.blast) ** 0.5, pen=pen, blast=ammo.blast(kg) * fx.blast, wobble=1.1 if stab else 1.5)


def bombs(load, dive=False, passes=6):
    b = ammo.bomb_calc(load.design)
    hits = {SEA, LAND, UNDER}
    return weapon(load.name.lower() if load.name == ammo.STD_BOMB else load.name, "bombs", hits, 0.7, load.n / passes, bang(load.one) * 2 * (0.4 if load.design["fill"] in ("Smoke", "Flare") else 1), pen=b["pen"], blast=b["blast"], err=b["miss"] * (0.3 if dive else 1),
                  rounds=load.n, deep=load.design["fill"].startswith("Depth"), many=load.n != 1)


def torps(t, n, rate, chance=0.0):
    r = ammo.torp_calc(t.design)
    return weapon("torpedoes" if n > 1 else "torpedo", "torpedo", {SEA, UNDER}, max(1.0, min(r["reach"], 9) * 0.75), rate, r["sinks"] ** 0.62 * (2 if t.design["m_guns"] else 1), rounds=n, chance=chance or r["chance"], homing=t.design["listen"], pen=999)


def profile(d, r=None):
    """What a design is worth in a fight."""
    r = r or calculate(d)
    f, k, w = facts(d, r), d["kind"], []
    p = SimpleNamespace(d=d, name=d["name"], kind=k, where=LAND, life=1.0, front=0.0, side=0.0, big=3.0, speed=(f.kmh or 0) * 0.6, soft=False, radar=False, night=d.get("night", False), hears=False, agile=1.0, cost=max(0.0005, f.worth), crew=f.crew, air=[], armoured=False, hide=0, fixed=False, dodge=1.0, sees=99, lit=0, roof=0.0, skill=1.0, owl=0)
    t = f.tonnes
    if k == "Warship":
        fx, aim = ammo.shells(d), 1.0
        aim *= (1.35 if d["director"] else 1) * (1.6 if d["fcradar"] else 1)
        p.where, p.life, p.front, p.side, p.big, p.speed = SEA, t**0.62 * (1 + d["belt"] / 600), d["belt"], d["deck"], math.sqrt(d["length"] * d["beam"]) / 2, f.kmh
        p.radar, p.hears, p.armoured = d["radar"] or d["fcradar"], d["hydro"], d["belt"] >= 40
        if r["guns"]:
            w.append(naval_guns(r["guns"], d["gun"], f"{d['gun']:g} cm guns", r["far"], r["pen10"], fx, aim))
            turret_helps(r, w[-1])
        if d["sec"]:
            sfx = ammo.shells(d, "secshell", None)
            w.append(naval_guns(d["sec"] / 2, d["seccal"], f"{d['seccal']:g} cm guns", min(18, 6 + 0.9 * d["seccal"]) * sfx.reach, 5.6 * d["seccal"] * sfx.pen, sfx, aim * 0.8))
        flak = d["aa"] + (d["sec"] * 0.8 if r["flak"] else 0)
        if flak:
            w.append(weapon("anti-aircraft guns", "flak", {AIR}, 3.5, 60 * flak, 0.28 * 2, chance=0.0016 * (1.7 if d["fcradar"] else 1)))
        if d["tubes"]:
            w.append(torps(ammo.torpedo(d), d["tubes"], d["tubes"] / 6))
        if d["missiles"]:
            w.append(weapon("guided missiles", "missile", {AIR, SEA}, 40, 2, 45, rounds=d["missiles"], chance=0.6, pen=400))
        if d["charges"]:
            w.append(weapon("depth charges", "charges", {UNDER}, 0.5, 3, 22, rounds=d["charges"], chance=0.16 if d["hydro"] else 0.04))
        for s in r["air"].squads:
            plane = s.design or ammo.LIBRARY["Aircraft"]["Carrier fighter" if d["flightdeck"] else "Torpedo seaplane"]
            p.air.append((dict(plane, name=s.name, nation=d["nation"]), s.n))
    elif k == "U-boat":
        fx = ammo.shells(d)
        p.where, p.life, p.big, p.speed, p.hears = UNDER, t**0.62, math.sqrt(d["length"] * d["width"]) / 2, d["subspeed"] * 1.852, d["hydro"]
        n = r["tubes"]
        if n and d["torps"]:
            w.append(torps(ammo.torpedo(d), d["torps"], n / 8))
        if r["nguns"]:
            w.append(naval_guns(r["nguns"], d["gun"], f"{d['gun']:g} cm deck gun{'s' * (r['nguns'] > 1)}", min(8, r["far"]), 5.6 * d["gun"], fx, 0.5))
            turret_helps(r, w[-1])
    elif k == "Airship":
        p.where, p.life, p.big, p.speed = AIR, 0.6 * t**0.62 * (0.35 if d["gas"].startswith("Hydrogen") else 1), 40, f.kmh
        p.agile = 0.15
        if d["mgs"] + r["tur"].guns:
            w.append(mgs(d["mgs"] + r["tur"].guns, bullets=ammo.BULLETS[d["bullets"]]))
        if d["cannon"]:
            w.append(weapon("light cannon", "flak", {AIR, LAND}, 1.5, 40 * d["cannon"], 0.4, chance=0.006))
        if r["bombs"].n:
            w.append(bombs(r["bombs"], passes=12))
        if d["fighters"]:
            p.air.append((dict(ammo.LIBRARY["Aircraft"]["Fighter"], name="Fighter", nation=d["nation"]), d["fighters"]))
    elif k == "Aircraft":
        p.where, p.life, p.big, p.speed, p.radar = AIR, 0.35 * t**0.62 * (1 + d["armour"] / 20), 6, f.kmh, d["radar"]
        p.agile = (f.kmh / 300) ** 1.4 * (150 / max(40, r["turn"])) ** 0.35
        front = max(0, d["mgs"])
        if front:
            w.append(weapon("machine guns" if front > 1 else "machine gun", "dogfight", {AIR, LAND}, 0.5, 600 * front, 0.0136 * 1.4 * ammo.BULLETS[d["bullets"]], pen=9, rounds=900 * front, chance=0.02))
        if r["tur"].guns:
            w.append(weapon("turret guns" if r["tur"].guns > 1 else "turret gun", "turret", {AIR}, 0.5, 250 * r["tur"].guns, 0.0136 * (d["tcal"] / 7.9) ** 1.5, pen=7, rounds=1200 * r["tur"].guns, chance=0.012))
        if r["bombs"].n:
            w.append(bombs(r["bombs"], d["dive"], 3 if r["bombs"].n < 8 else 6))
        if d["torpedo"]:
            w.append(torps(r["torp"], 1, 0.5, 0.5 * min(1.5, r["torp"].use)))
            w[-1].label, w[-1].many = "torpedoes", True
    elif k == "Helicopter":
        p.where, p.life, p.big, p.speed, p.agile = AIR, 0.3 * t**0.62 * (1 + d["armour"] / 15), 5, f.kmh, 0.5
        if d["mgs"]:
            w.append(mgs(d["mgs"]))
        if d["rockets"]:
            w.append(weapon("rockets" if d["rockets"] > 1 else "rocket", "direct", {LAND, SEA}, 1.5, d["rockets"] / 3, bang(8), pen=60, blast=15, rounds=d["rockets"], wobble=6, heat=True))
    elif k in ("Tank", "Walker"):
        slope = 1.25 if d.get("sloped") else 1
        p.life, p.front, p.side, p.big, p.speed, p.armoured = t**0.62, d["front"] * slope, d["side"], 1.0 + 0.012 * t + (0.4 if k == "Walker" else 0), (r["rough"] + r["kmh"]) / 2 if k == "Tank" else r["kmh"], d["side"] >= 7
        fx = ammo.shells(d)
        if r["cannons"]:
            howitzer = d["guntype"].startswith("Howitzer")
            w.append(tank_gun(r["cannons"], d["gun"], r["pen"], min(r["far"], 2.5) if not howitzer else r["far"], fx, d["stab"]))
            p.front *= 0.6 + 0.4 * turret_helps(r, w[-1], d["tarm"] / 100)
        n = d["mgs"] + d["topmgs"] + 1.4 * d["minit"]
        if n:
            w.append(mgs(n, d["mgcal"], bullets=ammo.BULLETS[d["bullets"]]))
        if d["flame"]:
            w.append(weapon("flamethrower", "flame", {LAND}, 0.05, 12, 0.6, blast=5))
    elif k == "Strider":
        p.life, p.front, p.side, p.big, p.speed, p.armoured = 0.75 * t**0.85, d["front"], d["side"], 1.6 + 0.02 * d["tall"] ** 1.3, r["kmh"], True
        p.radar = d["tall"] >= 20 and d["radio"]  # the lookouts at the top see for miles
        fx, heat, n = ammo.shells(d), 0.35 + 0.65 * r["steady"], r["n"]
        high = min(1.0, d["tall"] / 40)
        for key, many, cal in ((strider.GUN, n["gun"], d["gun"]), (strider.HOW, n["how"], d["gun"]), (strider.RAPID, 6 * n["rapid"], r["rcal"])):
            if many:
                far, pen = r["shots"][key]
                g = tank_gun(many, cal, pen, far if key == strider.HOW else min(far, 2.5 + 7 * high), fx if key != strider.RAPID else ammo.SAME, d["stab"], label=strider.arm_text(dict(d, guns=min(2, many)), r, key).replace("twin ", ""))
                g.rate *= heat * (0.5 if key == strider.RAPID else 1)
                w.append(g)
        tops, arms = [d["top1"], d["top2"]], [d["right"], d["left"]]
        if strider.TURRET in tops:
            far, pen = r["shots"][strider.TURRET]
            w.append(tank_gun(tops.count(strider.TURRET), d["topcal"], pen, min(far, 5), ammo.SAME, d["stab"], label="shoulder guns"))
        if strider.ROCKETS in tops:
            m = tops.count(strider.ROCKETS) * d["tubes"]
            w.append(weapon("shoulder rockets", "area", {LAND, SEA}, 2.5 + 0.12 * d["topcal"], m / 4, bang(0.0125 * d["topcal"] ** 3 * 0.8), blast=8 + d["topcal"], err=70, rounds=m * 4, pen=20, first=m / 2))
        if strider.FLAK in tops and d["flak"]:
            w.append(weapon("anti-aircraft guns", "flak", {AIR}, 3.5, 60 * d["flak"] * tops.count(strider.FLAK), 0.56, chance=0.0016))
        m = d["mgs"] + 4 * (d["chest"] == "Machine guns")
        if m:
            w.append(mgs(m, bullets=ammo.BULLETS[d["bullets"]]))
        m = arms.count(strider.FLAME) + (d["chest"] == strider.FLAME)
        if m:
            w.append(weapon("flame projectors" if m > 1 else "flame projector", "flame", {LAND}, 0.05 + 0.004 * d["tall"], 12 * m, 0.05 * d["tall"], blast=4 + 0.3 * d["tall"]))
        if d["chest"] == strider.BEAM:
            w.append(weapon("spice beam", "direct", {LAND, SEA}, 1.5, 4 * heat, 0.35 * d["tall"], pen=12 * d["tall"], heat=True, wobble=1.0, many=False))
        m = arms.count(strider.FIST) + arms.count(strider.BLADE)
        if m:
            w.append(weapon("fists and blades" if m > 1 else "chain blade" if strider.BLADE in arms else "giant fist", "direct", {LAND}, 0.06, 5 * m, 0.4 * d["tall"], pen=r["shots"][strider.FIST][1], heat=True, wobble=1.0, many=m > 1))
        w.append(weapon("feet", "flame", {LAND}, 0.03, 8, 0.02 * d["tall"], blast=2 + 0.1 * d["tall"], many=True))
    elif k == "Troop carrier":
        p.life, p.front, p.side, p.big, p.speed, p.armoured = t**0.62, d["front"], d["side"], 1.3, (r["rough"] + r["kmh"]) / 2, d["side"] >= 7
        if d["gun"]:
            w.append(tank_gun(1, d["gun"], r["pen"], 2.0, ammo.SAME, False))
        if d["mgs"]:
            w.append(mgs(d["mgs"]))
        if d["seats"] and d["job"] == "Troops":
            w.append(weapon("soldiers aboard", "bullets", {LAND}, 0.45, 12 * d["seats"], 0.0136, pen=7, spread=0.02, many=True))
    elif k == "Small boat":
        fx = ammo.shells(d)
        p.where, p.life, p.big, p.speed = SEA, 0.9 * t**0.62 * r["tough"] ** 0.3, math.sqrt(d["length"] * d["beam"]) / 2, f.kmh
        p.front, p.side, p.radar, p.hears = max(d["belt"], d["armour"] * 0.5), 0, d["radar"], d["hydro"]
        p.dodge = 1 / (1 + (r["knots"] / 45) ** 1.5 * 0.7)  # hard to hit when she's fast
        if d["guns"]:
            w.append(naval_guns(d["guns"], d["gun"], f"{d['gun']:g} cm gun{'s' * (d['guns'] > 1)}", r["far"], 5.6 * d["gun"] * fx.pen, fx, 0.6))
        if d["cannon"]:
            w.append(weapon("light cannon", "flak", {AIR, LAND, SEA}, 2.5, 50 * d["cannon"], 0.3, chance=0.004))
        if d["mgs"]:
            w.append(mgs(d["mgs"], bullets=ammo.BULLETS[d["bullets"]]))
        if d["tubes"]:
            fish = torps(ammo.torpedo(d), d["tubes"], d["tubes"] / 4)
            fish.chance *= 0.7  # aimed by eye from a bouncing deck
            w.append(fish)
        if d["rockets"]:
            w.append(weapon("rockets", "area", {LAND, SEA}, 4, d["rockets"] / 2, bang(20) * 1.3, blast=24, err=130, rounds=d["rockets"], pen=20))
        if d["missiles"]:
            w.append(weapon("guided missiles", "missile", {SEA}, 30, 2, 45, rounds=d["missiles"], chance=0.55 if d["radar"] else 0.15, pen=400))
        if d["charges"]:
            w.append(weapon("depth charges", "charges", {UNDER}, 0.5, 3, 22, rounds=d["charges"], chance=0.16 if d["hydro"] else 0.04))
        if d["seats"] and not d["doctor"]:
            w.append(weapon("soldiers aboard", "bullets", {LAND}, 0.45, 8 * d["seats"], 0.0136, pen=7, spread=0.02, many=True))
    elif k == "Landing craft":
        p.where, p.life, p.big, p.speed, p.front = SEA, t**0.62, math.sqrt(d["long"] * d["wide"]) / 2, f.kmh, d["armour"]
        if d["mgs"]:
            w.append(mgs(d["mgs"]))
        if d["cannon"]:
            w.append(weapon("light cannon", "flak", {AIR, LAND, SEA}, 2, 50 * d["cannon"], 0.3, chance=0.004))
        if d["rockets"]:
            w.append(weapon("rockets", "area", {LAND, SEA}, 4, d["rockets"] / 2, bang(20) * 1.3, blast=24, err=130, rounds=d["rockets"], pen=20))
        if d["troops"]:
            w.append(weapon("soldiers aboard", "bullets", {LAND}, 0.45, 8 * d["troops"], 0.0136, pen=7, spread=0.02, many=True))
    elif k == "Rocket launcher":
        p.life, p.front, p.side, p.speed, p.soft, p.armoured = t**0.62, d["armour"], d["armour"], f.kmh * 0.5, not d["armour"], d["armour"] >= 7
        w.append(weapon("rockets", "area", {LAND, SEA}, r["reach"], d["tubes"] / max(1.0, r["again"] + r["salvo"] / 60), bang(r["kg"]) * 1.2, blast=r["blast"], err=r["error"], pen=20, rounds=d["tubes"] * (1 + d["reload"]), first=d["tubes"] / 2, slow=True))
        if d["mg"]:
            w.append(mgs(d["mg"]))
    elif k == "Missile":
        p.life, p.soft, p.speed = max(1.0, t**0.62), True, 0
        on = {"Aircraft": {AIR}, "Ships": {SEA}}.get(d["target"], {LAND, SEA})
        w.append(weapon("missiles" if d["ready"] > 1 else "missile", "missile" if d["target"] != "Cities and bases" else "area", on, r["reach"], d["ready"] / max(1, r["prep"]), bang(d["warhead"]) * 2.5, blast=r["blast"], err=r["error"], rounds=d["ready"] * 2, first=d["ready"], chance=r["chance"], pen=400, slow=True))
    elif k == "Artillery":
        p.life, p.soft, p.speed, p.hide = (0.5 * t**0.62 + 0.3) * (1 + d["shield"] / 12), True, 0.5, 1.0 if t < 1.2 else 2.0
        aa = d["elev"] >= 70 and d["barrel"] >= 40
        w.append(weapon(f"{d['cal']:g} cm shells", "shells", {LAND, SEA} | ({AIR} if aa else set()), r["reach"], r["rate"], bang(r["shell"]) * 1.1, pen=r["pen"], blast=r["blast"], err=r["error"], wobble=1.1, chance=0.012, flat=d["barrel"] >= 25))
    elif k in forts.FORTS:
        fort_profile(d, r, p, w)
    else:  # people
        dug = 3 if k == "Small arm" and d["crew"] > 1 or d.get("shield") else 1  # a team picks a good spot and lies low
        p.life, p.soft, p.speed, p.big, p.hide = MAN * max(1, d["crew"] if "crew" in d else 1) * dug, True, 4 if t < 0.05 else 2, 0.5, 0.5
        if k == "Small arm":
            w.append(weapon(d["name"], "bullets", {LAND, AIR}, max(0.03, r["reach"] / 1000), r["rpm"], 0.0136 * min(3, (r["energy"] / 4000) ** 0.6) * (0.1 if d["bullets"].startswith("Rubber") else 1), pen=r["pen"], spread=0.02 * (13 / max(1, r["rpm"])) ** 0.35 * (1.5 if d["scope"] else 1) * (2.5 if r["shot"] else 1), many=False))
        elif k == "Grenade":
            w.append(weapon(d["name"], "area", {LAND}, r["throw"] / 1000, 4, 0.25, blast=r["radius"], err=4, pen=r["pen"], rounds=d["number"], many=False))
        elif k == "Flamethrower":
            w.append(weapon(d["name"], "flame", {LAND}, r["reach"] / 1000, 12, 0.5, blast=4, rounds=max(1, round(r["burn"] / 2)), many=False))
        else:
            w.append(weapon(d["name"], "direct", {LAND, SEA}, r["reach"] / 1000, max(1, r["rate"]), 1.1, pen=r["pen"], blast=4, heat=True, rounds=d["rounds"], chance=r["chance"], wobble=None, many=False))
    if d.get("m_guns"):
        for x in w:
            x.dmg *= 2 if x.how != "torpedo" else 1.3
    if d.get("m_armour"):
        p.life *= 2.5
    p.weapons = w
    return p


def fort_profile(d, r, p, w):
    """A fort can't move, but it's hard to hit and harder to break. Its guns are steadier than a ship's."""
    p.fixed, p.life, p.big, p.speed, p.armoured = True, 0.9 * max(20, r["tonnes"]) ** 0.62 * r["tough"], math.sqrt(d["long"] * d["wide"]) / 2, 0, True
    p.front, p.side, p.roof, p.dodge, p.sees = r["front"], r["lid"] * 110, r["lid"], r["dodge"], r["sees"]
    p.radar, p.hears, coast = d["radar"], d.get("hydro", False), d["kind"] == "Coastal fort"
    p.lit = 3 + 1.2 * d["lights"] ** 0.5 if coast and d["lights"] else 0
    n, blind = r["guns"] * r["bears"], 0.35 if d["mount"] == forts.CASEMATE and not coast else 1  # a slit in the wall only points one way
    held = 1 + 0.06 * d["wire"] + 0.02 * d["ditch"] + 0.15 * d["teeth"]  # anyone stuck in front of it is shot at for longer
    fx = ammo.shells(d)
    if n and coast:
        g = naval_guns(n, d["gun"], f"{d['gun']:g} cm gun{'s' * (r['guns'] > 1)}", r["far"], r["pen10"], fx, 1.5 * r["aim"])
        g.rate *= r["rof"] / max(0.1, forts.fire_rate(d["gun"]))
        w.append(g)
    elif n:
        kg = r["shell"]
        w.append(weapon(f"{d['gun']:g} cm gun{'s' * (r['guns'] > 1)}", "shells", {LAND, SEA}, max(0.5, r["far"]), n * r["rof"] * (0.5 + 0.5 * blind), bang(kg) * 1.1 * min(1.6, fx.blast) ** 0.5, pen=r["pen"], blast=r["blast"], err=r["error"], wobble=1.0, chance=0.01, flat=d["barrel"] >= 25))
    if d["sec"]:
        sfx, kg = ammo.shells(d, "secshell", None), 0.0159 * d["seccal"] ** 3
        if coast:
            w.append(naval_guns(d["sec"] * r["bears"], d["seccal"], f"{d['seccal']:g} cm guns", r["far2"], 5.6 * d["seccal"] * sfx.pen, sfx, 1.3 * r["aim"]))
        else:
            w.append(tank_gun(d["sec"] * r["bears"], d["seccal"], ammo_punch(d["seccal"]) * sfx.pen, min(3.0, r["far2"]), sfx, True, label=f"{d['seccal']:g} cm guns"))
    flak = d["aa"] + 3 * r["flak"]
    if flak:
        w.append(weapon("anti-aircraft guns", "flak", {AIR}, 3.5 if not r["flak"] else 5.0, 60 * flak, 0.56, chance=0.0016 * (1.7 if d["radar"] else 1.25 if d["plot"] else 1)))
    if d["mgs"]:
        w.append(mgs(d["mgs"] * r["bears"] * held, reach=1.0, bullets=ammo.BULLETS[d["bullets"]], hits=(LAND, AIR)))
    if d["mortars"]:
        w.append(weapon("mortars", "area", {LAND}, 2.5, 10 * d["mortars"], bang(4) * held, blast=ammo.blast(4), err=35, pen=6))
    if d["flame"]:
        w.append(weapon("flamethrowers", "flame", {LAND}, 0.06, 12 * d["flame"], 0.6, blast=6))
    if d["garrison"]:
        w.append(weapon("garrison's rifles", "bullets", {LAND}, 0.5, 10 * d["garrison"] * held, 0.0136, pen=7, spread=0.03, many=True))
    if d["mines"]:
        w.append(weapon("landmines", "charges", {LAND}, 0.12, d["mines"] / 40, 6.0, rounds=d["mines"], chance=0.06, many=True))
    if not coast:
        return
    if d["tubes"]:
        w.append(torps(ammo.torpedo(d), 3 * d["tubes"], d["tubes"] / 8))
    if d["seamines"]:
        w.append(weapon("sea mines", "charges", {SEA, UNDER}, 2.5, d["seamines"] / 30, 40, rounds=d["seamines"], chance=0.035 * (1.6 if d["boom"] and d["site"] == forts.HARBOUR else 1), many=True))


def ammo_punch(cal):
    return forts.punch(cal, 720)


def group(p, n, side):
    return SimpleNamespace(p=p, n=n, side=side, tag="", home=None, want=None, doc=None, quit=0.25, sly=False, likes={})


def muster(units, side):
    """Turns [(design, how many)] into groups, with a carrier's planes as groups of their own."""
    out = []
    for d, n in units:
        p = profile(d)
        own = group(p, n, side)
        out.append(own)
        for plane, m in p.air:
            q = profile(plane)
            q.name = plane["name"] + ("" if plane["name"].endswith(("s", "craft")) else "s")
            out.append(group(q, n * m, side))
            out[-1].home = own
    return out


# --- one shot ----------------------------------------------------------------------------------------------------
def shot(w, a, b, alive, dist, sky, seen=True):
    """(chance to hit, damage if it goes through, damage if it doesn't, chance that it goes through) for one shot from a at b."""
    if b.where not in w.hits or dist > w.reach * 1.02 or w.rate <= 0:
        return None
    if b.where == UNDER and not seen and not a.hears and w.how != "torpedo" and w.label != "sea mines":
        return None
    see_sea, see_land, aim, flying = SKIES[sky]
    if a.owl and sky != "Clear day":
        see_sea, see_land, aim = see_sea * (1 + 0.12 * a.owl), see_land * (1 + 0.12 * a.owl), aim + (1 - aim) * 0.1 * a.owl
    aim *= a.skill
    see = see_land if LAND in (a.where, b.where) and SEA not in (a.where, b.where) else see_sea
    if b.hide and a.where != AIR:
        see = min(see, b.hide * (0.5 if b.life * alive < 0.13 and b.life < 1 else 1))
    if a.radar and w.how in ("naval", "missile", "flak", "dogfight"):
        see = max(see, 30)
    if a.night and sky == "Night":
        see *= 2.5
    if a.fixed:
        if sky == "Night" and b.where != LAND:
            see = max(see, a.lit)
        see = min(see, a.sees)
    if dist > see * 1.03:
        if w.how not in ("area", "shells") and not (b.fixed and w.how == "naval"):  # everyone knows where a fort is
            return None
        aim *= 0.4  # firing at the map
    if a.where == AIR:
        aim *= flying
    elif b.where == AIR and not a.radar:
        aim *= (1 + flying) / 2
    if b.fixed and w.how == "charges":  # a fort doesn't walk into a minefield
        return None
    if b.fixed and w.how == "bullets" and dist <= 0.05 and not a.fixed and (a.soft or w.label == "soldiers aboard"):
        return 0.05 * aim, 0.04, 0, 1.0  # soldiers storming the doors and slits with charges
    area = lambda err, size: 1 - math.exp(-size * size / (2 * err * err))
    arm = b.front
    if w.how == "flak":
        c = w.chance * (1 - 0.7 * dist / w.reach) * (5 if b.big > 20 else 1) * (6 if b.where != AIR else 1)
    elif w.how == "missile":
        c = w.chance
    elif w.how == "charges":
        c = w.chance
    elif w.how == "torpedo":
        c = 0.4 * w.chance * (1 - 0.65 * dist / w.reach) * min(1.4, (b.big / 25) ** 0.5) * (1 if b.where == SEA else 0.5 if w.homing else 0.08)
    elif w.how == "dogfight":
        c = w.chance * min(2.5, max(0.04, (a.agile / b.agile) ** (1.5 if a.agile > b.agile else 2.5))) if b.where == AIR else 0.003 if b.soft else 0.05
        c *= 4 if b.big > 20 else 1
    elif w.how == "turret":
        c = w.chance
    elif w.how == "bullets":
        c = w.spread * math.exp(-((dist / w.reach) ** 2)) * (1 if b.soft and b.life < 1 else 6 if b.where != AIR else 0.05 if b.big < 20 else 1) * (0.075 if w.spread == 0.19 else 1)
    elif w.how == "naval":
        c = min(0.45, 0.03 * w.aim * (10 / max(1.5, dist)) ** 1.4 * (b.big / 30) ** 0.8) * (1 if b.where == SEA else 0.4)
    elif w.how == "bombs":
        c = area(w.err, (b.big if b.where != LAND else b.big + 0.12 * w.blast)) * (0.25 if b.where == UNDER and not w.deep else 1)
    elif w.how in ("direct", "shells"):
        if w.how == "direct" and w.wobble is None:
            c = w.chance * (1.25 - 0.5 * dist / w.reach)
        else:
            err = 0.35 + w.wobble * dist
            if w.how == "shells" and b.where == AIR:
                err = None
                c = w.chance * (1 - 0.5 * dist / w.reach)
            elif w.how == "shells" and not (w.flat and dist < 1.6):
                err = 3 + w.err * dist / w.reach * 1.5
            if err:
                c = min(0.8, area(err, b.big * 1.15 + (0.1 * w.blast if w.how == "shells" else 0)))
    elif w.how == "flame":
        c = 0.6
    else:  # rockets and grenades, spread over an area
        c = area(3 + w.err * (0.4 + 0.6 * dist / w.reach), b.big + 0.15 * w.blast)
    dmg, c = w.dmg, c * b.dodge
    if w.blast > 300:  # an atomic weapon doesn't need to hit
        return min(0.95, area(max(50.0, w.err or 100), w.blast)), 0.7 * b.life * max(1, alive), 0, 1.0
    if b.soft and w.blast and w.how not in ("bullets",):
        room = max(400.0, (100 if b.life < 1 else 900) * alive)
        err = w.err * (0.4 + 0.6 * dist / w.reach) if w.err else 2 + 3 * dist
        if w.how == "naval":
            err = 10 + 6 * dist
        land = area(max(1, err), math.sqrt(room / math.pi) + 0.3 * w.blast)
        share = min(1, math.pi * w.blast**2 * 0.3 / room) * (0.5 if b.life < 1 else 0.3)
        return min(1, land) * aim, max(b.life * min(1, alive * share), share * alive * b.life), 0, 1.0
    # does it go through?
    if w.how in ("torpedo", "charges") or b.where in (AIR, UNDER):
        through = 1.0
        if w.how in ("bombs", "naval", "missile") or b.where == AIR and w.how in ("shells",):
            dmg *= 3
    else:
        if w.how == "naval":
            pen = w.pen * min(1.5, (10 / max(2, dist)) ** 0.35)
            arm = b.front if dist < 15 else b.front * 0.6 + b.side * 0.6 if b.where == SEA else b.front
        elif w.how == "bombs":
            pen, arm = (w.pen, b.side if b.where == SEA else b.side * 0.4) if not b.fixed else (100 * forts.through_concrete(w.pen), 100 * b.roof)
        else:
            pen = w.pen if w.heat or w.how in ("area", "missile") else w.pen * math.exp(-0.25 * max(0, dist - 0.5))
            arm = 0.7 * b.front + 0.3 * b.side
        if arm < 3:
            through = 1.0
        else:
            go = lambda armour: 1 / (1 + math.exp(-11 * (pen / max(1, armour) - 1)))
            through = 0.7 * go(b.front) + 0.3 * go(b.side) if b.where == LAND and w.how != "bombs" else go(arm)
            through = max(through, 0.0) if pen > 0.3 * arm else 0.0
            if b.fixed and w.how == "flame":  # through the slits
                through = 0.4
    if b.where == LAND and w.how in ("direct", "shells", "naval", "area", "missile") and not b.fixed:
        dmg *= 6
    if w.how == "bullets" and b.where == LAND and not b.soft:
        dmg *= 2
    weak = 0 if w.how in ("bullets", "dogfight", "turret") else dmg * (0.25 if b.where == SEA else 0.02 if w.heat else 0.05)
    if b.fixed and w.how not in ("bullets", "dogfight", "turret", "flame", "torpedo"):
        weak = 0.06 * dmg * min(1, pen / max(1, arm)) ** 1.5  # small shells hardly chip it
    return min(0.95, c * aim), dmg, weak, through


def rate(w, a, b, dist, sky, alive=1, seen=True):
    """Expected share of b destroyed each minute by one a."""
    s = shot(w, a, b, alive, dist, sky, seen)
    if not s:
        return 0.0
    c, dmg, weak, through = s
    each = max(b.life * alive, 1e-9)
    return w.rate * c * (min(1, dmg / each) * through + min(1, weak / each) * (1 - through))


# --- the battle --------------------------------------------------------------------------------------------------
def carrier(g):
    return g.p.where == SEA and sum(n for _, n in g.p.air) >= 8


def usual_start(sides):
    """A sensible distance to start from."""
    best = 0.3
    for g in sides[0] + sides[1]:
        foes = sides[1 - g.side]
        if g.p.fixed:
            sea = any(f.p.where == SEA for f in foes)
            best = max(best, min(25 if sea else 6, 0.95 * max((w.reach for s in (g, *foes) for w in s.p.weapons if (sea or w.how != "naval") and (s is not g or w.hits & {f.p.where for f in foes})), default=1)))
        elif g.p.where in (SEA, UNDER):
            best = max(best, 100 if carrier(g) else 20 if any(f.p.where == SEA for f in foes) and g.p.where == SEA else 4)
        elif g.p.where == AIR:
            best = max(best, 5)
        elif g.p.life > 1:
            best = max(best, 1.5)
        for w in g.p.weapons:
            if g.p.where == LAND and w.how in ("shells", "area", "missile") and w.reach > 2 and not (w.how == "shells" and w.flat and g.p.life < 1.2) and any(f.p.where in w.hits for f in foes):
                best = max(best, min(100 if w.reach > 100 else 25 if w.how == "missile" else 6, w.reach * 0.7))
    return round(best) if best >= 10 else round(best, 1)


def plan(sides, sky, start):
    """Where each group wants to be: the distance at which it hands out the most for what it takes."""
    spots = sorted({0.0, 0.03, 0.1, 0.2, 0.35, 0.6, 1, 1.5, 2.2, 3.2, 5, 8, 12, 16, 20, 25, 30, 40, start})
    for g in sides[0] + sides[1]:
        foes, best, top, gives = sides[1 - g.side], None, None, []
        for x in spots:
            give = sum(g.n * max((rate(w, g.p, f.p, x, sky, f.n) for w in g.p.weapons), default=0) * f.p.cost * f.n for f in foes)
            take = sum(f.n * sum(rate(w, f.p, g.p, x, sky, g.n) for w in f.p.weapons) for f in foes) * g.p.cost * g.n
            if give > 1e-9:
                score = give / (take + 0.02 * give + 1e-9) + 1e-6 * give + 0.001 * x
                score *= min(1.0, give * (40 if g.p.where != LAND else 15) / (sum(f.p.cost * f.n for f in foes) * 0.4))  # no good if it takes all day
                if best is None or score > top:
                    best, top = x, score
                gives.append((x, give))
        if g.doc and best is not None:
            if g.doc["range"] == "Get in close":
                best *= 0.5
            elif g.doc["range"] == "Keep your distance":
                good = next(v for x, v in gives if x == best)
                best = max(x for x, v in gives if v >= 0.4 * good)
        g.want = None if carrier(g) and g.p.speed >= 30 else best  # None means it can't hurt anyone, so it runs
        g.tooslow = g.p.speed < 1
        g.likes = doctrine.favour(g, foes, lambda f: f.n * max(sum(rate(w, f.p, g.p, x, sky, g.n) for w in f.p.weapons) for x in (0.1, 0.5, 1.5, 5, 12)))


def draw(n, p):
    """How many of n tries succeed."""
    if n <= 0 or p <= 0:
        return 0
    whole = int(n) + (random.random() < n - int(n))
    mean = whole * p
    if whole <= 12:
        return sum(random.random() < p for _ in range(whole))
    if mean > 25:
        return min(whole, max(0, round(random.gauss(mean, math.sqrt(mean * (1 - p))))))
    limit, k, q = math.exp(-mean), 0, random.random()
    while q > limit and k < whole:
        k += 1
        q *= random.random()
    return k


def far(x):
    return f"{x:.0f} km" if x >= 10 else f"{x:.1f} km".replace(".0 ", " ") if x >= 1 else f"{x * 1000:.0f} m"


def clock(m):
    return f"{m * 60:.0f} seconds" if m < 1.5 else f"{m:.0f} minutes" if m < 90 else f"{m / 60:.1f} hours"


def title(g):
    return (g.p.name if g.n == 1 else f"{g.p.name} ({g.n:,})") + g.tag


SHOCK = {SEA: 8, UNDER: 8, AIR: 3, LAND: 2}  # minutes until an enemy gets over a surprise attack


def battle(sides, sky, start, dt, steps):
    """Fights it once."""
    groups = sides[0] + sides[1]
    st = {id(g): SimpleNamespace(life=g.p.life * g.n, ahead=0.0, rounds=[None if w.rounds is None else w.rounds * g.n for w in g.p.weapons], seen=g.p.where != UNDER, half=False, back=0) for g in groups}
    luck = [random.lognormvariate(0, 0.22) for _ in (0, 1)]
    worth = [sum(g.p.cost * g.n for g in s) for s in sides]
    log, hurt, hits, bounced, quiet = [], [{}, {}], [0, 0], [0, 0], 0
    first = [None, None]
    dry = set()
    cache = {}
    now, how, met, gone = 0.0, "time", None, None
    many = max(len(sides[0]), len(sides[1]), sides[0][0].n, sides[1][0].n) > 1
    quit = [sum(g.quit * g.p.cost * g.n for g in s) / w for s, w in zip(sides, worth)]  # how little is left when each side pulls back
    strong = [1.0, 1.0]
    slowest = max(3, min((g.p.speed for g in groups if g.p.speed >= 3), default=3))
    order = sorted(groups, key=lambda g: g.p.speed)
    log.append((0, f"They start {far(start)} apart."))
    for step in range(steps):
        now = (step + 1) * dt
        # moving
        for g in order:  # the slow ones first, so the fast ones can follow them
            q = st[id(g)]
            if q.life <= 0 or g.p.speed <= 0:
                continue
            if g.home and all(r is not None and r < 1 for r in q.rounds) and not q.back and st[id(g.home)].life > 0:
                q.back = now + 45 + 2 * 60 * start / g.p.speed
            if q.back:
                if now < q.back:
                    continue
                q.back, q.rounds = 0, [w.rounds * g.n for w in g.p.weapons]
                q.ahead = min(q.ahead, start)
                dry.discard(id(g))
                log.append((now, f"{title(g)} {'comes' if g.n == 1 else 'come'} back for another attack."))
            foes = [f for f in sides[1 - g.side] if st[id(f)].life > 0 and not st[id(f)].back and (st[id(f)].seen or g.p.hears)]
            if not foes:
                continue
            if g.p.where != AIR:  # a scout plane overhead is no reason to stop short of the ship it came from
                foes = [f for f in foes if f.p.where != AIR] or foes
            gap = min(max(0.0, start - q.ahead - st[id(f)].ahead) for f in foes)
            go = g.p.speed / 60 * dt
            armed = any(r is None or r >= 1 for r in q.rounds)
            if g.want is None or not armed:
                q.ahead -= go * 0.9
            elif gap > g.want:
                q.ahead += min(go, gap - g.want)
            elif gap < g.want * 0.95:
                q.ahead -= min(go * 0.7, g.want - gap)
        # shooting, both sides at once
        due, busy = [], False
        for side in (0, 1):
            for g in sides[side]:
                q = st[id(g)]
                if q.life <= 0 or q.back:
                    continue
                x = q.life / g.p.life
                whole = math.floor(x + 1e-9)
                units = whole + (0.4 + 0.6 * (x - whole) if x - whole > 1e-6 else 0) if g.n > 1 or whole < 1 else 1
                foes = [f for f in sides[1 - side] if st[id(f)].life > 0 and not st[id(f)].back]
                for i, w in enumerate(g.p.weapons):
                    left = q.rounds[i]
                    if left is not None and left < 1:
                        continue
                    pick, top, info = None, 0, None
                    for f in foes:
                        t = st[id(f)]
                        dist = max(0.0, start - q.ahead - t.ahead)
                        alive = max(1, math.ceil(t.life / f.p.life - 1e-9))
                        key = (id(g), i, id(f), round(dist, 2 if dist < 3 else 1), alive if alive < 8 else alive // 4 * 4, t.seen)
                        s = cache.get(key, 0)
                        if s == 0:
                            s = cache[key] = shot(w, g.p, f.p, key[4], dist, sky, t.seen)
                        if not s:
                            continue
                        c, dmg, weak, through = s
                        good = c * (min(dmg, t.life) * through + weak * (1 - through)) / f.p.life * f.p.cost * random.uniform(0.6, 1.4) * g.likes.get(id(f), 1)
                        if good > top:
                            pick, top, info = f, good, s
                    if not pick:
                        continue
                    c, dmg, weak, through = info
                    if c * w.rate * units * dt * max(dmg * through, weak) < 1e-7 * pick.p.life:
                        continue
                    if met is None:
                        met = now
                    n = w.rate * units * dt * (0.5 if pick.sly and now - met < SHOCK[pick.p.where] else 1)
                    if w.first and left == w.rounds * g.n:  # the ones already on the launcher
                        n = max(n, w.first * units)
                    if left is not None:
                        n = min(n, left)
                        q.rounds[i] = left - n
                        if q.rounds[i] < 1 and id(g) not in dry and all(r is not None and r < 1 for r in q.rounds):
                            dry.add(id(g))
                            log.append((now, f"{title(g)} {'has' if g.n == 1 else 'have'} nothing left to fire."))
                    busy = True
                    if g.p.where == UNDER:
                        q.seen = True
                    k = draw(n, min(0.95, c * luck[side]))
                    if not k:
                        continue
                    good = draw(k, through) if through < 1 else k
                    hits[side] += k
                    bounced[side] += k - good
                    harm = good * dmg + (k - good) * weak
                    if pick.p.where == SEA and good and w.how in ("naval", "bombs", "torpedo", "missile") and random.random() < 1 - 0.996 ** min(good, 50):
                        harm += 0.5 * pick.p.life
                        log.append((now, f"A hit on {title(pick)} sets off the ammunition inside."))
                    if first[side] is None and harm > 0:
                        first[side] = now
                        log.append((now, f"{title(g)} {'gets' if g.n == 1 else 'get'} the first hits in with the {w.label}." if first[1 - side] is None else f"{title(g)} {'hits' if g.n == 1 else 'hit'} back with the {w.label}."))
                    due.append((g, w, pick, harm))
        for g, w, f, harm in due:
            t = st[id(f)]
            if t.life <= 0:
                continue
            took = min(harm, t.life)
            t.life -= took
            book = hurt[g.side]
            book[g.p.name, w.label] = book.get((g.p.name, w.label), 0) + took / f.p.life * f.p.cost / worth[f.side]
            if t.life <= f.p.life * 0.02:
                t.life = 0
                end = {SEA: "sunk", UNDER: "sunk", AIR: "shot down"}.get(f.p.where, "knocked out" if f.p.life >= 0.3 else "out of the fight")
                log.append((now, f"{title(f)} {'is' if f.n == 1 else 'are all'} {end} by the {w.label} of {title(g)}."))
            elif not t.half and t.life < 0.5 * f.p.life * f.n:
                t.half = True
                log.append((now, f"{title(f)} {'is badly damaged' if f.n == 1 else 'have lost half their number'}."))
        strong = [sum(st[id(g)].life / g.p.life * g.p.cost for g in s) / w for s, w in zip(sides, worth)]
        if min(strong) <= 0:
            how = "destroyed"
            break
        away = [s for s in (0, 1) if strong[s] < quit[s] and strong[1 - s] > max(0.35, strong[s])] if many else []
        if away:
            gone = min(away, key=lambda s: strong[s])
            how = "broke"
            log.append((now, f"Side {'AB'[gone]} {'pulls back while it still can' if quit[gone] > 0.3 else 'has lost too much and pulls back'}."))
            break
        quiet = 0 if busy else quiet + 1
        if any(st[id(g)].back and st[id(g)].life > 0 for g in groups):
            quiet = 0
        if quiet * dt > max(20, min(300, 90 * start / slowest)) or quiet > 400:
            how = "apart"
            break
    if how in ("destroyed", "broke"):
        winner = None if max(strong) <= 0 else 1 - gone if gone is not None else 0 if strong[0] > strong[1] else 1
    else:
        winner = None if abs(strong[0] - strong[1]) < 0.12 else 0 if strong[0] > strong[1] else 1
        log.append((now, "Neither side can do any more, so they part." if how == "apart" else "It gets too late to go on, so they part."))
    return SimpleNamespace(winner=winner, how=how, time=now, strong=strong, hurt=hurt, hits=hits, bounced=bounced, first=first, log=log)


class Fight:
    """A battle set up and ready to be fought again and again."""
    def __init__(self, a, b, sky="Clear day", start=None, names=(None, None), orders=(None, None)):
        self.names = names
        self.sides = [muster(a, 0), muster(b, 1)]
        for side, o in zip(self.sides, orders):
            doctrine.order(side, o)
        self.sky = sky
        self.start = start or usual_start(self.sides)
        everyone = self.sides[0] + self.sides[1]
        shared = {g.p.name for g in self.sides[0]} & {g.p.name for g in self.sides[1]}
        places = {g.p.where for g in everyone}
        water = places & {SEA, UNDER}
        self.dt, self.steps = (1.0, 200) if water and AIR not in places else (0.5, 480) if water else (0.25, 200)
        slow = max((g.p.speed for g in everyone), default=5) or 5
        self.steps = min(700, max(self.steps, int(self.start / slow * 60 / self.dt * 2)))
        plan(self.sides, sky, self.start)
        for g in everyone:
            if g.p.name in shared:  # so the story says which one it means
                g.tag = f" on side {'AB'[g.side]}"
        self.runs = []

    def go(self):
        self.runs.append(battle(self.sides, self.sky, self.start, self.dt, self.steps))

    def doctrines(self, side):
        """The doctrines in use on a side: [name]."""
        return list(dict.fromkeys(g.doc["name"] for g in self.sides[side] if g.doc))

    # what happened ------------------------------------------------------------
    def odds(self):
        n = max(1, len(self.runs))
        return [sum(r.winner == s for r in self.runs) / n for s in (0, 1)]

    def name(self, side):
        own = self.sides[side]
        if self.names[side]:
            return self.names[side]
        first = own[0].p.name if own[0].n == 1 else f"{own[0].p.name} ({own[0].n:,})"
        return first if len(own) == 1 or own[0].p.air else f"Side {'AB'[side]}"

    def verdict(self):
        a, b = self.odds()
        if max(a, b) < 0.2 and all(r.how != "destroyed" for r in self.runs) and all(max(r.strong) - min(r.strong) < 0.12 for r in self.runs):
            return "Nobody wins: they can hardly hurt each other"
        if abs(a - b) < 0.1:
            return "Too close to call"
        s = 0 if a > b else 1
        top = max(a, b)
        word = "wins almost every time" if top > 0.95 else "usually wins" if top > 0.7 else "has the edge"
        names = [self.name(0), self.name(1)]
        return f"{f'Side {chr(65 + s)}, {names[s]},' if names[0] == names[1] else names[s]} {word}"

    def leaders(self, side):
        """The groups that matter most on a side: [(name, weapon, share of the damage)]."""
        book = {}
        for r in self.runs:
            for k, v in r.hurt[side].items():
                book[k] = book.get(k, 0) + v
        all_ = sum(book.values())
        return [(k[0], k[1], v / all_) for k, v in sorted(book.items(), key=lambda x: -x[1])] if all_ else []

    def reasons(self):
        """Up to four sentences on why it goes the way it does."""
        a, b = self.odds()
        s = 0 if a > b or a == b and self.left(0) >= self.left(1) else 1
        o = 1 - s
        n = [self.name(0), self.name(1)]
        if n[0] == n[1]:
            n = [f"{x} on side {c}" for x, c in zip(n, "AB")]
        out = []
        lead = self.leaders(s)
        tot = lambda f: sum(f(r) for r in self.runs)
        if not lead and not self.leaders(o):
            for i in (0, 1):
                if not any(w.hits & {g.p.where for g in self.sides[1 - i]} for g in self.sides[i] for w in g.p.weapons):
                    out.append(f"{n[i]} has nothing that can be aimed at {n[1 - i]}.")
            return out or ["They never get close enough, or see each other well enough, to do any harm."]
        hits, bounce = [tot(lambda r: r.hits[i]) for i in (0, 1)], [tot(lambda r: r.bounced[i]) for i in (0, 1)]
        if lead:
            who, what, share = lead[0]
            many = any(w.label == what and w.many for g in self.sides[s] for w in g.p.weapons)
            whose = what if what == who else f"The {what} of {who}" if len(self.sides[s]) > 1 else f"The {what} of {n[s]}"
            out.append(f"{whose} {'do' if many else 'does'} {100 * share:.0f}% of the damage it hands out." if share < 0.995 else f"{whose} {'do' if many else 'does'} all of the damage it hands out.")
        if not self.leaders(o):
            can = any(w.hits & {g.p.where for g in self.sides[s]} for g in self.sides[o] for w in g.p.weapons)
            out.append(f"{n[o]} {'never gets a useful shot in' if can else f'has nothing that can be aimed at {n[s]}'}.")
        elif hits[o] > 10 and bounce[o] / hits[o] > 0.6:
            out.append(f"Almost none of the hits from {n[o]} get through the armour." if bounce[o] / hits[o] > 0.95 else f"{100 * bounce[o] / hits[o]:.0f}% of the hits from {n[o]} don't get through the armour.")
        reach = [max((w.reach for g in self.sides[i] if not g.p.where == AIR for w in g.p.weapons if w.hits & {f.p.where for f in self.sides[1 - i]}), default=0) for i in (0, 1)]
        if reach[o] and reach[s] > 1.3 * reach[o] and reach[o] < self.start * 1.2:
            out.append(f"It can reach out to {far(reach[s])}, and {n[o]} only to {far(reach[o])}.")
        firsts = [r for r in self.runs if r.first[s] is not None and (r.first[o] is None or r.first[s] < r.first[o])]
        if len(firsts) > 0.8 * len(self.runs) and self.leaders(o):
            out.append(f"It gets the first hit in {100 * len(firsts) / len(self.runs):.0f}% of the time.")
        if self.verdict().startswith(("Nobody", "Too close")):
            return out[:3]
        if len(self.sides[s]) == len(self.sides[o]) == 1:
            x, y = self.sides[s][0], self.sides[o][0]
            tough = x.p.life * x.n / (y.p.life * y.n)
            if tough > 1.4:
                out.append(f"It can take about {tough:.1f} times as much damage." if tough < 20 else "It can take far more damage.")
            elif tough < 0.7 and 20 * hits[o] > hits[s] > 1.3 * hits[o]:
                out.append(f"It hits {hits[s] / hits[o]:.1f} times as often, which makes up for being easier to destroy.")
            if x.p.speed > 1.25 * y.p.speed > 0 and x.want is not None:
                out.append("It's faster, so it picks the distance they fight at.")
        elif 20 * hits[o] > hits[s] > 1.5 * hits[o]:
            out.append(f"It lands {hits[s] / hits[o]:.1f} times as many hits.")
        return out[:4]

    def usual(self):
        """The most ordinary of the battles, to tell as a story."""
        a, b = self.odds()
        kinds = {0: a, 1: b, None: 1 - a - b}
        w = max(kinds, key=kinds.get)
        some = sorted((r for r in self.runs if r.winner == w), key=lambda r: r.time)
        return some[len(some) // 2]

    def left(self, side):
        """What a side has left on average, as a share of what it started with."""
        return sum(r.strong[side] for r in self.runs) / max(1, len(self.runs))

    def time(self):
        t = sorted(r.time for r in self.runs)
        return t[len(t) // 2]
