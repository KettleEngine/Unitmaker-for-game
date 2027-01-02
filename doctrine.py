"""Doctrines: how a nation trains its army, navy and air force, and how they fight. They change what happens in the battle tester.

A doctrine has points to spend on training, and a plan: a few choices that each give something and cost something.
Yours are kept in parts/doctrines.json, with which nation uses which.
"""
import json
from pathlib import Path

import raster
import share
from kinds import NATIONS, bounds, corner_flag

FILE = Path(__file__).resolve().parent / "parts" / "doctrines.json"
BRANCHES = ("Land", "Sea", "Air")
SERVICE = {"Land": ("Army", "Tank"), "Sea": ("Navy", "Warship"), "Air": ("Air force", "Airship")}  # what it's called, and something that flies its flag
POINTS, TOP = 12, 5
SAME = "No special orders"

# what a level of each skill does: key -> (what it's called in each branch, what it does)
SKILLS = {
    "aim": (("Marksmanship", "Gunnery", "Gunnery and bombing"), "Hits {:.0%} more often", 0.03),
    "load": (("Quick reloading", "Quick reloading", "Steady attack runs"), "Fires {:.0%} faster", 0.03),
    "move": (("Fast marching", "Hard steaming", "Tight flying"), "Moves {:.0%} faster", 0.05),
    "dark": (("Night fighting", "Night fighting", "Flying blind"), "Sees {:.0%} further at night and in bad weather", 0.12),
    "cover": (("Digging in and hiding", "Dodging and smoke", "Dodging"), "Gets hit {:.0%} less", 0.025),
    "aid": (("Medics and repairs", "Damage control", "Tough crews"), "Takes {:.0%} more damage before it's lost", 0.035),
    "nerve": (("Discipline", "Discipline", "Discipline"), "Keeps its nerve: pulls back later, and fires {:.0%} faster", 0.01),
    "team": (("Working together", "Working together", "Working together"), "Hits {:.0%} more often for each other kind of unit beside it, up to three", 0.015),
}

ARMS = {
    "Land": {"Infantry": ("Small arm", "Grenade", "Flamethrower", "Anti-tank launcher"), "Tanks": ("Tank",), "Walkers and Striders": ("Walker", "Strider"), "Guns and rockets": ("Artillery", "Rocket launcher", "Missile"), "Troop carriers": ("Troop carrier",), "Forts": ("Fort",)},
    "Sea": {"Warships": ("Warship",), "Aircraft carriers": ("Carrier",), "U-boats": ("U-boat",), "Small boats": ("Small boat", "Landing craft"), "Coastal forts": ("Coastal fort",)},
    "Air": {"Fighters": ("Fighter",), "Bombers": ("Bomber",), "Airships": ("Airship",), "Helicopters": ("Helicopter",)},
}
ALIKE = "All of them alike"

# the plan: key -> (question, {choice: what it does})
PLAN = {
    "start": ("How do they open the battle?", {
        SAME: "They go straight in.",
        "Surprise attack": "The enemy fires at half speed for the first few minutes. Spread out to stay hidden, they hit 6% less often.",
        "All-out attack": "They fire 10% faster, but get hit 10% more.",
        "Softening up first": "Big guns, rockets and bombs do 15% more. Everything else does 8% less.",
        "Stand and wait": "Dug in or in tight formation, they get hit 15% less, but move at under half speed.",
    }),
    "range": ("How close do they fight?", {
        SAME: "Each one fights at the distance that suits it best.",
        "Get in close": "They fight at half the usual distance, and hit 8% harder there.",
        "Keep your distance": "They stay as far off as they can and still do harm, and get hit 7% less.",
    }),
    "target": ("What do they shoot at first?", {
        SAME: "Whatever they can hurt the most.",
        "The biggest": "They go for the biggest and toughest.",
        "The weakest": "They pick off the small and weak first.",
        "The most dangerous": "They go for whatever is hurting them most.",
    }),
    "quit": ("When do they pull back?", {
        SAME: "When they're down to a quarter of their strength.",
        "At half strength": "They leave at half strength. That gives up the field, but saves what's left.",
        "Never": "They fight to the last one.",
    }),
}
KEYS = tuple(PLAN)


def make(branch, about, arm=ALIKE, start=SAME, range=SAME, target=SAME, quit=SAME, **skills):
    return {"kind": "Doctrine", "name": "", "branch": branch, "arm": arm, "start": start, "range": range, "target": target, "quit": quit, "skills": {k: skills.get(k, 0) for k in SKILLS}, "words": about}


READY = {
    "Land": {
        "Fast breakthrough": make("Land", "Tanks punch one hole in the line and keep going. Everyone else follows through the gap.", "Tanks", "All-out attack", "Get in close", "The most dangerous", move=4, team=4, load=4),
        "Hold the line": make("Land", "Dig in, wire it, and let them come. Ground is only given up when it costs the enemy more.", "Infantry", "Stand and wait", quit="Never", cover=5, nerve=3, aid=4),
        "The guns go first": make("Land", "Shells first, men second. The guns break the enemy and the rest take what's left.", "Guns and rockets", "Softening up first", "Keep your distance", "The most dangerous", aim=5, load=5, team=2),
        "Human wave": make("Land", "There are always more soldiers. The line goes forward until it gets there.", "Infantry", "All-out attack", "Get in close", quit="Never", nerve=5, load=4, move=3),
        "Hit and run": make("Land", "Never where the enemy looks. Strike, do harm, and be gone before the answer comes.", start="Surprise attack", target="The weakest", quit="At half strength", move=4, dark=4, cover=4),
        "Strider spearhead": make("Land", "The great machines walk in front, slow and certain. Everything else exists to keep them walking.", "Walkers and Striders", SAME, SAME, "The biggest", aid=5, aim=4, team=3),
        "Night raiders": make("Land", "The day belongs to the enemy. The night is ours.", "Infantry", "Surprise attack", "Get in close", "The most dangerous", dark=5, aim=4, cover=3),
        "Fortress nation": make("Land", "Every pass and crossroads has a fort, and the army only has to hold the gaps between them.", "Forts", "Stand and wait", quit="Never", aim=4, load=4, aid=4),
    },
    "Sea": {
        "One great battle": make("Sea", "All the big ships in one line, and one day that decides the war.", "Warships", SAME, SAME, "The biggest", aim=5, aid=4, load=3),
        "Wolf packs": make("Sea", "U-boats wait alone and strike together, at night, and leave before they can be found.", "U-boats", "Surprise attack", SAME, "The weakest", "At half strength", dark=4, aim=5, cover=3),
        "Carrier strike": make("Sea", "The enemy should never see our ships, only our planes.", "Aircraft carriers", SAME, "Keep your distance", "The biggest", aim=4, load=4, team=4),
        "Torpedo swarm": make("Sea", "Many small boats, all at once, from every side. Some will get through.", "Small boats", "Surprise attack", "Get in close", "The biggest", "Never", move=4, cover=5, dark=3),
        "Fleet in waiting": make("Sea", "A fleet that still floats ties down the enemy's. Fight only when the odds are good.", "Warships", SAME, "Keep your distance", "The most dangerous", "At half strength", aid=5, cover=4, aim=3),
        "Guard the coast": make("Sea", "Nobody lands here. The forts, the boats and the minefields see to it.", "Coastal forts", "Stand and wait", target="The biggest", quit="Never", aim=4, team=4, dark=4),
    },
    "Air": {
        "Rule the sky": make("Air", "First shoot down every enemy plane. After that, everything else is easy.", "Fighters", "All-out attack", SAME, "The most dangerous", move=4, aim=5, cover=3),
        "Help the army": make("Air", "The planes are the army's longest guns. They go where the soldiers point.", "Bombers", SAME, "Get in close", "The most dangerous", aim=5, team=4, load=3),
        "Heavy bombing": make("Air", "Big loads from tight formations, straight through whatever comes up to meet them.", "Bombers", "Softening up first", SAME, "The biggest", "Never", aid=5, nerve=3, aim=4),
        "Airship raiders": make("Air", "They come over in the dark, high and quiet, and they're gone by morning.", "Airships", "Surprise attack", "Keep your distance", dark=5, aid=4, aim=3),
        "Strike and vanish": make("Air", "One pass, then home. No dogfights.", start="Surprise attack", target="The weakest", quit="At half strength", move=5, aim=4, dark=3),
    },
}
for _b in READY.values():
    for _n, _d in _b.items():
        _d["name"] = _n

STATE = {"list": [], "nations": {}}


# --- reading, writing and finding --------------------------------------------------------------------------------
def blank(branch="Land", name="New doctrine"):
    return dict(make(branch, ""), name=name)


def copy(d):
    return dict(d, skills=dict(d["skills"]))


def spent(d):
    return sum(d["skills"].values())


def read(raw):
    """A doctrine from a file, code or card, checked piece by piece."""
    if not isinstance(raw, dict) or raw.get("kind") != "Doctrine":
        raise ValueError("That isn't a doctrine.")
    d = blank(raw.get("branch") if raw.get("branch") in BRANCHES else "Land")
    d["name"] = " ".join(str(raw.get("name") or "New doctrine").split())[:50] or "New doctrine"
    d["words"] = str(raw.get("words") or "").strip()[:400]
    if raw.get("arm") in tuple(ARMS[d["branch"]]):
        d["arm"] = raw["arm"]
    for k, (_, options) in PLAN.items():
        if isinstance(raw.get(k), str) and raw[k] in options:
            d[k] = raw[k]
    got, left = raw.get("skills") if isinstance(raw.get("skills"), dict) else {}, POINTS
    for k in SKILLS:
        v = got.get(k, 0)
        v = int(min(TOP, left, max(0, v))) if isinstance(v, (int, float)) and not isinstance(v, bool) and v == v else 0
        d["skills"][k], left = v, left - v
    return d


def load_state():
    """Returns what went wrong, if anything did."""
    STATE["list"], STATE["nations"] = [], {}
    if not FILE.is_file():
        return None
    try:
        raw = json.loads(FILE.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            raise ValueError
    except (OSError, ValueError, RecursionError):
        spare = FILE.with_name("doctrines-broken.json")
        try:
            FILE.replace(spare)
        except OSError:
            return "I couldn't read your doctrines, so none are loaded."
        return f"I couldn't read your doctrines, so I started afresh and kept the old file as {spare.name}."
    for d in raw["list"] if isinstance(raw.get("list"), list) else []:
        try:
            d = read(d)
        except ValueError:
            continue
        d["name"] = free(d["name"])
        STATE["list"].append(d)
    for nation, uses in (raw["nations"] if isinstance(raw.get("nations"), dict) else {}).items():
        if isinstance(uses, dict):
            STATE["nations"][nation] = {b: str(uses[b]) for b in BRANCHES if isinstance(uses.get(b), str)}
    return None


def save_state():
    FILE.parent.mkdir(exist_ok=True)
    spare = FILE.with_suffix(".new")
    spare.write_text(json.dumps({"kind": "Doctrines", **STATE}, indent=1, ensure_ascii=False), encoding="utf-8")
    spare.replace(FILE)


def free(name, but=None):
    """The name, with a number if you already have one called that."""
    have = {d["name"].casefold() for d in STATE["list"] if d is not but}
    out, n = name, 2
    while out.casefold() in have:
        out, n = f"{name} {n}", n + 1
    return out


def choices(branch):
    """Every doctrine for a branch: yours first, then the ready-made ones."""
    mine = [d for d in STATE["list"] if d["branch"] == branch]
    have = {d["name"] for d in mine}
    return mine + [d for n, d in READY[branch].items() if n not in have]


def of(nation, branch):
    """The doctrine a nation uses, or None."""
    name = STATE["nations"].get(nation, {}).get(branch)
    return next((d for d in choices(branch) if d["name"] == name), None) if name else None


def use(nation, branch, name):
    uses = STATE["nations"].setdefault(nation, {})
    if name:
        uses[branch] = name
    else:
        uses.pop(branch, None)


def renamed(old, new, branch):
    for uses in STATE["nations"].values():
        if uses.get(branch) == old:
            if new:
                uses[branch] = new
            else:
                del uses[branch]


# --- in words ----------------------------------------------------------------------------------------------------
def skill_name(key, branch):
    return SKILLS[key][0][BRANCHES.index(branch)]


def effect(key, level):
    return SKILLS[key][1].format(SKILLS[key][2] * level) if level else "No extra training"


def in_short(d):
    """A sentence or two on what it's like."""
    best = sorted((k for k in SKILLS if d["skills"][k] >= 3), key=lambda k: -d["skills"][k])[:3]
    names = [skill_name(k, d["branch"]) for k in best]
    names = [n[0].lower() + n[1:] for n in names]
    out = [f"Trained hardest in {', '.join(names[:-1]) + ' and ' if len(names) > 1 else ''}{names[-1]}." if names else "Trained a little in everything." if spent(d) else "No special training yet."]
    say = {"Surprise attack": "strikes by surprise", "All-out attack": "attacks with everything", "Softening up first": "shells and bombs before it moves", "Stand and wait": "waits for the enemy to come", "Get in close": "gets in close", "Keep your distance": "keeps its distance",
           "The biggest": "goes for the biggest first", "The weakest": "picks off the weakest first", "The most dangerous": "goes for the most dangerous first", "At half strength": "pulls back at half strength", "Never": "never pulls back"}
    bits = [say[d[k]] for k in KEYS if d[k] != SAME]
    if d["arm"] != ALIKE:
        bits.insert(0, f"is built around its {d['arm'] if d['arm'].startswith('U-') or 'Strider' in d['arm'] else d['arm'].lower()}")
    if bits:
        out.append(f"It {', '.join(bits[:-1]) + ' and ' if len(bits) > 1 else ''}{bits[-1]}.")
    return " ".join(out)


# --- in battle ---------------------------------------------------------------------------------------------------
def branch_of(g):
    """Which doctrine a group in a battle listens to. Planes from a ship belong to the navy."""
    if g.home or g.p.where in ("sea", "under") or g.p.kind == "Coastal fort":
        return "Sea"
    return "Air" if g.p.where == "air" else "Land"


def arm_of(g):
    if g.home and g.home.p.kind == "Warship" or g.p.kind == "Warship" and sum(n for _, n in g.p.air) >= 8:
        return "Carrier"
    if g.p.kind == "Aircraft":
        return "Bomber" if any(w.how in ("bombs", "torpedo", "missile", "area") for w in g.p.weapons) else "Fighter"
    return g.p.kind


def order(groups, orders):
    """Gives each group on a side its doctrine. orders is None, "own" for each nation's own, or one doctrine."""
    for g in groups:
        b = branch_of(g)
        g.doc = of((g.home or g).p.d["nation"], b) if orders == "own" else orders if orders and orders["branch"] == b else None
    for g in groups:
        if g.doc:
            train(g, len({arm_of(x) for x in groups}) - 1)


def train(g, others):
    """Changes what a group can do. Its profile was made for this battle, so nothing else notices."""
    d, p = g.doc, g.p
    up = lambda k: SKILLS[k][2] * d["skills"][k]
    hit, fire = (1 + up("aim")) * (1 + up("team") * min(3, others)), (1 + up("load")) * (1 + up("nerve"))
    p.owl = d["skills"]["dark"]
    p.life *= 1 + up("aid")
    p.dodge *= 1 - up("cover")
    p.speed *= 1 + up("move")
    if d["arm"] != ALIKE:
        mine = arm_of(g) in ARMS[d["branch"]][d["arm"]]
        hit *= 1.1 if mine else 0.95
        p.life *= 1.06 if mine else 1
    if d["start"] == "Surprise attack":
        hit *= 0.94
        g.sly = True
    elif d["start"] == "All-out attack":
        fire *= 1.1
        p.dodge *= 1.1
    elif d["start"] == "Stand and wait":
        p.dodge *= 0.85
        p.speed *= 0.4
    if d["range"] == "Keep your distance":
        p.dodge *= 0.93
    p.skill *= hit
    for w in p.weapons:
        w.rate *= fire
        if d["start"] == "Softening up first":
            w.dmg *= 1.15 if w.how in ("naval", "shells", "area", "bombs") else 0.92
        if d["range"] == "Get in close":
            w.dmg *= 1.08
    g.quit = {SAME: 0.25, "At half strength": 0.5, "Never": 0.0}[d["quit"]]
    g.quit = max(0.0, g.quit - 0.03 * d["skills"]["nerve"])


def favour(g, foes, threat):
    """How much more a group likes to shoot at each enemy: {id: times}."""
    how = g.doc["target"] if g.doc else SAME
    if how == SAME or len(foes) < 2:
        return {}
    size = {id(f): max(1e-6, threat(f) if how == "The most dangerous" else f.p.life) for f in foes}
    top = max(size.values())
    return {i: (v / top) ** (-0.6 if how == "The weakest" else 0.6) for i, v in size.items()}


def notes(nation, units):
    """Whether a force suits the doctrines of its nation: [text]. units are [(design, how many)]."""
    import fight
    groups, out = fight.muster([(d, n) for d, n in units if d["kind"] in fight.FIGHTERS], 0), []
    for b in BRANCHES:
        d, mine = of(nation, b), [g for g in groups if branch_of(g) == b]
        if d and mine and d["arm"] != ALIKE and not any(arm_of(g) in ARMS[b][d["arm"]] for g in mine):
            arm = d["arm"] if d["arm"].startswith("U-") or "Strider" in d["arm"] else d["arm"].lower()
            out.append(f"{nation}'s {SERVICE[b][0].lower()} doctrine, {d['name']}, is built around {arm}, and there are none here.")
    return out


# --- trying it out -----------------------------------------------------------------------------------------------
USUAL = {  # what each sort of doctrine is tried with, and against: [(kind, design, how many)]
    ("Land", ALIKE): ([("Tank", "Medium tank", 8), ("Small arm", "Service rifle", 100), ("Artillery", "Field gun", 5)],), ("Land", "Infantry"): ([("Small arm", "Service rifle", 150), ("Small arm", "Heavy machine gun", 8)],),
    ("Land", "Tanks"): ([("Tank", "Medium tank", 12), ("Small arm", "Service rifle", 60)],), ("Land", "Walkers and Striders"): ([("Strider", "Line strider", 2), ("Walker", "Spider tank", 5)],),
    ("Land", "Guns and rockets"): ([("Artillery", "Field gun", 12), ("Small arm", "Service rifle", 60)],), ("Land", "Troop carriers"): ([("Troop carrier", "Half-track troop carrier", 10), ("Small arm", "Service rifle", 80)],),
    ("Land", "Forts"): ([("Fort", "Bunker", 2)], [("Tank", "Medium tank", 12)]),
    ("Sea", ALIKE): ([("Warship", "Heavy cruiser", 1), ("Warship", "Destroyer", 4)],), ("Sea", "Warships"): ([("Warship", "Battleship", 2), ("Warship", "Destroyer", 3)],),
    ("Sea", "Aircraft carriers"): ([("Warship", "Aircraft carrier", 1), ("Warship", "Destroyer", 3)],), ("Sea", "U-boats"): ([("U-boat", "Attack U-boat", 2)], [("Warship", "Submarine hunter", 5)]),
    ("Sea", "Small boats"): ([("Small boat", "Motor torpedo boat", 16)], [("Warship", "Destroyer", 2)]), ("Sea", "Coastal forts"): ([("Coastal fort", "Heavy fortress battery", 3)], [("Warship", "Battleship", 3)]),
    ("Air", ALIKE): ([("Aircraft", "Fighter", 8), ("Aircraft", "Dive bomber", 4)],), ("Air", "Fighters"): ([("Aircraft", "Fighter", 12)],), ("Air", "Bombers"): ([("Aircraft", "Dive bomber", 8), ("Aircraft", "Fighter", 4)], [("Tank", "Medium tank", 6), ("Aircraft", "Fighter", 7)]),
    ("Air", "Airships"): ([("Airship", "Zeppelin bomber", 2)], [("Aircraft", "Fighter", 2)]), ("Air", "Helicopters"): ([("Helicopter", "Armed helicopter", 6)], [("Tank", "Medium tank", 5)]),
}


def trial(d, sky="Clear day", force=None):
    """Two battles to compare, with and without the doctrine: (without, with, what fights what)."""
    import fight
    from kinds import KINDS
    nation = next(iter(NATIONS))
    if force:
        sides = [[(x, n) for x, n in force["units"] if x["kind"] in fight.FIGHTERS]] * 2
    else:
        sides = [[(dict(KINDS[k].PRESETS[name], name=name, nation=nation), n) for k, name, n in side] for side in USUAL[d["branch"], d["arm"]]]
        sides = sides * 2 if len(sides) == 1 else sides
    say = lambda side: ", ".join(f"{n:,} × {x['name']}" for x, n in side[:4]) + (" and more" if len(side) > 4 else "")
    text = f"{say(sides[0])}, against {'the same' if sides[0] == sides[1] else say(sides[1])}"
    return fight.Fight(*sides, sky), fight.Fight(*sides, sky, orders=(d, None)), text


# --- sharing -----------------------------------------------------------------------------------------------------
def card(d, nation):
    """The doctrine as a PNG, with the doctrine itself hidden inside."""
    W, pad, half = 1200, 32, 600
    words = raster.wrap(d["words"], W - 2 * pad - 40, 24, "serif") if d["words"] else []
    short = raster.wrap(in_short(d), W - 2 * pad, 23)
    rows = [(PLAN[k][0], d[k], raster.wrap(PLAN[k][1][d[k]], half - pad - 40, 18)) for k in KEYS]
    left = 48 + 58 * len(SKILLS)
    right = 48 + sum(62 + 24 * len(t) for _, _, t in rows) + 62
    top = 132 + 32 * len(words) + (24 if words else 0)
    H = top + max(left, right) + 20 + 31 * len(short) + 62
    p = raster.Picture(W, H, share.SHEET)
    flags = corner_flag({"nation": nation, "kind": SERVICE[d["branch"]][1]}, W, 150)
    b = bounds(flags)
    fit = min(1, 92 / (b[3] - b[1]))
    wide = (b[2] - b[0]) * fit
    p.text(pad, 66, raster.shorten(d["name"], W - 2 * pad - wide - 24, 50, "serif"), 50, share.INK, "serif")
    p.text(pad, 102, f"{SERVICE[d['branch']][0]} doctrine, {nation}", 26, share.SOFT)
    p.shapes(flags, W - pad - b[2] * fit, 14 + b[3] * fit, fit, 1)
    p.rect(0, 118, W, 120, share.LINE)
    for i, t in enumerate(words):
        p.text(pad + 20, 156 + 32 * i, t, 24, share.SOFT, "serif")
    y = top + 30
    p.text(pad, y, "Training", 26, share.INK, "bold")
    for k in SKILLS:
        y += 58
        n = d["skills"][k]
        p.text(pad, y - 14, skill_name(k, d["branch"]), 22, share.INK if n else share.SOFT, "bold" if n else "sans")
        p.text(pad, y + 10, raster.shorten(effect(k, n), half - 2 * pad, 17), 17, share.SOFT)
        for i in range(TOP):
            p.rect(half - 190 + 32 * i, y - 30, half - 164 + 32 * i, y - 14, "#1F4E79" if i < n else share.CELL)
    y = top + 30
    p.text(half + 20, y, "How they fight", 26, share.INK, "bold")
    for q, a, text in [("What is it built around?", d["arm"], [])] + rows:
        y += 34
        p.text(half + 20, y, q, 18, share.SOFT)
        y += 26
        p.text(half + 20, y, a, 22, share.INK, "bold")
        for t in text:
            y += 24
            p.text(half + 20, y, t, 18, share.SOFT)
    y = top + max(left, right) + 34
    for t in short:
        p.text(pad, y, t, 23, share.INK)
        y += 31
    p.rect(0, H - 44, W, H, "#35444F")
    p.text(pad, H - 15, "Ship Maker doctrine. Download it, then press Open in Ship Maker to use it.", 19, "#F3E6C8")
    share.hide(p, dict(d, nation=nation))
    return p.png()
