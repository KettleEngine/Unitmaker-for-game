"""The section builder for anything that flies, falls or swims to a target: shells, bombs, torpedoes, missiles and rockets.

Each one is a row of sections from tail to nose. You pick a section, choose what goes in it, and set it up. This file only has the facts;
builder_menu.py draws them.
"""
import math
from types import SimpleNamespace

import munitions as mu
import rockets as ro
import small_arms as arms

YELLOW, RED, BLUE, GREEN, PURPLE, STEEL, BRASS, ORANGE = "#E3C93C", "#C8402F", "#3F8FC4", "#57A05A", "#8B5E9B", "#8C9196", "#C49A3A", "#D9852F"
SPEED_STATS = ("swift", "agile")


def part(name, colour, options=(), rows=(), about="", tune=False):
    """options: (label, what it's good for, {setting: value}). The first whose settings all match is the one fitted.
    rows: the controls shown for it, or a function of the design that gives them."""
    return SimpleNamespace(name=name, colour=colour, options=list(options), rows=rows, about=about, tune=tune)


def each(key, notes, **also):
    """One option for each choice of a setting."""
    return [(label, note, {key: label, **also}) for label, note in notes.items()]


def fitted(section, d):
    """The number of the option that's fitted, or None."""
    return next((i for i, (_, _, want) in enumerate(section.options) if all(d[k] == v for k, v in want.items())), None)


def rows(section, d):
    return section.rows(d) if callable(section.rows) else section.rows


def joint(d, a, b, lo, hi, step, rate=1.0, least=1, key_range=None):
    """Settings that move room from b to a while their total stays the same. rate: how much of b one step of a is worth."""
    whole, out = d[a] * rate + d[b], []
    x = lo
    while x <= hi:
        other = whole - x * rate
        if other >= least and (not key_range or other <= key_range):
            out.append({a: x, b: other})
        x += step
    return out


def spread(key, lo, hi, step):
    return [{key: mu.tidy(lo + step * i, lo, hi, step)} for i in range(int(round((hi - lo) / step)) + 1)]


def share(sizes):
    """Turns sizes into [(start, end)] along the body, from 0 at the tail to 1 at the nose."""
    whole, at, out = sum(sizes), 0.0, []
    for s in sizes:
        out.append((at, at + s / whole))
        at += s / whole
    return out


# --- shells --------------------------------------------------------------------------------------------------------
SHELL = [
    part("Charge", BRASS, [("Weak charge", "Easy on the barrel, but slow", {"charge": 80}), ("Normal charge", "What most guns use", {"charge": 100}), ("Strong charge", "Faster and further, but it wears the barrel", {"charge": 115})], ["charge"], "The powder that fires the shell out of the gun."),
    part("Tail", YELLOW, [("Flat tail", "Simple, with the most room inside", {"tail": False, "push": "None"}), ("Tapered tail", "Slips through the air, so it flies further", {"tail": True, "push": "None"}),
                          ("Gas bleeder", "Burns slowly to fill the gap behind it, for more range", {"tail": True, "push": mu.BLEED}), ("Rocket motor", "The most range, with less room for filling", {"tail": False, "push": mu.ROCKET})], ["tracer"], "What the back of the shell does in flight."),
    part("Filling", RED, each("fill", {"High explosive": "Blast, for almost any target", "Armour-piercing": "Thick walls and little filling, for tanks and ships", "Semi armour-piercing": "Gets through thin armour and still has a good blast", "Shrapnel (steel balls)": "Bursts in the air over soldiers",
        "Smoke": "Hides your own side", "Star (lights up the night)": "Burns bright as it comes down", "Fire": "Sets things alight", "Nuclear": "Flattens a town. Needs a 20 cm gun"}), ["share"], "Drag the marker to trade filling for steel."),
    part("Body", STEEL, (), ["cal", "length"], "The steel around the filling. The calibre is only for this picture. It scales to fit any gun."),
    part("Fuse", GREEN, each("fuse", {mu.IMPACT: "Simple and reliable", mu.DELAY: "Goes off after it gets inside", mu.TIMED: "Set by hand before firing, for planes and shrapnel", mu.NEAR: "Radar sets it off as it gets close"}), (), "What sets it off."),
    part("Nose", BLUE, [("Plain nose", "Nothing extra", {"cap": False, "windcap": False}), ("Soft cap", "Helps it bite into hard armour", {"cap": True, "windcap": False}), ("Hollow streamlined tip", "Flies further", {"cap": False, "windcap": True}), ("Soft cap under a streamlined tip", "Both at once", {"cap": True, "windcap": True})],
         ["nose"], "The shape of the front."),
]


def shell_sizes(d):
    f = 0.10 + 0.52 * (d["share"] / 40) ** 0.6
    return share([0.20, 0.10, f, 0.72 - f, 0.08, 0.14])


# --- bombs ---------------------------------------------------------------------------------------------------------
BOMB = [
    part("Tail", STEEL, each("fins", {"Four fins": "Falls fast and fairly straight", "Fins with a ring": "Straighter, a little slower", "Parachute": "Drifts down. Good for flares and low drops", "None (tumbles)": "Cheap, and lands anywhere"}), ["spin"], "What keeps it pointing down."),
    part("Motor", YELLOW, [("No motor", "It just falls", {"boost": False}), ("Rocket motor", "Hits much harder, for thick roofs and decks", {"boost": True})], (), "A push on the way down."),
    part("Filling", RED, each("fill", dict(zip(mu.BOMB_FILLS, ("Blast and splinters, for anything", "All blast, for buildings", "Goes deep before it goes off, for ships and bunkers", "A wide shower of steel, for soldiers", "Sets things alight", "Many small bombs over a wide area", "Goes off underwater, for U-boats",
        "Hides your own side", "Flattens a city", "Flattens a region", "Lights up the night")))), ["share"], "Drag the marker to trade filling for casing."),
    part("Casing", ORANGE, each("body", {"Teardrop": "Falls fast", "Cylinder": "Easy to make and to pack", "Slim and pointed": "Falls fastest, and goes deepest", "Round (old style)": "Slow and short"}), ["weight", "slim"], "Its shape, weight and length."),
    part("Guidance", GREEN, each("guide", dict(zip(mu.STEER, ("Aimed only by the aircraft", "Someone in the aircraft steers it all the way", "Finds ships and big metal things by itself", "Steered by what it sees")))), ["height"], "How it finds the target."),
    part("Fuse", PURPLE, each("fuse", dict(zip(mu.BOMB_FUSES, ("Goes off at once, for the widest damage", "Goes off once it's inside or under the ground", "Goes off in the air", "Goes off deep down, for U-boats")))), (), "What sets it off."),
    part("Nose", BLUE, [("Plain nose", "Nothing extra", {"hardnose": False, "scream": False}), ("Hardened nose", "Breaks through more", {"hardnose": True, "scream": False}), ("Siren", "Screams as it falls, to frighten people", {"hardnose": False, "scream": True}), ("Hardened nose and a siren", "Both at once", {"hardnose": True, "scream": True})], (), "The front end."),
]


def bomb_sizes(d):
    f = 0.08 + 0.5 * (d["share"] / 85)
    return share([0.17, 0.10 if d["boost"] else 0.05, f, 0.62 - f, 0.09 if d["guide"] != mu.FREE else 0.05, 0.05, 0.09])


# --- torpedoes -----------------------------------------------------------------------------------------------------
EAR_NOTES = {"Listens for propellers": "Silent, but slow ships are hard to hear", "Pings (active sonar)": "Finds quiet ships, but they hear it coming", "Follows the wake": "Chases the trail a ship leaves. Hard to fool"}
TORP = [
    part("Engine", YELLOW, each("motor", dict(zip(mu.MOTORS, ("Simple, with a short range", "The usual choice: fast and far", "Leaves no trail, but is slower for its weight", "The longest range by far, and dangerous to carry")))), ["speed"], "Turns the propellers. Pull the dot towards what matters most.", tune=True),
    part("Fuel", ORANGE, (), ["length", "dia"], "Whatever room is left goes to fuel. A longer or wider torpedo holds more. Drag the marker to trade fuel for warhead."),
    part("Steering", GREEN, each("pattern", {"Straight": "Runs where you aim it", "Zigzag": "Crosses a convoy's path several times", "Circles (for convoys)": "Runs out, then circles among the ships"}), lambda d: ["gyro", "depth"] + ["lost"] * d["listen"], "How it runs through the water."),
    part("Extra part", PURPLE, [("Nothing", "More room for fuel", {"aux": "None", "cutter": False}), ("Net cutter", "Cuts through harbour nets", {"aux": "None", "cutter": True})] + [(n.split(" (")[0], n.split(" (")[1][:-1].capitalize(), {"aux": n, "cutter": False}) for n in list(mu.TORP_AUX)[1:]], ["airdrop"], "One spare place for something useful."),
    part("Warhead", RED, each("fuse", {"When it hits": "Blows a hole in the side", "Magnetic (under the keel)": "Breaks the ship's back, when it works"}), ["warhead"], "How big it is, and what sets it off."),
    part("2nd seeker", "#6FB3D9", [("None", "Cheaper, with more room for fuel", {"seek2": "None"})] + each("seek2", EAR_NOTES, listen=True), lambda d: ["both"] * (d["listen"] and d["seek2"] != "None"), "Another way to find the target, if the first one is fooled."),
    part("Seeker", BLUE, [("None", "Runs on its set path", {"listen": False})] + each("seek", EAR_NOTES, listen=True), (), "Lets it steer itself to a ship."),
]


def torp_sizes(d):
    p = mu.torp_calc(d)["parts"]
    fuel, head = max(p["Fuel"], 0) / 950, d["warhead"] / 1650
    left = 0.62 / max(1e-6, fuel + head)
    return share([0.14, 0.03 + fuel * left, 0.05, 0.05 if d["aux"] != "None" or d["cutter"] else 0.03, 0.03 + head * left, 0.07 if d["listen"] and d["seek2"] != "None" else 0.03, 0.08 if d["listen"] else 0.04])


# --- missiles ------------------------------------------------------------------------------------------------------
EYES = {"Radar": "Works in any weather, at any range", "Radar, lit up by the launcher": "Cheap, but the launcher must keep its radar on the target", "Heat": "Best against planes, up to 25 km", "Enemy radar signals": "Silent. Follows the enemy's own radar home", "Television camera": "Hard to fool, but blind at night. Up to 40 km"}
MISSILE = [
    part("Boosters", ORANGE, [("No boosters", "Lighter and cheaper", {"boosters": 0}), ("One booster", "A strong shove off the launcher", {"boosters": 1}), ("Two boosters", "A stronger one", {"boosters": 2}), ("Four boosters", "The strongest", {"boosters": 4})], ["boosters", "start"], "Extra rockets that fall away after launch."),
    part("Engine", YELLOW, [("Solid fuel", "Ready at once", {"liquid": False}), ("Liquid fuel", "Much lighter for its size, but slow to prepare", {"liquid": True})], ["stages", "wings"], "Pull the dot towards what matters most.", tune=True),
    part("Fuel", "#F0DE7A", (), ["burn", "long", "dia"], "More fuel means more range. Drag the marker to trade fuel for warhead."),
    part("Extra part", PURPLE, each("aux", {"None": "More weight left for everything else", "Hardened skin": "Keeps flying after a few hits", "Radar-soaking paint": "Seen later by enemy radar", "Jammer": "Blinds the guns aiming at it", "Decoys": "Draws fire away. Heavy and dear", "Cold gas jets": "Turns harder as it arrives", "Quick-start electronics": "Ready three times sooner, but some are duds"}), (), "One spare place for something useful."),
    part("Warhead", RED, each("fill", {"High explosive": "For ships and buildings", "Splinters": "For planes", "Nuclear": "Needs 45 cm of width and 200 kg", "Hydrogen": "Needs 45 cm of width and 600 kg"}), ["warhead", "prox"], "What it does when it arrives."),
    part("Avionics", GREEN, each("guide", {"Set before launch": "Cheap. Only for places that don't move", "Steered by radio": "Someone steers it all the way", "Rides a radar beam": "Follows the launcher's radar", ro.HOMES: "Uses the seekers in the nose", "Computer and gyroscopes": "The best for cities far away"}),
         lambda d: ["target", "route", "dodge"] + ["lost"] * (d["guide"] == ro.HOMES), "Its brain: how it steers, and the path it takes."),
    part("2nd seeker", "#6FB3D9", [("None", "Cheaper and lighter", {"seek2": "None"})] + each("seek2", EYES, guide=ro.HOMES), lambda d: ["both"] * (d["guide"] == ro.HOMES and d["seek2"] != "None"), "Two different seekers are much harder to fool than one."),
    part("Seeker", BLUE, [("None", "Steered some other way", {"guide": "Rides a radar beam"})] + each("seek", EYES, guide=ro.HOMES), (), "What it uses to find the target by itself."),
]
MISSILE[-1].none = lambda d: d["guide"] != ro.HOMES


def missile_sizes(d):
    kg = ro.missile_calc(d)["kg"]
    fuel, head = kg * d["burn"] / 100 / (1000 if d["liquid"] else 1700), d["warhead"] / 1900
    left = 0.56 / (fuel + head)
    homes = d["guide"] == ro.HOMES
    return share([0.09 if d["boosters"] else 0.04, 0.10, 0.03 + fuel * left, 0.06 if d["aux"] != "None" else 0.03, 0.04 + head * left, 0.07, 0.06 if homes and d["seek2"] != "None" else 0.03, 0.08 if homes else 0.04])


def missile_moves(d):
    kg = ro.missile_calc(d)["kg"]
    return [{"burn": m["burn"], "warhead": mu.tidy(m["warhead"], 2, 5000, 1)} for m in joint(d, "burn", "warhead", 20, 92, 1, kg / 100, 2, 5000)]


# --- rockets -------------------------------------------------------------------------------------------------------
ROCKET = [
    part("Tail", STEEL, each("steady", {"Fins": "Simple, but the wind pushes it about", "Spin": "Lands closer together"}), (), "What keeps it straight."),
    part("Motor", YELLOW, (), ["motor", "long", "cal"], "More fuel means more range. Pull the dot towards what matters most, and drag the marker to trade fuel for explosive.", tune=True),
    part("Warhead", RED, each("fill", {"High explosive": "Blast, for almost anything", "Splinters": "For soldiers in the open", "Fire": "Sets things alight", "Smoke": "Hides your own side", "Nuclear": "Needs to be at least 28 cm wide"}), ["share"], "What it carries."),
    part("Fuse", GREEN, each("pop", {"When it hits": "Simple and cheap", "Just after it hits (inside)": "For dug-in targets", "Above the ground (timed)": "Spreads further over soldiers"}), (), "What sets it off."),
]


def rocket_sizes(d):
    a, b = d["motor"] / 105, d["share"] / 105
    left = 0.66 / (a + b)
    return share([0.12, 0.05 + a * left, 0.05 + b * left, 0.10])


# --- what one soldier carries ----------------------------------------------------------------------------------------
GRENADE = [
    part("Body", STEEL, each("shape", {"Stick": "The handle helps you throw it further", "Egg": "Fits a pocket", "Disc": "Flies flat and far", "Rifle grenade": "Fired from a rifle, for five times the range", "Bundle": "Several tied together. Heavy, for tanks"}), ["weight", "number"], "Its shape and weight."),
    part("Extra part", PURPLE, [("Nothing", "Plain", {"grip": False, "sticky": False, "wire": False}), ("Ridged grip", "Easier to throw", {"grip": True, "sticky": False, "wire": False}), ("Sticky coating", "Clings to tanks", {"grip": False, "sticky": True, "wire": False}), ("Tripwire kit", "Makes it a trap as well", {"grip": False, "sticky": False, "wire": True})], ["grip", "sticky", "wire"], "Fit one, or tick more than one."),
    part("Casing", ORANGE, (), ["share"], "Steel around the filling. Splinter grenades need plenty. Drag the marker to trade it for filling."),
    part("Filling", RED, each("fill", {"Blast": "For rooms and trenches", "Splinters": "For soldiers in the open", "Anti-tank": "Punches through thin armour", "Smoke": "Hides your own side", "Flare": "Lights up the night", "Fire": "Sets things alight"}), (), "What it does."),
    part("Fuse", GREEN, [("Timed", "Goes off a few seconds after you throw it", {"impact": False}), ("When it hits", "Can't be thrown back, but don't drop it", {"impact": True})], lambda d: [] if d["impact"] else ["fuse"], "What sets it off."),
]


def grenade_sizes(d):
    f = 0.06 + 0.4 * d["share"] / 75
    return share([0.28, 0.08, 0.52 - f, f, 0.12])


AT = [
    part("Motor", YELLOW, (), ["rounds"], "Its push depends on the launcher. Set that up in the Weapon tab."),
    part("Cone", ORANGE, each("cone", {"Steel": "Cheap", "Copper": "Burns through half as much armour again"}), (), "The metal that turns into a jet and burns through armour."),
    part("Warhead", RED, (), ["head"], "A wider warhead burns deeper."),
]

RANGE, BLAST, ARMOUR = ("Range", lambda d, r: r["reach"]), ("Blast", lambda d, r: r["blast"]), ("Armour beaten", lambda d, r: r["pen"] if r["pen"] >= 2 else 0)
HITS = ("Hits", lambda d, r: r["chance"])
# for each kind: its sections from tail to nose, how long each one is, the tabs this replaces, and what to compare. marker: (the section on its left, the settings it can take)
KINDS = {
    "Shell": SimpleNamespace(parts=SHELL, sizes=shell_sizes, tabs=("Design", "Fuse", "Tech"), marker=(2, lambda d: spread("share", 1, 40, 1)), stats=[("Range", lambda d, r: r["far"]), ARMOUR, BLAST], first=2),
    "Bomb": SimpleNamespace(parts=BOMB, sizes=bomb_sizes, tabs=("Design", "Drop", "Tech"), marker=(2, lambda d: spread("share", 5, 85, 1)), stats=[("Miss", lambda d, r: r["miss"]), ARMOUR, BLAST], first=2),
    "Torpedo": SimpleNamespace(parts=TORP, sizes=torp_sizes, tabs=("Design", "Aiming", "Tech", "Seeker"), marker=(1, lambda d: spread("warhead", 20, 1500, 10)), stats=[RANGE, HITS, ("Ship it sinks", lambda d, r: r["sinks"])], first=0),
    "Missile": SimpleNamespace(parts=MISSILE, sizes=missile_sizes, tabs=("Missile", "Warhead", "Seeker"), marker=(2, missile_moves), stats=[RANGE, HITS, BLAST], first=4),
    "Rocket launcher": SimpleNamespace(parts=ROCKET, sizes=rocket_sizes, tabs=("Rocket",), marker=(1, lambda d: joint(d, "motor", "share", 5, 55, 1, 1, 3, 50)), stats=[RANGE, BLAST, ("Miss", lambda d, r: r["error"])], first=2),
    "Anti-tank launcher": SimpleNamespace(parts=AT, sizes=lambda d: share([0.5, 0.15, 0.35]), tabs=("Round",), marker=None, stats=[("Range", lambda d, r: r["reach"]), ARMOUR, HITS], first=2),
    "Grenade": SimpleNamespace(parts=GRENADE, sizes=grenade_sizes, tabs=("Design", "Fuse", "Tech"), marker=(2, lambda d: spread("share", 5, 75, 1)), stats=[("Throw", lambda d, r: r["throw"]), ("Area covered", lambda d, r: r["radius"]), ARMOUR], first=3),
}


def current(kind, i, d):
    s = KINDS[kind].parts[i]
    return 0 if getattr(s, "none", None) and s.none(d) else next((j for j, (_, _, want) in enumerate(s.options) if all(d[k] == v for k, v in want.items()) and not (j == 0 and hasattr(s, "none"))), None)


def name_of(kind, i, d):
    """What's in a section, for the label under it."""
    s, j = KINDS[kind].parts[i], current(kind, i, d)
    return s.options[j][0].split(" (")[0] if j is not None else ""


def drag(d, x):
    """The settings that put the marker closest to x (0 at the tail, 1 at the nose)."""
    b = KINDS[d["kind"]]
    at, moves = b.marker
    return min(moves(d), key=lambda m: abs(b.sizes({**d, **m})[at][1] - x), default={})


def change(d, r, new, rate):
    """What picking an option would change, in a few words. rate gives a design's results."""
    e = {**d, **new}
    if all(d[k] == v for k, v in new.items()):
        return ""
    q, out = rate(e), []
    for name, get in KINDS[d["kind"]].stats + [("Work", lambda d, r: r["work"])]:
        a, b = get(d, r), get(e, q)
        if name == "Armour beaten" and min(a, b) < 12:  # too little to give as a percentage
            if round(a) != round(b):
                out.append(f"Armour beaten {b:,.0f} mm" if b else "beats no armour")
        elif a > 1e-9 and abs(b / a - 1) >= 0.01:
            out.append(f"{name} {'+' if b > a else '−'}{abs(b / a - 1) * 100:,.0f}%" if b / a < 11 else f"{name} ×{b / a:,.0f}")
    if q["bad"] and not r["bad"]:
        out.append("won't work yet")
    return ", ".join(out)


def outline(kind, d, t):
    """Half the width of the body at t, where 1 is the widest."""
    if kind == "Torpedo":
        return min(1, 0.3 + t / 0.16 * 0.7) * math.sqrt(max(0, 1 - max(0, (t - 0.95) / 0.05) ** 2))
    if kind == "Grenade":
        return (0.34 if t < 0.28 else 1) if d["shape"] in ("Stick", "Bundle", "Rifle grenade") else math.sqrt(max(0.05, 1 - (2 * t - 1) ** 4))
    if kind == "Anti-tank launcher":
        return 0.5 if t < 0.5 else 1 - max(0, (t - 0.72) / 0.28) ** 1.6
    if kind == "Bomb":
        nose, tail = (0.36, 0.30) if d["body"] in ("Teardrop", "Slim and pointed") else (0.5, 0.5) if d["body"].startswith("Round") else (0.14, 0.10)
        return (0.35 + 0.65 * math.sin(min(1, t / tail) * math.pi / 2)) * math.sqrt(max(0, 1 - max(0, (t - 1 + nose) / nose) ** 2))
    if kind == "Shell" and t < 0.2:
        return 1.08
    nose = {"Shell": 0.26 + 0.14 * d.get("nose", 0) / 100, "Missile": 0.17}.get(kind, 0.24)
    return (0.84 if kind == "Shell" and d["tail"] and 0.1645 > t - 0.1667 > 0 and t < 0.25 else 1) * math.sqrt(max(0, 1 - max(0, (t - 1 + nose) / nose) ** 2))
