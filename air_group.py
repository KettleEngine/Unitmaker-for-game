"""The planes a ship carries: squadrons, hangars, flight deck, bombs, torpedoes and fuel. Game-style estimates."""
import math
from types import SimpleNamespace

import aircraft
import industry
import munitions as ammo
from ship_draw import line, oval, poly, rect

STD = ammo.STD_PLANE
COLOURS = ["#C9B06A", "#7F96A8", "#B06A4B", "#6E9A62", "#9A7BAF", "#4F9C9C", "#D08FA0", "#8A8A7A"]
MOST = len(COLOURS)  # different air wings on one ship
ALIKE = 20  # and how many of each
SLOTS, WINGS = range(1, MOST + 1), "Air wings"
HANGARS = {"Open sides (roomy, lets fumes out)": (0.82, -0.010), "Closed": (0.74, 0.0), "Armoured box (small but tough)": (0.66, 0.035)}  # share of the width you can use, extra tonnes per square metre of hull
OPEN, CLOSED, BOX = HANGARS
PLACES = ["In the middle of the deck", "On the edge of the deck"]
TANKS = {"Ordinary tanks": 1.05, "Tanks with water around them": 1.35, "Armoured tanks": 1.6}  # weight with the fuel in
ARMING = ["Up on the flight deck", "Down in the hangar (faster, riskier)"]
DEFAULT = dict({f"plane{i}": STD for i in SLOTS}, **{f"n{i}": 0 for i in SLOTS}, **{f"w{i}": 1 for i in SLOTS}, spares=0,
    hangtype=CLOSED, hangars=1, hangh=5.2, hangarm=0, lifts=2, liftsize=14, liftplace=PLACES[0], curtains=True, workshop=True,
    deckpark=20, wires=6, barrier=True, cats=0,
    airbomb=ammo.STD_BOMB, nbomb=0, airbomb2=ammo.NONE, nbomb2=0, airtorp=ammo.STD_TORP, ntorp=0, mgammo=0, avgas=0, avstore=list(TANKS)[1], amag=0, weaplifts=2, arming=ARMING[0])
TABS = {  # shown when you press the Aircraft button on a ship
    WINGS: [row for i in SLOTS for row in ((f"plane{i}", f"Aircraft in air wing {i}", ammo.PLANES), (f"n{i}", "Planes in each", 0, 60, 1, ""), (f"w{i}", "Wings like this", 1, ALIKE, 1, ""))] + [("spares", "Spare planes, kept in pieces", 0, 30, 1, "")],
    "Hangar": [("hangtype", "Hangar", list(HANGARS)), ("hangars", "Hangar decks", 1, 3, 1, ""), ("hangh", "Height of each hangar", 3.5, 9, 0.1, "m"), ("hangarm", "Hangar armour", 0, 120, 5, "mm"), ("lifts", "Aircraft lifts", 1, 4, 1, ""), ("liftsize", "Lift size", 6, 26, 0.5, "m"),
               ("liftplace", "Where the lifts are", PLACES), ("curtains", "Fire curtains and sprinklers"), ("workshop", "Repair workshop")],
    "Flight deck": [("flightdeck", "Flight deck (makes her a carrier)"), ("deckpark", "Share of the deck used for parking", 0, 60, 1, "%"), ("wires", "Wires that catch landing planes", 0, 16, 1, ""), ("barrier", "Crash barrier (protects parked planes)"), ("cats", "Launch catapults", 0, 4, 1, ""), ("catapult", "Steam catapult and angled deck (for jets)")],
    "Bombs": [("airbomb", "Bomb", ammo.BOMBS), ("nbomb", "How many", 0, 5000, 10, ""), ("airbomb2", "Second type of bomb", ammo.BOMBS2), ("nbomb2", "How many", 0, 5000, 10, ""), ("airtorp", "Torpedo", ammo.TORPS), ("ntorp", "How many", 0, 300, 1, ""), ("mgammo", "Ammunition for the planes' guns", 0, 200, 1, "t")],
    "Fuel and stores": [("avgas", "Fuel for the planes", 0, 8000, 10, "t"), ("avstore", "How it's stored", list(TANKS)), ("amag", "Armour around the bomb store", 0, 200, 5, "mm"), ("weaplifts", "Bomb lifts", 1, 8, 1, ""), ("arming", "Where planes are armed", ARMING)],
}


def update(raw):
    """Designs saved before the Aircraft menu only had a number of planes. Gives them matching squadrons and stores."""
    n = raw.get("planes")
    if raw.get("kind") != "Warship" or "n1" in raw or not isinstance(n, (int, float)) or isinstance(n, bool) or not 0 < n <= 200:
        return raw
    n, raw = int(n), dict(raw)
    raw.update(n1=min(60, n), n2=min(60, max(0, n - 60)), n3=max(0, n - 120))
    if raw.get("flightdeck") is True:
        raw.update(avgas=3 * n, nbomb=10 * n, ntorp=n)
    return raw


def squads(d):
    """What's known about each squadron that has any planes."""
    out = []
    for i in SLOTS:
        n, name = d[f"n{i}"], d[f"plane{i}"]
        if not n:
            continue
        a = ammo.LIBRARY["Aircraft"].get(name)
        many = d[f"w{i}"]
        s = SimpleNamespace(n=n * many, each=n, many=many, name=name, slot=i, colour=COLOURS[i - 1], design=a, ok=True, long=8.0, span=10.0, wide=3.2, chord=1.6, tall=3.6, tonnes=2.5, bombs=230.0, torp=True, guns=2, fuel=200.0, stall=24.0, pull=3.2, jet=False, swept=False, engines=1,
                            wings=2, hook=True, floats=False, worth=1.0, cost=66 / 1.6, work=industry.line("fighter").work, reach=450, kind="Standard aircraft")
        if a:
            r = aircraft.calc(a)
            jet = a["power"].startswith("Turbojet")
            hp = a["hp"] * a["engines"] * (2 if a["m_engine"] else 1)
            v = r["stall"] / 3.6 * 1.1
            push = hp * 746 * 0.72 / 150 * (1.35 if a["power"].endswith("afterburner") else 1) if jet else hp * 746 * 0.6 / max(20, v)
            wings = aircraft.WINGS.index(a["wings"]) + 1
            s.__dict__.update(ok=r["ok"], long=a["length"], span=a["span"], wide=min(a["span"], max(2.6 + 0.05 * a["length"], a["span"] * 0.38)) if a["hook"] else a["span"], chord=a["chord"], tall=1.5 + 0.2 * a["length"] + 0.6 * (wings > 1), tonnes=r["total"] / 1000,
                bombs=float(a["bombs"]), torp=a["torpedo"], guns=a["mgs"] + r["tur"].guns, fuel=a["fuel"] * (1.5 if a["droptanks"] else 1), stall=r["stall"] / 3.6, pull=max(0.3, 9.81 * (push / (r["total"] * 9.81) - 0.05)), jet=jet, swept=a["swept"],
                engines=a["engines"], wings=wings, hook=a["hook"], floats=a["floats"], worth=min(2.6, max(0.4, r["power"] / 45)), cost=r["cost"], work=industry.rate(a, r, ["m_engine", "m_guns", "m_armour"])["cost"], reach=r["reach"], kind=r["type"])
        out.append(s)
    return out


def rooms(d):
    """The places planes can stand: [(name, stretches along the ship, usable width)]."""
    L, B = d["length"], d["beam"]
    share = HANGARS[d["hangtype"]][0]
    a, b = L * 0.14, L * 0.86
    spots = lift_spots(d)
    cuts, at = [], a
    if d["liftplace"] == PLACES[0]:  # nothing can stand on the lifts
        for x in spots:
            cuts.append((at, max(at, x - d["liftsize"] / 2 - 0.3)))
            at = max(at, x + d["liftsize"] / 2 + 0.3)
    cuts.append((at, max(at, b)))
    out = [(f"Hangar {i + 1}" if d["hangars"] > 1 else "Hangar", cuts, B * share) for i in range(d["hangars"])]
    return out + [("Flight deck", [(L * 0.03, L * (0.03 + 0.94 * d["deckpark"] / 100))], B * 0.78)]


def lift_spots(d):
    n = d["lifts"]
    return [d["length"] * (0.26 + 0.50 * (i / (n - 1) if n > 1 else 0.5)) for i in range(n)]


def pack(d, group):
    """Fills the parking on deck, then the hangars, biggest planes first. Returns the places taken and how many didn't fit."""
    todo = [[s, s.n] for s in sorted(group, key=lambda s: (s.tall + 0.2 <= d["hangh"], -s.long * s.wide))]
    placed = []
    *inside, deck = rooms(d)
    for name, stretches, width in [deck, *inside]:
        spots = []
        low = name != "Flight deck"
        for a, b in stretches:
            x = a
            for item in todo:
                s = item[0]
                rows = int((width + 0.4) // (s.wide + 0.4))
                if low and s.tall + 0.2 > d["hangh"]:
                    rows = 0
                while item[1] and rows and x + s.long <= b:
                    k = min(rows, item[1])
                    spots += [(s, x, (j - (rows - 1) / 2) * (s.wide + 0.4)) for j in range(k)]
                    item[1] -= k
                    x += s.long + 0.4
        placed.append((name, spots))
    return placed[1:] + placed[:1], sum(k for _, k in todo)


def room_for(d, s):
    """How many of one kind of plane the ship could hold if she carried nothing else."""
    one = SimpleNamespace(**dict(s.__dict__, n=999))
    return 999 - pack(d, [one])[1]


def used(d):
    """The numbers of the air wings that have planes."""
    return [i for i in SLOTS if d[f"n{i}"]]


def count(d):
    """All the planes in her air wings."""
    return sum(d[f"n{i}"] * d[f"w{i}"] for i in used(d))


def spare_room(d):
    """About how many more planes would fit, if every wing grew alike."""
    return count({**d, **fitted(d, lambda e: True)}) - count(d)


def choices(d, D, slot):
    """Every aircraft, with why it couldn't fly from this ship, or nothing if it could."""
    out, clear = [], {f"n{i}": 0 for i in SLOTS}
    for name in ammo.PLANES:
        a = calc(dict(d, **{**clear, f"n{slot}": 1, f"w{slot}": 1, f"plane{slot}": name, "airbomb": ammo.STD_BOMB, "airbomb2": ammo.NONE, "nbomb": 0, "nbomb2": 0, "ntorp": 0, "avgas": 0, "mgammo": 0}), D)
        s, why = a.squads[0], ""
        if d["flightdeck"]:
            mine = [b for b in a.bad if s.name in b or b.startswith(("With no wires", "No room for"))]
            why = mine[0].split(". ")[0].rstrip(".") + "." if mine else ""
            why = why.replace(f"The {s.name} ", "It ").replace(f"the {s.name} ", "it ").replace(f"The plane “{s.name}” ", "It ")
            if why.startswith("No room"):
                why = "It's too big for this ship."
        elif not s.ok:
            why = "It doesn't work yet."
        elif not s.floats and s.design:
            why = "It has no floats, so it can't land again."
        out.append((s, why))
    return out


NEXT = ["Carrier fighter", "Carrier torpedo plane", "Dive bomber", "Carrier monoplane fighter", "Carrier jet fighter"]


def another(d, own=()):
    """The settings that add an air wing, with a kind of plane she doesn't have yet. own: your aircraft to pick from first."""
    i = next(i for i in SLOTS if not d[f"n{i}"])
    have = {d[f"plane{j}"] for j in used(d)}
    new = next((n for n in own if n not in have), own[0]) if own else next((n for n in NEXT if n not in have), NEXT[0]) if d["flightdeck"] else "Torpedo seaplane"
    return {f"plane{i}": new, f"n{i}": 6 if d["flightdeck"] else 1, f"w{i}": 1}


def fitted(d, good, grow=True):
    """The numbers that fill the hangars and deck, or that cut the wings down until they fit, keeping their shares. good says if a design is still sound."""
    slots = used(d)
    now, many = {i: d[f"n{i}"] for i in slots}, {i: d[f"w{i}"] for i in slots}
    whole = count(d)

    def split(total):
        want = {i: total * n / whole for i, n in now.items()}  # planes in each wing of that sort
        out = {i: max(1, int(w)) for i, w in want.items()}
        left = total - sum(out[i] * many[i] for i in slots)
        for i in sorted(slots, key=lambda i: int(want[i]) - want[i]):
            if many[i] <= left and want[i] > out[i]:
                out[i] += 1
                left -= many[i]
        return {f"n{i}": min(60, n) for i, n in out.items()}

    def fits(total):
        e = {**d, **split(total)}
        return pack(e, squads(e))[1] == 0 and good(e)

    least = sum(many.values())
    lo, hi = (whole, 60 * least) if grow else (least, whole)
    if not grow and not fits(lo):
        if least == len(slots):
            return split(whole)
        top = max(slots, key=lambda i: many[i])  # even one plane in each is too many, so carry fewer wings
        fewer = {f"w{top}": many[top] - 1}
        return {**fewer, **fitted({**d, **fewer}, good, grow)}
    while lo < hi:
        mid = (lo + hi + 1) // 2
        lo, hi = (mid, hi) if fits(mid) else (lo, mid - 1)
    return split(lo)


def stores(d, good):
    """Bombs, torpedoes, bullets and fuel for about five full strikes, or as much as she can hold."""
    group = squads(d)
    fish = sum(s.n for s in group if s.torp and s.design)
    loads = [s for s in group if s.bombs and not (s.torp and s.design)]
    new = {"airbomb": d["airbomb"]}
    most = max((s.bombs for s in loads), default=0)
    weigh = lambda name: ammo.bomb_load({"bomb": name}, 1e9)
    if loads and not (weigh(new["airbomb"]).ok and weigh(new["airbomb"]).one <= most):  # too heavy for them, so take the biggest plain one they can lift
        plain = [n for n in ammo.BOMBS if weigh(n).ok and weigh(n).one <= most and ammo.LIBRARY["Bomb"].get(n, {}).get("fill", ammo.BOMB_FILLS[0]) == ammo.BOMB_FILLS[0]]
        new["airbomb"] = max(plain, key=lambda n: weigh(n).one, default=new["airbomb"])
    one = weigh(new["airbomb"]).one
    need = {"nbomb": 5 * sum(s.n * max(1, s.bombs // one) for s in loads), "ntorp": 4 * fish, "mgammo": 12 * sum(s.n * s.guns for s in group) * 8 / 1000, "avgas": 12 * sum(s.n * s.fuel for s in group) / 1000}
    step = {row[0]: row[2:5] for rows in TABS.values() for row in rows if row[0] in need}
    share = 1.0
    while True:
        out = {**new, **{k: ammo.tidy(math.ceil(v * share / step[k][2]) * step[k][2], *step[k]) for k, v in need.items()}}
        if share < 0.1 or good({**d, **out}):
            return out
        share *= 0.85


def listed(d):
    """The air wings in words."""
    return ", ".join((f"{d[f'w{i}']} wings of " if d.get(f"w{i}", 1) > 1 else "") + f"{d[f'n{i}']} × {d[f'plane{i}']}" for i in SLOTS if d.get(f"n{i}"))


def calc(d, D):
    """Everything about the air group. D is the weight of the ship."""
    L, B, deck = d["length"], d["beam"], d["flightdeck"]
    group = squads(d)
    n = sum(s.n for s in group)
    bad, warn = [], []
    planes = sum(s.n * (1 + s.tonnes * 1.6 - 0.5 * (s.design is None) if deck else s.tonnes + 11.5) for s in group)
    mean = sum(s.n * s.tonnes for s in group) / n if n else 2.5
    planes += d["spares"] * mean * 0.55
    # what's in the magazines
    bombs = []
    for key, num in (("airbomb", "nbomb"), ("airbomb2", "nbomb2")):
        if d[num] and d[key] != ammo.NONE:
            b = ammo.bomb_load({"bomb": d[key]}, 1e9)
            bombs.append((b, d[num]))
            if not b.ok:
                bad.append(f"The bomb “{b.name}” doesn't work yet. Open it and fix it, or load another.")
    tp = ammo.torpedo({"torp": d["airtorp"]}, True)
    bomb_t = sum(b.one * k for b, k in bombs) / 1000
    torp_t = d["ntorp"] * tp.kg / 1000
    arms = bomb_t + torp_t + d["mgammo"]
    box = 6 * (arms * 1.8) ** (2 / 3) * d["amag"] * 7.85 / 1000
    fuel_t = d["avgas"] * TANKS[d["avstore"]]
    # the hangar and deck gear
    hull = armour = 0.0
    if deck:
        share, extra = HANGARS[d["hangtype"]]
        hull = L * B * (extra * d["hangars"] + 0.034 * (d["hangars"] - 1) + 0.004 * (d["hangh"] - 5.2) * d["hangars"]) + (d["lifts"] * d["liftsize"] ** 2 * (1.12 if d["liftplace"] == PLACES[1] else 1) - 392) * 0.11
        hull += 0.9 * d["wires"] + 3 * d["barrier"] + 14 * d["cats"] + 12 * d["curtains"] + 10 * d["workshop"] + 5 * d["weaplifts"]
        armour = (0.72 * L * B * share + 1.44 * L * d["hangh"] * d["hangars"]) * d["hangarm"] * 7.85 / 1000
    placed, left = pack(d, group) if deck else ([], 0)
    out = SimpleNamespace(n=n, squads=group, planes=planes, stores=arms * 1.2 + fuel_t, hull=hull, armour=armour + box, bad=bad, warn=warn, placed=placed, left=left, crew=n * (9 if deck else 3), mean=mean, bomb_t=bomb_t, torp_t=torp_t, bombs=bombs, torp=tp,
                          cost=sum(s.n * s.cost for s in group) * (1.6 if deck else 2) + d["spares"] * mean * 12, power=0.0, strike=0, launch=0, land=0, rearm=0, sorties=None, strikes=None, below=0, parked=0, hints={})
    for s in group:
        if not s.ok:
            bad.append(f"The plane “{s.name}” doesn't work yet. Open it and fix it, or pick another.")
    if arms * 1.2 + fuel_t > 0.16 * D:
        bad.append(f"The bombs and plane fuel don't fit. This hull has room for about {0.16 * D:,.0f} tonnes of them.")

    # how many times the planes can go out
    load = sum(s.n * (tp.kg if s.torp and s.design else max(s.bombs, 0)) for s in group)
    drink = sum(s.n * s.fuel for s in group)
    bullets = sum(s.n * s.guns for s in group) * 8
    if n:
        out.sorties = d["avgas"] * 1000 / max(1, drink)
        out.strikes = (bomb_t + torp_t) * 1000 / load if load else None
        if deck and bullets and 0 < d["mgammo"] * 1000 < bullets:
            warn.append("Not enough ammunition to fill every plane's guns once.")

    if deck:
        lift = SimpleNamespace(**{k: d[k] for k in ("lifts", "liftsize")})
        steam = d["catapult"]
        for s in group:
            who = f"The {s.name}" if s.design else "The standard plane"
            if s.floats:
                bad.append(f"{who} has floats, so it can't use a flight deck.")
                continue
            if s.tall + 0.2 > d["hangh"] and not d["deckpark"]:
                bad.append(f"{who} is too tall for the hangar. It needs {s.tall + 0.2:.1f} m.")
            elif s.tall + 0.2 > d["hangh"]:
                warn.append(f"{who} is too tall for the hangar ({s.tall + 0.2:.1f} m), so it has to live on deck.")
            elif s.long > lift.liftsize * 1.05 or s.wide > lift.liftsize:
                bad.append(f"{who} doesn't fit on the lifts. It needs lifts of {max(s.long / 1.05, s.wide):.0f} m" + ("." if s.hook else ", or folding wings."))
            wind = d["speed"] * 0.5144
            go = max(0, s.stall * 1.1 - wind - (62 if steam else 24 if d["cats"] and s.tonnes < 9 else 0))
            run, free = go * go / 2 / s.pull, L * 0.95 * (1 - d["deckpark"] / 100 * 0.6)
            if run > free:
                bad.append(f"{who} needs {run:,.0f} m to take off, and there's only {free:.0f} m. " + ("Free up some deck, or go faster." if steam else "A catapult, more speed or fewer parked planes would help."))
            fast = max(0, s.stall * 1.05 - wind)
            hold = 62 if steam else 22 + 1.2 * d["wires"]
            if d["wires"] and not s.hook:
                bad.append(f"{who} has no hook to catch the wires. Tick “Folding wings and hook” in its Tech tab.")
            elif d["wires"] and fast > hold:
                bad.append(f"{who} lands too fast for the wires. " + ("Slow its landing with bigger wings." if steam else "More wires, or the steam catapult's angled deck, would help."))
            elif not d["wires"] and fast * fast / 4 > L * 0.6:
                bad.append(f"With no wires, {who[0].lower() + who[1:]} can't stop before the end of the deck.")
        if left:
            bad.append(f"No room for {left} of the planes. Add a hangar deck, park more on deck, or carry fewer.")
        if d["hangh"] * d["hangars"] > 5 + 0.045 * L:
            bad.append("The hangars are too tall for this hull. Use fewer, or make them lower.")
        if d["lifts"] * d["liftsize"] > 0.5 * L * 0.72 or d["liftsize"] > B * (0.8 if d["liftplace"] == PLACES[0] else 0.95):
            bad.append("The lifts are too big for this ship.")
        if d["spares"] and n and d["hangh"] < max(s.tall for s in group) + 1.2:
            warn.append(f"The spare planes hang from the hangar roof, so it needs to be {max(s.tall for s in group) + 1.2:.1f} m high.")
        if d["deckpark"] and not d["barrier"] and n:
            warn.append("With no crash barrier, one bad landing could smash every plane parked on deck.")
        if d["arming"] == ARMING[1] and d["hangtype"] != OPEN and n:
            warn.append("Arming planes in a closed hangar: with fuel fumes about, one hit could blow her apart.")
        if not d["curtains"] and out.n:
            warn.append("With no fire curtains, one burning plane could take the whole hangar with it.")
        if d["avgas"] and d["avstore"] == "Ordinary tanks":
            warn.append("Plane fuel in ordinary tanks leaks vapour, and one spark could finish her.")
        if d["hangtype"] == BOX and d["liftplace"] == PLACES[1]:
            warn.append("An edge lift leaves a hole in the side of the armoured hangar.")
        if d["hangarm"] and d["hangtype"] == OPEN:
            warn.append("Hangar armour does little when the sides are open.")
        if arms > 30 and not d["amag"] and not d["deck"]:
            warn.append("Nothing protects the bomb store.")
        if n:
            out.parked = len(placed[-1][1])
            out.below = n - left - out.parked
            spot = sum(s.n * s.long * s.span * 0.62 for s in group) / n
            out.strike = min(n, max(1, int(0.5 * L * B * 0.9 / spot)))
            out.launch = out.strike * 0.5 / (1 + 0.35 * d["cats"] + 0.6 * steam)
            out.land = out.strike * (0.75 if d["wires"] >= 4 else 1.4) * (1 if d["barrier"] or not out.parked else 1.3) * (0.8 if steam else 1)
            tonnes = out.strike * load / n / 1000
            down = max(0, out.strike - out.parked)  # planes that have to use the lifts
            out.rearm = (18 + tonnes * 9 / d["weaplifts"] + down * 1.6 / d["lifts"]) * (0.75 if d["arming"] == ARMING[1] else 1) * (0.92 if d["workshop"] else 1)
    else:
        if n and any(not s.floats and s.design for s in group):
            warn.append("Without floats, her planes can't land again. They have to ditch in the sea.")
    if n and deck:
        if load and not bomb_t + torp_t:
            warn.append("No bombs or torpedoes aboard for her planes.")
        if d["ntorp"] and not any(s.torp for s in group):
            warn.append("Torpedoes aboard, but none of her planes can carry one.")
        elif not d["ntorp"] and any(s.torp and s.design for s in group):
            warn.append("Torpedo planes, but no torpedoes aboard.")
        for b, _ in bombs:
            most = max(s.bombs for s in group)
            if b.one > most:
                warn.append(f"None of her planes can lift the {b.name}. " + (f"The most any carries is {most:,.0f} kg." if most else "None of them carry bombs."))
        if out.sorties < 1:
            warn.append("Not enough fuel to send every plane up once." if d["avgas"] else "No fuel aboard for her planes.")
        if any(s.guns for s in group) and not d["mgammo"]:
            warn.append("No ammunition aboard for the planes' guns.")
    if n:
        quality = sum(s.n * s.worth for s in group) / n
        stock = 1.0
        if deck:
            least = min(out.sorties, out.strikes) if out.strikes is not None else out.sorties
            use = sum(b.use * b.one * k for b, k in bombs) + tp.use * tp.kg * d["ntorp"]
            stock = (0.45 + 0.55 * min(1, least / 3)) * (0.85 + 0.15 * min(2, use / max(1, (bomb_t + torp_t) * 1000)))
            stock *= (1 + 0.04 * d["cats"] + 0.15 * d["catapult"]) * (0.85 + 0.15 * min(1.3, 45 / max(20, out.rearm)))
        out.power = min(1, n / 40) * 25 * quality * stock
    if deck:
        first = group[0] if group else None
        more = f" There's room for {room_for(d, first)} if every one was a {first.name if first.design else 'standard plane'}." if first else ""
        out.hints = {WINGS: f"{n} planes: {out.below} below and {out.parked} on deck.{more}" if n else "No planes yet. Pick a design and how many.",
                     "Hangar": "Planes need folding wings (in their Tech tab) to pack in tightly, and lifts big enough to carry them up.",
                     "Flight deck": "Parked planes are ready sooner, but they leave less room to take off.",
                     "Bombs": f"{bomb_t:,.0f} t of bombs and {torp_t:,.0f} t of torpedoes" + (f", enough for {out.strikes:.1f} full strikes." if out.strikes is not None and n else ".") + " Planes here carry what's in the ship's store, up to the weight in their own design.",
                     "Fuel and stores": f"Enough fuel to send every plane up {out.sorties:.0f} times." if n else "No planes to fuel."}
    else:
        out.hints = {k: "She has no flight deck, so this does nothing yet. Tick one in the Flight deck tab." for k in ("Hangar", "Bombs", "Fuel and stores")}
        out.hints[WINGS] = "Without a flight deck, she launches seaplanes from a small catapult and lifts them back with a crane."
        out.hints["Flight deck"] = "Tick the flight deck to turn her into a carrier. The rest needs one."
    return out


# --- what the menu shows -----------------------------------------------------------------------------------------
def minutes(m):
    return f"{m:.0f} minutes" if m >= 1.5 else "1 minute" if m > 0 else "None"


def stats(d, r, money):
    a, deck = r["air"], d["flightdeck"]
    times = lambda v: "None" if not v else "Under 1" if v < 1 else f"{v:.0f}" if v < 100 else "100+"
    return [("Planes", f"{a.n}" + (f" + {d['spares']} spare" if d["spares"] else "")), ("In the hangar, on deck", f"{a.below}, {a.parked}" if deck else "No hangar"), ("Planes in one strike", f"{a.strike}" if deck else f"{min(a.n, 2)}"), ("Weight of planes", f"{a.planes:,.0f} t"),
            ("Launching a strike", minutes(a.launch) if deck else "Slow"), ("Landing it again", minutes(a.land) if deck else "By crane"), ("Refuel and rearm", minutes(a.rearm) if deck else "Slow"), ("Bombs and torpedoes", f"{a.bomb_t + a.torp_t:,.0f} t"),
            ("Full strikes, bombs", times(a.strikes) if deck else "Not tracked"), ("Full strikes, fuel", times(a.sorties) if deck else "Not tracked"), ("Worker-weeks for planes", f"{sum(s.n * s.work for s in a.squads):,.0f}"), ("Air group rating", f"{a.power:.0f}")]


def card(d, r):
    a = r["air"]
    if not a.n:
        return []
    out = ["**Air group:** " + ", ".join(f"{s.n} × {s.name}" + (f" ({s.many} wings of {s.each})" if s.many > 1 else "") for s in a.squads) + (f", plus {d['spares']} in pieces" if d["spares"] else "") + "  "]
    if d["flightdeck"]:
        few = lambda v, one: f"{v} {one}" + ("" if v == 1 else "s")
        out.append(f"**Hangar:** {few(d['hangars'], 'deck')}, {d['hangtype'].split(' (')[0].lower()}, {few(d['lifts'], 'lift')}, {'steam catapults and an angled deck' if d['catapult'] else few(d['cats'], 'catapult')}  ")
        shown = [f"{k:,} × {b.name}" for b, k in a.bombs] + ([f"{d['ntorp']} × {a.torp.name}"] if d["ntorp"] else [])
        out.append(f"**Air stores:** {', '.join(shown) or 'no bombs'}, {d['avgas']:,} t of fuel  ")
        out.append(f"**A strike:** {a.strike} planes, launched in {minutes(a.launch)}  ")
    return out


# --- drawing -----------------------------------------------------------------------------------------------------
def plane_plan(s, x, y, folded=True, scale=1.0):
    """One plane from above with its tail at x, pointing right."""
    L, c = s.long, s.colour
    dark = "#" + "".join(f"{int(c[i:i + 2], 16) * 45 // 100:02X}" for i in (1, 3, 5))
    b = max(0.45, L * 0.055)
    half = (s.wide if folded else s.span) / 2
    front = x + L * 0.70
    out = []
    if folded and s.hook and s.span > s.wide + 0.2:  # wings swung back along the body
        reach = min(L * 0.62, max(s.chord, (s.span - s.wide) / 2))
        for sg in (-1, 1):
            out.append(poly([(front, y + sg * b * 0.5), (front, y + sg * half * 0.93), (front - reach, y + sg * half), (front - reach, y + sg * half * 0.55), (front - s.chord, y + sg * b)], c, dark, 1))
    else:
        lean = half * 0.55 if s.swept else 0
        out.append(poly([(front, y), (front - lean, y + half), (front - lean - s.chord * 0.8, y + half), (front - s.chord, y), (front - lean - s.chord * 0.8, y - half), (front - lean, y - half)], c, dark, 1))
    tail = min(half * 0.9, max(1.2, s.span * 0.16))
    out += [poly([(x, y - tail), (x + L * 0.10, y - tail * 0.8), (x + L * 0.10, y + tail * 0.8), (x, y + tail)], c, dark, 1), poly([(x, y - b * 0.3), (x + L * 0.6, y - b), (x + L * 0.96, y - b * 0.7), (x + L, y), (x + L * 0.96, y + b * 0.7), (x + L * 0.6, y + b), (x, y + b * 0.3)], c, dark, 1)]
    if not s.jet and s.engines % 2:
        out.append(line([(x + L, y - min(half, 1.4)), (x + L, y + min(half, 1.4))], dark, 1))
    return out


def lifts_drawn(d, half, colour, edge="#1B1B1B"):
    z, out = d["liftsize"], []
    for i, x in enumerate(lift_spots(d)):
        if d["liftplace"] == PLACES[0]:
            out += [rect(x - z / 2, -z / 2, x + z / 2, z / 2, colour, edge), line([(x - z / 2, -z / 2), (x + z / 2, z / 2)], edge, 1), line([(x - z / 2, z / 2), (x + z / 2, -z / 2)], edge, 1)]
        else:
            y = half if i % 2 else -half  # sticks out over the water
            y0, y1 = sorted((y, y + (z * 0.8 if y > 0 else -z * 0.8)))
            out += [rect(x - z / 2, y0, x + z / 2, y1, colour, edge), line([(x - z / 2, y0), (x + z / 2, y1)], edge, 1), line([(x - z / 2, y1), (x + z / 2, y0)], edge, 1)]
    return out


def deck_marks(d, w):
    """Lifts, wires, barrier, catapults and parked planes on the flight deck. w is half its width."""
    L, out = d["length"], lifts_drawn(d, w * 0.98, "#75674C")
    group = squads(d)
    spots = pack(d, group)[0][-1][1]
    end = max([x + s.long for s, x, _ in spots], default=L * 0.05)
    for i in range(d["wires"]):
        x = max(L * 0.08, 0) + i * min(5, L * 0.3 / max(1, d["wires"]))
        out.append(line([(x, -w * 0.85), (x, w * 0.85)], "#2B2B2B", 1))
    if d["barrier"]:
        out.append(line([(L * 0.46, -w * 0.9), (L * 0.46, w * 0.9)], "#B5472F", 2))
    for i in range(d["cats"]):
        y = w * ((-0.5, 0.5, -0.15, 0.15)[i])
        out.append(line([(L * 0.70, y), (L * 0.95, y)], "#2B2B2B", 2))
    for i in range(2 * d["catapult"]):
        out.append(line([(L * 0.66, w * (0.35 - 0.7 * i)), (L * 0.985, w * (0.35 - 0.7 * i))], "#E9E6DC", 3))
    if d["catapult"]:
        out.append(line([(L * 0.10, -w * 0.45), (L * 0.62, w * 0.95)], "#F3E6C8", 2))
    # parked at the bow, clear of the wires, so planes can still land
    for s, x, y in spots:
        out += plane_plan(s, x + L * 0.94 - end, y + d["beam"] * 0.05)  # clear of the island
    return out


def views(d, r):
    """The flight deck and every hangar from above, with each plane in its place."""
    import ship_draw
    a, L, half = r["air"], d["length"], d["beam"] / 2
    if not d["flightdeck"]:
        return [("Side", ship_draw.warship_side(d, r), True), ("From above", ship_draw.warship_top(d, r), False)]
    out = [(f"Flight deck: {a.parked} parked", ship_draw.warship_top(d, r), False)]
    hullc = ship_draw.paint(d["nation"])[0]
    blunt = (d["fullness"] - 45) / 20
    us = [i / 60 for i in range(61)]
    share = HANGARS[d["hangtype"]][0]
    wall = 5 if d["hangtype"] == BOX or d["hangarm"] else 2
    decks = a.placed[:-1]
    row = []
    for i, (name, spots) in enumerate(decks):
        side = [(u * L, ship_draw.half_beam(u, half, blunt)) for u in us]
        if len(decks) > 1:  # only the middle of the ship, so they fit next to each other
            side = [(x, y) for x, y in side if 0.12 * L <= x <= 0.88 * L]
        s = [poly(side + [(x, -y) for x, y in reversed(side)], hullc), rect(L * 0.135, -half * share - 0.3, L * 0.865, half * share + 0.3, "#E4DAC0", "#1B1B1B", wall)]
        if d["hangtype"] == OPEN:
            for sg in (-1, 1):
                s += [line([(L * (0.16 + 0.09 * j), sg * (half * share + 0.3)), (L * (0.21 + 0.09 * j), sg * (half * share + 0.3))], "#E4DAC0", 3) for j in range(8)]
        s += lifts_drawn(d, half * share, "#B9AF97")
        if d["curtains"]:
            s += [line([(L * x, -half * share), (L * x, half * share)], "#B5472F", 1) for x in (0.38, 0.62)]
        for q, x, y in spots:
            s += plane_plan(q, x, y)
        row += [shift(q, i * L * 0.80) for q in s]
    title = f"Hangar: {len(decks[0][1])} planes" if len(decks) == 1 else "Hangars, top deck first: " + ", ".join(str(len(spots)) for _, spots in decks) + " planes"
    return out + [(title, row, False)]


def shift(shape, dx):
    """Moves a polygon or line along the ship."""
    return (shape[0], [(x + dx, y) for x, y in shape[1]], *shape[2:])


def legend(d, r):
    return [(s.colour, f"{s.n} × {s.name}") for s in r["air"].squads]
