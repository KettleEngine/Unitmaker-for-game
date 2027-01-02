"""Ship and airship maths for the NOD setting (about 1926 technology, plus magic).

Everything here is a rule of thumb tuned against real ships. No window code, so it
can be used or tested on its own.  Tonnes, metres, knots and millimetres throughout.
"""
import math

import air_group
import munitions as ammo
import parts as kit
import turrets
from ballistics import beaten, force_for, mage_time, shot_range, speed

ENGINES = {  # tonnes per shaft horsepower, tonnes of fuel per horsepower-hour, reliability note
    "Coal, piston": (0.100, 0.00095, "Old and slow, but any port can fix it."),
    "Coal turbine": (0.055, 0.00085, "Smoky, and needs a huge stoker crew."),
    "Oil turbine": (0.037, 0.00050, "The modern standard."),
    "Light oil turbine": (0.019, 0.00055, "Very light, but breaks down more often. Made for fast ships."),
    "Spice reactor (experimental)": (0.050, 0.0, "Never refuels. Heavy shielding, and nobody has made it safe."),
    "Uranium reactor": (0.042, 0.0, "Steams for years without refuelling, behind heavy shielding."),
}
NUCLEAR = "Uranium reactor"
REACTOR = "Spice reactor (experimental)"
GASES = {"Helium (from NOD)": 1.00, "Hydrogen": 1.09}  # kg of lift per cubic metre, 95% full

SEC_MOUNTS = {"Guns in the hull": (1.0, 1.0), "Open mounts": (0.88, 0.92), "Shielded mounts": (1.08, 1.04), "Small turrets": (1.45, 1.15)}  # weight, usefulness
SHIP_TURRETS = dict(turrets.DEFAULTS, tturn=turrets.ELECTRIC, telev=30, tcup=False, barrel=45, perb=0, traise=True, secmount="Guns in the hull", shell=ammo.STD_SHELL, shell2=ammo.NONE, secshell=ammo.STD_SHELL, torp=ammo.STD_TORP, rounds=100)
del SHIP_TURRETS["tarm"]
WARSHIP = dict(SHIP_TURRETS, **air_group.DEFAULT)
WARSHIP.update( kind="Warship", name="New ship", nation="Union", length=180, beam=24, draught=7, fullness=55,
    speed=28, engine="Oil turbine", fuel=2000, belt=150, deck=50, turret=150, bulge=False,
    gun=20.3, per=2, fore=2, mid=0, aft=2, sec=8, seccal=10.2, aa=8, tubes=8, n1=1, flightdeck=False,
    mines=0, charges=0, hydro=False, sweep=False, radio=True, director=True, smoke=False, lights=True, radar=False, fcradar=False, welded=False, missiles=0, catapult=False,
    m_guns=False, m_engine=False, m_armour=False, mages=40)
AIRSHIP = dict(turrets.AIR_DEFAULTS, bomb=ammo.STD_BOMB, bullets=ammo.BALL, kind="Airship", name="New airship", nation="Union", length=200, width=32, rigid=True,
    gas="Helium (from NOD)", speed=60, fuel=25, bombs=10, mgs=8, cannon=0, fighters=0, armour=0,
    radio=True, basket=False, lights=False, seamines=0,
    m_guns=False, m_engine=False, m_armour=False, mages=20)

PRESETS = {
    "Battleship": dict(WARSHIP, length=215, beam=32, draught=9.4, fullness=59, speed=24, fuel=2600, belt=330, deck=100,
        turret=330, bulge=True, trange=True, gun=38, per=2, fore=2, aft=2, sec=14, seccal=15, aa=8, tubes=0, n1=2),
    "Battlecruiser": dict(WARSHIP, length=250, beam=31, draught=9.2, fullness=56, speed=31, fuel=3400, belt=280, deck=80,
        turret=280, trange=True, tslope=25, gun=38, per=2, fore=2, aft=1, sec=12, seccal=12, aa=8, tubes=4, n1=2),
    "Heavy cruiser": dict(WARSHIP, length=190, beam=20.5, draught=6.5, fullness=54, speed=31, fuel=2200,
        engine="Light oil turbine", belt=120, deck=50, turret=60, gun=20.3, per=2, fore=2, aft=2, sec=6, tubes=8, n1=1),
    "Light cruiser": dict(WARSHIP, length=160, beam=15.5, draught=5.2, fullness=52, speed=32, fuel=1100,
        engine="Light oil turbine", belt=75, deck=25, turret=30, gun=15, per=2, fore=2, aft=2, sec=3, seccal=8.8, aa=4, tubes=6, n1=0),
    "Destroyer": dict(WARSHIP, length=95, beam=9.2, draught=3.0, fullness=50, speed=34, fuel=215,
        engine="Light oil turbine", belt=0, deck=0, turret=0, gun=12, per=1, fore=2, aft=2, sec=0, seccal=4, aa=2, tubes=6, n1=0),
    "Aircraft carrier": dict(WARSHIP, length=225, beam=27, draught=7.6, fullness=55, speed=30, fuel=4000, belt=120, deck=60,
        turret=0, gun=14, per=1, fore=0, aft=0, sec=10, seccal=14, aa=16, tubes=0, flightdeck=True,
        plane1="Carrier fighter", n1=18, plane2="Carrier torpedo plane", n2=14, plane3="Dive bomber", n3=8, spares=4, hangh=5.5, deckpark=25, avgas=130, nbomb=400, ntorp=45, mgammo=12, amag=50, lifts=2, wires=8),
    "Light carrier": dict(WARSHIP, length=185, beam=22, draught=6.2, fullness=53, speed=30, fuel=2200, belt=75, deck=30,
        turret=0, gun=12, per=1, fore=0, aft=0, sec=6, seccal=12, aa=16, tubes=0, flightdeck=True,
        plane1="Carrier fighter", n1=14, plane2="Carrier torpedo plane", n2=8, n3=0, spares=2, hangh=5.5, deckpark=25, avgas=80, nbomb=0, ntorp=24, mgammo=8, amag=25, lifts=2, wires=8),
    "Escort carrier": dict(WARSHIP, length=150, beam=20, draught=5.6, fullness=58, speed=18, fuel=1300, belt=0, deck=15,
        turret=0, gun=12, per=1, fore=0, aft=0, sec=2, seccal=12, aa=12, tubes=0, flightdeck=True, hydro=True,
        plane1="Carrier fighter", n1=10, plane2="Carrier torpedo plane", n2=6, n3=0, spares=2, hangh=5.5, deckpark=25, avgas=60, nbomb=0, ntorp=18, mgammo=6, amag=15, lifts=2, wires=9, cats=1),
    "Armoured carrier": dict(WARSHIP, length=230, beam=29, draught=8.6, fullness=56, speed=30, fuel=4200, belt=115, deck=80,
        turret=0, gun=11.4, per=1, fore=0, aft=0, sec=16, seccal=11.4, secmount="Small turrets", aa=32, tubes=0, flightdeck=True, hangtype=air_group.BOX, hangarm=60,
        plane1="Carrier fighter", n1=14, plane2="Carrier torpedo plane", n2=12, plane3="Dive bomber", n3=6, spares=2, hangh=5.5, deckpark=20, avgas=120, nbomb=300, ntorp=40, mgammo=10, amag=80, lifts=2, wires=8),
    "Minelayer": dict(WARSHIP, length=140, beam=16, draught=5, fullness=54, speed=27, fuel=1300, belt=0, deck=25, turret=20, gun=12, per=1,
        fore=2, aft=2, sec=0, seccal=4, aa=6, tubes=0, n1=0, mines=280),
    "Submarine hunter": dict(WARSHIP, length=72, beam=9.8, draught=2.6, fullness=50, speed=19, fuel=240, belt=0, deck=0, turret=0, gun=10.2, per=1,
        fore=1, aft=1, sec=0, seccal=4, aa=3, tubes=0, n1=0, charges=60, hydro=True, sweep=True, director=False),
    "Guided-missile cruiser": dict(WARSHIP, length=190, beam=20, draught=6.0, fullness=54, speed=32, fuel=2300, engine="Light oil turbine", belt=60, deck=40, turret=40, gun=15.2, per=3, fore=2, aft=0, telev=75, sec=6, seccal=12.7, secmount="Small turrets",
        aa=16, tubes=0, n1=0, missiles=30, hydro=True, radar=True, fcradar=True, welded=True, trange=True),
    "Supercarrier": dict(WARSHIP, length=310, beam=39, draught=10.6, fullness=57, speed=33, fuel=9000, engine="Oil turbine", belt=150, deck=90, turret=0, gun=12.7, per=1, fore=0, aft=0, sec=8, seccal=12.7, secmount="Small turrets", aa=24, tubes=0,
        flightdeck=True, catapult=True, plane1="Carrier jet fighter", n1=58, plane2="Carrier monoplane fighter", n2=18, n3=0, spares=6, hangars=2, hangh=5.4, deckpark=40, lifts=4, liftsize=16, liftplace=air_group.PLACES[1],
        wires=6, cats=0, avgas=4500, nbomb=4000, mgammo=80, amag=80, weaplifts=6, radar=True, welded=True),
    "Patrol blimp": dict(AIRSHIP, length=75, width=18, rigid=False, speed=52, fuel=2.5, bombs=2, mgs=3, mages=5),
    "Zeppelin bomber": dict(AIRSHIP, length=225, width=34, speed=65, fuel=24, bombs=20, mgs=8, cannon=1, ttop=1, ttail=True, tper=2),
    "Zeppelin carrier": dict(AIRSHIP, length=240, width=40, speed=68, fuel=40, bombs=4, mgs=14, cannon=1, fighters=5),
}
def shell_weight(cal_cm):
    return 0.0159 * cal_cm**3  # kg


def gun_weight(cal_cm, per):
    """Tonnes for one mounting without its armour."""
    one = 290 * (cal_cm / 38.0) ** 2.2
    if cal_cm <= 15.5:
        one *= 0.5
    return one * per * {1: 1.25, 2: 1.0, 3: 0.88, 4: 0.82}[per]


def penetration(cal_cm, km):
    """Millimetres of side armour beaten at a range."""
    return 14.2 * cal_cm * math.exp(-km / (0.9 * cal_cm))


def fire_rate(cal_cm):
    return min(15.0, 2.0 * (38 / cal_cm) ** 1.4)


@kit.install
def warship(d):
    fit = d["fit"]
    mill, big, small_gun, plate = fit.mill, fit.gun, fit.side, fit.plate
    L, B, T, Cb = d["length"], d["beam"], d["draught"], d["fullness"] / 100
    D = L * B * T * Cb * 1.025
    F = 2.2 + 0.024 * L  # freeboard
    depth = T + F
    warn, bad = [], []

    # power, from the Admiralty formula; long thin hulls are easier to push
    fr = d["speed"] * 0.5144 / math.sqrt(9.81 * L)
    adm = 250 - 290 * max(0, fr - 0.36) - 1500 * max(0, fr - 0.60)
    adm *= 1 - 0.9 * max(0, Cb - 0.56) - 0.6 * max(0, B / L - 0.15) - (0.02 if d["bulge"] else 0)
    adm = max(adm, 25)
    shp = D ** (2 / 3) * d["speed"] ** 3 / adm
    perhp, burn, note = ENGINES[d["engine"]]
    built = shp / 2 if d["m_engine"] else shp  # an imbued engine gives twice the power
    machinery = built * perhp + 6 + (1400 if d["engine"] in (REACTOR, NUCLEAR) else 0)
    if mill:
        machinery = kit.count_engines(d, built, bad, min(12, 3 + D / 2500)) * mill.t * (1.9 if d["engine"] in (REACTOR, NUCLEAR) else 1.12) + 6
        burn = mill.burn / 1000
    fuel = 0 if d["engine"] in (REACTOR, NUCLEAR) else d["fuel"]

    flyers = air_group.calc(d, D)
    crew = 1.23 * D**0.654 * (1.25 if d["engine"].startswith("Coal") else 1) + flyers.crew
    perb = d["perb"] or d["per"]
    each = [d["per"]] * (d["fore"] + d["mid"]) + [perb] * d["aft"]  # guns in each turret
    guns, nt = sum(each), len(each)
    tur = turrets.calc(d, gun_weight(d["gun"], d["per"]) * 2)
    fx, fx2 = ammo.shells(d), ammo.shells(d, "secshell", None)
    tp = ammo.torpedo(d)
    sw, sgood = SEC_MOUNTS[d["secmount"]]
    hull = (0.37 - 0.07 * max(0, 1 - D / 4500)) * D * (L / depth / 14.5) ** 0.35
    if d["flightdeck"]:
        hull += L * B * (0.125 if d["catapult"] else 0.11)
    if d["welded"]:
        hull *= 0.92
    fittings = 0.05 * D + crew * 0.18
    hb = 2.0 + 0.33 * T
    belt = 0.6 * L * hb * 2 * d["belt"] / 1000 * 7.85 * plate.weight
    deck = 0.62 * L * B * 0.8 * d["deck"] / 1000 * 7.85 * plate.weight
    tarm = sum(0.7 + 0.15 * p for p in each) * 2.1 * (0.30 * d["gun"] * tur.size) ** 2 * d["turret"] / 1000 * 7.85 * tur.weight / 1.04 * plate.weight
    tarm = kit.turret(d, tarm, nt)
    inner = 0.15 * (belt + deck + tarm)
    bulge = 0.022 * D if d["bulge"] else 0
    main = sum(gun_weight(d["gun"], p) for p in each) * (0.4 + 0.6 * d["barrel"] / 45) * big.weight * (0.7 + 0.3 * tur.size**2 * tur.weight / 1.04)
    sec = d["sec"] * gun_weight(d["seccal"], 1) * sw * small_gun.weight
    small = d["aa"] * 2.2 + d["tubes"] * (1.6 * (tp.dia / 53) ** 2 + tp.kg / 1000)
    rounds = 100 if d["gun"] > 25 else 150
    magazine = (guns * rounds * shell_weight(d["gun"]) * fx.weight + d["sec"] * 200 * shell_weight(d["seccal"]) * fx2.weight) * 1.6 / 1000 * d["rounds"] / 100
    air = flyers.planes
    mine_t = d["mines"] * 1.05 + d["charges"] * 0.22
    tech = 5 * d["hydro"] + 9 * d["sweep"] + 3 * d["radio"] + (6 + D**0.5 * 0.12) * d["director"] + 2.5 * d["smoke"] + 2 * d["lights"] + 18 * d["radar"] + 14 * d["fcradar"] + 9 * d["missiles"] + 60 * d["catapult"]
    parts = {
        "Hull and fittings": hull + fittings + flyers.hull, "Engines": machinery, "Fuel": fuel,
        "Armour": belt + deck + tarm + inner + bulge + flyers.armour, "Guns and ammo": main + sec + small + magazine, "Aircraft": air + flyers.stores, "Mines and tech": mine_t + tech,
    }
    total = sum(parts.values())
    spare = D - total

    # balance: height of the weight against the shape of the hull
    raised = (0.6 * (d["fore"] > 1) + 0.6 * (d["aft"] > 1)) * d["traise"] + 0.03 * d["gun"] * (tur.high - 1)
    kg_top = depth + 0.05 * d["gun"] + raised
    moments = (
        hull * 0.60 * depth + fittings * 1.05 * depth + machinery * 0.48 * T + fuel * 0.35 * T
        + (belt + inner) * (T + 0.6) + deck * (T + 0.5 * F) + bulge * 0.5 * T + tarm * (depth - 0.5) + main * kg_top
        + (sec + small) * (depth + 1) + magazine * 0.4 * T
        + mine_t * (depth + 0.6) + tech * (depth + 3) + air * (depth + 5) + (flyers.hull + flyers.armour * 0.7) * (depth + 2) + (flyers.stores + flyers.armour * 0.3) * 0.4 * T + (L * B * 0.05 * 6 if d["flightdeck"] else 0) + max(0, spare) * 0.6 * depth
    )
    kg = moments / max(1, total + max(0, spare))
    cwp = min(0.9, Cb + 0.17)
    beam_eff = B * (1.03 if d["bulge"] else 1)
    gm = 0.55 * T + cwp**2 * beam_eff**2 / (11.7 * T * Cb) - kg
    steady = gm / B

    # room on deck for the turrets
    pitch = lambda p: turret_pitch(d, p)
    need = max(d["fore"] * pitch(d["per"]), d["aft"] * pitch(perb))
    room = 0.27 * L
    wide = turret_width(d, max(each, default=1))

    cruise = 14.0
    cruise_hp = D ** (2 / 3) * cruise**3 / 245 * 1.25 + 0.05 * D
    reach = None if d["engine"] in (REACTOR, NUCLEAR) else fuel / (cruise_hp * burn) * cruise

    # combat
    broadside = guns * shell_weight(d["gun"]) * fx.weight + d["sec"] / 2 * shell_weight(d["seccal"]) * fx2.weight
    v0 = speed(d["barrel"], 1.63)
    far = shot_range(d["gun"], v0, d["telev"]) * (0.6 + 0.4 * min(1, d["gun"] / 38)) * fx.reach * big.reach if guns else 0
    flak = guns > 0 and d["telev"] >= 65 and d["gun"] <= 16
    weight_min = guns * shell_weight(d["gun"]) * fire_rate(d["gun"]) * tur.loading * tur.aim / 0.99 * ammo.score(fx) * big.fire + d["sec"] / 2 * shell_weight(d["seccal"]) * fire_rate(d["seccal"]) * sgood * ammo.score(fx2) * small_gun.fire
    pen_boost = (2**0.7 if d["m_guns"] else 1) * fx.pen * big.pen * (d["barrel"] / 45) ** 0.55  # imbued guns give twice the energy
    belt_eff = d["belt"] * plate.strong * (1.4 if d["m_armour"] else 1) * (1.08 if d["welded"] else 1)
    pen10 = beaten(penetration(d["gun"], 10) * pen_boost) if guns else 0
    proof = None
    if guns and d["belt"]:
        p0 = penetration(d["gun"], 0) * pen_boost
        proof = min(99.0, max(0.0, 0.9 * d["gun"] * math.log(p0 / force_for(belt_eff)))) if force_for(belt_eff) < p0 else 0.0

    # magic: hundreds of thousands of hours for a warship, millions for a battleship
    hours = (main + sec) * 250 * d["m_guns"] + (built * perhp) * 300 * d["m_engine"] + (belt + deck + tarm + inner) * 100 * d["m_armour"]
    n_magic = d["m_guns"] + d["m_engine"] + d["m_armour"]
    boost = 3 ** (n_magic / 3)  # fully imbued: a match for three ships of her size

    base = (min(1, weight_min / 16000) * 42 + min(1, (belt_eff + 2 * d["deck"] * plate.strong) / 600) * 33 + min(1, d["speed"] / 36) * 15
            + min(1, d["tubes"] / 12) * 5 * min(2.5, tp.use) + 3 * flak + min(1, d["turret"] / 350) * 4 * (tur.prot - 1) * (nt > 0) + flyers.power + min(1, d["missiles"] / 12) * 40 + min(1, d["mines"] / 300) * 15 + min(1, d["charges"] / 60) * 6)
    base *= (1 + 0.12 * d["director"] * (guns > 0) + 0.03 * d["radio"] + 0.03 * d["smoke"] + 0.02 * d["lights"] + 0.12 * d["radar"] + 0.15 * d["fcradar"] * (guns > 0) + 0.04 * d["hydro"])
    power = base * boost

    if spare < 0:
        bad.append(f"Too heavy by {-spare:,.0f} tonnes. Cut weight, or make the hull bigger.")
    elif spare > 0.12 * D:
        warn.append(f"{spare:,.0f} tonnes unused. You could add more, or shrink the hull.")
    if steady < 0.006:
        bad.append("Top-heavy: she would roll over. Make her wider or take weight off the top.")
    elif steady < 0.03:
        warn.append("Tender: she leans a long way in turns and rough seas.")
    elif steady > 0.15:
        warn.append("Very stiff: she snaps upright in waves, which ruins aiming.")
    if need > room:
        bad.append("The turrets don't fit on deck. Use fewer or smaller ones, or a longer hull.")
    if nt:
        turrets.faults(tur, bad, warn)
        ammo.shell_faults(d, bad)
    if d["sec"]:
        ammo.shell_faults(d, bad, "secshell", None)
    if d["tubes"]:
        ammo.torp_faults(tp, bad)
    if nt and not d["traise"] and max(d["fore"], d["aft"]) > 1:
        warn.append("With no raised turrets, the ones behind can't fire straight ahead.")
    if nt and d["gun"] > 25 and d["tturn"] == turrets.HAND:
        warn.append("Turrets this heavy take minutes to crank round by hand.")
    if nt and d["barrel"] > 58:
        warn.append("Such long barrels droop and wear out quickly.")
    if d["secmount"] == "Open mounts" and d["sec"]:
        warn.append("The smaller guns' crews have no cover from splinters.")
    if d["rounds"] > 180:
        warn.append("Packed with shells: a hit in the magazine would be the end of her.")
    if nt and wide > 0.72 * B:
        bad.append("The turrets are too wide for this hull.")
    if L / depth > 17.5:
        warn.append("Long and shallow: the hull could crack in heavy seas.")
    if L / B < 5:
        warn.append("Short and fat: she'll handle well but burn a lot of fuel.")
    if fr > 0.62 or adm <= 60:
        warn.append("This hull is too short for that speed, so the engines are enormous." + (" The Small boat class is made for this." if D < 500 else ""))
    if d["flightdeck"] and L < 120:
        bad.append("Too short for a flight deck. Aim for at least 120 m.")
    hold = L * B * 0.0008 + 0.5
    need = sum(p.n * max(1, p.long * p.wide / 110) for p in flyers.squads)
    if not d["flightdeck"] and need > hold:
        bad.append(f"No room for {flyers.n} aircraft like these. This hull holds about {int(hold * flyers.n / need)}. A flight deck would hold more.")
    bad += flyers.bad
    warn += flyers.warn
    if d["flightdeck"] and nt:
        warn.append("Main turrets get in the way of the flight deck.")
    if d["tubes"] > L / 5:
        warn.append("Too many torpedo tubes for the deck space.")
    if d["mines"] > D / 14:
        bad.append(f"No room for {d['mines']} mines. This hull holds about {int(D / 14)}.")
    elif d["mines"] and belt + deck == 0:
        warn.append("Her mines sit on an unarmoured deck. One hit could set them all off.")
    if d["charges"] and not d["hydro"]:
        warn.append("Depth charges but no hydrophones: she can't hear what to drop them on.")
    if d["charges"] > L * 0.9:
        warn.append("Too many depth charges for the deck space.")
    if d["fcradar"] and not guns:
        warn.append("Radar gun control, but no main guns to aim.")
    if d["catapult"] and not d["flightdeck"]:
        bad.append("The steam catapult needs a flight deck.")
    if d["missiles"] > D / 400:
        bad.append(f"No room for {d['missiles']} missiles. This hull holds about {int(D / 400)}.")
    elif d["missiles"] and not (d["radar"] or d["fcradar"]):
        warn.append("Missiles but no radar, so she can't guide them.")
    if d["engine"] == REACTOR and not mill:
        warn.append("Fission at sea is still theory. The spice also halves every 30 days.")
    return dict(
        ok=not bad, bad=bad, warn=warn, parts=parts, capacity=D, total=total, spare=spare, steady=steady, gm=gm,
        shp=shp, crew=round(crew), reach=reach, broadside=broadside, pen10=pen10, proof=proof, guns=guns, freeboard=F, far=far, flak=flak, each=each,
        air=flyers,
        hints={**flyers.hints, "Extras": "Her planes have their own controls. Press Aircraft above these tabs.", "Turrets": turrets.note(tur, d["turret"], far) if nt else "No main turrets fitted. Add some in the Guns tab.",
               "Ammo": (ammo.shell_note(fx) if nt else "No main guns to load.") + (" " + tp.note if d["tubes"] else "")},
        months=6 + 0.15 * math.sqrt(D), cost=total * 0.9 + machinery * 2.2 + (belt + deck + tarm) * 1.6 + main * 4 + flyers.cost,
        hours=hours, years=mage_time(hours, d["mages"]), power=power, engine_note=note, type=classify(d, D),
    )


def turret_body(d, per):
    """Length of a main turret in metres."""
    k = per if d["tline"] == turrets.SIDE else math.ceil(per / 2)
    return 0.30 * d["gun"] * (1 + 0.12 * (k - 2)) * d["tsize"] / 100


def turret_width(d, per):
    k = per if d["tline"] == turrets.SIDE else math.ceil(per / 2)
    return 0.30 * d["gun"] * (0.75 + 0.14 * k) * d["tsize"] / 100


def turret_pitch(d, per):
    """Deck length each turret needs. Without raised turrets, the barrels need clear deck in front."""
    barrel = d["gun"] / 100 * d["barrel"] * 0.9
    return turret_body(d, per) * 1.35 + barrel * (0.23 if d["traise"] else 0.72)


def classify(d, D):
    if d["mines"] >= 60 and d["mines"] * 25 > D and not d["flightdeck"]:
        return "Minelayer"
    if d["charges"] >= 25 and D < 2500 and d["speed"] < 28:
        return "Submarine hunter"
    if d["missiles"] >= 4 and not d["flightdeck"]:
        return "Guided-missile cruiser" if D > 6000 else "Guided-missile destroyer"
    if d["flightdeck"]:
        return "Supercarrier" if D > 60000 else "Aircraft carrier" if D > 15000 else "Light carrier" if d["speed"] >= 22 else "Escort carrier"
    if d["gun"] >= 25 and d["fore"] + d["mid"] + d["aft"]:
        if D < 12000:
            return "Monitor" if d["speed"] < 18 else "Coastal battleship"
        return "Battlecruiser" if d["speed"] >= 28 and d["belt"] < 11 * d["gun"] * 0.7 else ("Fast battleship" if d["speed"] >= 28 else "Battleship")
    if D > 5000 and d["gun"] >= 17:
        return "Heavy cruiser"
    if D > 2800:
        return "Light cruiser"
    if D > 700:
        return "Destroyer" if d["speed"] >= 25 else "Escort"
    return "Torpedo boat" if d["speed"] >= 22 else "Patrol boat"


@kit.install
def airship(d):
    fit, bad = d["fit"], []
    L, W = d["length"], d["width"]
    V = math.pi / 4 * W**2 * L * 0.66  # gas volume, cubic metres
    lift = V * 1.0 * GASES[d["gas"]] / 1000 * (0.94 if d["rigid"] else 1)
    v = d["speed"] * 0.5144
    hp = 0.5 * 1.2 * 0.039 * V ** (2 / 3) * v**3 / 746 * (1 if d["rigid"] else 1.15)
    built = hp / 2 if d["m_engine"] else hp
    frame = V * (0.40 if d["rigid"] else 0.36) / 1000 * (max(L / W, 4) / 6.5) ** 0.25
    engines = built * 0.0042
    if fit.mill:
        engines = kit.count_engines(d, built, bad, 4 + L / 25) * fit.mill.t * 1.3
    crew = (12 + V / 4500 if d["rigid"] else 4 + V / 3000) + 2 * d["fighters"] + d["cannon"] * 2 + d["tnose"] + d["ttop"] + d["tbelly"] + d["ttail"]
    tur = turrets.air_calc(d)
    load = ammo.bomb_load(d, d["bombs"] * 1000)
    guns = d["mgs"] * 0.09 + d["cannon"] * 0.7 + tur.kg / 1000
    air = d["fighters"] * 1.35 + (2.5 if d["fighters"] else 0)
    armour = d["armour"] / 1000 * 7.85 * (30 + L * 0.35)
    parts = {"Frame and skin": frame, "Engines": engines, "Fuel": d["fuel"], "Armour": armour,
             "Bombs and guns": d["bombs"] + guns + d["seamines"] * 0.7, "Crew and fighters": crew * 0.16 + air,
             "Mines and tech": 0.35 * d["radio"] + 0.9 * d["basket"] + 0.2 * d["lights"]}
    total = sum(parts.values())
    spare = lift - total
    cruise = 0.7
    reach = d["fuel"] * 1000 / (hp * cruise**3 * (fit.mill.burn if fit.mill else 0.24)) * d["speed"] * cruise if hp else 0
    ceiling = max(0, 8500 * math.log(max(1.0, lift / max(1, total - 0.5 * d["bombs"])))) + 1500
    if d["m_engine"] or d["m_armour"]:
        ceiling *= 1.35
    hours = guns * 3000 * d["m_guns"] + engines * 4000 * d["m_engine"] + (frame * 700 + armour * 700) * d["m_armour"]
    n = d["m_guns"] + d["m_engine"] + d["m_armour"]
    power = (min(1, load.kg / 40000) * 35 * min(1.6, load.use) + min(1, (d["mgs"] + tur.fire) * ammo.BULLETS[d["bullets"]] / 20) * 15 + min(1, d["fighters"] / 6) * 25
             + min(1, d["speed"] / 80) * 15 + min(1, d["armour"] / 10) * 10 + min(1, d["seamines"] / 20) * 10) * (1 + 0.05 * d["radio"] + 0.05 * d["basket"]) * 3 ** (n / 3)
    warn = []
    if spare < 0:
        bad.append(f"Too heavy to fly by {-spare:,.1f} tonnes. Cut weight, or make it bigger.")
    elif spare > 0.2 * lift:
        warn.append(f"{spare:,.0f} tonnes of lift unused. You could carry more bombs or fuel.")
    if not d["rigid"] and L > 110:
        bad.append("Too long for a blimp: it would fold in the middle. Give it a rigid frame.")
    if not d["rigid"] and d["fighters"]:
        bad.append("Fighters need a rigid frame to hang from.")
    if d["fighters"] and L < 150:
        bad.append("Too small to carry fighters. Aim for at least 150 m.")
    if L / W < 3.2:
        warn.append("Very round: it will be hard to steer.")
    if L / W > 9.5:
        warn.append("Very thin: the frame could break in a storm.")
    if d["speed"] > 80:
        warn.append("Faster than any airship ever built.")
    if d["gas"] == "Hydrogen":
        warn.append("Hydrogen burns. One incendiary bullet could be enough.")
    if d["armour"]:
        warn.append("Armour covers only the gondola and engines, not the gas bags.")
    ammo.bomb_faults(load, d["bombs"], bad)
    if d["ttop"] > L / 45:
        bad.append("Too many turrets on top for this length.")
    if d["ttop"] and not d["rigid"]:
        bad.append("A turret on top needs a rigid frame to stand on.")
    if tur.n and d["tpower"]:
        warn.append("Powered turrets are ahead of their time, so expect jams.")
    if d["gas"] == "Hydrogen" and (d["bullets"] in ("Fire bullets", "Tracer")) and (d["mgs"] or tur.n):
        warn.append("Firing burning bullets from a hydrogen airship is asking for trouble.")
    kind = "Zeppelin" if d["rigid"] else "Blimp"
    if d["fighters"]:
        kind += " carrier"
    elif d["seamines"] >= 8:
        kind += " minelayer"
    elif d["bombs"] >= 8:
        kind += " bomber"
    else:
        kind += " scout"
    return dict(ok=not bad, bad=bad, warn=warn, parts=parts, capacity=lift, total=total, spare=spare, volume=V, hp=hp,
        crew=round(crew), reach=reach, ceiling=ceiling, bombs=load, tur=tur, hints={"Turrets": tur.note, "Ammo": load.note}, months=3 + math.sqrt(V) / 28, cost=frame * 22 + engines * 60 + guns * 20 + air * 25,
        hours=hours, years=mage_time(hours, d["mages"]), power=power, type=kind)
