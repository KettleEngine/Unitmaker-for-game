"""The worker sheet: how much work everything takes. The numbers are in industry.txt; this file matches designs to its lines.

Work is counted in worker-weeks. A rifle at 1,000/400 takes 2.5 of them, a destroyer 16,000.
"""
from pathlib import Path
from types import SimpleNamespace

FILE = Path(__file__).resolve().parent / "industry.txt"
SET = 1000  # workers in one set
FASTER = 0.5  # extra work a set does with enchanted machinery
EDUCATED = 1000  # anything that takes more work than this needs educated mages to enchant it


def number(text):
    v = float(text.replace(",", "").strip())
    if not 0 < v < 1e15:
        raise ValueError
    return v


def read_sheet(text):
    """({name: line}, {economy: share of the people who work in industry})"""
    lines, pools, group = {}, {}, "Other"
    for n, raw in enumerate(text.splitlines(), 1):
        raw = raw.strip()
        if not raw or raw.startswith("#"):
            continue
        if raw.startswith("[") and raw.endswith("]"):
            group = raw[1:-1].strip()
            continue
        bits = [b.strip() for b in raw.split("|", 3)] + ["", ""]
        try:
            if bits[1].endswith("%"):
                pools[bits[0]] = number(bits[1][:-1]) / 100
                continue
            people, made = (number(v) for v in bits[1].split("/"))
        except (ValueError, IndexError):
            raise ValueError(f"industry.txt, line {n}: this line isn't laid out like the others.") from None
        if not bits[0] or bits[0] in lines:
            raise ValueError(f"industry.txt, line {n}: {bits[0] or 'the name'} is {'in there twice' if bits[0] else 'missing'}.")
        lines[bits[0]] = SimpleNamespace(name=bits[0], group=group, id=bits[2], note=bits[3], people=people, made=made, work=people / made, guess=group.startswith("Guesses"), only=group == "Enchant only")
    return lines, pools


SHEET, POOLS = read_sheet(FILE.read_text(encoding="utf-8-sig"))
IDS = {x.id: x for x in SHEET.values() if x.id}
POOLS = {**{"Peacetime": 0.04, "Balanced": 0.06, "Wartime": 0.08}, **POOLS}


def step(v, *steps):
    """step(12, (10, "small"), (20, "medium"), "big") gives "medium"."""
    for top, name in steps[:-1]:
        if v < top:
            return name
    return steps[-1]


# --- which line a design uses ------------------------------------------------------------------------------------
def gun_line(cal, long=False):
    """A gun or howitzer, by calibre in cm."""
    return "at-rifle" if cal < 6 and long else step(cal, (12, "field-gun"), (20, "medium-gun"), "siege-gun")


def ship(d, r):
    t, D = r["type"], r["capacity"]
    known = {"Battleship": "battleship", "Fast battleship": "battleship", "Battlecruiser": "battlecruiser", "Heavy cruiser": "heavy-cruiser", "Light cruiser": "light-cruiser", "Destroyer": "destroyer", "Guided-missile destroyer": "destroyer",
             "Escort": "corvette", "Submarine hunter": "corvette", "Torpedo boat": "torpedo-boat", "Patrol boat": "torpedo-boat", "Aircraft carrier": "fleet-carrier", "Light carrier": "escort-carrier", "Supercarrier": "supercarrier",
             "Monitor": "heavy-cruiser", "Coastal battleship": "heavy-cruiser"}
    return [known.get(t) or step(D, (700, "torpedo-boat"), (1500, "corvette"), (2800, "destroyer"), (10000, "light-cruiser"), "heavy-cruiser")]


def plane(d, r):
    t, tonnes = r["type"].lower(), r["total"] / 1000
    if "transport" in t:
        return ["jet-large" if t.startswith("jet") else "transport-light" if tonnes < 7 else "transport-heavy"]
    if "supersonic" in t:
        return ["supersonic"]
    if "jet" in t:
        return ["jet" if tonnes < 15 else "jet-large"]
    return ["scout-plane" if "scout" in t else "fighter" if "fighter" in t else "heavy-bomber" if "heavy" in t or "giant" in t else "light-bomber"]


def tank(d, r):
    t, tonnes = r["type"], r.get("like", r["total"])
    if t in ("Self-propelled howitzer", "Self-propelled gun", "Tank hunter"):  # the gun comes first, then the vehicle
        return [step(d["gun"], (12, "sp-light"), (15.6, "sp-medium"), "sp-heavy")] + [gun_line(d["gun"], d["barrel"] >= 36)] * max(1, d["guns"]) * bool(d["gun"])
    if "armoured car" in t.lower():
        return ["armoured-car"]
    return [step(tonnes, (6, "tankette"), (12, "light-tank"), (22.5, "medium-tank"), (40, "early-heavy"), (60, "breakthrough"), "landship")]


def troops(d, r):
    if d["job"] == "Gun tractor" or r["type"] == "Gun tractor":
        return ["hauler" if r["total"] >= 8 else "heavy-truck"]
    if d["drive"] == "Wheels":
        return ["armoured-car" if max(d["front"], d["side"]) >= 5 else step(r["total"], (2.5, "car"), (5.5, "truck"), (13, "heavy-truck"), "hauler")]
    return ["half-track" if d["drive"] == "Half-track" else "tracked-carrier"]


def big_gun(d, r):
    t, c = r["type"], d["cal"]
    if t == "Mortar":
        return ["mortar"]
    if t == "Heavy mortar":
        return ["mortar-heavy"]
    if t == "Railway gun":
        return ["railway-gun"]
    if t == "Anti-aircraft gun":
        return ["aa-light" if c < 7 else "aa-gun"]
    return [gun_line(c, t == "Anti-tank gun")]


def small(d, r):
    return [{"Pistol": "handgun", "Carbine": "carbine", "Submachine gun": "smg", "Semi-automatic rifle": "semi-auto", "Automatic rifle": "assault-rifle", "Assault rifle": "assault-rifle", "Light machine gun": "lmg", "Heavy machine gun": "hmg",
             "Anti-tank rifle": "at-rifle", "Shotgun": "shotgun"}.get(r["type"], "rifle")]


def shell(d, r):
    if d["fill"] == "Nuclear":
        return ["atomic"]
    if str(d["fuse"]).startswith(("In the air", "Near")) and d["fill"] == "High explosive" and 5 <= d["cal"] < 13:
        return ["aa-ammo"]
    return [step(d["cal"], (7.5, "mortar-ammo"), (12, "field-ammo"), (20, "medium-ammo"), "siege-ammo")]


def bomb(d, r):
    if d["fill"] == "Atomic" or str(d["fill"]).startswith("Hydrogen"):
        return ["atomic" if d["fill"] == "Atomic" else "hydrogen"]
    return [step(r["total"], (40, "bomb-small"), (300, "bomb-medium"), "bomb-large")]


def missile(d, r):
    out = ["missile-small" if d["target"] != "Cities and bases" else "missile-short" if r["reach"] < 1000 else "missile-long"]
    return out + {"Nuclear": ["atomic"], "Hydrogen": ["hydrogen"]}.get(d["fill"], [])


def rockets(d, r):
    return [{"Towed rocket launcher": "rockets-towed", "Armoured rocket battery": "rockets-tracked"}.get(r["type"], "rockets-truck")] + ["atomic"] * (d["fill"] == "Nuclear")


def own_line(kind, r):
    """A part costs what its builder works out, so it needs no line in the file."""
    name = {"Armour plate": "A tonne of armour plate", "Suspension": "A suspension for a 10-tonne tank"}.get(kind, kind)
    return SimpleNamespace(name=name, group="Parts", id="", note="", people=r["own"], made=1, work=r["own"], guess=True, only=False)


STRIDERS = ((45, "strider-scout"), (150, "strider-line"), (600, "strider-heavy"), (2500, "strider-battle"), "detriment")
MATCH = {
    **{k: (lambda d, r, k=k: [own_line(k, r)]) for k in ("Engine", "Vehicle gun", "Armour plate", "Suspension", "Radio")},
    "Warship": ship, "Aircraft": plane, "Tank": tank, "Troop carrier": troops, "Artillery": big_gun, "Small arm": small, "Shell": shell, "Bomb": bomb, "Missile": missile, "Rocket launcher": rockets,
    "U-boat": lambda d, r: ["submarine-nuclear" if d["nuclear"] else "submarine"], "Airship": lambda d, r: ["zeppelin" if d["rigid"] else "blimp"], "Helicopter": lambda d, r: ["helicopter"],
    "Walker": lambda d, r: [step(r.get("like", r["total"]), (12, "walker-light"), (28, "walker-medium"), "walker-heavy")], "Strider": lambda d, r: [step(r.get("like", r["total"]), *STRIDERS)],
    "Landing craft": lambda d, r: [step(r["capacity"], (150, "craft-small"), (1500, "craft-tank"), "craft-ship")], "Torpedo": lambda d, r: ["torpedo"], "Flamethrower": lambda d, r: ["flamethrower"],
    **{k: (lambda d, r: [r["batteries"][0]] * r["batteries"][1]) for k in ("Fort", "Coastal fort")},
    "Grenade": lambda d, r: ["at-grenade" if d["fill"] == "Anti-tank" else "grenade"],
    "Anti-tank launcher": lambda d, r: [{"One-shot anti-tank launcher": "at-oneshot", "Anti-tank missile": "at-missile", "Recoilless gun": "at-rifle"}.get(r["type"], "at-launcher")],
}
GUESS = " (a guess, it isn't on the sheet)"
SPARE = {}  # lines someone has deleted from the file


def line(name):
    if name in IDS:
        return IDS[name]
    return SPARE.setdefault(name, SimpleNamespace(name=name, group="Missing", id=name, note="", people=1000, made=1, work=1000.0, guess=True, only=False))


parts_of = lambda d, r, base: []  # parts.py puts the real one here


def rate(d, r, parts):
    """Adds the work a design takes to its results. parts is how many of its parts could be enchanted."""
    lines = [line(n) if isinstance(n, str) else n for n in MATCH[d["kind"]](d, r)]
    base = sum(x.work for x in lines)
    r["fitted"] = parts_of(d, r, base)  # engines, guns and so on of your own, in place of the standard ones
    r["lines"], r["work"] = lines, max(0.1 * base, base + sum(new - old for _, new, old in r["fitted"]))
    r["magic"] = r["work"] * sum(bool(d.get(k)) for k in parts) / max(1, len(parts))  # 1 for 1 when all of it is enchanted
    r["educated"], r["guess"] = r["work"] > EDUCATED, any(x.guess for x in lines)
    r["cost"] = r["work"] + r["magic"]
    return r


# --- words -------------------------------------------------------------------------------------------------------
def few(v):
    """A number with only as many decimals as it needs."""
    return f"{v:,.0f}" if v >= 100 or abs(v - round(v)) < 0.005 and v >= 1 else f"{v:,.1f}" if v >= 10 else f"{v:,.2f}".rstrip("0").rstrip(".") if v >= 0.1 else f"{v:.2g}" if v >= 0.0001 else f"{v:.6f}"


def work_text(v):
    return "Nothing" if v <= 0 else f"{few(v)} worker-week{'' if few(v) == '1' else 's'}"


def long_text(weeks):
    return f"{few(weeks)} weeks" if weeks < 1000 else f"{weeks / 52:,.0f} years"


def pace(work, people=1000):
    """What a number of workers do with it: "400 a week" or "in 16 weeks"."""
    each = people / max(work, 1e-12)
    return f"{few(each)} a week" if each > 1 else "1 a week" if each > 0.9999 else f"in {long_text(1 / each)}"


def sentence(d, r):
    """How the sheet sees a design, in words."""
    count = {}
    for x in r["lines"]:
        count[x.name] = count.get(x.name, 0) + 1
    names = [(f"{n} × " if n > 1 else "") + k for k, n in count.items()]
    what = names[0] + (f", with {' and '.join(names[1:])} built first" if len(names) > 1 else "")
    out = f"{what}{GUESS if r['guess'] else ''}. {work_text(r['work'])}"
    own = [f"{what} ({few(new)} instead of {few(old)})" for what, new, old in r.get("fitted", [])]
    if own:
        out += f" with your own parts: {', '.join(own)}"
    if r["magic"]:
        out += f", and {few(r['magic'])} more to enchant it" + (" by educated mages" if r["educated"] else "")
    return out + f". 1,000 workers build {'it ' if r['work'] > 1000 else ''}{pace(r['work'])}."
