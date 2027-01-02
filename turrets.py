"""Turrets shared by ships, tanks and walkers, and the small gun turrets on aircraft and airships."""
import math
from types import SimpleNamespace

from ship_draw import line, oval, poly, rect

# weight, protection, room inside, all compared with a plain angular turret
SHAPES = {"Angular": (1.0, 1.0, 1.0), "Flat-sided box": (1.04, 0.92, 1.14), "Round drum": (0.95, 1.08, 0.93), "Dome": (0.90, 1.16, 0.80), "Sloped wedge": (1.03, 1.18, 0.86), "Stepped": (1.05, 0.97, 1.08)}
HAND, ELECTRIC, HYDRAULIC = "Cranked by hand", "Electric motor", "Hydraulic (fast)"
TURNS = {HAND: (1.0, 5), ELECTRIC: (1.04, 12), HYDRAULIC: (1.08, 20)}  # weight, degrees a second for a small turret
SIDE, STACK = "Side by side", "One above the other"
LINES = [SIDE, STACK]
DEFAULTS = dict(tshape="Angular", tsize=100, theight=100, tslope=12, tarm=100, tturn=HAND, telev=15, tline=SIDE, tcup=True, trange=False, tback=False)


def rows(*skip):
    out = [("tshape", "Shape", list(SHAPES)), ("tsize", "Turret size", 60, 200, 1, "%"), ("theight", "Turret height", 50, 200, 1, "%"), ("tslope", "Slope of the front", 0, 60, 1, "°"),
           ("tarm", "Armour, compared with the hull", 30, 300, 5, "%"), ("telev", "Highest gun angle", 5, 85, 1, "°"), ("tturn", "How it turns", list(TURNS)), ("tline", "How the guns sit", LINES)]
    return [r for r in out if r[0] not in skip]


EXTRAS = [("tcup", "Lookout hatch on top"), ("trange", "Rangefinder (sticks out both sides)"), ("tback", "Ammunition box at the back")]


def calc(d, tonnes):
    """How the turret settings change a turret that would normally weigh so many tonnes."""
    own = getattr(d.get("fit"), "turret", None)
    if own:  # one that you designed, which knows its own numbers. Vehicles add its real weight themselves
        return SimpleNamespace(size=d["tsize"] / 100, high=d["theight"] / 100, weight=1.0, prot=own.prot, room=own.room, loading=own.loading, turn=own.turn, aim=own.aim)
    w, prot, room = SHAPES[d["tshape"]]
    s, h, a = d["tsize"] / 100, d["theight"] / 100, d["tslope"]
    drive, turn = TURNS[d["tturn"]]
    weight = w * (0.45 + 0.55 * h) * drive * (1 + 0.03 * d["tcup"] + 0.04 * d["trange"] + 0.12 * d["tback"])
    prot = prot / math.cos(math.radians(a)) ** 0.8 / 1.018
    room = s * s * h * room * (1 - a / 150) / 0.92 * (1.15 if d["tback"] else 1)
    loading = min(1.25, max(0.55, room**0.35))
    turn = turn / (1 + max(0.1, tonnes) / 14) ** 0.55
    good = 1 + 0.05 * d["trange"] + 0.03 * d["tcup"]
    return SimpleNamespace(size=s, high=h, weight=weight, prot=prot, room=room, loading=loading, turn=turn, aim=good * (0.94 + 0.012 * min(10, turn)))


def note(t, armour, reach=None):
    speed = 360 / t.turn
    load = "normal speed" if abs(t.loading - 1) < 0.03 else f"{abs(t.loading - 1) * 100:.0f}% {'faster' if t.loading > 1 else 'slower'}"
    out = [f"Full turn: {speed:.0f} seconds" if speed < 100 else f"Full turn: {speed / 60:.1f} minutes", f"Loading: {load}"]
    if armour:
        out.append(f"Front stops hits like {armour * t.prot:.0f} mm")
    return ". ".join(out) + (f". Guns reach {reach:.1f} km." if reach else ".")


def faults(t, bad, warn, stack_tall=False):
    if t.room < 0.42:
        bad.append("The turret is too cramped to load the guns. Make it bigger, taller or less sloped.")
    elif t.room < 0.65:
        warn.append("Cramped turret: the crew load slowly.")
    if t.high > 1.6:
        warn.append("Such a tall turret is an easy target.")


# drawing -------------------------------------------------------------------------------------------------------
def side(d, x, y, half, tall, f, light, body, opentop=False):
    """Seen from the side. x is the middle, f is 1 when it points right."""
    h, t, dark = half, tall, "#2F3128"
    lean = min(t * math.tan(math.radians(d["tslope"])) * 0.8, h * 0.95)
    at = lambda pts: [(x + f * u, y + v) for u, v in pts]
    s, shape = [], d["tshape"]
    if d["tback"]:
        s.append(poly(at([(-h * 0.9, t * 0.28), (-h * 1.5, t * 0.36), (-h * 1.5, t * 0.84), (-h * 0.8, t * 0.88)]), body))
    if shape == "Flat-sided box":
        s.append(poly(at([(-h, 0), (h, 0), (h - lean, t), (-h, t)]), light))
    elif shape == "Round drum":
        s.append(poly(at([(-h, 0), (h, 0), (h - lean * 0.4, t * 0.86), (h * 0.8 - lean * 0.4, t), (-h * 0.8, t), (-h, t * 0.86)]), light))
        s += [line(at([(u * h, t * 0.03), (u * h, t * 0.9)]), dark, 1) for u in (-0.6, 0.15)]
    elif shape == "Dome":
        s.append(poly(at([(h * math.cos(q * math.pi / 16) - lean * 0.25 * math.sin(q * math.pi / 16), t * math.sin(q * math.pi / 16)) for q in range(17)]), light))
    elif shape == "Sloped wedge":
        s.append(poly(at([(-h, 0), (h, 0), (h, t * 0.16), (-h * 0.1 - lean * 0.35, t), (-h * 0.86, t), (-h, t * 0.72)]), light))
    elif shape == "Stepped":
        s += [poly(at([(-h * 0.75, t * 0.5), (h * 0.35, t * 0.5), (h * 0.25 - lean * 0.2, t), (-h * 0.7, t)]), light), poly(at([(-h, 0), (h, 0), (h - lean * 0.5, t * 0.58), (-h, t * 0.58)]), light)]
    else:
        s.append(poly(at([(-h, 0), (h, 0), (h - lean * 0.6, t * 0.68), (h * 0.35 - lean * 0.4, t), (-h * 0.9, t)]), light))
    if d["tcup"] and not opentop:
        r, m = (t * 0.93, h * 0.28 - lean * 0.25) if shape == "Dome" else (t * 0.99, 0)
        s.append(poly(at([(m - h * 0.68, r), (m - h * 0.12, r), (m - h * 0.18, r + t * 0.2), (m - h * 0.62, r + t * 0.2)]), body))
    if d["trange"]:
        s += [oval(x - f * h * 0.55, y + t * 0.70, t * 0.13, t * 0.13, dark), oval(x - f * h * 0.55, y + t * 0.70, t * 0.06, t * 0.06, "#C9DCE6", w=0)]
    return s


def top(d, x, y, half, wide, f, col, body):
    """Seen from above. wide is half the width."""
    h, w, shape = half, wide, d["tshape"]
    at = lambda pts: [(x + f * u, y + v) for u, v in pts]
    s = []
    if d["trange"]:
        s.append(poly(at([(-h * 0.62, -w * 1.3), (-h * 0.46, -w * 1.3), (-h * 0.46, w * 1.3), (-h * 0.62, w * 1.3)]), body))
    if d["tback"]:
        s.append(poly(at([(-h * 0.8, -w * 0.6), (-h * 1.5, -w * 0.5), (-h * 1.5, w * 0.5), (-h * 0.8, w * 0.6)]), body))
    if shape in ("Round drum", "Dome"):
        s.append(oval(x, y, h, w, col))
        if shape == "Dome":
            s.append(oval(x, y, h * 0.6, w * 0.6, col))
    elif shape == "Flat-sided box":
        s.append(poly(at([(-h, -w), (h, -w), (h, w), (-h, w)]), col))
    elif shape == "Sloped wedge":
        s += [poly(at([(-h, -w * 0.9), (h * 0.1, -w), (h, -w * 0.45), (h, w * 0.45), (h * 0.1, w), (-h, w * 0.9)]), col), line(at([(-h * 0.1, -w * 0.95), (-h * 0.1, w * 0.95)]), "#1B1B1B", 1)]
    else:
        s.append(poly(at([(-h, -w * 0.75), (h * 0.2, -w), (h, -w * 0.7), (h, w * 0.7), (h * 0.2, w), (-h, w * 0.75)]), col))
        if shape == "Stepped":
            s.append(poly(at([(-h * 0.75, -w * 0.55), (h * 0.35, -w * 0.55), (h * 0.35, w * 0.55), (-h * 0.75, w * 0.55)]), col))
    if d["tcup"]:
        s.append(oval(x - f * h * 0.4, y + w * 0.35, min(h, w) * 0.24, min(h, w) * 0.24, body))
    return s


def front(d, x, y, wide, tall, light, body, opentop=False):
    w, t, shape = wide, tall, d["tshape"]
    at = lambda pts: [(x + u, y + v) for u, v in pts]
    s = []
    if d["trange"]:
        s.append(rect(x - w * 1.25, y + t * 0.62, x + w * 1.25, y + t * 0.78, body))
    if shape == "Dome":
        s.append(poly(at([(w * math.cos(q * math.pi / 16), t * math.sin(q * math.pi / 16)) for q in range(17)]), light))
    elif shape == "Flat-sided box":
        s.append(rect(x - w, y, x + w, y + t, light))
    elif shape == "Round drum":
        s.append(poly(at([(-w, 0), (w, 0), (w, t * 0.86), (w * 0.8, t), (-w * 0.8, t), (-w, t * 0.86)]), light))
    elif shape == "Stepped":
        s += [rect(x - w * 0.6, y + t * 0.5, x + w * 0.6, y + t, light), rect(x - w, y, x + w, y + t * 0.58, light)]
    else:
        k = 0.62 if shape == "Sloped wedge" else 0.82
        s.append(poly(at([(-w, 0), (w, 0), (w * k, t), (-w * k, t)]), light))
    if d["tcup"] and not opentop:
        r = t * (0.93 if shape == "Dome" else 0.99)
        s.append(poly(at([(w * 0.02, r), (w * 0.48, r), (w * 0.44, r + t * 0.2), (w * 0.06, r + t * 0.2)]), body))
    return s


def barrels_side(d, n, x, y, length, width, degrees, f, ink="#14160F"):
    a = math.radians(degrees)
    gap = width * 1.15 if n > 1 and d["tline"] == STACK else 0
    return [("thick", [(x - f * k * math.sin(a), y + k * math.cos(a)), (x + f * (length * math.cos(a) - k * math.sin(a)), y + length * math.sin(a) + k * math.cos(a))], ink, width) for k in ((-gap, gap) if gap else (0,))]


def mini_side(x, y, d, light, ink, f=1):
    """A small machine gun turret."""
    w = 0.02 + d["mgcal"] * 0.003
    return [("thick", [(x + f * 0.2, y + 0.22), (x + f * (0.78 + d["mgcal"] * 0.012), y + 0.24)], ink, w), poly([(x - 0.34, y - 0.03), (x + 0.34, y - 0.03), (x + 0.32, y + 0.36), (x + 0.2, y + 0.42), (x - 0.2, y + 0.42), (x - 0.32, y + 0.36)], light)]


def columns(d, n):
    """How many barrels you see from above."""
    return n if d["tline"] == SIDE else math.ceil(n / 2)


# gun turrets on aircraft and airships --------------------------------------------------------------------------
COVERS = {"Open ring": (14, 0.0011), "Glass dome": (34, 0.0006), "Armoured turret": (95, 0.0009)}  # kilograms, extra drag on a small plane
AIR_DEFAULTS = dict(tnose=False, ttop=0, tbelly=0, ttail=False, tper=1, tcal=7.9, tcover="Open ring", tpower=False)


def air_rows(most):
    return [("tnose", "Turret in the nose"), ("ttop", "Turrets on top", 0, most, 1, ""), ("tbelly", "Turrets underneath", 0, most, 1, ""), ("ttail", "Turret in the tail"), ("tper", "Guns in each turret", 1, 4, 1, ""),
            ("tcal", "Turret gun calibre", 6, 37, 0.1, "mm"), ("tcover", "Cover", list(COVERS)), ("tpower", "Powered turning")]


def air_calc(d):
    n = d["tnose"] + d["ttop"] + d["tbelly"] + d["ttail"]
    gun = 27 * (d["tcal"] / 7.9) ** 1.8
    kg = n * (COVERS[d["tcover"]][0] * (1 + 0.15 * (d["tper"] - 1)) + d["tper"] * gun + 22 * d["tpower"])
    guns = n * d["tper"]
    turn = (55 if d["tpower"] else 26) / (1 + d["tper"] * gun / 90)
    text = "No turrets fitted." if not n else f"{n} turret{'s' * (n > 1)} with {guns} gun{'s' * (guns > 1)}, {kg:,.0f} kg in all. Each turns {turn:.0f}° a second and needs one gunner."
    return SimpleNamespace(n=n, kg=kg, guns=guns, drag=n * COVERS[d["tcover"]][1], fire=guns * (d["tcal"] / 7.9) ** 0.7 * (1.2 if d["tpower"] else 1), note=text)


def air_side(d, x, y, up, f, size, metal):
    """A small gun turret. up is 1 on top, -1 underneath, 0 in the nose or tail; f is the way it faces."""
    ink, r = "#1E2124", size
    a = math.radians(28 if up else 6)
    dx, dy = f * math.cos(a), (up or 1) * math.sin(a)
    cy = y + up * r * 0.35
    s = []
    long = r * 1.1 + 0.55 + d["tcal"] * 0.02
    for k in ((-0.09, 0.09) if d["tper"] > 1 else (0,)):
        s.append(("thick", [(x - dy * k, cy + dx * k), (x + dx * long - dy * k, cy + dy * long + dx * k)], ink, 0.05 + d["tcal"] * 0.003))
    if d["tcover"] == "Open ring":
        s += [oval(x - f * 0.12, cy + up * r * 0.35 + (0.1 if not up else 0), 0.17, 0.20, "#5A4632"), rect(x - r, y - 0.07, x + r, y + 0.07, metal)]
    else:
        glass = d["tcover"] == "Glass dome"
        s.append(oval(x, cy, r, r * 0.85, "#C9DCE6" if glass else metal))
        if glass:
            s += [line([(x, cy - r * 0.85), (x, cy + r * 0.85)], ink, 1), line([(x - r, cy), (x + r, cy)], ink, 1)]
        else:
            s.append(rect(x + f * r * 0.3 - r * 0.12, cy - r * 0.35, x + f * r * 0.3 + r * 0.12, cy + r * 0.35, ink))
    return s


def air_top(d, x, y, f, size, metal):
    s = [("thick", [(x, y + k), (x + f * (size + 0.55 + d["tcal"] * 0.02), y + k)], "#1E2124", 0.05 + d["tcal"] * 0.003) for k in [(i - (d["tper"] - 1) / 2) * 0.16 for i in range(d["tper"])]]
    return s + [oval(x, y, size * 0.9, size * 0.9, {"Open ring": "#5A4632", "Glass dome": "#C9DCE6"}.get(d["tcover"], metal))]
