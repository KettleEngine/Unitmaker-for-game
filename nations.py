"""Nations and their flags. Use the Nations button in the window to add your own; they are kept in nations.json."""
import functools
import json
import math
import random
import re
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
PLAIN = {"prefix": "", "hull": "#6D7A83", "upper": "#8F9CA5", "dark": "#2E363B", "skin": "#B4BAB9", "army": "#7C7F5C", "deck": "#B99A6B",
         "roundel": ["#444444", "#EEEEEE", "#444444"], "flags": {}, "first": ["New"], "second": ["Hope"]}
SERVICES = ("navy", "air", "army")
FILE = HERE / "nations.json"


def load_nations():
    """Reads nations.json, falling back to the last good copy if it has been damaged."""
    for f in (FILE, FILE.with_suffix(".backup.json")):
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
            good = {str(k): {**PLAIN, **v} for k, v in data.items() if isinstance(v, dict)}
        except (OSError, ValueError, AttributeError):
            continue
        if good:
            return good
    return {"Nation": dict(PLAIN)}


NATIONS = load_nations()


def save_nations():
    """Writes nations.json, keeping the previous version as a backup."""
    text = json.dumps(NATIONS, indent=2, ensure_ascii=False)
    if FILE.exists():
        FILE.with_suffix(".backup.json").write_bytes(FILE.read_bytes())
    new = FILE.with_suffix(".new")
    new.write_text(text, encoding="utf-8")
    new.replace(FILE)


COLOURS = dict(black="#000000", white="#FFFFFF", red="#FF0000", green="#008000", blue="#0000FF", yellow="#FFFF00", gold="#FFD700", orange="#FFA500", purple="#800080", navy="#000080",
               maroon="#800000", silver="#C0C0C0", gray="#808080", grey="#808080", darkred="#8B0000", crimson="#DC143C", darkgreen="#006400", darkblue="#00008B", royalblue="#4169E1",
               skyblue="#87CEEB", lightblue="#ADD8E6", teal="#008080", olive="#808000", lime="#00FF00", cyan="#00FFFF", aqua="#00FFFF", magenta="#FF00FF", fuchsia="#FF00FF", pink="#FFC0CB",
               brown="#A52A2A", tan="#D2B48C", beige="#F5F5DC", ivory="#FFFFF0", khaki="#F0E68C", violet="#EE82EE", indigo="#4B0082", firebrick="#B22222", forestgreen="#228B22",
               steelblue="#4682B4", dimgray="#696969", dimgrey="#696969", darkgray="#A9A9A9", lightgray="#D3D3D3", whitesmoke="#F5F5F5", tomato="#FF6347", goldenrod="#DAA520")


def colour(text, gradients=None):
    """Any SVG colour as #RRGGBB, or None for no colour."""
    t = (text or "").strip().lower()
    if t in ("none", "transparent", ""):
        return None
    m = re.match(r"url\(\s*['\"]?#([^'\")]+)", t)
    if m:
        return (gradients or {}).get(m.group(1), "#888888")
    if re.fullmatch(r"#[0-9a-f]{3,8}", t):
        t = t[1:]
        t = "".join(c * 2 for c in t[:3]) if len(t) < 6 else t[:6]
        return "#" + t.upper()
    if t.startswith("rgb"):
        v = [float(x) * (2.55 if p else 1) for x, p in re.findall(r"([\d.]+)(%?)", t[t.find("(") :])[:3]]
        return "#%02X%02X%02X" % tuple(max(0, min(255, round(x))) for x in v) if len(v) == 3 else "#888888"
    return COLOURS.get(t, "#000000" if t == "currentcolor" else "#888888")


def random_name(nation):
    n = NATIONS[nation]
    return f"{random.choice(n['first'])} {random.choice(n['second'])}"


# --- a small SVG reader: enough for flags (shapes, paths, groups and transforms) ---
NUM = re.compile(r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?")


def nums(s):
    return [float(x) for x in NUM.findall(s or "")]


def mul(a, b):
    return (a[0] * b[0] + a[2] * b[1], a[1] * b[0] + a[3] * b[1], a[0] * b[2] + a[2] * b[3], a[1] * b[2] + a[3] * b[3],
            a[0] * b[4] + a[2] * b[5] + a[4], a[1] * b[4] + a[3] * b[5] + a[5])


def matrix(text):
    m = (1, 0, 0, 1, 0, 0)
    for name, args in re.findall(r"(\w+)\s*\(([^)]*)\)", text or ""):
        v = nums(args)
        if name == "translate":
            t = (1, 0, 0, 1, v[0], v[1] if len(v) > 1 else 0)
        elif name == "scale":
            t = (v[0], 0, 0, v[1] if len(v) > 1 else v[0], 0, 0)
        elif name == "rotate":
            a = math.radians(v[0])
            t = (math.cos(a), math.sin(a), -math.sin(a), math.cos(a), 0, 0)
            if len(v) > 2:
                t = mul(mul((1, 0, 0, 1, v[1], v[2]), t), (1, 0, 0, 1, -v[1], -v[2]))
        elif name == "matrix":
            t = tuple(v[:6])
        else:
            continue
        m = mul(m, t)
    return m


def arc(x1, y1, rx, ry, rot, large, sweep, x2, y2):
    if (x1, y1) == (x2, y2) or not rx or not ry:
        return [(x2, y2)]
    p = math.radians(rot)
    c, s = math.cos(p), math.sin(p)
    dx, dy = (x1 - x2) / 2, (y1 - y2) / 2
    u, v = c * dx + s * dy, -s * dx + c * dy
    rx, ry = abs(rx), abs(ry)
    k = u * u / rx**2 + v * v / ry**2
    if k > 1:
        rx, ry = rx * math.sqrt(k), ry * math.sqrt(k)
    top = rx**2 * ry**2 - rx**2 * v**2 - ry**2 * u**2
    q = math.sqrt(max(0, top / (rx**2 * v**2 + ry**2 * u**2))) * (-1 if bool(large) == bool(sweep) else 1)
    cu, cv = q * rx * v / ry, -q * ry * u / rx
    cx, cy = c * cu - s * cv + (x1 + x2) / 2, s * cu + c * cv + (y1 + y2) / 2
    a1 = math.atan2((v - cv) / ry, (u - cu) / rx)
    da = math.atan2((-v - cv) / ry, (-u - cu) / rx) - a1
    if sweep and da < 0:
        da += 2 * math.pi
    if not sweep and da > 0:
        da -= 2 * math.pi
    n = max(3, int(abs(da) / 0.2) + 1)
    return [(cx + rx * math.cos(a1 + da * i / n) * c - ry * math.sin(a1 + da * i / n) * s,
             cy + rx * math.cos(a1 + da * i / n) * s + ry * math.sin(a1 + da * i / n) * c) for i in range(1, n + 1)]


def path(d):
    """[(points, closed)] with every curve flattened."""
    out, pts, x, y, x0, y0, last, ctrl = [], [], 0.0, 0.0, 0.0, 0.0, "", None
    for cmd, args in re.findall(r"([MmLlHhVvCcSsQqTtAaZz])([^MmLlHhVvCcSsQqTtAaZz]*)", d):
        v, up, rel = nums(args), cmd.upper(), cmd.islower()
        if up == "Z":
            if pts:
                out.append((pts, True))
            pts, x, y = [], x0, y0
            continue
        size = {"M": 2, "L": 2, "H": 1, "V": 1, "C": 6, "S": 4, "Q": 4, "T": 2, "A": 7}[up]
        for i in range(0, len(v) - size + 1, size):
            a = v[i : i + size]
            ox, oy = (x, y) if rel else (0, 0)
            if up == "M" and i == 0:
                if len(pts) > 1:
                    out.append((pts, False))
                x, y = a[0] + ox, a[1] + oy
                x0, y0, pts = x, y, [(x, y)]
                continue
            if not pts:
                pts = [(x, y)]
            if up in "ML":
                new = [(a[0] + ox, a[1] + oy)]
            elif up == "H":
                new = [(a[0] + ox, y)]
            elif up == "V":
                new = [(x, a[0] + oy)]
            elif up == "A":
                new = arc(x, y, a[0], a[1], a[2], a[3], a[4], a[5] + ox, a[6] + oy)
            else:
                p = [(a[j] + ox, a[j + 1] + oy) for j in range(0, size, 2)]
                if up in "ST":
                    same = ctrl and last in ("CS" if up == "S" else "QT")
                    p = [(2 * x - ctrl[0], 2 * y - ctrl[1]) if same else (x, y)] + p
                ctrl, b = p[-2], [(x, y)] + p
                deg = len(b) - 1
                new = [tuple(sum(math.comb(deg, j) * (1 - t) ** (deg - j) * t**j * b[j][k] for j in range(deg + 1)) for k in (0, 1)) for t in (n / 10 for n in range(1, 11))]
            pts += new
            x, y = new[-1]
            last = up
    if len(pts) > 1:
        out.append((pts, False))
    return out


def ring(cx, cy, rx, ry):
    n = 36
    return [(cx + rx * math.cos(2 * math.pi * i / n), cy + ry * math.sin(2 * math.pi * i / n)) for i in range(n)]


def clip(pts):
    """Cuts a shape down to the flag's own rectangle (0 to 1 wide, 0 to `top` high)."""

    def run(p, inside, cross):
        out = []
        for a, b in zip(p[-1:] + p[:-1], p):
            if inside(b):
                if not inside(a):
                    out.append(cross(a, b))
                out.append(b)
            elif inside(a):
                out.append(cross(a, b))
        return out

    def cut(p, axis, limit, sign):
        def cross(a, b):
            t = (limit - a[axis]) / (b[axis] - a[axis])
            return (a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]))

        return run(p, lambda q: sign * q[axis] <= sign * limit, cross) if p else p

    def go(p, top):
        for axis, limit, sign in ((0, 0, -1), (0, 1, 1), (1, 0, -1), (1, top, 1)):
            p = cut(p, axis, limit, sign)
        return p

    return go(*pts)


def parse_flag(file):
    """(height / width, shapes) in flag units: x 0 to 1 from the pole, y 0 at the bottom."""
    root = ET.parse(file).getroot()
    if not str(root.tag).endswith("svg"):
        raise ValueError("That isn't an SVG picture.")
    box = nums(root.get("viewBox")) or [0, 0] + nums(root.get("width"))[:1] + nums(root.get("height"))[:1]
    if len(box) != 4 or box[2] <= 0 or box[3] <= 0:
        raise ValueError("That SVG doesn't say how big it is.")
    ox, oy, w, h = box
    top, shapes = h / w, []
    link = lambda el: (el.get("href") or el.get("{http://www.w3.org/1999/xlink}href") or "").lstrip("#")
    tag_of = lambda el: el.tag.split("}")[-1] if isinstance(el.tag, str) else ""
    ids = {el.get("id"): el for el in root.iter() if el.get("id")}
    rules = {}
    for el in root.iter():
        if tag_of(el) == "style":
            for names, body in re.findall(r"([^{}]+)\{([^}]*)\}", el.text or ""):
                for name in names.split(","):
                    rules.setdefault(name.strip(), {}).update(p.split(":", 1) for p in re.sub(r"\s+", " ", body).strip().split(";") if ":" in p)
    rules = {k: {a.strip(): b.strip() for a, b in v.items()} for k, v in rules.items()}
    grads = {}
    for name, el in ids.items():
        if tag_of(el).endswith("Gradient"):
            source = el if any(tag_of(c) == "stop" for c in el) else ids.get(link(el), el)
            for c in source:
                css = dict(p.split(":", 1) for p in (c.get("style") or "").split(";") if ":" in p)
                grads[name.lower()] = colour(css.get("stop-color", c.get("stop-color"))) or "#888888"
                break

    def style(el, inherited):
        s = dict(inherited)
        css = {}
        for sel in [tag_of(el)] + ["." + c for c in (el.get("class") or "").split()] + ["#" + (el.get("id") or "")]:
            css.update(rules.get(sel, {}))
        css.update((a.strip(), b) for a, b in (p.split(":", 1) for p in (el.get("style") or "").split(";") if ":" in p))
        for k in s:
            val = css.get(k, el.get(k))
            if val and val.strip() != "inherit":
                s[k] = val.strip()
        s["hidden"] = inherited["hidden"] or css.get("display", el.get("display") or "").strip() == "none"
        return s

    def add(kind, pts, col, width=0.0):
        half = width / 2
        if all(-1e-6 <= x - half and x + half <= 1 + 1e-6 and -1e-6 <= y - half and y + half <= top + 1e-6 for x, y in pts):
            shapes.append((kind, pts, col) if kind == "fill" else (kind, pts, col, width))
        elif kind == "fill":
            p = clip((pts, top))
            if len(p) > 2:
                shapes.append(("fill", p, col))
        else:  # a wide line running off the edge: turn it into blocks and trim them
            for a, b in zip(pts, pts[1:]):
                n = math.dist(a, b)
                if n:
                    nx, ny = (a[1] - b[1]) / n * half, (b[0] - a[0]) / n * half
                    p = clip(([(a[0] + nx, a[1] + ny), (b[0] + nx, b[1] + ny), (b[0] - nx, b[1] - ny), (a[0] - nx, a[1] - ny)], top))
                    if len(p) > 2:
                        shapes.append(("fill", p, col))

    def walk(el, m, inherited, depth=0):
        tag = tag_of(el)
        if depth > 30 or tag in ("defs", "clipPath", "mask", "pattern", "symbol", "title", "desc", "metadata", "style", "") and depth >= 0 and not (tag == "symbol" and inherited.get("used")):
            return
        if el is not root:
            m = mul(m, matrix(el.get("transform")))
        s = style(el, inherited)
        if s["hidden"]:
            return

        def g(k):
            t = el.get(k) or "0"
            v = (nums(t) or [0.0])[0]
            return v * (h if k in ("y", "height", "cy", "ry") else w) / 100 if t.strip().endswith("%") else v

        if tag == "use":
            target = ids.get(link(el))
            if target is not None:
                walk(target, mul(m, (1, 0, 0, 1, g("x"), g("y"))), {**s, "used": True}, depth + 1)
            return
        paths = []
        if tag == "rect":
            x, y, a, b = g("x"), g("y"), g("width"), g("height")
            paths = [([(x, y), (x + a, y), (x + a, y + b), (x, y + b)], True)]
        elif tag == "circle":
            paths = [(ring(g("cx"), g("cy"), g("r"), g("r")), True)]
        elif tag == "ellipse":
            paths = [(ring(g("cx"), g("cy"), g("rx"), g("ry")), True)]
        elif tag in ("polygon", "polyline"):
            v = nums(el.get("points"))
            paths = [(list(zip(v[::2], v[1::2])), tag == "polygon")]
        elif tag == "line":
            paths = [([(g("x1"), g("y1")), (g("x2"), g("y2"))], False)]
        elif tag == "path":
            paths = path(el.get("d", ""))
        k = math.sqrt(abs(m[0] * m[3] - m[1] * m[2]))
        fill, stroke = colour(s["fill"], grads), colour(s["stroke"], grads)
        sets = [([((m[0] * x + m[2] * y + m[4] - ox) / w, (h - (m[1] * x + m[3] * y + m[5] - oy)) / w) for x, y in pts], closed) for pts, closed in paths]
        solid = [q for q, _ in sets if len(q) > 2]
        if fill and solid:
            if len(solid) == 1:
                add("fill", solid[0], fill)
            else:  # join the pieces with invisible bridges, so holes stay holes
                start, joined = solid[0][0], []
                for q in solid:
                    joined += q + [q[0], start]
                add("fill", joined, fill)
        if stroke:
            wide = (nums(s["stroke-width"]) or [1])[0] * k / w
            for q, closed in sets:
                if wide > 0 and len(q) > 1:
                    add("stroke", q + q[:1] if closed else q, stroke, wide)
        for child in el:
            walk(child, m, s, depth + 1)

    walk(root, (1, 0, 0, 1, 0, 0), {"fill": "#000000", "stroke": "none", "stroke-width": "1", "hidden": False})
    if not shapes:
        raise ValueError("I couldn't find any shapes in that SVG. If it has a photo inside, save it as a PNG and use that.")
    return top, shapes


@functools.lru_cache(maxsize=None)
def read_flag(filename):
    """Like parse_flag, for a file in the flags folder. A missing or broken flag becomes plain grey."""
    try:
        return parse_flag(HERE / "flags" / filename)
    except (OSError, ValueError, KeyError, IndexError, TypeError, ZeroDivisionError, ET.ParseError):
        return 0.625, [("fill", [(0, 0), (1, 0), (1, 0.625), (0, 0.625)], "#999999")]


def flag_file(nation, service="navy"):
    names = NATIONS[nation]["flags"]
    return names.get(service) or names.get("main") or next(iter(names.values()), "missing.svg")


def flag_colours(shapes):
    """The flag's colours, largest area first."""
    total = {}
    area = lambda p: abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(p, p[1:] + p[:1]))) / 2
    left = area(shapes[0][1]) if shapes else 0
    for s in shapes:
        size = area(s[1]) if s[0] == "fill" else s[3] * sum(math.dist(a, b) for a, b in zip(s[1], s[1][1:]))
        total[s[2]] = total.get(s[2], 0) + size
        if s is not shapes[0]:
            total[shapes[0][2]] -= min(size, left) * 0.9
            left -= min(size, left)
    return sorted(total, key=lambda c: -total[c])


def flag(x, y, width, nation, service="navy", mirror=False):
    """Drawing shapes for a flag whose top corner at the pole is (x, y). Mirrored flags fly to the left."""
    return place_flag(read_flag(flag_file(nation, service)), x, y, width, mirror)


def place_flag(art, x, y, width, mirror=False):
    ratio, shapes = art
    sx = -width if mirror else width
    place = lambda pts: [(x + sx * a, y - width * ratio + width * b) for a, b in pts]
    out = [("poly", place(s[1]), s[2], s[2], 0) if s[0] == "fill" else ("thick", place(s[1]), s[2], s[3] * width) for s in shapes]
    corners = place([(0, 0), (1, 0), (1, ratio), (0, ratio), (0, 0)])
    return out + [("line", corners, "#1B1B1B", 1)]
