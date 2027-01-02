"""Fits the parts you've designed (engines, guns, armour, suspension, radios, turrets) into vehicles, and works out what they add to the price.

A vehicle with only standard parts works and costs exactly what it did before this file existed.
"""
import functools
import math
from types import SimpleNamespace

import components as comp
import engines as eng
import gun_turret as tower
import munitions as ammo

ENGINE, GUN, PLATE, GEAR, RADIO, TURRET = PARTS = ("Engine", "Vehicle gun", "Armour plate", "Suspension", "Radio", "Turret")
STANDARD = {ENGINE: "Standard engine", GUN: "Standard gun", PLATE: "Standard armour", GEAR: "Standard suspension", RADIO: "Standard radio", TURRET: "Standard turret"}
SPECS = {  # kind: (default, presets, tabs, calc, stats, card, views, what to say when it works)
    ENGINE: (eng.DEFAULT, eng.PRESETS, eng.TABS, eng.calc, eng.stats, eng.card, eng.views, "It runs"), GUN: (comp.GUN, comp.GUN_PRESETS, comp.GUN_TABS, comp.gun_calc, comp.gun_stats, comp.gun_card, comp.gun_views, "It fires"),
    PLATE: (comp.PLATE, comp.PLATE_PRESETS, comp.PLATE_TABS, comp.plate_calc, comp.plate_stats, comp.plate_card, comp.plate_views, "It holds"), GEAR: (comp.GEAR, comp.GEAR_PRESETS, comp.GEAR_TABS, comp.gear_calc, comp.gear_stats, comp.gear_card, comp.gear_views, "It rolls"),
    RADIO: (comp.RADIO, comp.RADIO_PRESETS, comp.RADIO_TABS, comp.radio_calc, comp.radio_stats, comp.radio_card, comp.radio_views, "It works"),
    TURRET: (tower.DEFAULT, tower.PRESETS, tower.TABS, tower.calc, tower.stats, tower.card, tower.views, "It turns")}
MENUS = {}
for _k in PARTS:
    if _k == TURRET:  # a turret holds one of the guns above
        tower.TABS["Guns"].insert(0, ("maingun", "Gun fitted", MENUS[GUN]))
    MENUS[_k] = ammo.register(_k, *SPECS[_k][:3], standard=STANDARD[_k])
KEYS = {"mill": ENGINE, "maingun": GUN, "sidegun": GUN, "plate": PLATE, "running": GEAR, "wireless": RADIO, "house": TURRET}
ammo.KEYS.update(KEYS)

FORTS = ("Fort", "Coastal fort")
MOST = 12  # engines in one vehicle
LAND, AIRBORNE = (eng.PETROL, eng.DIESEL, eng.GAS, eng.ROTOR, eng.BULB), (eng.PETROL, eng.DIESEL, eng.ROTOR)
RUNS = {  # the types of engine that can drive each thing
    "Tank": LAND + (eng.STEAM,), "Troop carrier": LAND + (eng.STEAM,), "Walker": LAND + (eng.STEAM, eng.TURBINE), "Strider": tuple(t for t in eng.TYPES if t != eng.JET), "Aircraft": AIRBORNE + (eng.JET, eng.GAS), "Helicopter": AIRBORNE + (eng.GAS,),
    "Warship": tuple(t for t in eng.TYPES if t != eng.JET), "U-boat": (eng.DIESEL, eng.PETROL, eng.BULB, eng.URANIUM, eng.SPICE), "Airship": AIRBORNE + (eng.GAS,), "Landing craft": LAND + (eng.STEAM, eng.TURBINE), "Small boat": LAND + (eng.STEAM, eng.TURBINE),
    **{k: tuple(t for t in eng.TYPES if t != eng.JET) for k in FORTS}}
START = {"Tank": "Tank petrol engine", "Troop carrier": "Truck petrol engine", "Walker": "Tank petrol engine", "Strider": "Strider turbine", "Aircraft": "V aircraft engine", "Helicopter": "Helicopter gas turbine", "Warship": "Ship oil turbine", "U-boat": "U-boat diesel engine", "Airship": "Airship diesel engine", "Landing craft": "Landing craft diesel engine", "Small boat": "Landing craft diesel engine", "Fort": "Tank diesel engine", "Coastal fort": "Tank diesel engine"}
TAB = {"Small boat": "Engines", "Warship": "Engines", "U-boat": "Engines", "Airship": "Engines", "Aircraft": "Engines", "Landing craft": "Engine", "Fort": "Garrison", "Coastal fort": "Garrison"}  # where the engine goes; "Engine" for the rest
COUNTS = ("Tank", "Troop carrier", "Walker", "Strider", "Helicopter", *FORTS)  # you choose how many engines. A plane already has a number, and ships work out their own
GUNS = {"Tank": ("Weapons", "gun"), "Walker": ("Weapons", "gun"), "Strider": ("Arms", "gun"), "Warship": ("Guns", "gun"), "U-boat": ("Weapons", "gun"), "Small boat": ("Guns", "gun"), "Fort": ("Guns", "gun"), "Coastal fort": ("Guns", "gun")}
PLATES = {"Tank": "Armour", "Troop carrier": "Armour", "Walker": "Body", "Strider": "Body", "Warship": "Armour", "Landing craft": "Weapons", "Small boat": "Armour", "Fort": "Turrets", "Coastal fort": "Turrets"}
GEARS = {"Tank": "Hull", "Troop carrier": "Hull"}
RADIO_KM = {"Tank": 10, "Troop carrier": 10, "Walker": 10, "Strider": 20, "Aircraft": 35, "Helicopter": 30, "Warship": 700, "U-boat": 500, "Airship": 400, "Landing craft": 60, "Small boat": 120, "Rocket launcher": 10, "Fort": 120, "Coastal fort": 250}  # a standard set
TURRETS = {"Tank": "Turrets", "Walker": "Turrets", "Warship": "Turrets", "U-boat": "Deck guns", "Fort": "Turrets", "Coastal fort": "Turrets"}
TAKES = {"maingun", "gun", "barrel", "per", "perb", "telev", "tline", "tshape", "tsize", "theight", "tslope", "tarm", "turret", "dome", "tturn", "tcup", "trange", "tback", "stab", "mount"}  # what a turret of your own decides


# --- putting the menus into each vehicle -------------------------------------------------------------------------
def insert(rows, row, after=None):
    at = next((i + 1 for i, r in enumerate(rows) if r[0] == after), 0) if after else 0
    rows.insert(at, row)


SPOTS = {}  # the tabs of each vehicle


def equip(kind, default, presets, tabs):
    """Adds the part menus to a vehicle. The dictionaries are changed where they are, so everything that uses them sees it."""
    SPOTS[kind] = tabs
    new = {}
    if kind in RUNS:
        rows = tabs.setdefault(TAB.get(kind, "Engine"), [])
        insert(rows, ("mill", "Engine fitted", MENUS[ENGINE]))
        new["mill"] = STANDARD[ENGINE]
        if kind in COUNTS:
            insert(rows, ("mills", "How many of that engine", 1, MOST, 1, ""), "mill")
            new["mills"] = 1
    if kind in GUNS:
        tab, before = GUNS[kind]
        insert(tabs[tab], ("maingun", "Gun fitted", MENUS[GUN]))
        new["maingun"] = STANDARD[GUN]
        if kind in ("Warship", *FORTS):
            insert(tabs[tab], ("sidegun", "Smaller guns fitted", MENUS[GUN]), "sec")
            new["sidegun"] = STANDARD[GUN]
    if kind in PLATES:
        insert(tabs[PLATES[kind]], ("plate", "Armour made from", MENUS[PLATE]), None if PLATES[kind] in ("Armour", "Weapons", "Turrets") else "crew")
        new["plate"] = STANDARD[PLATE]
    if kind in GEARS:
        insert(tabs[GEARS[kind]], ("running", "Suspension and gears", MENUS[GEAR]), "layout" if kind == "Tank" else "drive")
        new["running"] = STANDARD[GEAR]
    if kind in RADIO_KM:
        insert(tabs["Tech"], ("wireless", "Radio fitted", MENUS[RADIO]), "radio")
        new["wireless"] = STANDARD[RADIO]
    if kind in TURRETS:
        insert(tabs[TURRETS[kind]], ("house", "Turret fitted", MENUS[TURRET]))
        new["house"] = STANDARD[TURRET]
    for d in (default, *presets.values()):
        for k, v in new.items():
            d.setdefault(k, v)


# --- what is fitted ----------------------------------------------------------------------------------------------
def fitted_kind(d, key):
    return ammo.LIBRARY[KEYS[key]].get(d.get(key))


@functools.lru_cache(maxsize=256)
def worked_out(kind, frozen):
    return SPECS[kind][3](dict(frozen))


def result(kind, d):
    if kind == TURRET:
        return tower.calc(d)  # worked out afresh, because the gun inside it may have changed
    return worked_out(kind, tuple((k, v) for k, v in d.items() if k not in ("versions", "loaded", "name", "nation") and isinstance(v, (str, int, float, bool))))


SAME_GUN = dict(weight=1.0, rate=1.0, aim=1.0, pen=1.0, reach=1.0, kick=1.0)
SAME_PLATE = dict(strong=1.0, weight=1.0, work=1.0, safe=0.37, rocket=1.0)
SAME_GEAR = dict(top=1.0, ride=1.0, pull=1.0, grip=1.0, weight=1.0, spread=1.0, handle=1.0, trust=1.0, work=1.0)


def room_for_turret(d):
    """Whether this design has somewhere to put a turret at all."""
    k = d["kind"]
    if k == "Warship" and not d["fore"] + d["mid"] + d["aft"]:
        return False
    return k in TURRETS and (k != "Tank" or d["layout"] in ("Turret on top", "Armoured car (wheels)")) and bool(d.get({"Walker": "turrets", "U-boat": "nguns"}.get(k, "mounts"), 1))


def space(fx):
    s = SimpleNamespace(**fx)
    if "rate" in fx:
        s.fire = (s.rate * s.aim) ** 0.6  # how much more a faster, straighter gun is worth in a fight
    return s


ENDLESS = 1e6  # km or hours, for anything with a reactor


def far(text):
    return "Unlimited" if text in ("1,000,000 km", "1,852,000 km", "1000000.0 hours") else text


def look(d):
    """Everything fitted to a design: each part is None if it's the standard one."""
    k = d["kind"]
    h = fitted_kind(d, "house") if room_for_turret(d) else None
    if h:
        d = dict(d, maingun=h["maingun"])  # the turret brings its own guns
    get = lambda key, where: fitted_kind(d, key) if k in where else None
    fit = SimpleNamespace(mill=None, gun=space(SAME_GUN), side=space(SAME_GUN), plate=space(SAME_PLATE), gear=space(SAME_GEAR), radio=None, turret=None, used=[], wrong=[], n=0)
    if h:
        r = result(TURRET, h)
        fit.turret = SimpleNamespace(name=h["name"], d=h, **r["fx"])
        if not r["ok"]:
            fit.wrong.append(f"The turret “{h['name']}” doesn't work yet. Open it and fix it, or fit another.")
        elif not fit.turret.guns and k not in ("Tank", "Walker"):
            fit.wrong.append(f"The turret “{h['name']}” has no gun. Open it and add one, or fit another.")
        elif k == "U-boat" and fit.turret.guns > 2:
            fit.wrong.append("A U-boat's deck turret can only hold one or two guns.")
    e = get("mill", RUNS)
    if e:
        r = result(ENGINE, e)
        fit.mill = SimpleNamespace(name=e["name"], hp=r["hp"], t=r["kg"] / 1000, burn=r["burn"], m3=r["m3"], trust=r["trust"], fire=r["fire"], family=e["type"], work=r["own"], coal=e["fuelkind"] == eng.COAL and e["type"] in eng.STEAMERS, air=e.get("cool") == eng.AIR, boosted=e["type"] in (eng.PETROL, eng.DIESEL, eng.ROTOR) and e["boost"] != eng.NO_BOOST, burner=e["burner"], high=r["size"][2], snap=r.get("snap", 1.0), danger=r.get("danger", 0), refuel=r.get("refuel"), sink=e["sink"] if e["type"] in eng.STEAMERS and e["condenser"] or e["type"] in eng.REACTORS else None)
        if not r["ok"]:
            fit.wrong.append(f"The engine “{e['name']}” doesn't work yet. Open it and fix it, or fit another.")
        if e["type"] not in RUNS[k]:
            fit.wrong.append(f"{art(e['type'].split(' (')[0].lower())} can't drive this. Fit another engine.")
    for key, slot in (("maingun", "gun"), ("sidegun", "side")):
        g = get(key, GUNS)
        if g:
            r = result(GUN, g)
            part = space(r["fx"])
            part.name, part.work, part.ok = g["name"], r["own"], r["ok"]
            setattr(fit, slot, part)
            if not r["ok"]:
                fit.wrong.append(f"The gun “{g['name']}” doesn't work yet. Open it and fix it, or fit another.")
    for key, slot, where, kind, word in (("plate", "plate", PLATES, PLATE, "armour"), ("running", "gear", GEARS, GEAR, "suspension")):
        p = get(key, where)
        if p:
            r = result(kind, p)
            part = space(r["fx"])
            part.name = p["name"]
            setattr(fit, slot, part)
            if not r["ok"]:
                fit.wrong.append(f"The {word} “{p['name']}” doesn't work yet. Open it and fix it, or fit another.")
    w = get("wireless", RADIO_KM)
    if w and d.get("radio"):
        r = result(RADIO, w)
        fit.radio = SimpleNamespace(name=w["name"], work=r["own"], far=r["far"], good=min(2.2, max(0.25, (r["far"] / RADIO_KM[k]) ** 0.3 * (0.4 + 0.75 * r["clear"]) * (0.85 + 0.2 * (1 - r["heard"])))), kg=r["kg"], fixed=w["aerial"] in ("Tall mast", "Wire on a balloon or kite") and w["high"] > 4)
        if not r["ok"]:
            fit.wrong.append(f"The radio “{w['name']}” doesn't work yet. Open it and fix it, or fit another.")
    return fit


def art(word):
    return ("An " if word[0] in "aeiou" else "A ") + word


def ready(d):
    """The same design, with the numbers that its parts decide filled in, such as the engine's power or the gun's calibre."""
    return settle(dict(d), look(d))


def settle(d, fit):
    """Writes the numbers that the parts decide into a design."""
    k, m = d["kind"], fit.mill
    if fit.turret:
        fill(d, fit.turret)
    if m:
        t = m.family
        n = d.get("mills", 1)
        if k in COUNTS:
            d["hp"] = round(m.hp * n, 1) if m.hp * n < 100 else round(m.hp * n)
        if k == "Aircraft":
            d["hp"] = round(m.hp)
            d["power"] = d["power"] if t not in RUNS[k] else ("Turbojet with afterburner" if m.burner else "Turbojet") if t == eng.JET else "Piston with a supercharger" if m.boosted else "Piston"
        elif k in ("Tank", "Troop carrier"):
            d["diesel"] = t == eng.DIESEL
        elif k == "Walker":
            d["drive"] = "Steam and pistons" if t in eng.STEAMERS else "Petrol and hydraulics"
        elif k == "Strider":
            d["drive"] = "Uranium reactor" if t in eng.REACTORS else "Steam turbines and hydraulics" if t in eng.STEAMERS else "Diesel and electric motors" if t == eng.DIESEL else "Petrol and hydraulics"
        elif k == "Helicopter":
            d["engine"] = "Gas turbine" if t == eng.GAS else "Piston"
        elif k == "Small boat":
            d["hp"] = max(1, round(m.hp))
            d["engine"] = "Gas turbine" if t == eng.GAS else "Steam" if t in eng.STEAMERS else "Petrol" if t in (eng.PETROL, eng.ROTOR) else "Diesel"
        elif k == "U-boat":
            d["nuclear"] = t in eng.REACTORS
        elif k == "Warship":
            d["engine"] = {eng.URANIUM: "Uranium reactor", eng.SPICE: "Spice reactor (experimental)", eng.STEAM: "Coal, piston"}.get(t, "Coal turbine" if m.coal else "Light oil turbine" if m.t / m.hp < 0.022 else "Oil turbine")
    for part, cal, long in ((fit.gun, "gun", "barrel"), (fit.side, "seccal", None)):
        if hasattr(part, "cal") and cal == "gun" and not d.get("guns", 1):
            d[cal] = 0  # it has no main gun at all
        elif hasattr(part, "cal") and cal in d:
            d[cal] = part.cal
            if long:
                d[long] = part.barrel
    if hasattr(fit.plate, "name") and "alloy" in d:
        d["alloy"] = False  # the plate already counts what it's made from
    if hasattr(fit.gear, "name") and "sprung" in d:
        d["sprung"] = fit.gear.sprung
    return d


def fill(d, t):
    """Turns the real sizes of a turret into the settings of the vehicle it sits on."""
    k, h = d["kind"], t.d
    d.update({x: h[x] for x in ("telev", "tline", "tshape", "tslope", "tturn", "tcup", "trange", "tback")}, maingun=h["maingun"])
    d["barrel"] = t.barrel or d["barrel"]
    if k in ("Tank", "Walker"):
        d["gun"], d["guns"], d["stab"] = t.cal, t.guns, h["steady"]
        d["tarm"] = round(100 * h["front"] / d["front"])
    else:
        d["gun"], d["per"] = t.cal or d["gun"], max(1, t.guns)
        if k == "Warship":
            d["perb"], d["turret"] = 0, h["front"]
        elif k == "U-boat":
            d["mount"], d["tarm"] = "Watertight turret", 100
        else:
            d["mount"], d["dome"] = "Armoured turrets", h["front"]
    L, W, H = tower.usual(k, d["gun"], d["per"] if "per" in d else d["guns"], d["tline"], d.get("height", 2.6))
    d["tsize"], d["theight"] = round(100 * math.sqrt(h["long"] * h["wide"] / L / W), 1), round(100 * h["tall"] / H, 1)


def chosen(d, key, before=None):
    """Tidies up after a choice: fitting a gun to something with none gives it one, and another type of engine starts from one that works and is about as strong."""
    if key == "type" and d["kind"] == ENGINE and before:
        want = before.get("hp") or 300
        now = eng.calc(d)
        if not now["ok"] or not want / 3 < now["hp"] < want * 3:
            pool = [p for p in eng.PRESETS.values() if p["type"] == d["type"]]
            best = min(pool, key=lambda p: abs(math.log(result(ENGINE, p)["hp"] / want)))
            d.update(near(dict(best, name=d["name"], nation=d["nation"]), want))
        return
    if d["kind"] == TURRET and key == "maingun" and fitted_kind(d, key):
        d["gun"], d["barrel"] = fitted_kind(d, key)["cal"], fitted_kind(d, key)["barrel"]
    if key == "house" and not fitted_kind(d, key):  # back to an ordinary one, so its settings have to fit their sliders again
        for row in (row for rows in SPOTS[d["kind"]].values() for row in rows if row[0] in TAKES and len(row) == 6):
            d[row[0]] = ammo.tidy(d[row[0]], *row[2:5])
    if key in ("maingun", "house") and fitted_kind(d, key):
        for n in ("guns", "turrets", "nguns", "mounts"):
            if d.get(n) == 0 and not (n == "turrets" and d["kind"] != "Walker"):
                d[n] = 1


def hidden(d):
    """The controls that a chosen part has taken over, so they needn't be shown."""
    if d["kind"] == ENGINE:
        return eng.hidden(d)
    if d["kind"] == TURRET:
        return tower.hidden(d)
    out, k = set(), d["kind"]
    if k in FORTS:
        import forts  # which needs this file first
        out |= forts.hidden(d) - {"house"}
        out |= {"maingun"} if not d["mounts"] else set()
        out |= {"sidegun"} if not d["sec"] else set()
        out |= {"plate"} if "dome" in out else set()
        out |= {"house"} if not d["mounts"] else set()
    if k in RUNS:
        if fitted_kind(d, "mill"):
            out |= {"hp", "power", "diesel", "engine", "nuclear"} if k != "Warship" else {"engine"}
            if k in ("Walker", "Strider"):
                out.add("drive")
        else:
            out.add("mills")
    if k in GUNS:
        if fitted_kind(d, "maingun"):
            out |= {"gun", "barrel"}
        if fitted_kind(d, "sidegun"):
            out.add("seccal")
    if k in TURRETS:
        if k in ("Tank", "Warship") and not room_for_turret(d):
            out.add("house")
        elif room_for_turret(d) and fitted_kind(d, "house"):
            out |= TAKES | ({"guns"} if k in ("Tank", "Walker") else set())
    if k in PLATES and fitted_kind(d, "plate"):
        out.add("alloy")
    if k in GEARS and fitted_kind(d, "running"):
        out.add("sprung")
    if k in RADIO_KM and not d.get("radio"):
        out.add("wireless")
    return out


# --- what it does to the vehicle ---------------------------------------------------------------------------------
def install(calc):
    """Wraps a vehicle's sums, so that it gets its parts first and reports their faults after."""
    @functools.wraps(calc)
    def run(d):
        fit = look(d)
        d = settle(dict(d), fit)
        d["fit"] = fit
        endless = fit.mill and not fit.mill.burn and d["kind"] not in ("Warship", "U-boat", "Strider", *FORTS)  # those have their own rule for reactors
        if endless:
            fit.mill.burn = 1e-9
        if fit.radio:
            d["radio"] = fit.radio.good  # the sums below count a radio as 1 or 0, so a better one counts for more
        r = calc(d)
        r["fit"] = fit
        if fit.turret and GUNS[d["kind"]][0] != TURRETS[d["kind"]]:
            old = r.get("hints", {}).get(GUNS[d["kind"]][0])
            r.setdefault("hints", {})[GUNS[d["kind"]][0]] = f"The main guns come with the turret “{fit.turret.name}”, in the {TURRETS[d['kind']]} tab." + (f" {old}" if old else "")
        for key in KEYS:
            if key in d and d[key] != STANDARD[KEYS[key]] and not fitted_kind(d, key):
                r["warn"].append(f"You don't have “{d[key]}” any more, so a standard one is used.")
        if endless:
            r["reach"] = ENDLESS
            if "hours_up" in r:
                r["hours_up"] = ENDLESS
        fit.n = fit.n or (d["engines"] if d["kind"] in ("Aircraft", "Small boat") else d.get("mills", 1))
        if fit.wrong:
            r["bad"][:0] = fit.wrong
            r["ok"] = False
        plain = r["parts"].get("Armour", 0) if hasattr(fit.plate, "name") else 0
        r["like"] = r["total"] + plain / fit.plate.weight - plain  # its weight with standard armour, which is how the worker sheet sorts tanks
        if fit.radio:
            land, flies = d["kind"] in ("Tank", "Troop carrier", "Walker", "Rocket launcher"), d["kind"] in ("Aircraft", "Helicopter")
            if fit.radio.fixed and flies:
                r["bad"].append("A radio mast can't fly. Fit a radio with a whip or a wire.")
            elif fit.radio.fixed and land:
                r["warn"].append("The radio's big aerial only works while standing still.")
            if (land or flies) and fit.radio.kg > 350:
                r["bad"].append(f"The radio weighs {fit.radio.kg:,.0f} kg, which is far too big for this.")
            r["ok"] = not r["bad"]
        trust = 1.0
        if fit.mill:
            whole = fit.mill.trust if fit.n < 2 else 1 - (1 - fit.mill.trust) * 0.75  # with two, one can limp home
            trust *= 0.55 + 0.45 * min(1, whole / 0.95)
            if fit.mill.trust < 0.85:
                r["warn"].append(f"The engine breaks down often ({fit.mill.trust * 100:.0f}% reliable).")
            trust *= 0.9 + 0.1 * min(1.1, fit.mill.snap)  # a turbo that wakes up slowly
            if fit.mill.danger >= 0.4:
                r["warn"].append("The reactor could melt down.")
            if fit.mill.refuel and fit.mill.refuel < 365:
                r["warn"].append(f"The reactor needs fresh Nebulium every {fit.mill.refuel:.0f} days.")
            if fit.mill.sink == eng.SEA and d["kind"] not in ("Warship", "U-boat", "Landing craft", "Small boat", "Coastal fort"):
                r["bad"].append("The turbine is cooled by sea water, so it only works at sea. Change how the used steam is cooled.")
                r["ok"] = False
            if fit.mill.fire > 0.9 and d["kind"] in ("Tank", "Walker"):
                r["warn"].append("Petrol burns easily when it's hit. A diesel or a fireproof wall would be safer.")
        if hasattr(fit.gear, "name"):
            trust *= 0.8 + 0.2 * min(1.1, fit.gear.trust)
            trust *= 0.94 + 0.06 * fit.gear.handle
        if hasattr(fit.plate, "name") and d["kind"] in ("Tank", "Walker", "Troop carrier", "Strider"):
            trust *= (0.96 + 0.11 * fit.plate.safe) * (0.97 + 0.03 * fit.plate.rocket)
        if trust != 1.0:
            r["power"] *= trust
        return r
    return run


def engine(d, usual, gearbox=0.0, size=1.0):
    """Tonnes of engine: the usual sum, or the real weight of the fitted ones with their gears and mountings."""
    m = d["fit"].mill if "fit" in d else None
    if not m:
        return usual
    return (m.t * d.get("mills", 1) + gearbox * d["hp"]) * size


def turret(d, tonnes, many=1):
    """Tonnes of turret armour and machinery: the usual sum, or the real weight of the ones you designed."""
    t = d["fit"].turret
    return t.steel * many * d["fit"].plate.weight if t else tonnes


def count_engines(d, hp, bad, room):
    """How many fitted engines it takes to make this much power, for ships. Complains if they don't fit."""
    m, fit = d["fit"].mill, d["fit"]
    fit.n = max(1, math.ceil(hp / m.hp - 0.02))
    if fit.n > room:
        bad.append(f"She would need {fit.n:,} of those engines, and has room for about {room:.0f}. Fit bigger ones, or slow down.")
    return fit.n


# --- what it adds to the price -----------------------------------------------------------------------------------
SHARE = {ENGINE: 0.33, GUN: 0.25, PLATE: 0.22, GEAR: 0.12, RADIO: 0.05, TURRET: 0.14}  # the most of a vehicle's work that its standard part can be


def usual_engine(d, hp):
    """The work in the standard engines of this power, for this kind of vehicle."""
    k = d["kind"]
    if k in ("Warship", "U-boat", "Strider") and str(d.get("engine", d.get("drive", ""))).startswith(("Uranium", "Spice")) or d.get("nuclear"):
        return 6000 + 3.2 * size_work(hp)
    if k == "Aircraft":
        return (0.5 if "jet" in d["power"] else 1.6 if "super" in d["power"] else 0.95) * size_work(hp)
    return {"Helicopter": 1.0, "Airship": 1.2, "Warship": 0.9, "U-boat": 0.95, "Strider": 0.75, "Small boat": 0.6}.get(k, 0.42) * size_work(hp)


def size_work(hp):
    return 150 * (max(5, hp) / 300) ** 0.695


def prices(d, r, base):
    """[(what, work of yours, work of the standard parts it replaces)] for every part of your own. base is the sheet's work."""
    fit, out, k = r.get("fit"), [], d["kind"]
    if not fit:
        return out
    if fit.mill:
        n = fit.n
        out.append((f"{n} × {fit.mill.name}" if n > 1 else fit.mill.name, fit.mill.work * n, min(SHARE[ENGINE] * base, usual_engine(d, fit.mill.hp) * n)))
    for g, key, n in ((fit.gun, "gun", guns_of(d, r)), (fit.side, "seccal", d.get("sec", 0))):
        if hasattr(g, "name") and n:
            usual = comp.gun_work(g.cal) * (g.barrel / 35) ** 0.35 if key == "gun" else comp.gun_work(g.cal)
            out.append((f"{n} × {g.name}" if n > 1 else g.name, g.work * n, min(SHARE[GUN] * base * (1 if key == "gun" else 0.4), usual * n)))
    if k in FORTS:  # the sheet's forts are cheap for the guns in them, so a part like the standard one still costs the same
        full = [usual_engine(d, fit.mill.hp) * fit.n] if fit.mill else []
        full += [comp.gun_work(g.cal) * n * (g.barrel / 35 if g is fit.gun else 1) ** 0.35 for g, n in ((fit.gun, guns_of(d, r)), (fit.side, d.get("sec", 0))) if hasattr(g, "name") and n]
        out = [(name, new * min(1, old / usual), old) for (name, new, old), usual in zip(out, full)]
    if fit.turret:
        out.append((fit.turret.name, SHARE[TURRET] * base * fit.turret.work, SHARE[TURRET] * base))  # what the sheet's line already counts is its size and guns
    if hasattr(fit.plate, "name"):
        tonnes = max(0.0, r.get("steel", r["parts"].get("Armour", 0))) / fit.plate.weight
        plain = min(SHARE[PLATE] * base, comp.WORK_TONNE * tonnes)
        if plain:
            out.append((fit.plate.name, plain * fit.plate.work * fit.plate.weight, plain))
    if hasattr(fit.gear, "name"):
        out.append((fit.gear.name, SHARE[GEAR] * base * fit.gear.work, SHARE[GEAR] * base))
    if fit.radio:
        usual = 4.5 if k not in ("Warship", "U-boat", "Airship", *FORTS) else 55
        out.append((fit.radio.name, fit.radio.work, min(SHARE[RADIO] * base, usual)))
    return out


def guns_of(d, r):
    k = d["kind"]
    return r["guns"] if k == "Warship" else r["nguns"] * d["per"] if k == "U-boat" else r.get("cannons", 0)


# --- starting a new part from a vehicle --------------------------------------------------------------------------
def start(ship, key, r):
    """A first design for a part, close to what the vehicle has now."""
    kind, k = KEYS[key], ship["kind"]
    if kind == ENGINE:
        want = ship.get("hp") or (r.get("shp") or r.get("hp") or 300) / (2 if k != "Warship" or r["capacity"] < 15000 else 4)
        want = max(r["hp"], r["ehp"]) if ship.get("nuclear") else want
        pool = [n for n, e in eng.PRESETS.items() if e["type"] in RUNS[k]]
        if k == "Aircraft":
            jet = "jet" in ship["power"]
            pool = [n for n in pool if (eng.PRESETS[n]["type"] == eng.JET) == jet and (jet or "ircraft" in n) and not eng.PRESETS[n]["bypass"]]
        elif k in ("Tank", "Troop carrier"):
            pool = [n for n in pool if n.startswith(("Tank", "Truck", "Heavy")) and ("diesel" in n) == bool(ship["diesel"])]
        elif k == "Warship":
            pool = ["Uranium ship reactor"] if "reactor" in ship["engine"] else ["Coal steam engine for ships"] if "piston" in ship["engine"] else ["Light ship turbine"] if ship["engine"].startswith("Light") else ["Ship oil turbine"]
        elif k == "U-boat":
            pool = ["Uranium ship reactor"] if ship["nuclear"] else ["U-boat diesel engine"]
        elif k == "Strider":
            pool = {"D": ["Tank diesel engine", "U-boat diesel engine"], "S": ["Strider turbine"], "P": ["Heavy tank petrol engine", "Supercharged aircraft engine"], "U": ["Uranium ship reactor"]}[ship["drive"][0]]
        elif k == "Small boat":
            pool = {"Petrol": ["Truck petrol engine", "Heavy tank petrol engine", "Supercharged aircraft engine"], "Diesel": ["Landing craft diesel engine", "Airship diesel engine", "U-boat diesel engine"], "Steam": ["Small steam engine", "Light ship turbine"]}.get(ship["engine"], ["Helicopter gas turbine"])
        elif k == "Walker":
            pool = ["Small steam engine"] if ship["drive"].startswith("Steam") else ["Tank petrol engine", "Heavy tank petrol engine"]
        else:
            pool = [START[k]]
        gap = lambda n: abs(math.log(result(ENGINE, eng.PRESETS[n])["hp"] / max(1, want)))
        best = min(pool or [START[k]], key=gap)
        return near(dict(eng.PRESETS[best]), want)
    if kind == GUN:
        cal = ship["seccal"] if key == "sidegun" else ship.get("gun") or 5
        d = dict(comp.GUN, cal=ammo.tidy(cal, 1.5, 50, 0.1), barrel=min(70, max(8, int(45 if key == "sidegun" else ship["barrel"]))))
        d["recoil"] = ammo.tidy(14 + 2.6 * cal, 8, 140, 1)
        if cal > 16:
            d["liner"] = True
        return d
    if kind == TURRET:
        return first_turret(ship, r)
    if kind == GEAR:
        return dict(comp.GEAR if ship.get("sprung", True) else comp.GEAR_PRESETS["No springs (trench tank)"])
    if kind == PLATE:
        return dict(comp.PLATE_PRESETS["Welded alloy plate"] if ship.get("alloy") or ship.get("welded") else comp.PLATE)
    return dict(comp.RADIO_PRESETS["Ship radio" if RADIO_KM[k] >= 400 else "Aircraft radio" if k in ("Aircraft", "Helicopter") else "Tank radio"])


def first_turret(ship, r):
    """A turret like the one the vehicle already has."""
    k, c = ship["kind"], ship["gun"] or 8.8 * (ship["kind"] == "U-boat")
    n = ship["guns"] if k in ("Tank", "Walker") else ship["per"]
    n = n if c else 0
    d = dict(tower.DEFAULT, **{x: ship[x] for x in ("maingun", "telev", "tline", "tshape", "tslope", "tturn", "tcup", "trange", "tback")})
    spec = {row[0]: row[2:5] for rows in tower.TABS.values() for row in rows if len(row) == 6}
    put = lambda x, v: d.update({x: ammo.tidy(v, *spec[x])})
    for x, v, s in zip(("long", "wide", "tall"), tower.usual(k, c, max(1, n), ship["tline"], ship.get("height", 2.6)), ("tsize", "tsize", "theight")):
        put(x, v * ship[s] / 100)
    put("gun", c if n else 0)
    put("barrel", ship["barrel"])
    put("guns", n)
    front = ship["front"] * ship["tarm"] / 100 if k in ("Tank", "Walker") else ship["turret"] if k == "Warship" else 12 if k == "U-boat" else ship["dome"]
    put("front", front)
    put("side", 0.75 * front)
    put("roof", 0.4 * front)
    d["steady"] = bool(ship.get("stab")) and d["tturn"] != tower.turrets.HAND
    if c > tower.BIG:
        d["load"] = tower.RAMMER
    for _ in range(12):  # the standard one always works, so make sure that this does
        fx = tower.calc(d)
        if fx["fx"]["room"] >= 0.5 and fx["ok"]:
            break
        for x in ("long", "wide", "tall"):
            put(x, d[x] * 1.05 + 0.02)
    return d


def near(d, want):
    """Nudges an engine's size until it makes about the power that's wanted."""
    t = d["type"]
    keys = {"bore": 1 / 3, "stroke": 1 / 3} if t in eng.PISTONS else {"steam": 1.0} if t in eng.STEAMERS else {"air": 1.0} if t in eng.JETS else {"chamber": 1.0} if t == eng.ROTOR else {"heat": 1.0}
    spec = {row[0]: row[2:] for rows in eng.TABS.values() for row in rows if len(row) == 6}
    for _ in range(6):
        hp = result(ENGINE, d)["hp"]
        q = min(3, max(0.33, want / hp))
        if abs(q - 1) < 0.01:
            break
        new = dict(d)
        for k, p in keys.items():
            new[k] = ammo.tidy(d[k] * q**p, *spec[k][:3])
        if not result(ENGINE, new)["ok"] and result(ENGINE, d)["ok"]:
            break
        d = new
    return d


def lines(d, r):
    """Lines for the lore card about each part of your own."""
    fit, out = r.get("fit"), []
    if not fit:
        return out
    if fit.mill:
        out.append(f"**Engine fitted:** {fit.n} × {fit.mill.name}, {fit.mill.hp:,.0f} hp each, {fit.mill.trust * 100:.0f}% reliable  ")
    if fit.turret:
        out.append(f"**Turret fitted:** {fit.turret.name}, {tower.turn_text(fit.turret.turn)} for a full turn  ")
    for g, word in ((fit.gun, "Gun fitted"), (fit.side, "Smaller guns fitted"), (fit.plate, "Armour made from"), (fit.gear, "Suspension")):
        if hasattr(g, "name"):
            out.append(f"**{word}:** {g.name}  ")
    if fit.radio:
        out.append(f"**Radio fitted:** {fit.radio.name}, reaches {fit.radio.far:,.0f} km  ")
    return out
