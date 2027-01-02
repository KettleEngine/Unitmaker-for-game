"""Shells, bombs and torpedoes, and the list of them that ships, planes and tanks can load.

Your own designs join the list when they are saved in the "designs" folder. Game-style estimates only, tuned to look right for the 1920s.
"""
import json
import math
import re
from pathlib import Path
from types import SimpleNamespace

from ballistics import TUNE, blast, mage_time, punch, shot_range, speed, tuning
from nations import NATIONS
from ship_draw import line, oval, person, poly, rect, ruler

SAVES = Path(__file__).resolve().parent / "designs"
STD_SHELL, STD_BOMB, STD_TORP, NONE = "Standard shells", "Standard bombs", "Standard torpedoes", "None"
STD_PLANE = "Standard aircraft"
STEEL, INK, BRASS, PALE = "#4B4F54", "#25282B", "#C49A3A", "#F3E6C8"
MAGIC = dict(m_guns=False, m_engine=False, m_armour=False, mages=1)

# --- shells ------------------------------------------------------------------------------------------------------
FILLS = {  # armour beaten, blast, body colour, band colour, filling colour, name
    "High explosive": (0.45, 1.30, "#6B6F5E", "#D9A441", "#D9A441", "High explosive shell"), "Armour-piercing": (1.22, 0.60, "#33373B", "#F3E6C8", "#B5472F", "Armour-piercing shell"),
    "Semi armour-piercing": (0.95, 0.95, "#4B4F54", "#D9A441", "#C97B3A", "Semi armour-piercing shell"), "Shrapnel (steel balls)": (0.12, 1.45, "#7C6A4A", "#B5472F", "#8E9499", "Shrapnel shell"),
    "Smoke": (0.10, 0.20, "#8E9499", "#F3E6C8", "#E9E6DC", "Smoke shell"), "Star (lights up the night)": (0.05, 0.10, "#B8BFC4", "#5FA8A0", "#F6E7A0", "Star shell"), "Fire": (0.18, 0.85, "#8C3B2A", "#E07B2E", "#E07B2E", "Fire shell"),
    "Nuclear": (0.60, 45.0, "#3B4A3A", "#F2D22E", "#B7E07A", "Nuclear shell"),
}
IMPACT, DELAY, TIMED, NEAR = "When it hits", "Just after it hits (inside)", "In the air (timed)", "Near the target (radar in the nose)"
FUSES = [IMPACT, DELAY, TIMED, NEAR]
BLEED, ROCKET = "Gas bleeder", "Rocket motor"
PUSH = {"None": (1, 1, 1), BLEED: (1.12, 0.97, 1.3), ROCKET: (1.30, 0.85, 2.0)}  # range, punch and blast, cost
SHELL = dict(kind="Shell", name="New shell", nation="Union", cal=10.5, fill="High explosive", length=4.0, share=13, nose=65, charge=100, fuse=IMPACT, tail=False, push="None", cap=False, windcap=False, tracer=False, **MAGIC)
SHELL_PRESETS = {
    "High explosive shell": dict(SHELL),
    "Armour-piercing shell": dict(SHELL, fill="Armour-piercing", length=3.4, share=3, nose=50, fuse=DELAY, cap=True),
    "Semi armour-piercing shell": dict(SHELL, fill="Semi armour-piercing", length=3.8, share=7, nose=60, fuse=DELAY),
    "Long-range shell": dict(SHELL, length=4.6, share=11, nose=95, charge=112, tail=True, windcap=True),
    "Shrapnel shell": dict(SHELL, fill="Shrapnel (steel balls)", length=3.5, share=9, nose=45, fuse=TIMED),
    "Anti-aircraft shell": dict(SHELL, length=3.8, share=10, nose=75, charge=112, fuse=TIMED, tracer=True),
    "Radar-fused shell": dict(SHELL, length=3.8, share=10, nose=75, charge=112, fuse=NEAR),
    "Smoke shell": dict(SHELL, fill="Smoke", length=3.8, share=16, nose=55),
    "Star shell": dict(SHELL, fill="Star (lights up the night)", length=3.8, share=10, nose=55, fuse=TIMED),
    "Fire shell": dict(SHELL, fill="Fire", length=3.8, share=18, nose=55),
}
SHELL_TABS = {
    "Design": [("fill", "Type", list(FILLS)), ("cal", "Calibre shown here (it scales to fit any gun)", 2, 60, 0.1, "cm"), ("length", "Length, in calibres", 2, 6, 0.1, "cal"), ("share", "Filling (the rest is steel)", 1, 40, 1, "%"),
               ("nose", "Pointed nose", 0, 100, 1, "%"), ("charge", "Strength of the charge", 50, 140, 1, "%")],
    "Fuse": [("fuse", "When it goes off", FUSES)],
    "Tech": [("cap", "Soft cap (helps it bite into armour)"), ("windcap", "Hollow streamlined tip"), ("tail", "Tapered tail (flies further)"), ("push", "Push from the tail", list(PUSH)), ("tracer", "Tracer (glows in flight)")],
}


def shell_fx(d):
    """How a shell compares with a standard one: 1 is the same."""
    pen, boom, *_ = FILLS[d["fill"]]
    dens = lambda s: 1 / (s / 160 + (100 - s) / 785)
    rel = d["length"] / 3.5 * dens(d["share"]) / dens(8) * (1.07 - 0.12 * d["nose"] / 100)
    v = math.sqrt(d["charge"] / 100) * rel**-0.45
    sleek = 0.80 + 0.30 * d["nose"] / 100 + 0.07 * d["windcap"] + 0.09 * d["tail"]
    m = d["m_guns"]
    reach = v * v * sleek * rel**0.35 * (1.15 if m else 1)
    hard = d["fill"] in ("Armour-piercing", "Semi armour-piercing")
    pen *= v**1.4 * rel**0.55 * (1.12 if d["cap"] else 1) * max(0.25, 1 - 0.022 * max(0, d["share"] - 4)) * (0.8 if hard and d["fuse"] == IMPACT else 0.4 if d["fuse"] in (TIMED, NEAR) else 1) * (1.3 if m else 1)
    boom *= (d["share"] / 8 * rel) ** 0.36 * {IMPACT: 1.0, DELAY: 0.93, TIMED: 1.08, NEAR: 1.45}[d["fuse"]] * (1.2 if m else 1)
    if d["fill"].startswith("Shrapnel") and d["fuse"] not in (TIMED, NEAR):
        boom *= 0.35
    far, less, _ = PUSH[d["push"]]
    reach, pen, boom = reach * far, pen * less, boom * less
    return SimpleNamespace(weight=rel, speed=v, reach=reach, pen=pen, blast=boom, both=False)


def shell_calc(d):
    fx, c = shell_fx(d), d["cal"]
    kg = 0.0159 * c**3 * fx.weight
    v = speed(40, 1.15) * fx.speed
    fill = kg * d["share"] / 100
    parts = {"Casing": kg - fill, "Filling": fill, "Extras": 0.02 * kg * (d["cap"] + 0.5 * d["windcap"] + 0.3 * d["tracer"])}
    total = sum(parts.values())
    capacity = 0.0159 * c**3 * 1.6
    bad, warn = [], []
    if total > capacity:
        bad.append("Too heavy for the gun to load and fire. Make it shorter.")
    if d["length"] > 5.4:
        bad.append("Too long: it would tumble in the air.")
    elif d["length"] > 4.8:
        warn.append("Very long, so it wobbles in flight unless the gun is a good one.")
    if d["fill"] == "Armour-piercing" and d["share"] > 9:
        bad.append("The walls are too thin to go through armour. Use 9% filling or less.")
    elif d["share"] > 32:
        bad.append("The walls are so thin that it would break up in the barrel.")
    if d["fill"] == "Nuclear" and c < 20:
        bad.append("A nuclear shell needs a gun of at least 20 cm.")
    elif d["fuse"] == NEAR and c < 4:
        bad.append("The radar fuse doesn't fit in a shell under 4 cm.")
    if d["charge"] > 118:
        warn.append("Such a strong charge wears the barrel out quickly.")
    if d["fill"].startswith("Shrapnel") and d["fuse"] not in (TIMED, NEAR):
        warn.append("Shrapnel only works well when it bursts in the air.")
    if d["fill"].startswith("Star") and d["fuse"] not in (TIMED, NEAR):
        warn.append("A star shell has to burst in the air to light anything up.")
    if d["fill"] == "Armour-piercing" and d["fuse"] != DELAY:
        warn.append("It goes off on the outside of the armour. Use a delay.")
    if d["cap"] and d["fill"] not in ("Armour-piercing", "Semi armour-piercing"):
        warn.append("A soft cap does nothing for this type.")
    if d["push"] != "None" and c < 7:
        bad.append("There's no room for that in the tail of a shell under 7 cm.")
    elif d["push"] == ROCKET:
        warn.append("The rocket carries it far, but it lands less exactly and holds less filling.")
    if d["m_guns"]:
        warn.append("Imbued shells curve in flight. Each one is fired once, and its magic is gone.")
    pen = punch(c, speed(40, 1.15)) * fx.pen
    far = shot_range(c, speed(40, 1.15)) * fx.reach
    hurt = blast(0.0159 * c**3) * fx.blast
    power = score(fx) * 42 * (1 + 0.1 * (fx.reach - 1)) * (0.45 if d["fill"].startswith(("Smoke", "Star")) else 1)
    hours = (6 + kg * 0.8) * d["m_guns"]
    return dict(ok=not bad, bad=bad, warn=warn, parts=parts, capacity=capacity, total=total, spare=capacity - total, type=FILLS[d["fill"]][5], fx=fx, kg=kg, v=v, fillkg=fill, pen=pen, far=far, blast=hurt, power=power,
        hours=hours, years=mage_time(hours, d["mages"]), months=0, cost=(0.002 + kg * 0.0011 * (1.5 if d["cap"] else 1)) * PUSH[d["push"]][2])


def kilos(kg):
    return f"{kg / 1000:,.2f} t" if kg >= 1000 else f"{kg:.0f} kg" if kg >= 20 else f"{kg:.1f} kg" if kg >= 1 else f"{kg * 1000:.0f} g"


def each(v):
    return f"{v * 1000:,.0f} each"


def percent(v):
    p = round((v - 1) * 100)
    return "Same as normal" if p == 0 else f"{abs(p)}% {'more' if p > 0 else 'less'}"


def shell_stats(d, r, money, imbue):
    fx = r["fx"]
    area = {"Smoke": "Smoke cloud across", "Star (lights up the night)": "Lights up an area across"}.get(d["fill"], "Danger area across")
    wide = r["blast"] * 2 * (5 if d["fill"] == "Smoke" else 60 if d["fill"].startswith("Star") else 1)
    return [("Weight", kilos(r["kg"])), ("Filling", kilos(r["fillkg"])), ("Speed when fired", f"{r['v']:.0f} m/s"), ("Range, from a long gun", f"{r['far']:.1f} km"), ("Armour beaten at 500 m", f"{r['pen']:.0f} mm"), (area, f"{wide:,.0f} m"),
            ("Range against standard", percent(fx.reach)), ("Armour beaten, same", percent(fx.pen)), ("Blast against standard", percent(fx.blast)), ("Cost", each(r["cost"])), ("Imbuing time", imbue(r)), ("Combat rating", f"{r['power']:.0f}")]


def shell_card(d, r):
    return [f"**Calibre:** {d['cal']:g} cm (scales to any gun)  ", f"**Goes off:** {d['fuse'].lower()}  "]


def profile(x0, y, long, wide, nose, sharp, tail=0.0, stern=1.0, n=14):
    """A body of revolution lying on its side with its nose at the right: [(x, y)...] all the way round."""
    r, up = wide / 2, []
    for i in range(n + 1):
        if tail:
            q = i / n
            up.append((x0 + long * tail * q, r * (stern + (1 - stern) * math.sin(q * math.pi / 2))))
    if not tail:
        up.append((x0, r))
    for i in range(n + 1):
        q = i / n
        up.append((x0 + long * (1 - nose + nose * q), r * ((1 - q * q) ** 0.5 * (1 - sharp) + (1 - q**1.7) * sharp)))
    return [(x, y + v) for x, v in up] + [(x, y - v) for x, v in reversed(up)]


def shell_views(d, r):
    _, _, col, band, inside, _ = FILLS[d["fill"]]
    c = d["cal"] / 100
    long = c * d["length"]
    nose = min(0.62, (0.55 + 1.6 * d["nose"] / 100) / d["length"])
    sharp = d["nose"] / 100
    tail = 0.5 / d["length"] if d["tail"] else 0
    s = []
    # the charge behind it: a brass case, or silk bags for big guns
    size = c * (3.0 + 2.2 * d["charge"] / 100)
    if d["cal"] <= 16:
        s += [rect(-size, -c * 0.56, c * 0.30, c * 0.56, BRASS), rect(-size - c * 0.10, -c * 0.66, -size + c * 0.05, c * 0.66, "#A9812C")]
    else:
        k = max(2, round(d["charge"] / 30))
        w = size / k
        for i in range(k):
            x = -size - c * 0.25 + i * w
            s += [rect(x + w * 0.04, -c * 0.46, x + w * 0.96, c * 0.46, "#E3D6B4"), line([(x + w * 0.5, -c * 0.46), (x + w * 0.5, c * 0.46)], "#9C8B63", 2)]
    s.append(poly(profile(0, 0, long, c, nose, sharp, tail, 0.74), col))
    s.append(rect(long * 0.16 + c * 0.05, -c * 0.52, long * 0.16 + c * 0.22, c * 0.52, "#A9683B"))
    y = long * (1 - nose) - c * 0.30
    s.append(rect(y, -c * 0.502, y + c * 0.16, c * 0.502, band))
    tip = profile(0, 0, long, c, nose, sharp)
    k = 0.70 if d["cap"] else 0.86
    end = [(x, v) for x, v in tip if x >= long * (1 - nose * (1 - k))]
    if len(end) > 2:
        s.append(poly(end, "#D7DBDD" if d["cap"] else PALE if d["windcap"] else BRASS))
    if d["tracer"]:
        s.append(rect(-c * 0.10, -c * 0.15, 0, c * 0.15, "#E07B2E"))
    s += ruler(-size - c * 0.10, -c * 1.05, 1.0 if long > 0.6 else 0.5 if long > 0.25 else 0.2)
    # cut open
    v = [poly(profile(0, 0, long, c, nose, sharp, tail, 0.74), "#9BA1A6")]
    f = (min(0.80, 0.16 + d["share"] / 100 * 1.75)) ** 0.5
    x0, x1 = long * (0.10 + 0.22 * (1 - f)), long * (0.60 + 0.28 * f)
    n2 = min(0.8, nose * long / (x1 - x0) * 0.85)
    v.append(poly(profile(x0, 0, x1 - x0, c * f * 0.86, n2, sharp), inside))
    if d["fill"].startswith("Shrapnel"):
        st = c * 0.13
        for i in range(int((x1 - x0) * (1 - n2) / st)):
            for j in range(-3, 4):
                if abs(j) * st + st / 2 < c * f * 0.43:
                    v.append(oval(x0 + st * (i + 0.6), j * st, st * 0.42, st * 0.42, "#C9CED2"))
    a = long - c * 0.02 if d["fuse"] != DELAY else x0
    v.append(rect(a - c * 0.34, -c * 0.09, a, c * 0.09, BRASS) if d["fuse"] != DELAY else rect(x0 - c * 0.16, -c * 0.12, x0 + c * 0.12, c * 0.12, BRASS))
    if d["cap"] and len(end) > 2:
        v.append(poly(end, "#D7DBDD"))
    return [("Side", s, False), ("Inside", v, False)]


# --- bombs -------------------------------------------------------------------------------------------------------
BOMB_FILLS = {  # steel beaten, blast, how useful, body, band, name
    "General purpose": (0.35, 1.0, 1.0, "#5B6153", "#D9A441", "bomb"), "Thin case (biggest blast)": (0.10, 1.25, 1.05, "#6B6F5E", "#D9A441", "blast bomb"), "Armour-piercing": (1.0, 0.75, 1.0, "#33373B", "#F3E6C8", "armour-piercing bomb"),
    "Splinters (against infantry)": (0.12, 1.55, 1.0, "#7C6A4A", "#B5472F", "splinter bomb"), "Fire": (0.15, 0.85, 1.05, "#8C3B2A", "#E07B2E", "fire bomb"), "Bundle of small bombs": (0.12, 1.9, 1.05, "#4B4F54", "#B5472F", "bomb bundle"),
    "Depth bomb (against U-boats)": (0.10, 0.9, 0.9, "#35444F", "#5FA8A0", "depth bomb"), "Smoke": (0.08, 0.9, 0.35, "#8E9499", "#F3E6C8", "smoke bomb"), "Atomic": (0.15, 75.0, 1.6, "#3B4A3A", "#F2D22E", "atomic bomb"), "Hydrogen (thermonuclear)": (0.15, 420.0, 1.6, "#2B3A4A", "#F2D22E", "hydrogen bomb"),
    "Flare": (0.05, 0.9, 0.3, "#B8BFC4", "#5FA8A0", "flare bomb"),
}
BODIES = {"Teardrop": (1.12, 0.42, 0.55, 0.42), "Cylinder": (0.88, 0.22, 0.0, 0.10), "Slim and pointed": (1.20, 0.45, 1.0, 0.32), "Round (old style)": (0.75, 0.50, 0.0, 0.50)}  # fall speed, nose, sharpness, tail
FINS = {"None (tumbles)": (0.80, 2.4), "Four fins": (1.0, 1.0), "Fins with a ring": (0.97, 0.82), "Parachute": (0.12, 2.6)}  # fall speed, scatter
BOMB_FUSES = [IMPACT, DELAY, TIMED, "Underwater, at a set depth"]
FREE = "None (falls free)"
STEER = {FREE: (1, 0), "Steered by radio": (0.22, 3), "Radar seeker": (0.16, 7), "Television camera": (0.12, 9)}  # how far it misses, cost
BOMB = dict(kind="Bomb", name="New bomb", nation="Union", fill="General purpose", weight=100, share=45, body="Teardrop", slim=4.5, fins="Four fins", fuse=IMPACT, height=2500, hardnose=False, scream=False, spin=False, guide=FREE, boost=False, **MAGIC)
BOMB_PRESETS = {
    "General purpose bomb": dict(BOMB),
    "Heavy bomb": dict(BOMB, weight=500, share=50, fuse=DELAY),
    "Blockbuster": dict(BOMB, weight=1800, fill="Thin case (biggest blast)", share=74, body="Cylinder", slim=3.6, fins="Fins with a ring"),
    "Armour-piercing bomb": dict(BOMB, weight=250, fill="Armour-piercing", share=14, body="Slim and pointed", slim=6, fuse=DELAY, hardnose=True, height=3500),
    "Splinter bomb": dict(BOMB, weight=12, fill="Splinters (against infantry)", share=18, fins="Fins with a ring", height=600),
    "Atomic bomb": dict(BOMB, weight=4400, fill="Atomic", share=20, body="Teardrop", slim=2.4, fins="Fins with a ring", fuse=TIMED, height=8000),
    "Fire bomb": dict(BOMB, weight=50, fill="Fire", share=62, body="Cylinder", slim=5),
    "Bomb bundle": dict(BOMB, weight=120, fill="Bundle of small bombs", share=30, body="Cylinder", slim=4, fuse=TIMED),
    "Depth bomb": dict(BOMB, weight=160, fill="Depth bomb (against U-boats)", share=68, body="Cylinder", slim=3, fuse=BOMB_FUSES[3], height=150),
    "Parachute flare": dict(BOMB, weight=20, fill="Flare", share=60, body="Cylinder", slim=5, fins="Parachute", fuse=TIMED, height=1500),
}
BOMB_TABS = {
    "Design": [("fill", "Type", list(BOMB_FILLS)), ("weight", "Weight", 2, 12000, 1, "kg"), ("share", "Filling (the rest is casing)", 5, 85, 1, "%"), ("body", "Shape", list(BODIES)), ("slim", "Length compared with width", 1.5, 10, 0.1, "×"), ("fins", "Tail", list(FINS))],
    "Drop": [("fuse", "When it goes off", BOMB_FUSES), ("height", "Dropped from", 20, 8000, 10, "m")],
    "Tech": [("hardnose", "Hardened nose"), ("spin", "Spinning fins (falls straighter)"), ("scream", "Siren (screams as it falls)"), ("guide", "Guidance", list(STEER)), ("boost", "Rocket motor in the tail (hits harder)")],
}


def bomb_size(d):
    """(length, width) in metres, without the tail."""
    s = d["share"] / 100
    if d["fill"].startswith(("Bundle", "Smoke", "Flare")):
        s = max(s, 0.5)
    m3 = d["weight"] / 1000 * (s / 1.5 + (1 - s) / 7.85) * 1.12
    slim = 1.15 if d["body"].startswith("Round") else d["slim"]
    wide = (4 * m3 / math.pi / slim / (0.66 if d["body"] in ("Teardrop", "Slim and pointed", "Round (old style)") else 0.88)) ** (1 / 3)
    return wide * slim, wide


def bomb_calc(d):
    w, h = d["weight"], d["height"]
    pen, boom, use, *_ = BOMB_FILLS[d["fill"]]
    drag = BODIES[d["body"]][0]
    slow, scatter = FINS[d["fins"]]
    long, wide = bomb_size(d)
    q = w * d["share"] / 100
    vt = 235 * (w / 100) ** 0.13 * drag * slow * (0.85 + 0.15 * min(1.4, d["slim"] / 4.5))
    hit = vt * math.sqrt(1 - math.exp(-19.62 * h / vt**2))
    if d["boost"]:
        hit = math.hypot(hit, 190)
    fall = vt / 9.81 * math.acosh(math.exp(min(50, 9.81 * h / vt**2)))
    m = d["m_guns"]
    hard = (1.15 if d["hardnose"] else 1) * max(0.2, 1 - 0.012 * max(0, d["share"] - 12))
    beats = 15 * w**0.36 * (hit / 250) ** 1.4 * pen * hard * (1.3 if m else 1) * (0.5 if d["fuse"] == IMPACT and pen > 0.3 else 1 if d["fuse"] == DELAY else 0.1)
    hurt = 9 * q**0.36 * boom * (1.08 if d["fuse"] == TIMED else 0.8 if d["fuse"] == DELAY else 1) * (1.2 if m else 1)
    water = d["fuse"] == BOMB_FUSES[3]
    if water:
        hurt *= 0.32
    crater = 0 if d["fuse"] == TIMED or water or d["fill"] in ("Smoke", "Flare", "Fire") else 1.5 * q**0.34 * (1.35 if d["fuse"] == DELAY else 1)
    miss = max(3, h * 0.055 * scatter * (0.75 if d["spin"] else 1) * (1 if w > 40 else 1.15) * (0.5 if m else 1) * STEER[d["guide"]][0])
    gear = (30 + 0.03 * w) * (d["guide"] != FREE) + 0.14 * w * d["boost"]
    parts = {"Casing": w - q - gear, "Filling": q, **({"Tech": gear} if gear else {})}
    bad, warn = [], []
    if gear and w - q - gear < 0.12 * w:
        bad.append("No room left for the guidance or the rocket. Make the bomb heavier, or use less filling.")
    if d["guide"] != FREE and d["fins"] in ("None (tumbles)", "Parachute"):
        bad.append("It can't steer without proper fins.")
    if d["guide"] == "Steered by radio":
        warn.append("The aircraft has to stay and steer it all the way down.")
    elif d["guide"] == "Television camera":
        warn.append("The camera sees nothing at night or through cloud.")
    if d["fill"] == "Armour-piercing" and d["share"] > 25:
        bad.append("The casing is too thin to go through armour. Use 25% filling or less.")
    elif d["share"] > 80:
        bad.append("The casing is too thin to hold together when dropped.")
    least = {"Atomic": 2500, "Hydrogen (thermonuclear)": 4500}.get(d["fill"], 0)
    if w < least:
        bad.append(f"The first ones can't be made this small. It needs at least {least:,} kg.")
    if d["slim"] > 8.5 and not d["body"].startswith("Round"):
        warn.append("So long and thin that it may snap when it lands.")
    if d["fins"].startswith("None"):
        warn.append("Without fins it tumbles, so it could land on its side and not go off.")
    if d["fins"] == "Parachute" and beats and pen > 0.3:
        warn.append("It falls too slowly to go through anything.")
    if d["fill"].startswith("Depth") != water:
        warn.append("It needs to go off underwater to hurt a U-boat." if not water else "This fuse only works in water.")
    if hurt > h * 0.9 and d["fins"] != "Parachute" and d["fill"] not in ("Smoke", "Flare"):
        warn.append("Dropped this low, the blast could catch the aircraft too.")
    if d["fill"] == "Flare" and d["fins"] != "Parachute":
        warn.append("Without a parachute, a flare only burns for a moment in the air.")
    if w > 1500:
        warn.append("Only giant bombers and zeppelins can lift it.")
    big = BOMB_FILLS[d["fill"]][5]
    kind = ("Heavy " + big if w >= 400 and d["fill"] != "Flare" else big).capitalize()
    if m:
        warn.append("Imbued bombs steer themselves towards the target. The magic goes with the bang.")
    power = min(60, 4 * q**0.4 * boom**0.5) * use + min(1, beats / 160) * 30 + max(0, 12 - miss / 15)
    hours = (10 + w * 0.5) * m
    return dict(ok=not bad, bad=bad, warn=warn, parts=parts, capacity=w, total=w, spare=0, type=kind, long=long, wide=wide, fall=fall, hit=hit, pen=beats, blast=hurt, crater=crater, miss=miss, power=power * (3 ** (1 / 3) if m else 1),
        hours=hours, years=mage_time(hours, d["mages"]), months=0, cost=0.004 + w * 0.0009 * (1.6 if d["hardnose"] else 1) + STEER[d["guide"]][1] * (0.6 + w / 2500) + 0.002 * w * d["boost"], fillkg=q)


def bomb_stats(d, r, money, imbue):
    area = {"Smoke": "Smoke cloud across", "Flare": "Lights up an area across"}.get(d["fill"], "Danger area across" if not d["fill"].startswith("Depth") else "Cracks U-boats within")
    wide = r["blast"] * {"Smoke": 4, "Flare": 40}.get(d["fill"], 1 if d["fill"].startswith("Depth") else 2)
    size = f"{r['long']:.1f} m × {r['wide'] * 100:.0f} cm" if r["long"] >= 1 else f"{r['long'] * 100:.0f} × {r['wide'] * 100:.0f} cm"
    return [("Weight", kilos(d["weight"])), ("Filling", kilos(r["fillkg"])), ("Size", size), ("Falls for", f"{r['fall']:.0f} seconds"), ("Hits at", f"{r['hit'] * 3.6:.0f} km/h"), ("Steel beaten", f"{r['pen']:.0f} mm" if r["pen"] >= 2 else "None"),
            (area, f"{wide:,.0f} m"), ("Crater across", f"{r['crater']:.0f} m" if r["crater"] >= 1 else "None"), ("Usually lands within", f"{r['miss']:.0f} m"), ("Cost", each(r["cost"])), ("Imbuing time", imbue(r)), ("Combat rating", f"{r['power']:.0f}")]


def bomb_card(d, r):
    return [f"**Shape:** {d['body'].split(' (')[0].lower()}, {d['fins'].split(' (')[0].lower()}  ", f"**Goes off:** {d['fuse'].lower()}  ", f"**Dropped from:** {d['height']:,} m  "]


def bomb_side(d, cx, cy, scale=1.0, plain=False):
    """The bomb lying on its side, nose to the right, centred on a point. Also used under aircraft."""
    long, wide = (v * scale for v in bomb_size(d))
    _, nose, sharp, tail = BODIES[d["body"]]
    _, _, _, col, band, _ = BOMB_FILLS[d["fill"]]
    x0 = cx - long / 2
    r = wide / 2
    s = []
    fl = max(long * 0.28, wide * 0.8)
    if d["fins"] == "Parachute" and not plain:
        px = x0 - long * 0.9
        s += [line([(x0, cy), (px, cy + wide * k)], "#6B6351", 1) for k in (-1.3, -0.6, 0, 0.6, 1.3)]
        s.append(poly([(px, cy - wide * 1.4)] + [(px - wide * 0.9 * math.sin(q * math.pi / 12), cy - wide * 1.4 * math.cos(q * math.pi / 12)) for q in range(13)], PALE))
    elif not d["fins"].startswith("None"):
        a = x0 - fl * 0.35
        for sg in (-1, 1):
            s.append(poly([(x0 + fl * 0.55, cy + sg * r * 0.55), (a + fl * 0.35, cy + sg * r * 1.05), (a, cy + sg * r * 1.05), (a, cy + sg * r * 0.1), (x0 + fl * 0.3, cy)], STEEL))
        if d["fins"].endswith("ring"):
            s.append(rect(a - fl * 0.02, cy - r * 1.12, a + fl * 0.26, cy + r * 1.12, STEEL))
        else:
            s.append(rect(a, cy - r * 0.06, x0 + fl * 0.4, cy + r * 0.06, INK))
    stern = 0.0 if d["body"].startswith("Round") else 0.28 if tail > 0.2 else 0.7
    s.append(poly(profile(x0, cy, long, wide, nose, sharp, tail, stern), col))
    if not plain:
        x = x0 + long * (1 - nose) - wide * 0.05
        s.append(rect(x - wide * 0.16, cy - r * 1.005, x, cy + r * 1.005, band))
        if d["fill"].startswith("Bundle"):
            s += [line([(x0 + long * tail, cy + r * k), (x0 + long * (1 - nose), cy + r * k)], INK, 1) for k in (-0.6, -0.2, 0.2, 0.6)]
        s += [("thick", [(cx - wide * 0.14, cy + r), (cx - wide * 0.14, cy + r * 1.22), (cx + wide * 0.14, cy + r * 1.22), (cx + wide * 0.14, cy + r)], INK, wide * 0.05)]
        if d["hardnose"]:
            tip = [p for p in profile(x0, cy, long, wide, nose, sharp) if p[0] >= x0 + long * (1 - nose * 0.45)]
            s.append(poly(tip, "#D7DBDD"))
        elif d["fuse"] != DELAY:
            s.append(rect(x0 + long - wide * 0.04, cy - r * 0.16, x0 + long + wide * 0.10, cy + r * 0.16, BRASS))
        if d["scream"]:
            s += [rect(x0 + long * 0.45, cy - r * 1.32, x0 + long * 0.45 + wide * 0.5, cy - r * 0.96, "#B5472F"), oval(x0 + long * 0.45 + wide * 0.5, cy - r * 1.14, wide * 0.05, r * 0.24, INK)]
    return s


def bomb_views(d, r):
    long, wide = r["long"], r["wide"]
    s = bomb_side(d, 0, 0)
    under = -wide * 0.95
    if max(long, wide) > 0.9:
        s += person(-long * 0.5 - (long * 0.9 + wide * 0.9 if d["fins"] == "Parachute" else max(long * 0.10, wide * 0.3)) - 0.7, -wide / 2)
        s += ruler(-long / 2, under - 0.05, 1.0)
    else:
        s += ruler(-long / 2, under, 0.5 if long > 0.35 else 0.2)
    # cut open
    _, nose, sharp, tail = BODIES[d["body"]]
    inside = {"Fire": "#E07B2E", "Smoke": "#E9E6DC", "Flare": "#F6E7A0"}.get(d["fill"], "#D9A441")
    stern = 0.0 if d["body"].startswith("Round") else 0.28 if tail > 0.2 else 0.7
    f = 0.35 + 0.6 * (d["share"] / 100) ** 0.6
    v = [poly(profile(-long / 2, 0, long, wide, nose, sharp, tail, stern), "#9BA1A6")]
    a, b = -long / 2 + long * (0.06 + 0.3 * (1 - f)), long / 2 - long * (0.05 + 0.45 * (1 - f))
    if d["fill"].startswith("Bundle"):
        k = 5
        st = wide * 0.86 / k
        for i in range(max(1, int(long * (1 - nose * 0.5 - tail * 0.5) / (st * 2.1)))):
            for j in range(k):
                v.append(poly(profile(-long / 2 + long * tail * 0.6 + i * st * 2.1, (j - (k - 1) / 2) * st, st * 1.9, st * 0.8, 0.4, 0.4, 0.3, 0.3, 5), "#B5472F"))
    else:
        v.append(poly(profile(a, 0, b - a, wide * f, min(0.7, nose), sharp, tail * 0.8, max(0.2, stern)), inside))
    if d["fuse"] == DELAY:
        v.append(rect(a - wide * 0.10, -wide * 0.10, a + wide * 0.22, wide * 0.10, BRASS))
    else:
        v.append(rect(b - wide * 0.12, -wide * 0.07, long / 2 + wide * 0.02, wide * 0.07, BRASS))
    lift = wide * 1.9  # the cut-open one goes above
    for kind, p, *st in v:
        s.append((kind, (p[0], p[1] + lift, p[2], p[3] + lift) if kind == "oval" else [(x, y + lift) for x, y in p], *st))
    return [("Side and inside", s, False)]


# --- torpedoes ---------------------------------------------------------------------------------------------------
MOTORS = {  # range, extra weight, wake, note
    "Compressed air": (0.42, 1.0, "Bubbles"), "Heated air and steam": (1.0, 1.0, "Bubbles"), "Electric (no bubbles)": (0.36, 1.15, "None"), "Pure oxygen (experimental)": (2.3, 1.1, "Very faint"),
}
EARS = {"Listens for propellers": (1.0, 0), "Pings (active sonar)": (1.10, 3), "Follows the wake": (1.16, 2)}  # chance to hit, cost
BOTH = ["Backup (if the first finds nothing)", "Double check (ignores decoys)"]
LOST = ["Blows itself up", "Searches again"]
TORP_AUX = {"None": (1, 0, 0), "Noise maker (fools enemy ears)": (1.04, 20, 0.8), "Hardened casing (survives near misses)": (1.05, 60, 0.6), "Rubber coat (harder to hear)": (1.06, 25, 1.0)}  # chance, kg, cost
TORP = dict(kind="Torpedo", name="New torpedo", nation="Union", dia=53, length=7.2, motor="Heated air and steam", speed=40, warhead=280, depth=4, fuse="When it hits", pattern="Straight", airdrop=False, gyro=True, listen=False, cutter=False, seek="Listens for propellers", seek2="None", both=BOTH[0], lost=LOST[0], aux="None", swift=0, agile=0, **MAGIC)
TORP_FUSES = ["When it hits", "Magnetic (under the keel)"]
PATTERNS = ["Straight", "Zigzag", "Circles (for convoys)"]
TORP_PRESETS = {
    "Steam torpedo": dict(TORP),
    "Homing torpedo": dict(TORP, motor="Electric (no bubbles)", speed=25, listen=True),
    "Aircraft torpedo": dict(TORP, dia=45, length=4.9, speed=35, warhead=180, airdrop=True),
    "Electric torpedo": dict(TORP, motor="Electric (no bubbles)", speed=30),
    "Heavy torpedo": dict(TORP, dia=61, length=8.6, speed=42, warhead=480),
    "Convoy torpedo": dict(TORP, speed=30, pattern="Circles (for convoys)"),
    "Oxygen torpedo": dict(TORP, dia=61, length=9, motor="Pure oxygen (experimental)", speed=48, warhead=490),
    "Short-range torpedo": dict(TORP, dia=45, length=4.6, speed=44, warhead=160),
}
TORP_TABS = {
    "Design": [("dia", "Width", 25, 90, 1, "cm"), ("length", "Length", 2, 12, 0.1, "m"), ("motor", "Engine", list(MOTORS)), ("speed", "Speed", 15, 70, 1, "knots"), ("warhead", "Warhead", 20, 1500, 5, "kg")],
    "Aiming": [("fuse", "When it goes off", TORP_FUSES), ("depth", "Depth it runs at", 1, 15, 0.5, "m"), ("pattern", "Path", PATTERNS)],
    "Tech": [("gyro", "Gyroscope (can turn after launch)"), ("airdrop", "Strengthened to drop from aircraft"), ("cutter", "Net cutter on the nose"), ("listen", "Steers itself to the target")],
    "Seeker": [("seek", "First seeker", list(EARS)), ("seek2", "Second seeker", ["None", *EARS]), ("both", "The second one is for", BOTH), ("lost", "If it loses the target", LOST), ("aux", "Extra part", list(TORP_AUX)), *TUNE],
}


def torp_calc(d):
    D, L, v = d["dia"] / 100, d["length"], d["speed"]
    m3 = math.pi / 4 * D * D * L * 0.92
    kg = m3 * 1040
    far, heavy, wake = MOTORS[d["motor"]]
    shell = kg * (0.40 + 0.06 * d["airdrop"])
    motor = kg * 0.118 * (v / 44) ** 3 * heavy / (2 if d["m_engine"] else 1)
    quick, longer, turns = tuning(d)
    also = d["listen"] and d["seek2"] not in ("None", d["seek"])
    better, more, dear = TORP_AUX[d["aux"]]
    extra = more + 40 * also + 12 * d["gyro"] + 14 * d["cutter"] + 40 * d["listen"] + 8 * (d["pattern"] != "Straight") + 10 * d["fuse"].startswith("Magnetic")
    fuel = kg - shell - motor - d["warhead"] - extra
    parts = {"Casing": shell, "Engine": motor, "Warhead": d["warhead"], "Extras": extra, "Fuel": max(0, fuel)}
    total = sum(parts.values())
    reach = max(0, fuel) * 0.0141 * far * (0.533 / D) ** 2 * (44 / v) ** 2 / (0.45 + 0.55 * L / 7.2) * longer
    v *= quick
    m = d["m_guns"]
    hole = 0.42 * d["warhead"] ** 0.5 * (1.25 if d["fuse"].startswith("Magnetic") else 1) * (1.4 if m else 1)
    sinks = 32 * d["warhead"] ** 1.0 * (1.35 if d["fuse"].startswith("Magnetic") else 1) * (1.6 if m else 1)
    seen = {"Bubbles": 0.0, "Very faint": 0.7, "None": 1.0}[wake]
    chance = 0.75 * (v / (v + 18)) * (1 + 0.12 * seen + 0.05 * d["gyro"] + 0.10 * (d["pattern"] != "Straight") + 0.35 * d["listen"] + 0.4 * m) * turns * better
    if d["listen"]:
        chance *= EARS[d["seek"]][0] * ((1.10 if d["both"] == BOTH[1] else 1.06) if also else 1) * (1.04 if d["lost"] == LOST[1] else 1)
    slim = L / D
    bad, warn = [], []
    if fuel <= 0:
        bad.append(f"No room left for fuel: {-fuel:,.0f} kg over. Make it bigger, slower or shrink the warhead.")
    elif reach < 1:
        warn.append("It runs out in under a kilometre.")
    if slim < 6:
        bad.append("Too short and fat to run straight.")
    if slim > 21:
        bad.append("Too long and thin: it would snap on launch.")
    if v > 52:
        warn.append("Faster than any 1920s torpedo.")
    if d["fuse"].startswith("Magnetic"):
        warn.append("Magnetic fuses are unreliable. Some go off early, some never.")
    if d["depth"] > 9:
        warn.append("Running this deep, it passes under most ships.")
    elif d["depth"] < 2:
        warn.append("Running this shallow, waves can throw it off course.")
    if d["listen"] and d["lost"] == LOST[1]:
        warn.append("When it searches again, it may find one of your own ships.")
    if also and D < 0.45:
        bad.append("Two seekers don't fit in a torpedo under 45 cm wide.")
    if d["motor"].startswith("Pure"):
        warn.append("Pure oxygen gives a huge range, but one spark on board could sink your own ship.")
    kind = "Aircraft torpedo" if d["airdrop"] else "Heavy torpedo" if D >= 0.58 else "Light torpedo" if D < 0.48 else "Torpedo"
    n = (m + d["m_engine"]) / 3
    power = (min(1, d["warhead"] / 500) * 40 + min(1, reach / 20) * 20 + chance * 40) * 3**n
    hours = (60 + kg * 0.4) * m + motor * 4 * d["m_engine"]
    return dict(ok=not bad, bad=bad, warn=warn, parts=parts, capacity=max(kg, 1), total=total, spare=0 if fuel >= 0 else fuel, type=kind, kg=kg, reach=reach, hole=hole, sinks=sinks, wake=wake, chance=min(0.97, chance), power=power,
        hours=hours, years=mage_time(hours, d["mages"]), months=0, cost=kg * 0.0045 * heavy * (2.5 if d["motor"].startswith("Pure") else 1) + 0.4 * d["gyro"] + 2 * d["listen"] + dear + d["listen"] * EARS[d["seek"]][1] + also * (2 + EARS.get(d["seek2"], (1, 0))[1]), kn=v)


def torp_stats(d, r, money, imbue):
    return [("Weight", kilos(r["kg"])), ("Warhead", kilos(d["warhead"])), ("Speed", f"{r['kn']:.0f} knots"), ("Range", f"{r['reach']:.1f} km"), ("Hole it makes", f"{r['hole']:.0f} m across"), ("One hit sinks ships up to", f"{round(r['sinks'], -2):,.0f} t"), ("Trail in the water", r["wake"]),
            ("Time to run 2 km", f"{2000 / (r['kn'] * 0.5144):.0f} seconds" if r["reach"] >= 2 else "Can't reach"), ("Hits a moving ship", f"{r['chance'] * 100:.0f}% of the time"), ("Cost", f"{r['cost']:,.1f}k each"), ("Imbuing time", imbue(r)), ("Combat rating", f"{r['power']:.0f}")]


def torp_card(d, r):
    return [f"**Size:** {d['length']:g} m long, {d['dia']} cm wide  ", f"**Engine:** {d['motor'].split(' (')[0].lower()}  ", f"**Goes off:** {d['fuse'].lower()}, running {d['depth']:g} m deep  ", f"**Path:** {d['pattern'].split(' (')[0].lower()}  "]


def torp_side(d, x0, cy, plain=False):
    """Tail at x0, nose to the right."""
    L, D = d["length"], d["dia"] / 100
    col = NATIONS[d["nation"]]["dark"] if d["nation"] in NATIONS else STEEL
    r = D / 2
    s = [oval(x0 - D * 0.05, cy, D * 0.07, r * 0.85, "#B08A3C"), oval(x0 - D * 0.24, cy, D * 0.07, r * 0.85, "#B08A3C")]
    for sg in (-1, 1):
        s.append(poly([(x0 + D * 1.1, cy + sg * r * 0.7), (x0 + D * 0.5, cy + sg * r * 1.25), (x0 + D * 0.15, cy + sg * r * 1.25), (x0 + D * 0.1, cy + sg * r * 0.2)], STEEL))
    s.append(poly(profile(x0, cy, L, D, 0.55 * D / L * 1.2, 0.05, 1.9 * D / L, 0.18), "#7C838B"))
    if not plain:
        w = min(L * 0.4, d["warhead"] / 1650 / (math.pi / 4 * D * D) + D * 0.25)
        tip = [p for p in profile(x0, cy, L, D, 0.55 * D / L * 1.2, 0.05) if p[0] >= x0 + L * (1 - 0.66 * D / L) - 1e-6]
        s += [rect(x0 + L - w, cy - r, x0 + L - 0.66 * D, cy + r, col), poly(tip, col), rect(x0 + L - w - D * 0.12, cy - r * 1.01, x0 + L - w, cy + r * 1.01, "#B5472F")]
        s += [line([(x0 + L * k, cy - r), (x0 + L * k, cy + r)], "#4B4F54", 1) for k in (0.38, 0.52)]
        if d["cutter"]:
            s.append(poly([(x0 + L - D * 0.05, cy + r * 0.2), (x0 + L + D * 0.45, cy + r * 0.7), (x0 + L + D * 0.2, cy), (x0 + L + D * 0.45, cy - r * 0.7), (x0 + L - D * 0.05, cy - r * 0.2)], "#D7DBDD"))
        else:
            s.append(rect(x0 + L - D * 0.02, cy - r * 0.12, x0 + L + D * 0.16, cy + r * 0.12, BRASS))
        if d["listen"]:
            s += [oval(x0 + L - D * 0.25, cy + sg * r * 0.45, D * 0.06, D * 0.09, "#5FA8A0") for sg in (-1, 1)]
        if d["airdrop"]:
            s.append(poly([(x0 - D * 0.35, cy - r * 1.5), (x0 + D * 0.35, cy - r * 1.5), (x0 + D * 0.35, cy + r * 1.5), (x0 - D * 0.35, cy + r * 1.5), (x0 - D * 0.35, cy + r * 1.3), (x0 + D * 0.2, cy + r * 1.3), (x0 + D * 0.2, cy - r * 1.3), (x0 - D * 0.35, cy - r * 1.3)], "#A5835A"))
    return s


def torp_views(d, r):
    L, D = d["length"], d["dia"] / 100
    s = torp_side(d, 0, D * 0.8) + person(-1.0, 0) + ruler(0, -0.10, 1.0)
    v = [oval(-D * 0.05, 0, D * 0.07, D * 0.42, "#B08A3C"), poly(profile(0, 0, L, D, 0.66 * D / L, 0.05, 1.9 * D / L, 0.18), "#9BA1A6")]
    p, total = r["parts"], max(1, r["total"])
    x, end = L * 0.05 + D * 0.6, L - D * 0.72
    usable = end - x
    inner = p["Engine"] + p["Fuel"] + p["Warhead"] + p["Extras"] + 1
    for name, col in (("Engine", "#B5472F"), ("Extras", "#8B5E83"), ("Fuel", "#5FA8A0"), ("Warhead", "#D9A441")):
        w = usable * p[name] / inner
        if w > 0.01:
            v.append(rect(x, -D * 0.36, x + w - 0.01, D * 0.36, col))
        x += w
    v.append(rect(L - D * 0.5, -D * 0.06, L, D * 0.06, BRASS))
    return [("Side", s, False), ("Inside", v, False)]


# --- the list that vehicles load from ----------------------------------------------------------------------------
KEYS = {"shell": "Shell", "shell2": "Shell", "secshell": "Shell", "bomb": "Bomb", "torp": "Torpedo", "airbomb": "Bomb", "airbomb2": "Bomb", "airtorp": "Torpedo", **{f"plane{i}": "Aircraft" for i in range(1, 9)}}  # eight air wings at most
BUILDERS = {"Shell": (SHELL, SHELL_PRESETS, SHELL_TABS), "Bomb": (BOMB, BOMB_PRESETS, BOMB_TABS), "Torpedo": (TORP, TORP_PRESETS, TORP_TABS)}
LIBRARY = {k: {n: dict(p, name=n) for n, p in v[1].items()} for k, v in BUILDERS.items()}
MENUS = {}  # kind: (name of the standard one, the choices in its menu), for the parts that vehicles are built from
EXTRA = {k: {} for k in BUILDERS}  # designs that arrived inside someone's saved ship
SHELLS, SHELLS2, BOMBS, BOMBS2, TORPS, PLANES = [], [], [], [], [], []  # the choices in the menus; changed in place so every menu sees it


def tidy(v, lo, hi, step):
    """Keeps a number inside its slider's range and on its step."""
    v = min(hi, max(lo, round(round(v / step) * step, 2)))
    return int(v) if float(step).is_integer() else v


RENAMED = {}  # choices that used to have another name


def clean(raw, default, tabs):
    """Copies a design from a file, checking every value."""
    d = dict(default)
    for key, _, *spec in (row for tab in tabs for row in tab):
        v = raw.get(key, d[key])
        v = RENAMED.get(v, v) if isinstance(v, str) else v
        if not spec:
            d[key] = bool(v)
        elif isinstance(spec[0], list):
            d[key] = v if v in spec[0] else d[key]
        elif isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v):
            d[key] = tidy(v, *spec[:3])
    d["name"] = str(raw.get("name", d["name"])).strip()[:60] or d["name"]
    d["nation"] = raw.get("nation") if raw.get("nation") in NATIONS else next(iter(NATIONS))
    return d


def register(kind, default, presets, tabs, standard=None):
    """Lets another file add its designs to the lists. Aircraft do this, so ships can carry them, and so do engines and other parts. Returns the menu, if there's a standard one."""
    if standard:
        MENUS[kind] = (standard, [])
        TAKEN.append(standard)
    BUILDERS[kind] = (default, presets, tabs)
    LIBRARY[kind] = {n: dict(p, name=n) for n, p in presets.items()}
    EXTRA[kind] = {}
    refresh()
    return MENUS[kind][1] if standard else None


MAGIC_ROWS = [("m_guns", ""), ("m_engine", ""), ("m_armour", ""), ("mages", "", 1, 300, 1, "")]


def clean_ammo(raw):
    default, _, tabs = BUILDERS[raw["kind"]]
    return clean(raw, default, [*tabs.values(), MAGIC_ROWS])


TAKEN = [STD_SHELL, STD_BOMB, STD_TORP, STD_PLANE, NONE]
PATHS = {}  # where each saved one lives


def store(d):
    """Saves a shell, bomb, torpedo or plane in the designs folder, over the old version of the same one."""
    p = PATHS.get((d["kind"], d["name"]))
    if not p:
        stem = re.sub(r"[^\w \-]", "", d["name"]).strip() or d["kind"].lower()
        p, n = SAVES / f"{stem}.json", 2
        while p.exists():
            p, n = SAVES / f"{stem} {n}.json", n + 1
    p.write_text(json.dumps(pack(d), indent=2, ensure_ascii=False), encoding="utf-8")
    refresh()


def refresh():
    """Reads your saved shells, bombs, torpedoes and planes again."""
    PATHS.clear()
    found = []
    for p in sorted(SAVES.glob("*.json")) if SAVES.is_dir() else []:
        try:
            raw = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(raw, dict) and raw.get("kind") in BUILDERS:
                found.append((p, raw))
        except (OSError, ValueError):
            continue  # a broken file shouldn't stop the program
    for kind, (_, presets, _) in BUILDERS.items():  # planes come last, because they load the others
        LIBRARY[kind] = {n: dict(p, name=n) for n, p in presets.items()}
        for p, raw in found:
            if raw["kind"] == kind:
                try:
                    d = clean_ammo(raw)
                except (ValueError, TypeError):
                    continue
                if d["name"] not in presets and d["name"] not in TAKEN:
                    LIBRARY[kind][d["name"]] = d
                    PATHS[kind, d["name"]] = p
        for n, d in EXTRA[kind].items():
            LIBRARY[kind].setdefault(n, d)
        fill_lists()


def fill_lists():
    SHELLS[:] = [STD_SHELL, *LIBRARY["Shell"]]
    SHELLS2[:] = [NONE, *LIBRARY["Shell"]]
    BOMBS[:] = [STD_BOMB, *LIBRARY["Bomb"]]
    BOMBS2[:] = [NONE, *BOMBS]
    TORPS[:] = [STD_TORP, *LIBRARY["Torpedo"]]
    PLANES[:] = [STD_PLANE, *LIBRARY.get("Aircraft", {})]
    for kind, (standard, menu) in MENUS.items():
        menu[:] = [standard, *LIBRARY.get(kind, {})]


def used_by(d, used):
    """Collects your own designs that this one loads, and whatever those load."""
    for key, kind in KEYS.items():
        n = d.get(key)
        if n in LIBRARY.get(kind, {}) and n not in BUILDERS[kind][1] and (kind, n) not in used:
            used[kind, n] = LIBRARY[kind][n]
            used_by(LIBRARY[kind][n], used)
    return used


def pack(d):
    """A design ready to save, with its own planes and ammunition inside, so friends can open it."""
    used = used_by(d, {})
    return dict(d, loaded=list(used.values())) if used else dict(d)


def unpack(raw):
    """Adds the planes and ammunition inside a saved design to the lists. Yours is kept if you have the same one."""
    raw, renamed = dict(raw), {}
    inside = [a for a in (raw.get("loaded") if isinstance(raw.get("loaded"), list) else []) if isinstance(a, dict) and isinstance(a.get("kind"), str) and a["kind"] in BUILDERS]

    def follow(x):
        for key, kind in KEYS.items():
            if isinstance(x.get(key), str) and (kind, x[key]) in renamed:
                x[key] = renamed[kind, x[key]]

    for a in sorted(inside, key=lambda a: a["kind"] in ("Aircraft", "Turret")):  # planes and turrets last, once what they load is known
        a = dict(a)
        follow(a)
        a = clean_ammo(a)
        kind, old = a["kind"], a["name"]
        if old in BUILDERS[kind][1] or old in TAKEN:
            continue
        mine, n = LIBRARY[kind].get(old), 2
        if mine and mine["nation"] == a["nation"]:
            continue
        while a["name"] in LIBRARY[kind] and LIBRARY[kind][a["name"]] != a:
            a["name"], n = f"{old[:54]} ({n})", n + 1
        EXTRA[kind][a["name"]] = a
        renamed[kind, old] = a["name"]
        refresh()
    follow(raw)
    return raw


SAME = SimpleNamespace(weight=1.0, speed=1.0, reach=1.0, pen=1.0, blast=1.0, both=False)


def score(fx):
    """How useful the shells are in a fight; 1 is standard."""
    return math.sqrt(0.45 * min(1.8, fx.pen) + 0.55 * min(1.8, fx.blast))


def shells(d, first="shell", second="shell2"):
    """The effect of the shells a vehicle has loaded. With two types, it uses the better one for each job."""
    a = LIBRARY["Shell"].get(d.get(first))
    fx = shell_fx(a) if a else SAME
    b = LIBRARY["Shell"].get(d.get(second)) if second else None
    if b:
        g = shell_fx(b)
        fx = SimpleNamespace(weight=(fx.weight + g.weight) / 2, speed=fx.speed, reach=fx.reach, pen=max(fx.pen, g.pen), blast=max(fx.blast, g.blast), both=True)
    return fx


def shell_faults(d, bad, first="shell", second="shell2"):
    for key in (first, second):
        a = LIBRARY["Shell"].get(d.get(key)) if key else None
        if a and not shell_calc(a)["ok"]:
            bad.append(f"The shell “{a['name']}” doesn't work yet. Open it and fix it, or load another.")


def shell_note(fx):
    return f"Range: {percent(fx.reach).lower()}. Armour beaten: {percent(fx.pen).lower()}. Blast: {percent(fx.blast).lower()}."


def bomb_load(d, kg):
    """What a bomb load comes to: how many, their real weight, and how useful they are compared with standard bombs."""
    b = LIBRARY["Bomb"].get(d.get("bomb"))
    if not b:
        n = round(kg / 100) if kg >= 100 else int(kg > 0)
        return SimpleNamespace(design=dict(BOMB, weight=min(100, max(2, kg or 2))), n=n, kg=kg, use=1.0, name=STD_BOMB, ok=True, one=100, note=f"{n} standard bombs." if n else "No bombs carried.")
    r = bomb_calc(b)
    n = int(kg // b["weight"])
    _, boom, use, *_ = BOMB_FILLS[b["fill"]]
    worth = use * (b["share"] / 45) ** 0.25 * (1 + 0.25 * min(1, r["pen"] / 120)) * (1.25 if b["m_guns"] else 1) * (0.9 + 0.1 * min(2, r["blast"] / 35)) * (1 if b["guide"] == FREE else 1.3)
    text = f"{n} × {b['name']}, {n * b['weight']:,} kg in all." if n else f"No bombs carried yet. Each weighs {b['weight']:,} kg."
    return SimpleNamespace(design=b, n=n, kg=n * b["weight"], use=worth, name=b["name"], ok=r["ok"], one=b["weight"], note=text)


def bomb_faults(b, kg, bad):
    if not b.ok:
        bad.append(f"The bomb “{b.name}” doesn't work yet. Open it and fix it, or load another.")
    if kg and not b.n:
        bad.append(f"One “{b.name}” weighs {b.one:,} kg, so none fit in this bomb load. Raise it.")


STD_AIR_TORP = dict(TORP_PRESETS["Aircraft torpedo"], length=4.6)


def torpedo(d, air=False):
    """The torpedo a vehicle has loaded, with its weight and how useful it is compared with a standard one."""
    t = LIBRARY["Torpedo"].get(d.get("torp"))
    if not t:
        return SimpleNamespace(design=STD_AIR_TORP if air else TORP, kg=730 if air else 1600, dia=45 if air else 53, long=4.6 if air else 7.2, use=1.0, name=STD_TORP, ok=True, air=True, note="Standard torpedoes.")
    r = torp_calc(t)
    base = 180 if air else 280
    use = (t["warhead"] / base) ** 0.45 * max(0.1, r["reach"] / 7) ** 0.12 * (r["chance"] / 0.54) ** 0.6 * (1.3 if t["m_guns"] else 1)
    return SimpleNamespace(design=t, kg=r["kg"], dia=t["dia"], long=t["length"], use=use, name=t["name"], ok=r["ok"], air=t["airdrop"], note=f"{t['name']}: {r['kn']:.0f} knots, {r['reach']:.1f} km, {t['warhead']} kg warhead, {r['kg']:,.0f} kg each.")


def torp_faults(t, bad):
    if not t.ok:
        bad.append(f"The torpedo “{t.name}” doesn't work yet. Open it and fix it, or load another.")


def loaded(d, *keys):
    """A line for the lore card saying what is loaded."""
    names = [d[k] for k in keys if d[k] not in (STD_SHELL, STD_BOMB, STD_TORP, NONE)]
    return [f"**Loaded with:** {', '.join(dict.fromkeys(names))}  "] if names else []


SHELL_ROWS = [("shell", "Main shell", SHELLS), ("shell2", "Second type (carried as well)", SHELLS2)]
BULLETS = {"Ball (plain bullets)": 1.0, "Tracer": 1.04, "Armour-piercing": 1.06, "Fire bullets": 1.10, "Exploding bullets": 1.10, "Mixed belt": 1.12}
BALL = "Ball (plain bullets)"
BULLET_ROW = ("bullets", "Machine gun bullets", list(BULLETS))
refresh()
