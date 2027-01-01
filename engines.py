"""The engine builder. An engine you save here can be fitted to anything with an engine, as often as you like.

Rules of thumb, tuned against real engines: the Liberty and Merlin, the Maybach tank engines, Parsons turbines, and the first jets.
"""
import math

import munitions as ammo
from ship_draw import line, oval, person, poly, rect, ruler

PETROL, DIESEL, STEAM, TURBINE, GAS, JET, URANIUM, SPICE, ROTOR, BULB = TYPES = [
    "Petrol (pistons)", "Diesel (pistons)", "Steam engine (pistons)", "Steam turbine", "Gas turbine (turns a shaft)", "Turbojet (pushes with hot air)", "Uranium reactor and turbine", "Nebulium reactor and turbine (experimental)", "Petrol (spinning rotors, no pistons)", "Hot bulb (simple, burns nearly anything)"]
ammo.RENAMED["Spice reactor and turbine (experimental)"] = SPICE
PISTONS, STEAMERS, JETS, REACTORS = (PETROL, DIESEL, BULB), (STEAM, TURBINE), (GAS, JET), (URANIUM, SPICE)
CYLINDERS = PISTONS + (ROTOR,)  # everything that burns its fuel in a closed chamber
LAYOUTS = {"In a row": (1, 1.08, 1.0), "V": (2, 1.0, 1.0), "W (three rows)": (3, 0.96, 1.05), "Flat (lies on its side)": (2, 1.03, 1.0), "Star": (1, 0.84, 1.05), "Double star": (2, 0.82, 1.12), "Opposed (two pistons in each cylinder)": (1, 1.15, 1.2)}  # rows, weight, work
WATER, AIR = "Water and radiators", "Air (fins)"
NO_BOOST, ONE, TWO, TURBO, TWIN, BOTH = BOOSTS = ["None", "Supercharger", "Two-stage supercharger (for high up)", "Turbo (runs on the exhaust)", "Two turbos", "Turbo feeding a supercharger"]
GEARED, EXHAUST = (ONE, TWO, BOTH), (TURBO, TWIN, BOTH)
BLOWERS = {"Flings the air outward (light)": (1.0, 1.0, 1.0, 1.0), "Two lobes (pulls hard from low speed)": (1.35, 1.15, 1.08, 0.95), "Two screws (best, costs more)": (0.9, 0.92, 1.06, 1.25)}  # power it eats, how hot it makes the air, pull at low speed, work
COOLERS = {"None": (1.0, 0.0, 0.0, 1.0), "Air cooler": (0.64, 0.045, 0.05, 1.05), "Water cooler": (0.5, 0.06, 0.08, 1.09)}  # heat left, extra power, kg for each hp, work
JUICES = {"Petrol": (1.0, 1.0, 0.0, 1.0), "Alcohol": (1.04, 1.6, 1.2, 0.75), "Wood gas (burns wood on board)": (0.58, 2.6, 2.5, 0.35)}  # power, how much it burns, how hard it can be squeezed, fire risk
METALS = {"Cast iron": (40, 1.0, 0.36), "Cast steel": (28, 1.12, 0.62), "Aluminium alloy": (15.5, 1.28, 0.84)}  # kg a litre, how hard it can be worked, work
CARE = {"Quick and cheap": (0.86, 0.75), "Ordinary": (1.0, 1.0), "Fitted by hand": (1.12, 1.25)}  # how hard it can be worked, work
BOILERS = {"Fire tubes (old, simple)": (6.5, 0.68, 18, 0.7), "Water tubes": (3.2, 0.78, 45, 1.0), "Small tubes (light)": (1.7, 0.76, 60, 1.25), "Flash coil (tiny)": (1.0, 0.68, 80, 0.9)}  # t for each tonne of steam an hour, efficiency, most pressure, work
COAL, OIL = "Coal", "Oil"
SPIN_OUT, AXIAL = COMPRESSORS = ["Flings the air outward (simple)", "Rows of blades (slim)"]
BLADES = {"A mix of both": (1.0, 1.0, 1.0), "Jets of steam hit cups (impulse)": (0.97, 0.9, 0.88), "Steam pushes all the way along (reaction)": (1.03, 1.1, 1.12)}  # efficiency, weight, work
CASINGS = {1: (0.95, 0.88, 0.94), 2: (1.0, 1.0, 1.0), 3: (1.03, 1.14, 1.08), 4: (1.045, 1.28, 1.16)}
SEA, FANS = "Sea water scoops (ships only)", "Fans and big radiators (dry land)"
SINKS = {"Ordinary condenser": (1.0, 1.0, 1.0), SEA: (1.04, 0.95, 1.0), FANS: (0.94, 1.08, 1.05), "Water spray (uses a lot of water)": (1.02, 0.97, 1.02)}
NO_COOL = "Not cooled"
BLADE_COOLS = {NO_COOL: (0, 1.0, 1.0), "Air blown through hollow blades": (150, 0.97, 1.15), "Liquid metal sealed inside them": (200, 0.99, 1.4), "A film of cool air over them": (270, 0.95, 1.35)}  # extra °C, power left, work
# how a reactor is cooled: weight, efficiency, work, family, added danger
PWR, BOIL, HEAVY, SODIUM, LEAD, SALT, HELIUM, CO2 = "Water under pressure", "Boiling water (steam goes straight to the turbine)", "Heavy water", "Liquid metal (hotter)", "Molten lead", "Molten salt", "Helium gas", "Carbon dioxide gas"
COOLANTS = {PWR: (1.0, 0.22, 1.0, "water", 0.0), BOIL: (0.92, 0.235, 0.94, "water", 0.03), HEAVY: (1.08, 0.22, 1.25, "water", 0.02), SODIUM: (0.8, 0.29, 1.35, "sodium", 0.10), LEAD: (1.12, 0.30, 1.3, "lead", 0.02), SALT: (0.88, 0.32, 1.5, "salt", -0.04),
            HELIUM: (1.25, 0.31, 1.3, "gas", -0.04), CO2: (1.35, 0.27, 1.1, "gas", 0.01)}
# what slows the neutrons down, so that they split more atoms: how big it makes the core, work
AUTO, H2O, D2O, CARBON, BERYL, FAST = "Whatever suits the cooling", "Ordinary water", "Heavy water (slows them best)", "Graphite", "Beryllium (small and dear)", "Nothing (a fast reactor)"
SLOWS = {AUTO: (1.0, 1.0), H2O: (1.0, 1.0), D2O: (1.45, 1.25), CARBON: (1.7, 1.0), BERYL: (0.85, 1.35), FAST: (0.65, 1.2)}
SUITS = {PWR: H2O, BOIL: H2O, HEAVY: D2O, SODIUM: FAST, LEAD: FAST, SALT: CARBON, HELIUM: CARBON, CO2: CARBON}
# the lowest and highest void coefficient each mix can have, and what it has if nobody does anything about it (pcm for each % of bubbles)
VOIDS = {("water", H2O): (-250, -20, -100), ("water", D2O): (-120, 50, 5), ("water", CARBON): (-60, 50, 25), ("water", BERYL): (-120, 20, -40), ("sodium", FAST): (-60, 50, 10), ("lead", FAST): (-90, 20, -20), ("salt", FAST): (-120, 20, -40), ("salt", CARBON): (-80, 30, -10)}
OTHER_VOID = (-90, 30, -10)
NATURAL, RICH = "Natural uranium (cheap, needs a big core)", "Very rich uranium (small core)"
UFUELS = {"Enriched uranium": (1.0, 1.0, 8), NATURAL: (1.5, 0.82, 2), RICH: (0.72, 1.45, 30), "Plutonium (small core, deadly dust)": (0.74, 1.4, 15), "Thorium (breeds its own uranium)": (1.15, 1.15, 20)}  # core size, work, most years
FRESH, ORE = "Fresh Nebulium gas (small, needs topping up)", "Nebulium ore (slowly makes its own gas)"
NFUELS = {FRESH: (1.0, 1.0, 0), "Nebulium to light it, then thorium": (1.3, 1.08, 15), "Nebulium to light it, then uranium (makes plutonium)": (1.2, 1.08, 10), ORE: (1.7, 1.2, 20)}
ITSELF = "Flows by itself (no pumps to fail)"
FLOWS = {"Pumps": (0.0, 1.0, 1.0), "Strong pumps with spares": (-0.04, 1.04, 1.07), ITSELF: (-0.07, 1.08, 1.0)}  # danger, weight, work
WALLS = {"None": (0, 0), "Steel shell": (0.4, 260), "Steel and concrete": (2.7, 700)}  # tonnes for each square metre, work
ROD = 4  # control rods for each 10 MW, as a rule

DEFAULT = dict(kind="Engine", name="New engine", nation="Union", type=PETROL, layout="In a row", cyl=6, bore=125, stroke=150, cr=5, valves=2, revs=1600, twostroke=False,
    cool=WATER, boost=NO_BOOST, push=40, octane=72, inject=False, juice="Petrol", blower="Flings the air outward (light)", tsize=100, cooler="None", wet=False, rotors=2, chamber=1.0,
    fuelkind=OIL, boiler="Water tubes", steam=110.0, press=18, hot=40, stages=3, wheels=30, geared=True, condenser=True,
    blades="A mix of both", casings=2, reheat=False, feed=0, sink="Ordinary condenser", electric=False,
    comp=AXIAL, air=21.0, ratio=3.1, temp=775, burner=False, bypass=0, spools=1, recup=False, bladecool=NO_COOL,
    heat=80, shield=160, coolant=PWR, ufuel="Enriched uranium", nfuel=FRESH, slow=AUTO, void=-100, rods=ROD, scram=True, flow="Pumps", backup=1, wall="None", years=5, gas=4.0,
    metal="Cast iron", care="Ordinary", margin=100, starter=True, filters=False, governor=False, silencer=False, fireproof=False, **ammo.MAGIC)
AERO = dict(DEFAULT, metal="Aluminium alloy")
MARINE = dict(DEFAULT, type=TURBINE, metal="Cast steel", starter=False)
PRESETS = {
    "Truck petrol engine": dict(DEFAULT, cyl=4, bore=102, stroke=140, revs=1500, cr=4.5),
    "Tank petrol engine": dict(DEFAULT),
    "Heavy tank petrol engine": dict(DEFAULT, layout="V", cyl=12, bore=130, stroke=150, revs=2100, cr=6, octane=78, metal="Cast steel"),
    "Tank diesel engine": dict(DEFAULT, type=DIESEL, layout="V", cyl=12, bore=150, stroke=180, revs=1700, cr=15, inject=True, metal="Aluminium alloy"),
    "Truck diesel engine": dict(DEFAULT, type=DIESEL, cyl=6, bore=110, stroke=140, revs=1500, cr=16, inject=True),
    "Star aircraft engine": dict(AERO, layout="Star", cyl=9, bore=146, stroke=165, revs=1750, cr=5.2, cool=AIR),
    "V aircraft engine": dict(AERO, layout="V", cyl=12, bore=127, stroke=178, revs=1700, cr=5.4),
    "Supercharged aircraft engine": dict(AERO, layout="V", cyl=12, bore=137, stroke=152, revs=2900, cr=6, boost=ONE, push=60, octane=100, valves=4, care="Fitted by hand"),
    "Airship diesel engine": dict(AERO, type=DIESEL, layout="V", cyl=16, bore=165, stroke=230, revs=1200, cr=15, inject=True),
    "U-boat diesel engine": dict(DEFAULT, type=DIESEL, cyl=6, bore=400, stroke=460, revs=430, cr=14, inject=True, metal="Cast steel", starter=False),
    "Landing craft diesel engine": dict(DEFAULT, type=DIESEL, cyl=8, bore=130, stroke=160, revs=1500, cr=16, inject=True),
    "Small steam engine": dict(DEFAULT, type=STEAM, boiler="Flash coil (tiny)", steam=2.1, press=40, hot=120, stages=2, revs=500, condenser=True, metal="Cast steel"),
    "Coal steam engine for ships": dict(MARINE, type=STEAM, fuelkind=COAL, boiler="Fire tubes (old, simple)", steam=85.0, press=15, hot=0, stages=3, revs=110, metal="Cast iron"),
    "Ship oil turbine": dict(MARINE),
    "Light ship turbine": dict(MARINE, boiler="Small tubes (light)", press=28, hot=120, wheels=36, steam=90.0, margin=85, care="Fitted by hand"),
    "Strider turbine": dict(MARINE, boiler="Small tubes (light)", press=45, hot=150, wheels=26, steam=110.0, margin=90, care="Fitted by hand", starter=True),
    "Helicopter gas turbine": dict(DEFAULT, type=GAS, air=7.0, ratio=6.0, temp=850, metal="Cast steel", care="Fitted by hand"),
    "First turbojet": dict(DEFAULT, type=JET, metal="Cast steel", air=33.0, ratio=3.2, temp=800),
    "Strong turbojet": dict(DEFAULT, type=JET, metal="Cast steel", comp=SPIN_OUT, air=52.0, ratio=4.3, temp=900, care="Fitted by hand"),
    "Turbojet with an afterburner": dict(DEFAULT, type=JET, metal="Cast steel", air=78.0, ratio=7.0, temp=930, burner=True, care="Fitted by hand"),
    "Turbocharged tank diesel": dict(DEFAULT, type=DIESEL, layout="V", cyl=8, bore=140, stroke=150, revs=1900, cr=15, inject=True, metal="Cast steel", boost=TURBO, push=60, cooler="Air cooler"),
    "Opposed-piston diesel": dict(DEFAULT, type=DIESEL, layout="Opposed (two pistons in each cylinder)", cyl=6, bore=110, stroke=130, revs=1700, cr=16, twostroke=True, boost=ONE, push=30, blower="Two lobes (pulls hard from low speed)", metal="Cast steel"),
    "Rotor engine": dict(AERO, type=ROTOR, rotors=2, chamber=1.2, revs=4200, cr=8, octane=90),
    "Hot bulb boat engine": dict(DEFAULT, type=BULB, cyl=2, bore=260, stroke=300, revs=350, cr=5, starter=False),
    "Turboprop engine": dict(DEFAULT, type=GAS, air=12.0, ratio=7.0, temp=930, metal="Cast steel", care="Fitted by hand", bladecool="Air blown through hollow blades"),
    "Turbofan engine": dict(DEFAULT, type=JET, metal="Cast steel", air=45.0, ratio=10.0, temp=1000, bypass=1.5, spools=2, bladecool="Air blown through hollow blades", care="Fitted by hand"),
    "Uranium ship reactor": dict(MARINE, type=URANIUM, heat=90),
    "Boiling water reactor": dict(MARINE, type=URANIUM, heat=150, coolant=BOIL, shield=190, void=-120),
    "Graphite reactor (cheap and dangerous)": dict(MARINE, type=URANIUM, heat=250, coolant=PWR, slow=CARBON, void=30, shield=180, rods=3, backup=1),
    "Molten salt reactor": dict(MARINE, type=URANIUM, heat=120, coolant=SALT, ufuel="Thorium (breeds its own uranium)", years=15, void=-30, flow="Strong pumps with spares", shield=180),
    "Fast breeder reactor": dict(MARINE, type=URANIUM, heat=150, coolant=SODIUM, ufuel=RICH, slow=FAST, void=-20, backup=2, years=10),
    "Small Nebulium reactor": dict(MARINE, type=SPICE, heat=60, coolant=HELIUM, nfuel=FRESH, backup=2, gas=8.0, shield=170),
    "Nebulium and thorium reactor": dict(MARINE, type=SPICE, heat=200, coolant=SALT, nfuel="Nebulium to light it, then thorium", void=-60, backup=2, years=12, shield=210),
}
TABS = {
    "Engine": [("type", "Type of engine", TYPES), ("metal", "Made from", list(METALS)), ("care", "How it's made", list(CARE)), ("margin", "Thickness of the parts (more is stronger, heavier)", 70, 160, 1, "%")],
    "Cylinders": [("layout", "How the cylinders sit", list(LAYOUTS)), ("cyl", "Cylinders", 1, 48, 1, ""), ("bore", "Width of each cylinder", 40, 900, 1, "mm"), ("stroke", "How far the piston travels", 40, 1600, 1, "mm"), ("valves", "Valves on each cylinder", 2, 4, 1, ""),
                  ("cr", "Squeeze before it fires (compression)", 3.5, 24, 0.1, ": 1"), ("revs", "Speed", 60, 9000, 10, "rpm"), ("twostroke", "Fires on every turn (two-stroke)"), ("rotors", "Rotors", 1, 8, 1, ""), ("chamber", "Size of each rotor's chamber", 0.2, 8, 0.05, "litres")],
    "Fuel and air": [("juice", "Burns", list(JUICES)), ("octane", "Fuel quality (octane)", 50, 150, 1, ""), ("inject", "Fuel injection (instead of a carburettor)"), ("cool", "Cooled by", [WATER, AIR])],
    "Boost": [("boost", "Forces extra air in", BOOSTS), ("push", "How much extra air", 10, 150, 5, "%"), ("blower", "Kind of supercharger", list(BLOWERS)), ("tsize", "Turbo size (small wakes up fast, big gives more)", 40, 200, 5, "%"), ("cooler", "Cools the squeezed air", list(COOLERS)), ("wet", "Water spray for short bursts of power")],
    "Steam": [("fuelkind", "Burns", [OIL, COAL]), ("boiler", "Boiler", list(BOILERS)), ("steam", "Steam made each hour", 0.2, 400, 0.1, "t"), ("press", "Steam pressure", 5, 80, 1, "bar"), ("hot", "Extra heat in the steam", 0, 300, 5, "°C"), ("stages", "Times the steam is used (cylinders in turn)", 1, 4, 1, ""),
              ("reheat", "Heats the steam again halfway"), ("condenser", "Condenser (turns the steam back to water)")],
    "Jet": [("comp", "Squeezes the air by", COMPRESSORS), ("air", "Air swallowed each second", 1, 220, 0.5, "kg"), ("ratio", "How hard the air is squeezed", 2, 30, 0.1, ": 1"), ("bypass", "Air round the outside (turbofan)", 0, 8, 0.1, "×"), ("temp", "Heat at the turbine", 600, 1500, 5, "°C"), ("recup", "Uses the exhaust to warm the air (saves fuel)"), ("burner", "Afterburner (burns fuel in the exhaust)")],
    "Reactor": [("heat", "Heat made", 2, 600, 1, "MW"), ("ufuel", "Fuel", list(UFUELS)), ("nfuel", "Fuel", list(NFUELS)), ("gas", "Gas loaded, in times what it needs", 1.5, 16, 0.5, "×"), ("years", "Years of fuel inside", 1, 30, 1, "years"), ("slow", "What slows the neutrons", list(SLOWS)),
                ("void", "Void coefficient (minus is steady, plus runs away)", -250, 50, 5, "pcm"), ("rods", "Control rods for each 10 MW", 1, 12, 1, ""), ("scram", "Emergency rods that drop by themselves"), ("shield", "Thickness of the shield", 40, 350, 5, "cm")],
    "Cooling": [("coolant", "Reactor cooled by", list(COOLANTS)), ("flow", "What moves it round", list(FLOWS)), ("backup", "Spare cooling systems", 0, 4, 1, ""), ("wall", "Outer building, in case it melts", list(WALLS))],
    "Turbine": [("blades", "How the steam turns it", list(BLADES)), ("wheels", "Rows of turbine blades", 4, 80, 1, ""), ("casings", "Turbines in a line (high to low pressure)", 1, 4, 1, ""), ("feed", "Heaters that warm the water first", 0, 8, 1, ""), ("sink", "How the used steam is cooled", list(SINKS)),
                ("bladecool", "How the blades are cooled", list(BLADE_COOLS)), ("spools", "Shafts inside each other", 1, 3, 1, ""), ("electric", "Makes electricity for motors (no gears)"), ("geared", "Gears between turbine and shaft")],
    "Extras": [("starter", "Electric starter"), ("filters", "Dust filters (for deserts and NOD)"), ("governor", "Governor (stops it over-revving)"), ("silencer", "Quiet exhaust"), ("fireproof", "Fireproof wall and extinguishers")],
}


ONLY = {  # which types use each control. Anything not listed here is for all of them
    ("layout", "cyl", "bore", "stroke", "valves", "twostroke"): PISTONS, ("cr", "cool"): CYLINDERS, ("rotors", "chamber"): (ROTOR,), ("octane", "inject", "juice"): (PETROL, ROTOR), ("revs",): CYLINDERS + (STEAM,), ("governor",): PISTONS,
    ("boost", "push", "blower", "tsize", "cooler"): (PETROL, DIESEL, ROTOR), ("wet",): (PETROL, ROTOR),
    ("fuelkind", "boiler", "steam", "condenser", "press", "hot", "reheat"): STEAMERS, ("stages",): (STEAM,), ("blades", "wheels", "casings", "geared", "electric"): (TURBINE, *REACTORS), ("feed", "sink"): (TURBINE, *REACTORS),
    ("comp", "air", "ratio", "temp", "bladecool", "spools"): JETS, ("burner", "bypass"): (JET,), ("recup",): (GAS,),
    ("heat", "coolant", "shield", "slow", "void", "rods", "scram", "flow", "backup", "wall", "years", "gas"): REACTORS, ("ufuel",): (URANIUM,), ("nfuel",): (SPICE,)}


def hidden(d):
    """The controls that do nothing for this engine."""
    t, out = d["type"], set()
    for keys, types in ONLY.items():
        if t not in types:
            out |= set(keys)
    if d["boost"] == NO_BOOST:
        out |= {"push", "cooler", "wet"}
    if d["boost"] not in GEARED:
        out.add("blower")
    if d["boost"] not in EXHAUST:
        out.add("tsize")
    if t in STEAMERS and not d["condenser"]:
        out.add("sink")
    if d["electric"]:
        out.add("geared")
    if d["juice"] != "Petrol":
        out.add("octane")
    if t in REACTORS:
        out |= {"margin"}
        if COOLANTS[d["coolant"]][3] == "gas":
            out.add("void")  # gas can't boil
        out.add("years" if t == SPICE and d["nfuel"] == FRESH else "gas")
    return out


BASE = {PETROL: 1 - 5.4**-0.30, DIESEL: 1 - 15**-0.30, BULB: 1 - 5.0**-0.30}


def extra_air(d, warn):
    """What superchargers and turbos do: (extra air, heat in it, power it costs, fuel, pull at low speed, kg for each hp, work)."""
    kind = d["boost"] if d["type"] != BULB else NO_BOOST
    if kind == NO_BOOST:
        return 0.0, 1.0, 1.0, 1.0, 1.0, 0.0, 1.0
    most = d["tsize"] * (1.5 if kind == TURBO else 1.9)
    boost = d["push"] / 100
    if kind in EXHAUST and d["push"] > most:
        boost = most / 100
        warn.append(f"The turbo is too small to push more than {most:.0f}% extra air.")
    eats, heat, low, effort = BLOWERS[d["blower"]] if kind in GEARED else (1.0, 1.0, 1.0, 1.0)
    left, more, kg, care = COOLERS[d["cooler"]]
    cost = 1 - 0.06 * boost * eats * {ONE: 1.0, TWO: 1.25, BOTH: 0.5}.get(kind, 0)
    thirst = 1 + 0.08 * boost * eats if kind in (ONE, TWO) else 1 - 0.01 * boost if kind == BOTH else 1 - 0.05 * boost
    lag = {TURBO: 0.25, TWIN: 0.15, BOTH: 0.06}.get(kind, 0) * boost * (d["tsize"] / 100) ** 1.3
    return boost, heat * left, cost * (1 + more * boost), thirst, low / (1 + lag), kg * boost + 0.04 * d["wet"], (1 + {ONE: 0.2, TWO: 0.4, TURBO: 0.3, TWIN: 0.42, BOTH: 0.55}[kind] * effort) * care * (1.04 if d["wet"] else 1)

def pistons(d, bad, warn):
    diesel, bulb = d["type"] == DIESEL, d["type"] == BULB
    opposed = d["layout"].startswith("Opposed")
    bore, stroke, n = d["bore"] / 100, d["stroke"] / 100, d["cyl"]
    litres = n * math.pi / 4 * bore * bore * stroke * (2 if opposed else 1)
    boost, hot, cost, thirst, snap, cool_kg, boost_work = extra_air(d, warn)
    juice, guzzle, easy, _ = JUICES[d["juice"]] if d["type"] == PETROL else (1.0, 1.0, 0.0, 1.0)
    inject = d["inject"] and d["type"] == PETROL
    kg_l, hard, _ = METALS[d["metal"]]
    hard *= CARE[d["care"]][0] * (d["margin"] / 100) ** 0.7
    eff = (1 - max(1.1, d["cr"]) ** -0.30) / BASE[d["type"]]
    slide = 2 * d["stroke"] / 1000 * d["revs"] / 60  # m/s, on average
    breath = (1 + 0.05 * (d["valves"] - 2)) * max(0.35, 1 - 0.0016 * slide**2 / (1 + 0.15 * (d["valves"] - 2)))
    push = (690 if diesel else 380 if bulb else 850 * juice) * eff * breath * (1 + 0.85 * boost)  # average pressure, in kPa
    hp = push * litres * d["revs"] / 120000 / 0.7457 * (1.55 if d["twostroke"] else 1) * (0.97 if d["cool"] == AIR else 1) * (0.94 if d["silencer"] else 1)
    hp *= cost
    rows, shape, _ = LAYOUTS[d["layout"]]
    star = "tar" in d["layout"]
    kg = (kg_l * litres**0.95 + 10 + 2.0 * n) * shape * (1.4 if diesel or bulb else 1) * (1 + 0.25 * boost) * (d["margin"] / 100) ** 0.8 * (1.1 if d["twostroke"] else 1) + (0.26 * hp if d["cool"] == WATER else 0.06 * hp) + cool_kg * hp + (30 + 0.9 * hp if d["juice"].startswith("Wood") and d["type"] == PETROL else 0)
    burn = (0.170 if diesel else 0.28 if bulb else 0.235 * guzzle) / max(0.3, eff) * thirst * (0.94 if inject else 1) * (1.14 if d["twostroke"] else 1) * (1.0 + 0.004 * max(0, slide - 9))
    load = slide / (10.5 * hard) * (push / 900) ** 0.5 * (0.95 if d["governor"] else 1) * (1.1 if d["twostroke"] else 1) * (0.9 if bulb else 1)
    # will it knock, or not light at all?
    if opposed and not d["twostroke"]:
        bad.append("With two pistons in each cylinder there's no room for valves. Make it fire on every turn.")
    if bulb:
        if d["cr"] > 9:
            bad.append("A hot bulb lights the fuel itself, so it only takes a gentle squeeze. Keep it under 9.")
        if d["revs"] > 900:
            bad.append("A hot bulb can't keep up this fast. Keep it under 900 rpm.")
        warn.append("It needs a few minutes with a blowlamp before it starts.")
    elif diesel:
        if d["cr"] < 12.5 - 3 * boost:
            bad.append("A diesel lights its fuel by squeezing it. Raise the squeeze to about 14.")
        elif d["cr"] > 21:
            warn.append("Squeezed this hard, a diesel is a beast to start and hard on its bearings.")
    else:
        most = 3.6 + d["octane"] / 25 - 0.9 * (d["bore"] / 100 - 1) - 1.25 * boost * hot + easy + 0.7 * (d["wet"] and boost > 0) - 0.3 * (d["cool"] == AIR) + 0.25 * inject + 0.1 * (d["valves"] - 2)
        if d["cr"] > most + 0.05:
            bad.append(f"It knocks: the fuel goes off too early and breaks the pistons. Squeeze it less than {most:.1f}, or use better fuel.")
        elif d["cr"] > most - 0.25:
            warn.append("Close to knocking, so it can't take bad fuel.")
        if d["octane"] > 100 and d["juice"] == "Petrol":
            warn.append("Fuel this good is scarce and dear.")
    per = n / rows
    if star and per not in (3, 5, 7, 9, 11):
        bad.append("A star runs smoothly only with 3, 5, 7, 9 or 11 cylinders in each ring.")
    elif per != int(per):
        bad.append(f"{n} cylinders can't be shared out between {rows} rows.")
    elif not star and per > 8:
        bad.append("The crankshaft is too long and would twist. Use more rows or fewer cylinders.")
    elif not star and n < 4 and d["bore"] < 250:
        warn.append("Few cylinders, so it shakes.")
    if d["cool"] == AIR and d["bore"] > 170:
        bad.append("Air can't cool cylinders this fat. Use water, or make them narrower.")
    elif d["cool"] == AIR and not star and n > 6:
        warn.append("The cylinders at the back get hardly any air. A star suits air cooling better.")
    if d["stroke"] > d["bore"] * 2.2:
        warn.append("Long thin cylinders rev poorly.")
    if snap < 0.85:
        warn.append("The turbo is slow to wake up, so it pulls badly from low speed. A smaller one, or two, would help.")
    if boost and d["boost"] in (TWO, TURBO, TWIN, BOTH) and d["metal"] == "Cast iron":
        warn.append("Cast iron is heavy for an engine as fine as this.")
    # size, in metres
    b, s = d["bore"] / 1000, d["stroke"] / 1000
    if star:
        wide = high = s * 4.6 + b * 1.9
        long = (b * 1.9 * rows + b * 1.5)
    else:
        long = per * b * 1.28 + b * 1.4
        high = s * 3.3 + b * 1.1
        wide = {"In a row": b * 2.2, "V": high * 0.95, "W (three rows)": high * 1.25, "Flat (lies on its side)": high * 1.8}.get(d["layout"], b * 2.4)
        if opposed:
            high = s * 5.2 + b * 1.6
        if d["layout"].startswith("Flat"):
            high = b * 2.4
    return dict(hp=hp, kg=kg, burn=burn, load=load, litres=litres, slide=slide, push=push, size=(long, wide, high), m3=long * wide * high * 1.15 * (1.35 if d["cool"] == WATER else 1),
                work=METALS[d["metal"]][2] * LAYOUTS[d["layout"]][2] * (1 + 0.006 * n) * boost_work * (1.12 if inject else 1) * (1.25 if diesel else 0.6 if bulb else 1) * (1 + 0.04 * (d["valves"] - 2)) * (1 + 0.15 * max(0, slide / 10.5 - 1)), snap=snap)


def rotary(d, bad, warn):
    """Triangles spinning in an oval box: small, light and smooth, but thirsty, and the seals at the tips wear out."""
    litres = d["rotors"] * d["chamber"]
    boost, hot, cost, thirst, snap, cool_kg, boost_work = extra_air(d, warn)
    juice, guzzle, easy, _ = JUICES[d["juice"]]
    kg_l, hard, metal = METALS[d["metal"]]
    hard *= CARE[d["care"]][0] * (d["margin"] / 100) ** 0.7
    eff = (1 - max(1.1, d["cr"]) ** -0.30) / BASE[PETROL]
    push = 640 * juice * eff * (1 + 0.85 * boost)
    hp = push * litres * 2 * d["revs"] / 120000 / 0.7457 * cost * (0.94 if d["silencer"] else 1)
    kg = (kg_l * 1.5 * litres**0.95 + 15 + 8 * d["rotors"]) * (1 + 0.2 * boost) * (d["margin"] / 100) ** 0.8 + (0.28 if d["cool"] == WATER else 0.08) * hp + cool_kg * hp + (30 + 0.9 * hp if d["juice"].startswith("Wood") else 0)
    load = 0.08 + d["revs"] * d["chamber"] ** (1 / 3) / 6000 / hard * (push / 800) ** 0.4
    most = 5.2 + d["octane"] / 25 - 1.25 * boost * hot + easy + 0.7 * (d["wet"] and boost > 0) + 0.25 * d["inject"]
    if d["cr"] > most + 0.05:
        bad.append(f"It knocks: the fuel goes off too early and cracks the rotor tips. Squeeze it less than {most:.1f}, or use better fuel.")
    if d["cr"] > 11:
        bad.append("The shape of a rotor can't squeeze more than 11 times.")
    if d["rotors"] > 4:
        warn.append("A shaft with this many rotors is hard to build.")
    if d["cool"] == AIR and d["chamber"] > 1:
        bad.append("Air can't cool rotors this big. Use water, or make them smaller.")
    if snap < 0.85:
        warn.append("The turbo is slow to wake up, so it pulls badly from low speed. A smaller one, or two, would help.")
    warn.append("The seals at the rotor tips wear out early.")
    w = 0.36 * d["chamber"] ** (1 / 3)
    long = w * 0.42 * d["rotors"] + w * 0.6
    return dict(hp=hp, kg=kg, burn=0.315 * guzzle / max(0.3, eff) * 1.05 * thirst * (0.94 if d["inject"] else 1), load=load, litres=litres, slide=None, push=push, size=(long, w * 1.1, w * 1.25), m3=long * w * w * 1.6, work=metal * 0.95 * boost_work * (1.12 if d["inject"] else 1) * (1 + 0.05 * max(0, d["rotors"] - 2)), snap=snap)


def spinning(d, warn, steam=True):
    """What the choices in the Turbine tab do to a steam turbine: (efficiency, weight, work)."""
    e, k, w = BLADES[d["blades"]]
    a, b, c = CASINGS[d["casings"]]
    n = d["feed"]
    e, k, w = e * a * (1 + 0.018 * n - 0.0012 * n * n), k * b * (1 + 0.015 * n), w * c * (1 + 0.012 * n)
    if steam and d["reheat"]:
        e, k, w = e * 1.045, k * 1.08, w * 1.08
    if d["electric"]:
        e, k, w = e * 0.96, k * 1.3, w * 1.15
    if d["casings"] > 2 and d["wheels"] < 8 * d["casings"]:
        warn.append("There are too few rows of blades to share between that many turbines.")
        e *= 0.96
    return e, k, w


def turbine(power_hp):
    """How well a turbine of this size works: small ones leak."""
    return min(1.08, (max(5, power_hp) / 12000) ** 0.05)


def steamer(d, bad, warn):
    tph, bar = d["steam"], d["press"]
    spin = d["type"] == TURBINE
    per, heat_eff, most, boiler_work = BOILERS[d["boiler"]]
    good = (bar / 17) ** 0.18 * (1 + 0.0009 * d["hot"]) * (1 if d["condenser"] else 0.5)
    geared = d["geared"] or d["electric"]
    more, heavier, effort = spinning(d, warn) if spin else (1.0, 1.0, 1.0)
    if not spin and d["reheat"]:
        more, heavier, effort = more * 1.03, heavier * 1.05, effort * 1.05
    if d["condenser"] and spin:
        more, heavier, effort = (x * y for x, y in zip((more, heavier, effort), SINKS[d["sink"]]))
    good *= more
    if spin:
        eff = 0.168 * good * (1 - 0.5 * math.exp(-d["wheels"] / 9)) / 0.98 * (1 if geared else 0.84)
        for _ in range(4):
            hp = tph * 1000 * 1.043 * eff * turbine(tph * 177)
        kg_hp = 11.0 * (max(50, hp) / 15000) ** -0.10 * (1 + 0.006 * (d["wheels"] - 30)) * (1 if geared else 1.45)
    else:
        eff = 0.128 * good * {1: 0.55, 2: 0.82, 3: 1.0, 4: 1.06}[d["stages"]]
        hp = tph * 1000 * 1.043 * eff
        kg_hp = 52 * (120 / d["revs"]) ** 1.05 * (0.7 + 0.1 * d["stages"])
    kg_hp *= {"Cast iron": 1.1, "Cast steel": 1.0, "Aluminium alloy": 0.9}[d["metal"]] * (1.0 if d["condenser"] else 0.75) * heavier
    coal = d["fuelkind"] == COAL
    hp *= 0.96 if d["silencer"] else 1
    strong = METALS[d["metal"]][1] * CARE[d["care"]][0] * (d["margin"] / 100) ** 0.7
    boil = per * tph * (1.3 if coal else 1) * (0.85 + 0.15 * bar / 18) * 1000
    kg = (boil + kg_hp * hp) * (d["margin"] / 100) ** 0.8
    burn = tph * 1000 * (2.75 + 0.0021 * d["hot"]) / ((28 if coal else 42) * heat_eff * hp)
    load = (bar / most * 0.9 + d["hot"] / 420) / strong + (0 if spin else d["revs"] / 900 * 0.6)
    if bar > most:
        bad.append(f"This boiler bursts above {most} bar. Lower the pressure or choose another boiler.")
    if d["boiler"].startswith("Flash") and tph > 12:
        bad.append("A flash coil only makes a little steam, up to 12 tonnes an hour.")
    if d["metal"] == "Aluminium alloy":
        bad.append("Aluminium goes soft in hot steam. Use iron or steel.")
    if d["hot"] > 200 and d["metal"] == "Cast iron":
        bad.append("Cast iron cracks in steam this hot. Use steel.")
    if not spin and d["stages"] > 1 and bar < 4 + 3 * d["stages"]:
        warn.append("There isn't enough pressure to use the steam that many times.")
        hp *= 0.85
    if not d["condenser"]:
        warn.append("With no condenser it throws its water away, so it needs filling up all the time.")
    if coal and tph > 20:
        warn.append("Feeding it takes a big crew of stokers.")
    if spin and not geared:
        warn.append("With no gears, the turbine and the propeller both run at the wrong speed.")
    t = kg / 1000
    long = 1.6 * t ** (1 / 3) * 1.25
    return dict(hp=hp, kg=kg, burn=burn, load=load, size=(long, long * 0.55, long * 0.5), m3=t * 1.5, litres=None, slide=None, push=None,
                work=(0.66 if spin else 0.42) * effort * boiler_work * (1 + 0.006 * max(0, bar - 18)) * (1 + 0.0012 * d["hot"]) * (1.0 if geared or not spin else 0.8) * {"Cast iron": 0.85, "Cast steel": 1.0, "Aluminium alloy": 1.3}[d["metal"]])


def hot_air(d, bad, warn):
    axial, jet = d["comp"] == AXIAL, d["type"] == JET
    air, ratio, temp = d["air"], d["ratio"], d["temp"]
    care = CARE[d["care"]][0]
    squeeze = 1 - math.exp(-ratio / 2.2)
    most = (14 if axial else 5) + (7 if axial else 2) * (d["spools"] - 1)
    cooled, left, blade_work = BLADE_COOLS[d["bladecool"]]
    fan = d["bypass"] if jet else 0
    if ratio > most:
        bad.append(f"This kind can't squeeze the air more than {most} times." + ("" if axial else " Use rows of blades instead.") + (" More shafts would help." if d["spools"] < 3 else ""))
    soft = 800 * METALS[d["metal"]][1] * care**0.5 * (d["margin"] / 100) ** 0.15 + cooled  # where the blades start to creep
    load = (temp / soft) ** 4 * (1 + 0.02 * max(0, ratio - 6)) * 0.85
    if d["metal"] == "Aluminium alloy":
        bad.append("Aluminium melts in a jet. Use steel.")
    if d["metal"] == "Cast iron":
        bad.append("Cast iron blades would fly apart. Use steel.")
    lean = ratio**0.2 if axial else ratio**0.22
    kg = air * (25.5 if axial else 13.5) * lean * (d["margin"] / 100) ** 0.8 * (1.22 if d["burner"] and jet else 1) * (1 if jet else 1.15) * (1 + 0.06 * (d["spools"] - 1)) * (1 + 0.24 * fan**0.85) * (1.35 if d["recup"] and not jet else 1)
    newtons = 0.70 * temp * squeeze * air * (1.0 if axial else 0.97) * (0.94 if d["silencer"] else 1) * left * (1 + fan) ** 0.33
    if jet:
        hp = newtons / 3.58  # the planes count a jet's push as the power it gives at 540 km/h
        burn = 0.17 * (4 / ratio) ** 0.25 * (temp / 850) ** 0.3
        burn *= (1.3 if d["burner"] else 1) / (1 + fan) ** 0.33 / left
        if fan > 3:
            warn.append("The fan is so big that it suits slow, heavy planes, not fighters.")
    else:
        hp = air * 105 * (temp / 880) ** 1.7 * squeeze / 0.93 * left
        burn = 0.33 * (6 / ratio) ** 0.3 * (880 / temp) ** 0.3 * (0.76 if d["recup"] else 1) / left
    thick = math.sqrt(air * (1 + 0.8 * fan)) * (0.125 if axial else 0.18)
    long = math.sqrt(air) * (0.125 if axial else 0.18) * (4.6 if axial else 2.1) * (1.35 if d["burner"] and jet else 1)
    return dict(hp=hp, kg=kg, burn=burn, load=load, size=(long, thick, thick), m3=long * thick * thick, litres=None, slide=None, push=None, newtons=newtons * (1.35 if d["burner"] else 1) if jet else None,
                work=0.62 * (1.0 if axial else 0.8) * (ratio / 4) ** 0.25 * (temp / 850) ** 1.2 * (1.2 if d["burner"] and jet else 1) * (1 if jet else 1.7) * blade_work * (1 + 0.12 * (d["spools"] - 1)) * (1 + 0.1 * fan**0.5) * (1.2 if d["recup"] and not jet else 1))


def slowed(d):
    """What slows the neutrons. Nebulium gives off so many that with gas cooling it needs nothing."""
    if d["slow"] != AUTO:
        return d["slow"]
    return FAST if d["type"] == SPICE and COOLANTS[d["coolant"]][3] == "gas" else SUITS[d["coolant"]]


def void_of(d):
    """(what you get, the lowest and highest this mix can have, what it has by itself), or None if nothing in it can boil."""
    family = COOLANTS[d["coolant"]][3]
    if family == "gas":
        return None
    slow = slowed(d)
    low, high, own = VOIDS.get((family, slow), OTHER_VOID)
    if d["type"] == SPICE:  # hot Nebulium spreads out and reacts less, so it steadies itself
        low, high, own = low - 40, high - 40, own - 40
    return min(high, max(low, d["void"])), low, high, own


def reactor(d, bad, warn):
    spice = d["type"] == SPICE
    light, eff, hard, family, danger = COOLANTS[d["coolant"]]
    slow = slowed(d)
    size, effort, longest = (NFUELS[d["nfuel"]] if spice else UFUELS[d["ufuel"]])
    fuel = d["nfuel"] if spice else d["ufuel"]
    hard *= effort * SLOWS[slow][1]
    size *= SLOWS[slow][0]
    better, heavier, effort = spinning(d, warn, steam=False)
    better, heavier, effort = (x * y for x, y in zip((better, heavier, effort), SINKS[d["sink"]]))
    eff *= better * (1 - 0.5 * math.exp(-d["wheels"] / 9)) / 0.98 * (1 if d["geared"] or d["electric"] else 0.84)
    danger += 0.18 if spice else 0.12
    usual = danger - COOLANTS[d["coolant"]][4]

    # the void coefficient: bending it away from what the mix does by itself takes work
    v = void_of(d)
    if v:
        v, low, high, own = v
        bent = max(0, abs(v - own) - 40) / 100
        hard *= 1 + 0.35 * bent
        size *= (1 - 0.0014 * (v + 100) if v > -100 else 1 + 0.0008 * (-100 - v)) * (1 + 0.1 * bent)
        danger += 0.9 * max(0, v) / 50 + 0.1 * max(0, -v - 150) / 100
        if v > 0:
            warn.append("A positive void coefficient: if the cooling boils, the power climbs, and that boils it faster.")
        elif v < -190:
            warn.append("So strongly negative that a rush of cold water would make the power jump.")
    # control, and what happens when something fails
    danger += 0.12 * max(0, ROD - d["rods"]) - 0.01 * min(4, max(0, d["rods"] - ROD)) + 0.25 * (not d["scram"])
    size *= 1 + 0.02 * (d["rods"] - ROD)
    safer, flow_kg, flow_work = FLOWS[d["flow"]]
    danger += safer + {0: 0.22, 1: 0.0, 2: -0.03, 3: -0.045, 4: -0.05}[d["backup"]]
    hard *= flow_work * (1 + 0.04 * (d["backup"] - 1))
    if d["flow"] == ITSELF and d["heat"] > 150:
        bad.append("Cooling that flows by itself can't carry more than about 150 MW. Use pumps, or make less heat.")
    if not d["scram"]:
        warn.append("With no emergency rods, someone has to push the control rods in by hand.")
    if not d["backup"]:
        warn.append("With no spare cooling, one broken pipe melts it. It stays hot for days after it's switched off.")

    # the fuel
    if spice and fuel == FRESH:
        refuel = 30 * math.log2(d["gas"])  # days. It halves every 30
        danger += 0.008 * (d["gas"] - 4)
        hard *= 1 + 0.02 * (d["gas"] - 4)
        warn.append(f"Nebulium gas halves every 30 days, so it needs fresh gas every {refuel:.0f} days.")
    else:
        years = min(d["years"], longest)
        refuel = years * 365
        size *= (years / 5) ** 0.07
        if d["years"] > longest:
            warn.append(f"This fuel only lasts {longest} years.")
    if fuel == NATURAL and slow not in (D2O, CARBON):
        bad.append("Natural uranium only lights up with heavy water or graphite to slow the neutrons. Pick one, or use richer fuel.")
    if slow == FAST and family == "water":
        bad.append("Water slows neutrons, so a fast reactor can't use it for cooling. Use liquid metal, lead, salt or gas.")
    if slow == FAST and fuel in ("Enriched uranium", "Thorium (breeds its own uranium)"):
        size *= 1.5
        warn.append("A fast reactor wants richer fuel. With this one it has to be much bigger.")
    if spice:
        warn.append("Nobody has run a Nebulium reactor yet.")

    hp = d["heat"] * 1e6 * eff / 745.7
    core = 1.3 + 0.07 * d["heat"] ** 0.5 * (0.8 if spice else 1) * size
    wall = d["shield"] / 100
    shield = 4 * math.pi * (core + wall / 2) ** 2 * wall * 2.6  # tonnes. Only some sides need the full thickness
    plate, wall_work = WALLS[d["wall"]]
    kg = ((shield + 60 + 0.9 * d["heat"]) * light * flow_kg * (1 + 0.02 * (d["backup"] - 1)) + plate * 4 * math.pi * (core + wall + 0.8) ** 2 * 0.6) * 1000 + 9 * hp * heavier
    need = (150 if spice else 125) * (0.9 + 0.1 * math.log10(max(2, d["heat"]))) * (1.08 if d["coolant"] == BOIL else 1)
    load = 0.55 * (1.25 if spice else 1) * (1.15 if family == "sodium" else 1.1 if family in ("salt", "lead") else 1) / CARE[d["care"]][0]
    if d["shield"] < need * 0.65:
        bad.append(f"The shield is so thin that it would kill the crew. Use at least {need * 0.65:.0f} cm.")
    elif d["shield"] < need:
        warn.append(f"The crew would get sick behind this shield. {need:.0f} cm would be safe.")
    note = {"sodium": "Liquid metal burns if it ever meets water.", "lead": "If it ever cools down, the lead sets solid with the reactor inside.", "salt": "Hot salt slowly eats the pipes."}.get(family)
    if note:
        warn.append(note)
    danger = max(0.02, danger)
    if danger > 1.0:
        bad.append("It would run away and melt almost at once. Lower the void coefficient, or add rods and spare cooling.")
    elif danger >= 0.4:
        warn.append("It could melt down" + (", and there's no building round it to hold the fallout in." if d["wall"] == "None" else ". The building would hold most of the fallout in."))
    wide = (core + wall) * 2
    return dict(hp=hp, kg=kg, burn=0.0, load=load, size=(wide * 2.1, wide, wide), m3=kg / 1000 * 0.9, litres=None, slide=None, push=None, work=3.2 * hard * (1 + 0.3 * (effort - 1)) * (1.15 if spice else 1), danger=danger, refuel=refuel, void=v, wall_work=wall_work, unsafe=max(0.0, danger - usual))


def danger_word(x):
    return "Very low" if x < 0.1 else "Low" if x < 0.25 else "Medium" if x < 0.4 else "High" if x < 0.7 else "Extreme"


def days(n):
    return f"{n / 365:.0f} year{'' if round(n / 365) == 1 else 's'}" if n >= 365 else f"{n:.0f} days"


def reactor_hint(d, r):
    v = void_of(d)
    if not v:
        return "Gas can't boil, so there's no void coefficient. Pick a liquid in the Cooling tab if you want to set one."
    got, low, high, own = v
    out = f"The void coefficient is what bubbles in the cooling do to the power. This mix can be from {low} to {high}, and is {own} if you leave it alone. Above 0 it's smaller and cheaper, but can run away."
    return out if got == d["void"] else out + f" You get {got}."


def calc(d):
    bad, warn = [], []
    t = d["type"]
    x = (pistons if t in PISTONS else rotary if t == ROTOR else steamer if t in STEAMERS else hot_air if t in JETS else reactor)(d, bad, warn)
    hp = max(0.5, x["hp"])
    extras = (4 + 0.03 * min(hp, 2000)) * d["starter"] * (1 if t in CYLINDERS + JETS else 0) + (0.05 * min(hp, 20000) + 2) * d["filters"] + 3 * d["governor"] * (t in PISTONS) + 0.06 * min(hp, 50000) * d["silencer"] * (t in CYLINDERS) + (6 + 0.04 * min(hp, 20000)) * d["fireproof"]
    kg = x["kg"] + extras
    load = x["load"] * (0.96 if d["filters"] else 1)
    trust = max(0.05, min(0.99, 1.0 - 0.06 * load**3 if load < 1 else 0.94 - 1.1 * (load - 1)) * (1 - 0.45 * min(1.5, x.get("unsafe", 0))) * (0.94 if t == ROTOR else 1))
    life = (1200 if t in PISTONS and d["bore"] < 250 else 120 if t in JETS else 350 if t == ROTOR else 9000) * max(0.02, 0.35 / max(0.3, load) ** 3)
    if load > 1.3:
        bad.append({PETROL: "It would shake itself to pieces. Slow it down, or make it stronger.", DIESEL: "It would shake itself to pieces. Slow it down, or make it stronger.", BULB: "It would shake itself to pieces. Slow it down, or make it stronger.", ROTOR: "The rotor tips would tear off. Slow it down, or make it stronger.", JET: "The turbine blades would melt. Cool it down.", GAS: "The turbine blades would melt. Cool it down."}.get(t, "It would burst. Lower the pressure or heat, or make it stronger."))
    elif load > 1.06:
        warn.append("Worked very hard, so expect breakdowns.")
    if t in PISTONS and hp > 300 and not d["starter"] and d["bore"] < 250:
        warn.append("With no starter, somebody has to swing it into life by hand.")
    if d["margin"] > 140 and t not in REACTORS:
        warn.append("Much thicker than it needs to be, so it carries dead weight.")
    size = 150 * (hp / 300) ** 0.695
    work = size * x["work"] * CARE[d["care"]][1] * (d["margin"] / 100) ** 0.3 * (1 + 0.03 * d["starter"] + 0.04 * d["filters"] + 0.02 * d["governor"] + 0.02 * d["silencer"] + 0.05 * d["fireproof"]) + (6000 + x["wall_work"] if t in REACTORS else 0)
    thirst = x["burn"] * hp
    fire = (JUICES[d["juice"]][3] if t in (PETROL, ROTOR) else 1.0 if t in JETS else 0.45 if t in (DIESEL, BULB) else 0.3) * (0.6 if d["fireproof"] else 1)
    name = {PETROL: "petrol engine", DIESEL: "diesel engine", STEAM: "steam engine", TURBINE: "steam turbine", GAS: "gas turbine", JET: "turbofan" if d["bypass"] >= 0.2 else "turbojet", URANIUM: "uranium reactor", SPICE: "Nebulium reactor", ROTOR: "rotor engine", BULB: "hot bulb engine"}[t]
    if t in PISTONS:
        name = ({"Star": "star ", "Double star": "double-star ", "V": f"V{d['cyl']} ", "W (three rows)": f"W{d['cyl']} ", "Flat (lies on its side)": "flat ", "Opposed (two pistons in each cylinder)": "opposed-piston "}.get(d["layout"], "")) + name
    if t in (PETROL, DIESEL, ROTOR):
        name = {ONE: "supercharged ", TWO: "supercharged ", TURBO: "turbocharged ", TWIN: "twin-turbo ", BOTH: "turbo-supercharged "}.get(d["boost"], "") + name
    parts = {PETROL: {"Block and cylinders": 0.62, "Crankshaft": 0.24, "Cooling and pumps": 0.14}, ROTOR: {"Block and cylinders": 0.66, "Crankshaft": 0.16, "Cooling and pumps": 0.18}, BULB: {"Block and cylinders": 0.66, "Crankshaft": 0.26, "Cooling and pumps": 0.08}, DIESEL: {"Block and cylinders": 0.64, "Crankshaft": 0.25, "Cooling and pumps": 0.11}, STEAM: {"Boiler": 0.45, "Cylinders": 0.35, "Condenser and pumps": 0.2},
             TURBINE: {"Boiler": 0.55, "Turbine": 0.27, "Condenser and pumps": 0.18}, GAS: {"Compressor": 0.4, "Burners": 0.2, "Turbine": 0.4}, JET: {"Compressor": 0.42, "Burners": 0.2, "Turbine": 0.38}}.get(t, {"Shield": 0.66, "Reactor": 0.16, "Turbine": 0.18})
    parts = {k: v * x["kg"] for k, v in parts.items()}
    parts["Extras"] = extras
    score = 100 * (1 - math.exp(-(hp / kg) / 0.9 * 0.55 - (0.28 / max(0.05, x["burn"] or 0.05)) * 0.35)) * (0.4 + 0.6 * trust)
    return dict(ok=not bad, bad=bad, warn=warn, parts=parts, capacity=max(kg, 1), total=kg, spare=0, type=name[0].upper() + name[1:], **{**x, "hp": hp, "kg": kg}, thirst=thirst, trust=trust, life=life, fire=fire, family=t, own=work, power=score,
        hours=0, years=0, months=0, cost=work / 100, hints={
            "Cylinders": f"{x['litres']:,.1f} litres in all. The pistons move at {x['slide']:.1f} m/s. Past about 11, cheap engines wear out fast." if x["slide"] else f"{x['litres'] or 0:,.1f} litres in all. Small chambers can spin faster." if t == ROTOR else "Slower is heavier, but lasts longer.",
            "Fuel and air": "Good fuel lets you squeeze it harder before it knocks.", "Boost": "Pushing in extra air gives more power from the same size, but it knocks sooner. Cooling the air helps." + (f" Pull from low speed: {x['snap'] * 100:.0f}%." if d["boost"] != NO_BOOST and "snap" in x else ""),
            "Steam": f"It burns {ammo.kilos(thirst)} of fuel an hour at full power.", "Jet": "Hotter and harder squeezed means more push, until the blades melt. The Turbine tab can cool the blades.",
            "Reactor": reactor_hint(d, x) if t in REACTORS else "", "Cooling": f"Danger of a meltdown: {danger_word(x['danger']).lower()}." if t in REACTORS else "",
            "Turbine": "Cooled blades can take more heat, but use some of the air or cost more." if t in JETS else "More turbines and heaters save fuel, but weigh more." if t not in REACTORS else "More turbines and heaters give more power from the same heat, but weigh more."})


def long_time(h):
    return f"{h:,.0f} hours" if h < 2000 else f"{h / 730:,.0f} months"


def stats(d, r, money, imbue):
    per = r["kg"] / r["hp"]
    size = " × ".join(f"{x:.0f}" if max(r["size"]) >= 10 else f"{x:.1f}" for x in r["size"]) + " m"
    work = ("Worker-weeks to build", f"{r['own']:,.0f}" if r["own"] >= 10 else f"{r['own']:.1f}")
    power = ("Push", f"{r['newtons'] / 1000:,.1f} kN") if r.get("newtons") else ("Power", f"{r['hp']:,.0f} hp")
    if d["type"] in REACTORS:
        v = void_of(d)
        return [power, ("Weight", ammo.kilos(r["kg"])), ("Weight for each hp", f"{per:.2f} kg" if per < 10 else f"{per:.0f} kg"), ("Fresh fuel needed", f"Every {days(r['refuel'])}"), ("Size", size), ("Void coefficient", f"{v[0]:+d} pcm" if v else "None (gas)"),
                ("Reliability", f"{r['trust'] * 100:.0f}%"), ("Runs before a rebuild", long_time(r["life"])), ("Meltdown risk", danger_word(r["danger"])), work, ("Cost", ""), ("Quality score", f"{r['power']:.0f}")]
    return [power, ("Weight", ammo.kilos(r["kg"])), ("Weight for each hp", f"{per:.2f} kg" if per < 10 else f"{per:.0f} kg"), ("Fuel each hour, flat out", ammo.kilos(r["thirst"]) if r["thirst"] else "None"),
            ("Size", size), ("Engine size", f"{r['litres']:,.1f} litres") if r["litres"] else ("Fuel for each hp an hour", f"{r['burn'] * 1000:.0f} g" if r["burn"] else "None"),
            ("Reliability", f"{r['trust'] * 100:.0f}%"), ("Runs before a rebuild", long_time(r["life"])), ("Fire risk", "High" if r["fire"] > 0.8 else "Medium" if r["fire"] > 0.4 else "Low"), work,
            ("Cost", ""), ("Quality score", f"{r['power']:.0f}")]


def card(d, r):
    t = d["type"]
    out = [f"**Built from:** {d['metal'].lower()}, {d['care'].lower()}  "]
    if t in PISTONS:
        out += [f"**Cylinders:** {d['cyl']} {d['layout'].split(' (')[0].lower()}, {d['bore']} × {d['stroke']} mm, squeezed {d['cr']:g} to 1  ", f"**Speed:** {d['revs']:,} rpm  ", f"**Cooling:** {d['cool'].split(' (')[0].lower()}  "]
    elif t == ROTOR:
        out += [f"**Rotors:** {d['rotors']} of {d['chamber']:g} litres, squeezed {d['cr']:g} to 1  ", f"**Speed:** {d['revs']:,} rpm  ", f"**Cooling:** {d['cool'].split(' (')[0].lower()}  "]
    elif t in STEAMERS:
        out += [f"**Boiler:** {d['boiler'].split(' (')[0].lower()}, {d['steam']:g} t of steam an hour at {d['press']} bar, burning {d['fuelkind'].lower()}  "]
    elif t in JETS:
        out += [f"**Air:** {d['air']:g} kg a second, squeezed {d['ratio']:g} to 1, {d['temp']} °C at the turbine  "]
        out.append(f"**Blades:** {d['bladecool'].lower()}{', ' + str(d['spools']) + ' shafts' if d['spools'] > 1 else ''}{', ' + format(d['bypass'], 'g') + ' times as much air round the outside' if t == JET and d['bypass'] else ''}  ")
    else:
        v, slow = void_of(d), slowed(d)
        out += [f"**Reactor:** {d['heat']} MW of heat, {d['shield']} cm shield, neutrons slowed by {slow.split(' (')[0].lower()}  ", f"**Fuel:** {(d['nfuel'] if t == SPICE else d['ufuel']).split(' (')[0]}, new every {days(r['refuel'])}  ",
                f"**Reactor cooling:** {d['coolant'].split(' (')[0].lower()}, {d['flow'].split(' (')[0].lower()}, {d['backup']} spare  ", f"**Void coefficient:** {format(v[0], '+d') + ' pcm for each % of bubbles' if v else 'none, gas cannot boil'}  ", f"**Meltdown risk:** {danger_word(r['danger']).lower()}  "]
        if t == SPICE:
            out.append("**Left in the waste:** gold, silver, lead and ruthenium  ")
    if t in (PETROL, DIESEL, ROTOR) and d["boost"] != NO_BOOST:
        out.append(f"**Extra air:** {d['boost'].split(' (')[0].lower()}, {d['push']}%{', ' + d['cooler'].lower() if d['cooler'] != 'None' else ''}  ")
    if t == TURBINE or t in REACTORS:
        out.append(f"**Turbine:** {d['casings']} in a line, {d['wheels']} rows of blades, {d['sink'].split(' (')[0].lower()}{', makes electricity' if d['electric'] else ''}  ")
    return out


# --- drawing -----------------------------------------------------------------------------------------------------
TONE = {"Cast iron": ("#6B6F73", "#55595D"), "Cast steel": ("#8A9197", "#6D747A"), "Aluminium alloy": ("#B9C0C5", "#949BA1")}
INK, DARK, COPPER, RED, BRASS, BLUE = "#25282B", "#35383B", "#A9683B", "#B5472F", "#C49A3A", "#5F8FA8"


def turned(cx, cy, pts, deg):
    """Points drawn standing up, then leaned over around a centre."""
    a = math.radians(deg)
    return [(cx + x * math.cos(a) + y * math.sin(a), cy - x * math.sin(a) + y * math.cos(a)) for x, y in pts]


def jug(cx, cy, lean, w, base, top, d, col, dark):
    """One cylinder seen end on."""
    s = [poly(turned(cx, cy, [(-w / 2, base), (w / 2, base), (w / 2, top), (-w / 2, top)], lean), col)]
    if d["cool"] == AIR:
        for i in range(1, 7):
            y = base + (top - base) * (0.25 + 0.72 * i / 7)
            s.append(line(turned(cx, cy, [(-w * 0.62, y), (w * 0.62, y)], lean), dark, 2))
    s.append(poly(turned(cx, cy, [(-w * 0.55, top), (w * 0.55, top), (w * 0.42, top + w * 0.28), (-w * 0.42, top + w * 0.28)], lean), dark))
    return s


def draw_pistons(d, r):
    col, dark = TONE[d["metal"]]
    b, st = d["bore"] / 1000, d["stroke"] / 1000
    L, W, H = r["size"]
    rows, _, _ = LAYOUTS[d["layout"]]
    star = "tar" in d["layout"]
    n = max(1, round(d["cyl"] / rows))
    s, f = [], []
    base, top = st * 0.85 + b * 0.25, st * 1.75 + b * 0.75
    if star:
        R = top + b * 0.35
        for k in range(rows):
            x = b * (0.9 + 1.9 * k)
            for i in range(n):  # side view: the ring edge on
                y = R * math.cos(2 * math.pi * (i + 0.5 * k) / n)
                lo = base * math.cos(2 * math.pi * (i + 0.5 * k) / n)
                s.append(rect(x - b * 0.55, min(lo, y), x + b * 0.55, max(lo, y), col))
                if d["cool"] == AIR:
                    s += [line([(x - b * 0.68, lo + (y - lo) * q), (x + b * 0.68, lo + (y - lo) * q)], dark, 1) for q in (0.3, 0.45, 0.6, 0.75, 0.9)]
        s += [rect(b * 0.1, -base, L - b * 0.5, base, dark), poly([(L - b * 0.5, -base * 0.8), (L - b * 0.5, base * 0.8), (L, base * 0.3), (L, -base * 0.3)], col), rect(L, -b * 0.16, L + b * 1.1, b * 0.16, "#D7DBDD")]
        for k in range(rows - 1, -1, -1):
            for i in range(n):
                f += jug(0, 0, 360 * (i + 0.5 * k) / n, b * 1.05, base * 0.9, top, d, col if k == 0 else dark, dark if k == 0 else INK)
        f += [oval(0, 0, base, base, col), oval(0, 0, base * 0.55, base * 0.55, dark), oval(0, 0, b * 0.16, b * 0.16, "#D7DBDD")]
        floor = -R - b * 0.2
    else:
        leans = {"In a row": [0], "V": [-30, 30], "W (three rows)": [-50, 0, 50], "Flat (lies on its side)": [-90, 90]}.get(d["layout"], [0])
        flat = d["layout"].startswith("Flat")
        up = math.cos(math.radians(leans[-1] if rows == 2 else 0))
        step = b * 1.28
        y0, y1 = (base * up, (top + b * 0.28) * up) if not flat else (-b * 0.5, b * 0.5)
        x0 = b * 0.8
        for i in range(n):
            x = x0 + step * (i + 0.5)
            s.append(rect(x - b * 0.58, y0, x + b * 0.58, y1 - b * 0.2 * up if not flat else y1, col))
            if d["cool"] == AIR:
                s += [line([(x - b * 0.62, y0 + (y1 - y0) * q), (x + b * 0.62, y0 + (y1 - y0) * q)], dark, 1) for q in (0.3, 0.45, 0.6, 0.75)]
            s.append(rect(x - b * 0.09, y1 - b * 0.2 * up if not flat else -b * 0.1, x + b * 0.09, y1 + b * 0.12 if not flat else b * 0.1, BRASS if d["type"] == DIESEL else "#E9E6DC"))
        if d["cool"] == WATER:
            s.append(("thick", [(x0, y1 - b * 0.34 * max(0.3, up)), (x0 + step * n, y1 - b * 0.34 * max(0.3, up))], BLUE, b * 0.14))
        s.append(("thick", [(x0 + b * 0.3, y0 + (y1 - y0) * 0.42), (x0 + step * n, y0 + (y1 - y0) * 0.42), (x0 + step * n + b * 0.5, y0 + (y1 - y0) * 0.2)], COPPER, b * 0.24))
        sump = -st * 0.95 - b * 0.2
        s += [poly([(x0 - b * 0.15, y0 if not flat else b * 0.35), (x0 + step * n + b * 0.15, y0 if not flat else b * 0.35), (x0 + step * n + b * 0.15, sump * 0.6), (x0 + step * n * 0.8, sump), (x0 + b * 0.2, sump), (x0 - b * 0.15, sump * 0.6)], dark),
              rect(x0 - b * 0.55, -st * 0.75, x0 - b * 0.15, st * 0.75, INK), rect(x0 + step * n + b * 0.15, -b * 0.16, x0 + step * n + b * 1.0, b * 0.16, "#D7DBDD")]
        for a in leans:
            f += jug(0, 0, a, b * 1.1, base * 0.8, top, d, col, dark)
            if d["cool"] == WATER:
                f.append(oval(*turned(0, 0, [(b * 0.5, top * 0.92)], a)[0], b * 0.09, b * 0.09, BLUE))
            f.append(oval(*turned(0, 0, [(-b * 0.68, top * 0.9)], a)[0], b * 0.13, b * 0.13, COPPER))
        w = base * 0.95
        f += [poly([(-w, base * 0.5), (-w * 0.6, base * 0.95), (w * 0.6, base * 0.95), (w, base * 0.5), (w, sump * 0.55), (w * 0.55, sump), (-w * 0.55, sump), (-w, sump * 0.55)], dark), oval(0, 0, st * 0.55, st * 0.55, INK), oval(0, 0, b * 0.16, b * 0.16, "#D7DBDD")]
        floor = sump
        if d["layout"].startswith("Opposed"):  # a second crankshaft on top
            over = y1 + st * 1.1
            s += [rect(x0 - b * 0.15, y1 - b * 0.1, x0 + step * n + b * 0.15, over, dark), rect(x0 - b * 0.5, sump * 0.4, x0 - b * 0.2, over * 0.92, BRASS)]
            f += [rect(-base * 0.8, y1 - b * 0.1, base * 0.8, over, dark), oval(0, (y1 + over) / 2, st * 0.45, st * 0.45, INK)]
    if d["boost"] != NO_BOOST and d["type"] != BULB:
        x = b * 0.2
        rr = (0.35 + 0.35 * d["push"] / 100) * b + st * 0.25
        s += [oval(x - rr * 0.3, base * 0.3, rr * 0.75, rr, BRASS if d["boost"] not in EXHAUST else RED), oval(x - rr * 0.3, base * 0.3, rr * 0.32, rr * 0.42, INK)]
        if d["cooler"] != "None":
            s += [rect(x + rr * 0.6, base * 0.3 - rr * 0.9, x + rr * 2.2, base * 0.3 - rr * 0.2, BLUE if d["cooler"].startswith("Water") else "#C9CED2")] + [line([(x + rr * (0.6 + 0.2 * i), base * 0.3 - rr * 0.9), (x + rr * (0.6 + 0.2 * i), base * 0.3 - rr * 0.2)], INK, 1) for i in range(1, 8)]
        if d["boost"] in (TWO, TWIN, BOTH):
            s += [oval(x - rr * 1.5, base * 0.3, rr * 0.6, rr * 0.8, BRASS), oval(x - rr * 1.5, base * 0.3, rr * 0.25, rr * 0.32, INK)]
    if d["filters"]:
        s.append(rect(L * 0.3, max(y for _, p, *_ in [q for q in s if q[0] == "poly"] for _, y in p) + b * 0.1, L * 0.55, max(y for _, p, *_ in [q for q in s if q[0] == "poly"] for _, y in p) + b * 0.55, "#4E6B3A"))
    return s, f, floor


def draw_rotor(d, r):
    col, dark = TONE[d["metal"]]
    L, W, H = r["size"]
    n, R = d["rotors"], H * 0.45
    step = (L - W * 0.3) / (n + 0.6)
    s = [rect(W * 0.1, -R * 0.35, L * 0.97, R * 0.35, dark)]
    for i in range(n):
        x = W * 0.25 + step * i
        s += [rect(x, -R, x + step * 0.8, R, col), line([(x + step * 0.4, -R), (x + step * 0.4, R)], dark, 1)]
        s.append(("thick", [(x + step * 0.4, -R * 0.55), (x + step * 0.4, -R * 1.15), (L * 0.95, -R * 1.15)], COPPER, R * 0.13))
    s += [rect(0, -R * 0.5, W * 0.1, R * 0.5, INK), rect(L * 0.97, -R * 0.08, L * 1.12, R * 0.08, "#D7DBDD")]
    if d["boost"] != NO_BOOST:
        s += [oval(W * 0.05, R * 1.05, R * 0.3, R * 0.34, BRASS if d["boost"] not in EXHAUST else RED), oval(W * 0.05, R * 1.05, R * 0.12, R * 0.14, INK)]
    egg = [(R * (0.93 - 0.10 * math.cos(2 * a)) * math.cos(a), R * (1.06 + 0.02 * math.cos(2 * a)) * math.sin(a)) for a in (2 * math.pi * i / 48 for i in range(48))]
    inner = [(x * 0.8, y * 0.8) for x, y in egg]
    tip = [(math.cos(math.radians(90 + 120 * i)) * R * 0.72, math.sin(math.radians(90 + 120 * i)) * R * 0.72) for i in range(3)]
    tri = []
    for i in range(3):  # a triangle with fat sides
        (x1, y1), (x2, y2) = tip[i], tip[(i + 1) % 3]
        tri += [(x1, y1), ((x1 + x2) * 0.5 * 1.32, (y1 + y2) * 0.5 * 1.32)]
    f = [poly(egg, col), poly(inner, "#E9E1CC"), poly(tri, dark), oval(0, 0, R * 0.26, R * 0.26, "#D7DBDD"), oval(0, 0, R * 0.1, R * 0.1, INK)]
    return s, f, -R * 1.2


def casing(x, y, long, r0, r1, col, dark, rows):
    """A turbine lying on its side."""
    s = [poly([(x, y - r0), (x, y + r0), (x + long, y + r1), (x + long, y - r1)], col)]
    for i in range(1, rows):
        q = i / rows
        rr = r0 + (r1 - r0) * q
        s.append(line([(x + long * q, y - rr), (x + long * q, y + rr)], dark, 1))
    return s


def train(d, x0, x1, y, small, big, col, dark):
    """The turbines in a line, each fatter than the last, and what cools the steam under them."""
    n, s = d["casings"], []
    wide = (x1 - x0) / n
    for i in range(n):
        a, b = (small + (big - small) * q / n for q in (i, i + 1))
        x = x0 + wide * i
        s += casing(x, y, wide * 0.9, a, b, col, dark, max(2, round(d["wheels"] / 4 / n) + 1))
        if i:
            s.append(rect(x - wide * 0.1, y - small * 0.25, x, y + small * 0.25, "#D7DBDD"))
    at, low, w = x1 - (x1 - x0) * 0.35, y - big * 1.35, (x1 - x0) * 0.42
    if d["sink"] == FANS:
        s += [rect(at - w, low - big * 0.3, at + w, low + big * 0.3, "#9A9FA3")] + [oval(at + w * q, low, w * 0.25, big * 0.24, INK) for q in (-0.66, 0, 0.66)]
    else:
        s.append(oval(at, low, w, big * 0.33, BLUE))
    return s


def draw_steam(d, r):
    col, dark = TONE[d["metal"]]
    L, W, H = r["size"]
    R = H * 0.42
    spin = d["type"] == TURBINE
    s, f = [], []
    # the boiler at the left
    coal = d["fuelkind"] == COAL
    bl = L * 0.45
    if d["boiler"].startswith("Fire"):
        s += [rect(0, 0, bl, R * 2, dark), *[line([(bl * q, 0), (bl * q, R * 2)], INK, 2) for q in (0.2, 0.5, 0.8)]]
    elif d["boiler"].startswith("Flash"):
        s += [rect(0, 0, bl * 0.8, R * 1.6, dark), *[("thick", [(bl * 0.1, R * (0.3 + 0.25 * i)), (bl * 0.7, R * (0.3 + 0.25 * i))], COPPER, R * 0.09) for i in range(5)]]
    else:
        s += [poly([(0, 0), (bl, 0), (bl * 0.72, R * 2), (bl * 0.28, R * 2)], dark), *[line([(bl * (0.08 + 0.07 * i), R * 0.25), (bl * (0.36 + 0.024 * i), R * 1.8)], COPPER, 1 if d["boiler"].startswith("Small") else 3) for i in range(13)], oval(bl * 0.5, R * 1.95, bl * 0.2, R * 0.28, col), oval(bl * 0.12, R * 0.22, bl * 0.1, R * 0.2, col), oval(bl * 0.88, R * 0.22, bl * 0.1, R * 0.2, col)]
    s += [rect(bl * 0.3, 0.0, bl * 0.7, R * 0.45, "#E07B2E" if not coal else RED), rect(bl * 0.40, R * 2, bl * 0.60, R * 3.1, INK)]
    s.append(("thick", [(bl * 0.5, R * 2.05), (bl * 0.95, R * 2.25), (L * 0.56, R * 2.25), (L * 0.56, R * 1.5)], "#D7DBDD", R * 0.13))
    if spin:
        s += train(d, L * 0.53, L * 0.88, R, R * 0.35, R * 0.9, col, dark)
        if d["geared"] or d["electric"]:
            s += [rect(L * 0.89, R * 0.3, L * 0.96, R * 1.6, BRASS)]
    else:
        n = d["stages"]
        w = L * 0.4 / n
        for i in range(n):
            x, q = L * 0.52 + w * i, 0.30 + 0.14 * i
            s += [rect(x + w * 0.5 - w * q, R * 1.35, x + w * 0.5 + w * q, R * 2.15, col), rect(x + w * 0.46, R * 0.55, x + w * 0.54, R * 1.35, "#D7DBDD"), oval(x + w * 0.5, R * 0.5, w * 0.24, R * 0.24, INK)]
        s.append(rect(L * 0.52, R * 0.2, L * 0.94, R * 0.35, dark))
    if d["condenser"] and not spin:
        s += [oval(L * 0.74, -R * 0.12, L * 0.17, R * 0.36, BLUE)]
    shaft = R if spin else R * 0.5
    s.append(rect(L * 0.94, shaft - R * 0.1, L * 1.06, shaft + R * 0.1, "#D7DBDD"))
    wb = W * 0.5
    f += [poly([(-wb, 0), (wb, 0), (wb * 0.55, R * 2), (-wb * 0.55, R * 2)], dark), oval(0, R * 1.95, wb * 0.42, R * 0.3, col), oval(-wb * 0.8, R * 0.22, wb * 0.2, R * 0.2, col), oval(wb * 0.8, R * 0.22, wb * 0.2, R * 0.2, col), rect(-wb * 0.45, 0, wb * 0.45, R * 0.45, "#E07B2E" if not coal else RED), rect(-wb * 0.2, R * 2.2, wb * 0.2, R * 3.1, INK)]
    return s, f, -R * 0.5


def draw_jet(d, r):
    col, dark = TONE[d["metal"]]
    L, W, _ = r["size"]
    fan = d["bypass"] if d["type"] == JET else 0
    whole, R = W / 2, W / 2 / math.sqrt(1 + 0.8 * fan)
    axial, jet = d["comp"] == AXIAL, d["type"] == JET
    body = L / (1.35 if d["burner"] and jet else 1)
    s = []
    c = body * (0.42 if axial else 0.30)
    skin = [(0, R * 0.82), (body * 0.10, R if not axial else R * 0.9), (c, R * (0.78 if axial else 1.0)), (c + body * 0.05, R * 0.92), (body * 0.72, R * 0.92), (body * 0.80, R * 0.80), (body, R * 0.62)]
    if body < L:
        skin += [(L * 0.98, R * 0.66), (L, R * 0.58)]
    s.append(poly(skin + [(x, -y) for x, y in reversed(skin)], "#C9CED2"))
    if axial:
        k = max(3, round(d["ratio"] * 1.6) + 2)
        for i in range(k):
            x = body * 0.05 + (c - body * 0.07) * i / k
            h = R * (0.80 - 0.30 * i / k)
            s.append(rect(x, -h, x + (c - body * 0.07) / k * 0.55, h, BLUE))
        s.append(poly([(body * 0.03, R * 0.18), (c, R * 0.42), (c, -R * 0.42), (body * 0.03, -R * 0.18)], dark))
    else:
        s += [poly([(body * 0.06, R * 0.35), (c * 0.72, R * 0.92), (c * 0.82, R * 0.92), (c * 0.82, -R * 0.92), (c * 0.72, -R * 0.92), (body * 0.06, -R * 0.35)], BLUE), rect(body * 0.02, -R * 0.13, c, R * 0.13, dark)]
    for g in (-1, 0, 1) if d["air"] < 60 else (-1, -0.5, 0, 0.5, 1):
        y = g * R * 0.60
        s.append(poly([(c + body * 0.02, y - R * 0.10), (c + body * 0.06, y - R * 0.19), (body * 0.62, y - R * 0.19), (body * 0.68, y - R * 0.12), (body * 0.68, y + R * 0.12), (body * 0.62, y + R * 0.19), (c + body * 0.06, y + R * 0.19), (c + body * 0.02, y + R * 0.10)], "#E07B2E"))
    for x in (0.70, 0.745) if d["ratio"] < 6 else (0.70, 0.735, 0.77):
        s.append(rect(body * x, -R * 0.74, body * (x + 0.02), R * 0.74, RED))
    if jet:
        s.append(poly([(body * 0.79, R * 0.34), (body * 0.97, 0), (body * 0.79, -R * 0.34)], dark))
        if body < L:
            s += [line([(body * 1.02, R * 0.4 * q), (L * 0.96, R * 0.5 * q)], "#E07B2E", 3) for q in (-1, -0.4, 0.4, 1)]
    else:
        s += [rect(-body * 0.16, -R * 0.09, body * 0.04, R * 0.09, "#D7DBDD"), rect(body * 0.01, -R * 0.4, body * 0.05, R * 0.4, BRASS)]
    if fan:  # the big fan in front, and the duct round it
        duct = [(-L * 0.14, whole * 0.94), (-L * 0.04, whole), (L * 0.30, whole * 0.97), (L * 0.50, whole * 0.86)]
        s = [poly(duct + [(x, -y) for x, y in reversed(duct)], "#DDE1E3"), rect(-L * 0.08, -whole * 0.9, -L * 0.045, whole * 0.9, BLUE)] + s
    f = [oval(0, 0, whole, whole, "#C9CED2"), oval(0, 0, whole - R * 0.16, whole - R * 0.16, INK)]
    for i in range(24 if axial else 14):
        a = 2 * math.pi * i / (24 if axial else 14)
        f.append(line([(R * 0.2 * math.cos(a), R * 0.2 * math.sin(a)), ((whole - R * 0.18) * math.cos(a + 0.18), (whole - R * 0.18) * math.sin(a + 0.18))], BLUE, 3))
    f.append(oval(0, 0, R * 0.26, R * 0.26, dark))
    return s, f, -R


def draw_reactor(d, r):
    L, W, _ = r["size"]
    R = W / 2
    wall = d["shield"] / 100
    core = R - wall
    glow = "#5FA8A0" if d["type"] == URANIUM else "#B7E07A"
    col, dark = TONE[d["metal"]]
    slow = slowed(d)
    bath = {H2O: "#35444F", D2O: "#2F5C7A", CARBON: "#26282A", BERYL: "#6F7F74", FAST: "#6B5F4A"}[slow]  # what slows the neutrons
    hot, cold = {"water": (RED, BLUE), "sodium": ("#D9A441", "#9A9FA3"), "lead": ("#8D6E55", "#55595D"), "salt": ("#D9772E", "#5FA8A0"), "gas": ("#D98C86", "#BFD3DC")}[COOLANTS[d["coolant"]][3]]
    s = [rect(0, -R, W, R, "#9AA0A4"), rect(wall, -core, W - wall, core, bath)]
    if d["wall"] != "None":  # the building round it
        out = 0.35 if d["wall"] == "Steel shell" else 0.9
        dome = [(-out - 0.3, -R), (-out - 0.3, R * 0.9)] + [(W / 2 - (W / 2 + out + 0.3) * math.cos(math.pi * i / 12), R * 0.9 + R * 0.75 * math.sin(math.pi * i / 12)) for i in range(13)] + [(W + out + 0.3, -R)]
        s = [poly(dome, "#7C838B" if out < 0.5 else "#C8C3B6"), poly([(x + (0.12 if x < W / 2 else -0.12) * (1 if out < 0.5 else 4), y - (0.12 if out < 0.5 else 0.5) * (y > -R)) for x, y in dome], "#EFE7D3")] + s
    k = max(3, min(11, round(3 + d["heat"] ** 0.4)))
    s += [rect(wall + (W - 2 * wall) * (i + 0.25) / k, -core * 0.6, wall + (W - 2 * wall) * (i + 0.75) / k, core * 0.55, glow) for i in range(k)]
    s += [line([(wall + (W - 2 * wall) * (i + 0.5) / k, core * 0.55), (wall + (W - 2 * wall) * (i + 0.5) / k, R * 1.15)], INK, 2) for i in range(0, k, 1 if d["rods"] > ROD else 2)]
    for i in range(d["backup"]):  # spare cooling
        s += [rect(-R * 0.34, -R + R * 0.44 * i, -R * 0.06, -R + R * (0.44 * i + 0.34), cold), line([(-R * 0.06, -R + R * (0.44 * i + 0.17)), (wall, -R + R * (0.44 * i + 0.17))], INK, 2)]
    s += [("thick", [(W - wall * 0.9, core * 0.5), (W * 1.15, core * 0.5), (W * 1.25, R * 0.3)], hot, R * 0.10), ("thick", [(W - wall * 0.9, -core * 0.5), (W * 1.15, -core * 0.5), (W * 1.25, -R * 0.45)], cold, R * 0.10)]
    s += train(d, W * 1.25, W * 1.9, 0, R * 0.25, R * 0.62, col, dark)
    if d["geared"] or d["electric"]:
        s.append(rect(W * 1.91, -R * 0.45, W * 2.0, R * 0.45, BRASS))
    s.append(rect(W * 2.0, -R * 0.08, W * 2.14, R * 0.08, "#D7DBDD"))
    f = [oval(0, 0, R, R, "#9AA0A4"), oval(0, 0, core, core, bath)]
    for i in range(-3, 4):
        for j in range(-3, 4):
            if math.hypot(i, j) < 3.3:
                f.append(oval(i * core * 0.24, j * core * 0.24, core * 0.085, core * 0.085, glow))
    return s, f, -R


def views(d, r):
    t = d["type"]
    s, f, floor = (draw_pistons if t in PISTONS else draw_rotor if t == ROTOR else draw_steam if t in STEAMERS else draw_jet if t in JETS else draw_reactor)(d, r)
    L = r["size"][0]
    if L > 1.2:
        s += person(-0.9 - (r["size"][1] * 0.19 * (d["backup"] > 0) + (1.4 if d["wall"] != "None" else 0) if t in REACTORS else 0) if t in STEAMERS + REACTORS else -1.1 - r["size"][2] * 0.3, floor)
        s += ruler(0, floor - 0.06 - L * 0.02, 1.0)
    else:
        s += ruler(0, floor - 0.03, 0.5)
    return [("Side", s, False), ("End on", f, False)]
