"""Small helpers that several windows share: showing numbers, reading designs, and the plain facts about any design."""
import re
from types import SimpleNamespace

import air_group
import industry
import munitions
import share
from kinds import CONTROLS, KINDS
from munitions import clean
from parts import FORTS, PARTS, far

LOOSE = ("Shell", "Bomb", "Torpedo", *PARTS)  # things that go into something else, so they have no crew and go nowhere


def read_design(path):
    """Loads a design, checking every value so a broken file can't crash the window."""
    return read_raw(share.read_file(path))


def read_raw(raw):
    if raw.get("kind") not in KINDS:
        if raw.get("kind") == "Doctrine":
            raise ValueError("That's a doctrine, not a design. Open it with the Open button in the main window.")
        raise ValueError("That's a whole force, not one design. Open it with the Open button in the main window.")
    raw = munitions.unpack(air_group.update(raw))
    tidy = lambda x: clean(x, KINDS[raw["kind"]].DEFAULT, CONTROLS[raw["kind"]].values())
    d = tidy(raw)
    if raw.get("versions"):
        import refit  # which needs this file first
        past = refit.read(raw["versions"], raw["kind"], tidy)
        if past:
            d["versions"] = past
    return d


def a_an(kind):
    return ("an " if kind[0] in "AEIOU" else "a ") + kind.lower()


def type_name(t):
    return t if t.startswith(("U-", "Attack U")) else " ".join(w if w.startswith("U-") or w[:1] in "VW" and w[1:].isdigit() or w == "Nebulium" else w.lower() for w in t.split())


def money(v):
    return f"{v/1000:,.0f}m" if v >= 10000 else f"{v/1000:,.1f}m" if v >= 1000 else f"{v:,.0f}k" if v >= 10 else f"{v:,.1f}k"


def imbue_text(r):
    return f"+{industry.few(r['magic'])} {'by mages' if r['educated'] else 'work'}" if r["magic"] else "None"


def stats(d, r):
    """The twelve boxes. What it takes to build always comes from the worker sheet."""
    new = {"Imbuing time": ("Enchanting it", imbue_text(r)), "Build time and cost": ("1,000 workers build", industry.pace(r["work"])), "Cost": ("1,000 workers make", industry.pace(r["work"]))}
    if d["kind"] in PARTS and d["kind"] not in ("Engine", "Vehicle gun", "Radio"):
        new["Cost"] = ("Counted on the sheet", "In the vehicle")
    return [new.get(label, (label, far(text))) for label, text in KINDS[d["kind"]].stats(d, r, money, imbue_text)]


def file_name(text, spare="design"):
    return re.sub(r"[^\w \-]", "", text).strip() or spare


def moves(d, r):
    """(top speed in km/h, how far it can go in km). None where that makes no sense."""
    k = d["kind"]
    if k in ("Warship", "U-boat", "Airship"):
        return d["speed"] * 1.852, None if r["reach"] is None else r["reach"] * 1.852
    if k == "Small boat":
        return r["knots"] * 1.852, r["reach"]
    if k == "Landing craft":
        return d["speed"] * 1.852, r["reach"]
    if k in ("Aircraft", "Helicopter", "Tank", "Walker", "Strider", "Troop carrier"):
        return r["kmh"], r["reach"]
    if k == "Rocket launcher":
        return r["kmh"], None
    if k == "Missile":
        return {"Fixed launch pad": 0, "Towed launcher": 30, "Truck launcher": 60, "Armoured tracks": 45}[d["base"]], None
    if k == "Artillery":
        return r["road"], None
    if k in FORTS:
        return None, None
    return (None if k in LOOSE else 5), None


def facts(d, r):
    """The numbers every design has, whatever kind it is: tonnes, crew, kmh, reach (km), fuel (t), work (worker-weeks to build one), magic (to enchant it), and cost (both together)."""
    k = d["kind"]
    kilos = k in ("Aircraft", "Helicopter", "Small arm", "Grenade", "Flamethrower", "Anti-tank launcher", *LOOSE)
    tonnes = r["capacity"] if k in ("Warship", "U-boat") else r["gun"] if k == "Artillery" else r["tonnes"] if k in FORTS else r["total"]
    kmh, reach = moves(d, r)
    fuel = d.get("fuel", 0) / (1 if k in ("Warship", "U-boat", "Airship", "Landing craft", "Small boat", *FORTS) else 1000)
    crew = 0 if k in LOOSE else r.get("crew", d.get("crew", 1))
    return SimpleNamespace(tonnes=tonnes / 1000 if kilos else tonnes, crew=crew, kmh=kmh, reach=reach, fuel=fuel, work=r["work"], magic=r["magic"], cost=r["cost"], worth=r["worth"], power=r["power"])


def weight(t):
    return f"{t:,.0f} t" if t >= 20 else f"{t:,.1f} t" if t >= 1 else f"{t * 1000:,.0f} kg" if t >= 0.02 else f"{t * 1000:,.1f} kg"


def time_text(weeks):
    if 0 < weeks < 0.9:
        return f"{weeks * 7:,.0f} days" if weeks * 7 >= 1.5 else "a day"
    return f"{weeks / 52:,.0f} years" if weeks >= 260 else f"{weeks * 12 / 52:,.0f} months" if weeks >= 26 else f"{weeks:,.0f} weeks" if weeks >= 1.5 else "a week" if weeks > 0 else "no time"


def price(v):
    """Work, in worker-weeks."""
    return industry.work_text(v)
