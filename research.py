"""The research tree: what each tech needs, what a design needs, and who has researched what.

The tree itself is in tech_tree.txt. Progress is saved in research.json, next to this file. No window code here.
"""
import json
import math
from pathlib import Path
from types import SimpleNamespace

import aircraft
import munitions
from nations import NATIONS
from parts import FORTS, KEYS, guns_of, result

HERE = Path(__file__).resolve().parent
FILE = HERE / "research.json"
START, WEEKS = 4301, 52
POWERS = {"Small Nation (5M)": 5, "Regional Power (15M)": 10, "Middle Power (40M)": 15, "Major Power (90M)": 20, "Superpower (190M)": 25}  # RP a week, which is one real day
FOCUS = {"Peacetime": (1.0, 0.0), "Balanced": (0.5, 0.5), "Wartime": (0.0, 1.0)}  # share that arrives as peacetime and wartime RP
TAGS = {"P": "Peacetime", "W": "Wartime", "D": "Either"}
TIERS = [(4305, "T1"), (4310, "T2"), (4315, "T3"), (4318, "T4"), (4321, "T5"), (4326, "T6"), (9999, "T7")]


def read_tree(text):
    tree, group = {}, "Other"
    for n, line in enumerate(text.splitlines(), 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("[") and line.endswith("]"):
            group = line[1:-1].strip()
            continue
        bits = [b.strip() for b in line.split("|", 5)]
        if len(bits) < 6 or not bits[1].isdigit() or not bits[3].isdigit() or bits[2] not in TAGS:
            raise ValueError(f"tech_tree.txt, line {n}: this line isn't laid out like the others.")
        if bits[0] in tree:
            raise ValueError(f"tech_tree.txt, line {n}: {bits[0]} is in there twice.")
        year, cost = int(bits[1]), int(bits[3])
        tree[bits[0]] = SimpleNamespace(name=bits[0], group=group, year=year, tag=bits[2], cost=cost, needs=[b.strip() for b in bits[4].split(";") if b.strip()], effect=bits[5],
                                        tier="Start" if not cost else next(t for y, t in TIERS if year <= y))
    for t in tree.values():
        full = []
        for part in t.needs:
            hits = [part] if part in tree else [n for n in tree if n.startswith(part)]
            if len(hits) != 1:
                raise ValueError(f"tech_tree.txt: {t.name} needs “{part}”, which matches {len(hits)} techs.")
            full += hits
        t.needs = full
    state = {}  # a loop would hang everything that follows prerequisites

    def visit(n):
        if state.get(n) == 1:
            raise ValueError(f"tech_tree.txt: {n} ends up needing itself.")
        if n not in state:
            state[n] = 1
            for m in tree[n].needs:
                visit(m)
            state[n] = 2
    for n in tree:
        visit(n)
    return tree


TREE = read_tree((HERE / "tech_tree.txt").read_text(encoding="utf-8"))
BASE = {n for n, t in TREE.items() if not t.cost}


def chain(names):
    """These techs and everything they need first, in an order that works."""
    out = []

    def visit(n):
        if n not in out:
            for m in TREE[n].needs:
                visit(m)
            if n not in out:
                out.append(n)
    for n in names:
        visit(n)
    return out


def earliest(names):
    """The first year a design with these techs makes sense."""
    return max([START] + [TREE[n].year for n in chain(names)])


# --- what a design needs -----------------------------------------------------------------------------------------
def gun_needs(cal, barrel, howitzer):
    """Anti-tank guns, judged by calibre and length."""
    if howitzer or barrel < 38:
        return []
    if cal > 8 and barrel >= 48:
        return ["Heavy High-Velocity AT Guns (88mm / 17-pdr)"]
    return ["Medium Anti-Tank Guns (50–75mm)"] if cal >= 5 else ["Light Anti-Tank Guns (37mm)"] if cal >= 3 else []


def ship_needs(d, r):
    t, big = r["type"], d["gun"] >= 25 and r["guns"]
    yield t in ("Heavy cruiser",), "Heavy Cruisers (Treaty Cruisers)"
    yield t in ("Battlecruiser", "Fast battleship") or big and d["speed"] >= 28, "Fast Battleships"
    yield big and (d["gun"] >= 42 or r["capacity"] >= 58000), "Super-Heavy Battleships"
    yield t == "Destroyer" and (r["capacity"] >= 1900 or r["flak"]), "Fleet Destroyers"
    yield t in ("Destroyer", "Escort") and r["flak"] and d["aa"] >= 10, "Anti-Aircraft Escort Destroyers"
    yield d["flightdeck"], "Converted Aircraft Carriers"
    yield d["flightdeck"] and r["capacity"] >= 30000, "Fleet Aircraft Carriers"
    yield d["flightdeck"] and d["deck"] >= 75, "Armored Flight Deck & Escort Carriers"
    yield d["flightdeck"] and d["hangtype"].startswith("Armoured"), "Armored Flight Deck & Escort Carriers"
    yield d["catapult"], "Steam-Catapult & Angled-Deck Carriers"
    yield t == "Supercarrier", "Supercarrier Fleet Architecture"
    yield d["charges"] or t == "Submarine hunter", "Improved Destroyers & Depth Charges"
    yield d["hydro"] or d["sweep"], "Naval Minesweeping & Sonar (ASDIC)"
    yield r["flak"] or d["aa"] > 16, "Medium Flak & Dual-Purpose AA Guns"
    yield d["radar"], "Centimetric & Cavity Magnetron Radar"
    yield d["fcradar"], "Radar-Guided Naval Fire Control"
    yield d["missiles"], "Guided-Missile Cruisers & Destroyers"
    yield d["welded"], "High-Grade Alloy Steel & Welding"
    yield d["engine"].startswith(("Spice", "Uranium")), "Civilian Nuclear Power Reactors"


def boat_needs(d, r):
    yield r["capacity"] >= 350, "Ocean-Going Submarines"
    yield r["capacity"] > 1300, "Long-Range Fleet Submarines"
    yield d["snorkel"], "Acoustic Torpedoes & Snorkel Submarines"
    yield d["nuclear"], "Nuclear-Powered Submarines"
    yield d["hydro"], "Naval Minesweeping & Sonar (ASDIC)"


def plane_needs(d, r):
    jet, metal, kmh = d["power"].startswith("Turbojet"), d["frame"].startswith("Metal"), r["kmh"]
    bomber = d["bombs"] > 0 and not d["dive"]
    yield r["type"].startswith("Fighter") and d["hp"] >= 200, "Biplane Fighters"
    yield metal, "All-Metal Monoplane Airframes"
    yield d["power"].startswith("Piston with"), "High-Octane Supercharged Engines"
    yield r["type"].startswith("Fighter") and metal and kmh >= 400, "Monoplane Interceptors"
    yield d["hook"] or d["torpedo"], "Carrier-Capable Naval Aircraft"
    yield d["dive"], "Dive Bombers"
    yield bomber and d["engines"] in (2, 3) and not jet, "Twin-Engine Medium Bombers"
    yield bomber and d["engines"] >= 4 and not jet, "Heavy Four-Engine Strategic Bombers"
    yield d["droptanks"], "High-Altitude Escort Fighters"
    yield jet, "Turbojet Fighters"
    yield d["swept"], "Swept-Wing Transonic Jet Fighters"
    yield d["power"].endswith("afterburner"), "Supersonic Fighters & Afterburners"
    yield jet and d["bombs"] >= 2000, "Strategic Jet Bombers"
    yield d["radar"], "Airborne & Fire-Control Radar"
    yield d["camera"] and metal and r["ceiling"] >= 8500, "Long-Range Strategic Recon"
    yield d["camera"] and jet and r["ceiling"] >= 13000, "High-Altitude Spy Aircraft Recon"
    yield r["type"].lower().endswith("transport plane"), "Civil & Utility Transport Aircraft"
    yield r["type"].endswith("Transport plane") and metal and d["chutes"], "Airborne Paratrooper Transports"


def tank_needs(d, r):
    t, turret = r["type"], d["layout"] == "Turret on top"
    how = d["guntype"].startswith("Howitzer")
    yield turret and (r["total"] >= 22 and not d["sloped"] or d["minit"] >= 2), "Interwar Multi-Turret / Heavy Tanks"
    yield turret and d["front"] >= 50 and r["kmh"] < 26, "Infantry Tanks (Heavy Slow Armor)"
    yield turret and t == "Medium tank", "Medium Tanks"
    yield turret and r["total"] >= 40 and d["front"] >= 60 and t != "Main battle tank", "Heavy Breakthrough Tanks"
    yield d["sloped"], "Sloped-Armor Medium Tanks"
    yield turret and d["sloped"] and d["gun"] >= 7.5 and d["barrel"] >= 48, "Advanced Late-War Medium Tanks"
    yield t == "Super-heavy tank", "Super-Heavy Tanks (Experimental)"
    yield t == "Main battle tank", "First-Generation Main Battle Tanks (MBTs)"
    yield t in ("Self-propelled howitzer", "Self-propelled gun"), "Self-Propelled Artillery & Assault Guns"
    yield t == "Tank hunter", "Tank Destroyers (Turretless / Open-Top)"
    yield d["diesel"], "Diesel Tank Engines & Improved Suspension"
    yield d["alloy"], "High-Grade Alloy Steel & Welding"
    yield d["stab"], "Stabilized-Gun & Early Composite MBTs"
    yield d["night"], "Night Vision & Infrared Scopes"
    yield d["nbc"], "NBC-Protected Armored Vehicles"
    yield d["amphib"], "Tracked Amphibious APCs"
    for n in gun_needs(d["gun"], d["barrel"], how) if r["cannons"] else []:
        yield True, n


def walker_needs(d, r):
    yield d["alloy"], "High-Grade Alloy Steel & Welding"
    yield d["stab"], "Stabilized-Gun & Early Composite MBTs"
    yield d["night"], "Night Vision & Infrared Scopes"
    for n in gun_needs(d["gun"], d["barrel"], d["guntype"].startswith("Howitzer")) if r["cannons"] else []:
        yield True, n


def strider_needs(d, r):
    yield d["alloy"], "High-Grade Alloy Steel & Welding"
    yield d["night"], "Night Vision & Infrared Scopes"
    yield d["drive"] == "Uranium reactor", "Civilian Nuclear Power Reactors"


def gun_carriage_needs(d, r):
    t = r["type"]
    yield d["wheels"] == "Rubber tyres" and t not in ("Railway gun", "Mortar", "Heavy mortar"), "Pneumatic-Tired Towed Artillery"
    yield t == "Heavy mortar", "Heavy Trench & Siege Mortars"
    yield t in ("Railway gun", "Siege howitzer"), "Heavy Railway & Siege Guns"
    yield t == "Anti-aircraft gun", "Medium Flak & Dual-Purpose AA Guns"
    yield t == "Anti-aircraft gun" and d["cal"] >= 7.5, "Heavy AA Guns & Proximity Fuses"
    yield d["radar"], "Airborne & Fire-Control Radar"
    for n in gun_needs(d["cal"], d["barrel"], False) if t == "Anti-tank gun" else []:
        yield True, n


def small_needs(d, r):
    t = r["type"]
    yield d["action"] == "Semi-automatic" and t != "Pistol", "Semi-Automatic Service Rifles"
    yield t == "Assault rifle", "Selective-Fire Assault Rifles"
    yield t == "Automatic rifle", "Full-Power Battle Rifles & Universal Gear"
    yield d["night"], "Night Vision & Infrared Scopes"


def ammo_needs(d, r):
    fill, fuse = d.get("fill"), d.get("fuse", "")
    yield str(fuse).startswith("Near the target"), "Heavy AA Guns & Proximity Fuses"
    yield d["kind"] == "Shell" and fill == "Nuclear", "Tactical Nuclear Artillery"
    yield fill == "Atomic", "Atomic Bomb Program"
    yield str(fill).startswith("Hydrogen"), "Thermonuclear (Hydrogen) Bomb Program"
    yield d.get("push") == "Rocket motor" or d.get("boost"), "Unguided Rocket Artillery"
    yield d.get("guide") == "Steered by radio", "Early Electromechanical Computing"
    yield d.get("guide") == "Radar seeker", "Airborne & Fire-Control Radar"
    yield d.get("guide") == "Television camera", "Transistor Electronics"
    yield d.get("listen"), "Acoustic Torpedoes & Snorkel Submarines"


def engine_needs(d, r):
    t = d["type"]
    yield t.startswith("Diesel") and r["hp"] >= 60 and d["bore"] < 250, "Diesel Tank Engines & Improved Suspension"
    yield t.startswith("Petrol") and d["boost"] != "None", "High-Octane Supercharged Engines"
    yield t.startswith(("Turbojet", "Gas turbine")), "Turbojet Fighters"
    yield t.startswith("Turbojet") and d["burner"], "Supersonic Fighters & Afterburners"
    yield t.startswith(("Uranium", "Nebulium")), "Civilian Nuclear Power Reactors"


def gun_part_needs(d, r):
    yield d["breech"] == "Automatic loader", "Advanced Late-War Medium Tanks"
    yield d["bore"].startswith("Smooth") or "computer" in d["sight"], "Stabilized-Gun & Early Composite MBTs"


def plate_needs(d, r):
    yield d["join"] in ("Welds", "Slots together, then welded") or d["steel"].startswith("Molybdenum"), "High-Grade Alloy Steel & Welding"
    yield d["tiles"], "Stabilized-Gun & Early Composite MBTs"


def turret_needs(d, r):
    yield d["make"] == "Welded plates", "High-Grade Alloy Steel & Welding"
    yield d["load"] == "Automatic loader" and d["guns"], "Advanced Late-War Medium Tanks"
    yield d["steady"], "Stabilized-Gun & Early Composite MBTs"


def gear_needs(d, r):
    yield d["springs"].startswith(("Torsion", "Big coil")), "Diesel Tank Engines & Improved Suspension"
    yield d["springs"].startswith("Gas") or d["box"] == "Automatic", "First-Generation Main Battle Tanks (MBTs)"


PART_RULES = {"Engine": engine_needs, "Vehicle gun": gun_part_needs, "Armour plate": plate_needs, "Suspension": gear_needs, "Radio": lambda d, r: (), "Turret": turret_needs}


def launcher_needs(d, r):
    yield True, "Unguided Rocket Artillery"
    yield d["mount"].startswith("On an arm") or d["mount"] == "On armoured tracks", "Self-Propelled Multiple Rocket Launchers"
    yield d["fill"] == "Nuclear", "Tactical Nuclear Artillery"


def missile_needs(d, r):
    yield d["liquid"] or d["target"] == "Cities and bases", "Liquid-Fuel Rocketry (Experimental)"
    yield d["target"] == "Aircraft", "Surface-to-Air Missiles (SAM) — Early"
    yield d["target"] == "Aircraft" and d["base"] in ("Truck launcher", "Armoured tracks"), "Mobile Radar-Guided AA & Field SAMs"
    yield d["target"] == "Cities and bases" and r["reach"] >= 60, "Rocket Interceptors / Ballistic Missiles"
    yield d["target"] == "Cities and bases" and (r["reach"] >= 1000 or d["stages"] > 1), "Intermediate-Range Ballistic Missiles (IRBM)"
    yield d["target"] == "Ships", "Guided-Missile Cruisers & Destroyers"
    yield d["guide"].startswith("Computer"), "Vacuum Tube Mainframe Computers"
    eyes = (d["seek"], d["seek2"]) if d["guide"].startswith("Homes") else ()
    yield "Heat" in eyes, "Night Vision & Infrared Scopes"
    yield "Enemy radar signals" in eyes or d["aux"] == "Jammer", "Global Signals Intelligence (SIGINT) Arrays"
    yield "Television camera" in eyes or eyes[1:] and eyes[1] != "None", "Transistor Electronics"
    yield d["fill"] == "Nuclear", "Atomic Bomb Program"
    yield d["fill"] == "Hydrogen", "Thermonuclear (Hydrogen) Bomb Program"


def handheld_needs(d, r):
    yield True, "Shaped-Charge AT Launchers"
    yield d["action"] == "Recoilless gun" or d["action"].startswith("Missile"), "Recoilless Rifles & Guided AT Prototypes"
    yield d["night"], "Night Vision & Infrared Scopes"


def heli_needs(d, r):
    yield True, "Utility & Transport Helicopters"
    yield d["engine"] == "Gas turbine", "Turbojet Fighters"


def troop_needs(d, r):
    armoured = d["front"] >= 5 or d["side"] >= 5
    yield d["drive"] != "Wheels" and armoured, "Half-Track Armored Personnel Carriers"
    yield d["drive"] == "Half-track" and d["seats"] >= 6, "Motorized Infantry & Half-Track Doctrine"
    yield d["drive"] == "Wheels" and not armoured, "National Highway & Trucking Logistics"
    yield d["amphib"], "Tracked Amphibious APCs"
    yield d["alloy"], "High-Grade Alloy Steel & Welding"
    yield d["diesel"], "Diesel Tank Engines & Improved Suspension"
    yield d["nbc"], "NBC-Protected Armored Vehicles"
    yield d["night"], "Night Vision & Infrared Scopes"


def fort_needs(d, r):
    yield r["guns"] and d["gun"] >= 24, "Heavy Railway & Siege Guns"
    yield d["aa"] > 16 or r["flak"], "Medium Flak & Dual-Purpose AA Guns"
    yield r["flak"] and d["gun"] >= 7.5, "Heavy AA Guns & Proximity Fuses"
    yield d["radar"], "Centimetric & Cavity Magnetron Radar"
    yield d["night"], "Night Vision & Infrared Scopes"
    yield d.get("hydro"), "Naval Minesweeping & Sonar (ASDIC)"


def craft_needs(d, r):
    yield True, "Amphibious Landing Craft"
    yield d["rockets"], "Unguided Rocket Artillery"


def small_boat_needs(d, r):
    yield d["charges"] >= 10, "Improved Destroyers & Depth Charges"
    yield d["hydro"] or d["sweep"], "Naval Minesweeping & Sonar (ASDIC)"
    yield d["radar"], "Centimetric & Cavity Magnetron Radar"
    yield d["rockets"], "Unguided Rocket Artillery"
    yield d["missiles"], "Guided-Missile Cruisers & Destroyers"
    yield d["built"] in ("Light alloy", "Welded alloy steel"), "High-Grade Alloy Steel & Welding"
    yield d["engine"] == "Gas turbine" and not r["fit"].mill, "Turbojet Fighters"


RULES = {"Small boat": small_boat_needs, **PART_RULES, "Fort": fort_needs, "Coastal fort": fort_needs, "Rocket launcher": launcher_needs, "Missile": missile_needs, "Anti-tank launcher": handheld_needs, "Helicopter": heli_needs, "Troop carrier": troop_needs, "Landing craft": craft_needs, "Warship": ship_needs, "U-boat": boat_needs, "Aircraft": plane_needs, "Tank": tank_needs, "Walker": walker_needs, "Strider": strider_needs, "Artillery": gun_carriage_needs, "Small arm": small_needs, "Shell": ammo_needs, "Bomb": ammo_needs, "Torpedo": ammo_needs}
MAKES = {  # what each tech gives you in the ship maker, shown in the Research window
    "High-Grade Alloy Steel & Welding": "Ships: welded hull. Small boats: alloy hulls. Tanks, walkers and striders: alloy steel armour. Turrets: welded plates.",
    "Civilian Nuclear Power Reactors": "Ships: uranium and spice reactors. Striders: uranium reactor.", "Atomic Bomb Program": "Bombs: the Atomic filling.", "Thermonuclear (Hydrogen) Bomb Program": "Bombs: the Hydrogen filling.",
    "Long-Range Strategic Recon": "Aircraft: metal camera planes that fly above 8,500 m.", "High-Altitude Spy Aircraft Recon": "Aircraft: jet camera planes that fly above 13,000 m.",
    "Centimetric & Cavity Magnetron Radar": "Ships, small boats and forts: radar.", "Airborne & Fire-Control Radar": "Aircraft: radar in the nose. Artillery: radar aiming.",
    "Semi-Automatic Service Rifles": "Small arms: semi-automatic rifles.", "Selective-Fire Assault Rifles": "Small arms: assault rifles.", "Full-Power Battle Rifles & Universal Gear": "Small arms: full-power automatic rifles.",
    "Night Vision & Infrared Scopes": "Small arms, tanks, walkers, striders and forts: night vision.",
    "Pneumatic-Tired Towed Artillery": "Artillery: rubber tyres.", "Light Anti-Tank Guns (37mm)": "Long guns of 3 to 5 cm, towed or on a tank.", "Heavy Trench & Siege Mortars": "Artillery: mortars over 14 cm.",
    "Medium Flak & Dual-Purpose AA Guns": "Artillery: anti-aircraft guns. Ships: main guns that aim at aircraft, or more than 16 anti-aircraft guns. Forts: the same.", "Heavy Railway & Siege Guns": "Artillery: railway guns and siege howitzers. Forts: guns of 24 cm or more.",
    "Medium Anti-Tank Guns (50–75mm)": "Long guns of 5 to 8 cm, towed or on a tank.", "Self-Propelled Artillery & Assault Guns": "Tanks: gun carriers.",
    "Heavy High-Velocity AT Guns (88mm / 17-pdr)": "Long guns over 8 cm, towed or on a tank.", "Heavy AA Guns & Proximity Fuses": "Shells: the radar fuse. Artillery: anti-aircraft guns of 7.5 cm or more.", "Tactical Nuclear Artillery": "Shells: the Nuclear filling.",
    "Interwar Multi-Turret / Heavy Tanks": "Tanks: 22 tonnes or more, or several small turrets.", "Diesel Tank Engines & Improved Suspension": "Tanks: diesel engine.", "Infantry Tanks (Heavy Slow Armor)": "Tanks: slow ones with 50 mm or more in front.",
    "Medium Tanks": "Tanks: turreted, 8.5 to 22 tonnes (up to 38 if sloped).", "Tank Destroyers (Turretless / Open-Top)": "Tanks: tank hunters.", "Sloped-Armor Medium Tanks": "Tanks: sloped hull armour.", "Heavy Breakthrough Tanks": "Tanks: 40 tonnes or more with 60 mm in front.",
    "Advanced Late-War Medium Tanks": "Tanks: sloped, with a long gun of 7.5 cm or more. Turrets: automatic loaders.", "Super-Heavy Tanks (Experimental)": "Tanks: 75 tonnes or more.", "First-Generation Main Battle Tanks (MBTs)": "Tanks: fast, sloped, with a long 9 cm gun or bigger.",
    "NBC-Protected Armored Vehicles": "Tanks and troop carriers: filtered air under pressure.", "Tracked Amphibious APCs": "Tanks and troop carriers: ones that float.", "Stabilized-Gun & Early Composite MBTs": "Tanks and walkers: steadied guns. Turrets: the same.",
    "Biplane Fighters": "Aircraft: fighters of 200 hp or more.", "Civil & Utility Transport Aircraft": "Aircraft: unarmed transport planes.", "All-Metal Monoplane Airframes": "Aircraft: metal frames.", "Carrier-Capable Naval Aircraft": "Aircraft: carrier hooks and torpedoes.",
    "High-Octane Supercharged Engines": "Aircraft: superchargers.", "Twin-Engine Medium Bombers": "Aircraft: bombers with 2 or 3 engines.", "Dive Bombers": "Aircraft: dive brakes.", "Monoplane Interceptors": "Aircraft: metal fighters faster than 400 km/h.",
    "Airborne Paratrooper Transports": "Aircraft: metal transport planes with parachutes.", "Heavy Four-Engine Strategic Bombers": "Aircraft: bombers with 4 or more engines.", "High-Altitude Escort Fighters": "Aircraft: drop tanks.", "Turbojet Fighters": "Aircraft: jet engines. Small boats: gas turbines.",
    "Swept-Wing Transonic Jet Fighters": "Aircraft: swept-back wings.", "Strategic Jet Bombers": "Aircraft: jets with 2 tonnes of bombs or more.", "Supersonic Fighters & Afterburners": "Aircraft: afterburners.",
    "Naval Minesweeping & Sonar (ASDIC)": "Ships, small boats, U-boats and coastal forts: hydrophones. Ships and small boats: minesweeping gear.", "Improved Destroyers & Depth Charges": "Ships: depth charges. Small boats: 10 or more depth charges.", "Ocean-Going Submarines": "U-boats: 350 tonnes or more.", "Heavy Cruisers (Treaty Cruisers)": "Ships: heavy cruisers.",
    "Converted Aircraft Carriers": "Ships: flight decks.", "Fleet Destroyers": "Ships: destroyers of 1,900 tonnes or more, or with guns that aim at aircraft.", "Long-Range Fleet Submarines": "U-boats: over 1,300 tonnes.", "Fleet Aircraft Carriers": "Ships: carriers of 30,000 tonnes or more.",
    "Fast Battleships": "Ships: big guns at 28 knots or more.", "Radar-Guided Naval Fire Control": "Ships: radar gun control.", "Anti-Aircraft Escort Destroyers": "Ships: destroyers with 10 or more anti-aircraft guns and guns that aim at aircraft.",
    "Armored Flight Deck & Escort Carriers": "Ships: carriers with 75 mm or more on the deck, or an armoured hangar.", "Super-Heavy Battleships": "Ships: guns of 42 cm or more, or 58,000 tonnes.", "Acoustic Torpedoes & Snorkel Submarines": "U-boats: air mast. Torpedoes: ones that listen for propellers.",
    "Steam-Catapult & Angled-Deck Carriers": "Ships: steam catapult.", "Guided-Missile Cruisers & Destroyers": "Ships and small boats: guided missiles. Missiles: ones aimed at ships.", "Nuclear-Powered Submarines": "U-boats: uranium reactor.", "Supercarrier Fleet Architecture": "Ships: carriers over 60,000 tonnes.",
    "Unguided Rocket Artillery": "Rocket launchers. Landing craft and small boats: rockets.", "Self-Propelled Multiple Rocket Launchers": "Rocket launchers: half-track and tracked ones.", "Liquid-Fuel Rocketry (Experimental)": "Missiles: liquid fuel, and rockets aimed at cities.",
    "Surface-to-Air Missiles (SAM) — Early": "Missiles: ones aimed at aircraft.", "Mobile Radar-Guided AA & Field SAMs": "Missiles: anti-air missiles on trucks or tracks.", "Rocket Interceptors / Ballistic Missiles": "Missiles: ones that reach a city 60 km away or more.",
    "Intermediate-Range Ballistic Missiles (IRBM)": "Missiles: 1,000 km or more, or several stages.", "Vacuum Tube Mainframe Computers": "Missiles: guidance by computer and gyroscopes.", "Shaped-Charge AT Launchers": "Anti-tank launchers.",
    "Recoilless Rifles & Guided AT Prototypes": "Anti-tank launchers: recoilless guns and wire-guided missiles.", "Utility & Transport Helicopters": "Helicopters.", "Half-Track Armored Personnel Carriers": "Troop carriers: armoured, on half or full tracks.",
    "Motorized Infantry & Half-Track Doctrine": "Troop carriers: half-tracks with 6 seats or more.", "National Highway & Trucking Logistics": "Troop carriers: unarmoured trucks.", "Amphibious Landing Craft": "Landing craft."
}


def carries(d, r):
    """The ammunition and planes a design really uses: [(kind, name)]."""
    k, out = d["kind"], []
    if k == "Warship":
        out = [("Shell", d["shell"]), ("Shell", d["shell2"])] * bool(r["guns"]) + [("Shell", d["secshell"])] * bool(d["sec"]) + [("Torpedo", d["torp"])] * bool(d["tubes"])
        out += [("Aircraft", s.name) for s in r["air"].squads] + [("Bomb", b.name) for b, _ in r["air"].bombs] + [("Torpedo", d["airtorp"])] * bool(d["ntorp"])
    elif k == "Small boat":
        out = [("Shell", d["shell"]), ("Shell", d["shell2"])] * bool(d["guns"]) + [("Torpedo", d["torp"])] * bool(d["tubes"])
    elif k == "U-boat":
        out = [("Shell", d["shell"]), ("Shell", d["shell2"])] * bool(r["nguns"]) + [("Torpedo", d["torp"])] * bool(r["tubes"])
    elif k in FORTS:
        out = [("Shell", d["shell"]), ("Shell", d["shell2"])] * bool(r["guns"]) + [("Shell", d["secshell"])] * bool(d["sec"]) + [("Torpedo", d.get("torp"))] * bool(d.get("tubes"))
    elif k == "Artillery" or k in ("Tank", "Walker", "Strider") and r["cannons"]:
        out = [("Shell", d["shell"]), ("Shell", d["shell2"])]
    elif k in ("Aircraft", "Airship"):
        out = [("Bomb", d["bomb"])] * bool(d["bombs"]) + [("Torpedo", d.get("torp"))] * bool(d.get("torpedo"))
    elif k == "Turret" and r["fx"]["guns"]:
        out = [("Vehicle gun", d["maingun"])]
    used = {"house": not r.get("fit") or r["fit"].turret, "maingun": guns_of(d, r), "sidegun": d.get("sec"), "wireless": d.get("radio")} if r.get("fit") else {}
    return out + [(kind, d[key]) for key, kind in KEYS.items() if r.get("fit") and d.get(key) and used.get(key, True)]


def needs(d, r):
    """Every tech a design uses directly, in tree order. A tech the file no longer has is skipped."""
    found = {n for ok, n in RULES[d["kind"]](d, r) if ok} if d["kind"] in RULES else set()
    for kind, name in carries(d, r):
        a = munitions.LIBRARY[kind].get(name)
        if a:
            found |= set(needs(a, aircraft.calc(a))) if kind == "Aircraft" else {n for ok, n in PART_RULES[kind](a, result(kind, a)) if ok} if kind in PART_RULES else {n for ok, n in ammo_needs(a, None) if ok}
    return [n for n in TREE if n in found and n not in BASE]


# --- who has researched what ------------------------------------------------------------------------------------
def blank():
    return {"power": "Middle Power (40M)", "focus": "Balanced", "P": 0.0, "W": 0.0, "done": [], "paid": {}}


STATE = {"year": START, "week": 1, "strict": False, "nations": {}}


def number(v, top=1e7):
    return min(top, max(0.0, float(v))) if isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) else 0.0


def load_state():
    """Reads research.json, checking every value. Returns a message if the file was unreadable."""
    try:
        raw = json.loads(FILE.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None
    except (OSError, ValueError):
        raw = None
    if not isinstance(raw, dict):
        try:
            FILE.replace(FILE.with_name("research-broken.json"))
        except OSError:
            pass
        return "research.json couldn't be read, so I started afresh and kept the old file as research-broken.json."
    STATE["year"] = int(min(9999, max(START, number(raw.get("year"), 9999))))
    STATE["week"] = int(min(WEEKS, max(1, number(raw.get("week"), WEEKS))))
    STATE["strict"] = raw.get("strict") is True
    STATE["nations"] = {}
    for name, s in (raw["nations"].items() if isinstance(raw.get("nations"), dict) else []):
        if not isinstance(s, dict):
            continue
        n = blank()
        n["power"] = s.get("power") if s.get("power") in POWERS else n["power"]
        n["focus"] = s.get("focus") if s.get("focus") in FOCUS else n["focus"]
        n["P"], n["W"] = number(s.get("P")), number(s.get("W"))
        n["done"] = [x for x in s.get("done", []) if isinstance(x, str)] if isinstance(s.get("done"), list) else []
        n["paid"] = {k: number(v) for k, v in s["paid"].items() if number(v)} if isinstance(s.get("paid"), dict) else {}
        STATE["nations"][name] = n
    return None


def save_state():
    spare = FILE.with_name("research.json.new")
    spare.write_text(json.dumps(STATE, indent=2, ensure_ascii=False), encoding="utf-8")
    spare.replace(FILE)


def of(nation):
    return STATE["nations"].setdefault(nation, blank())


def done(nation):
    s = STATE["nations"].get(nation)
    return BASE | (set(s["done"]) & TREE.keys() if s else set())


def missing(nation, names):
    have = done(nation)
    return [n for n in names if n not in have]


def ready(nation, name):
    """Can this be researched now?"""
    have = done(nation)
    return name not in have and all(n in have for n in TREE[name].needs)


def left(nation, name):
    return max(0.0, TREE[name].cost - of(nation)["paid"].get(name, 0))


def can_spend(nation, name):
    s, tag = of(nation), TREE[name].tag
    return s["P"] * (tag in "PD") + s["W"] * (tag in "WD")


def invest(nation, name, amount):
    """Puts RP into a tech, finishing it if that covers the cost. Returns the RP spent."""
    s, tag = of(nation), TREE[name].tag
    if not ready(nation, name):
        return 0
    amount = min(max(0.0, amount), left(nation, name), can_spend(nation, name))
    order = [tag] if tag != "D" else sorted("PW", key=lambda k: -s[k])  # either kind: use the bigger pile first
    rest = amount
    for k in order:
        take = min(rest, s[k])
        s[k] = round(s[k] - take, 2)
        rest -= take
    s["paid"][name] = round(s["paid"].get(name, 0) + amount, 2)
    if left(nation, name) < 0.01:
        grant(nation, [name])
    return amount


def grant(nation, names):
    s = of(nation)
    for n in chain(names):
        if n not in BASE and n not in s["done"]:
            s["done"].append(n)
        s["paid"].pop(n, None)


def built_on(nation, name):
    """What this nation has already researched that relies on this."""
    return [n for n in of(nation)["done"] if n in TREE and n != name and name in chain([n])]


def undo(nation, name):
    s = of(nation)
    gone = {name, *built_on(nation, name)}
    s["done"] = [n for n in s["done"] if n not in gone]


def advance(weeks):
    """Moves the date on and pays every nation."""
    for n in NATIONS:
        s = of(n)
        peace, war = FOCUS[s["focus"]]
        s["P"] = round(s["P"] + POWERS[s["power"]] * peace * weeks, 2)
        s["W"] = round(s["W"] + POWERS[s["power"]] * war * weeks, 2)
    total = STATE["week"] - 1 + weeks
    STATE["year"], STATE["week"] = STATE["year"] + total // WEEKS, total % WEEKS + 1
