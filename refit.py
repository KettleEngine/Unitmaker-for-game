"""Refits: what it costs to turn one version of a design into another, and the history a design carries with it."""
import research
from common import LOOSE, facts
from kinds import CONTROLS, KINDS, calculate

FIXED = {"length", "beam", "width", "draught", "fullness", "span", "chord", "long", "wide", "height", "high", "legs", "rigid", "wings", "frame", "layout", "shape", "drive", "bow", "rotors", "rotor", "depth", "site", "plan", "down", "wall"}  # the bones, which a refit can't change
SMALL = ("Small arm", "Grenade", "Flamethrower", "Anti-tank launcher", *LOOSE)
SHARE = {"Hull": 0.5, "Body": 0.4, "Engines": 0.28, "Engine": 0.28, "Engine and rotors": 0.4, "Armour": 0.3, "Guns": 0.25, "Weapons": 0.2, "Turrets": 0.15, "Ammo": 0.02, "Extras": 0.08, "Tech": 0.12, "Magic": 0, "Site": 0.35, "Walls": 0.4, "Defences": 0.12, "Coast": 0.15, "Garrison": 0.12}  # of the work, if everything on the tab changes
KEEP = 12  # versions a design remembers


def body(d):
    """The design without its history or its name, to tell if two are the same thing."""
    return {k: v for k, v in d.items() if k not in ("versions", "name", "nation", "pose", "tilt")}


def same(a, b):
    return body(a) == body(b)


def changes(old, new):
    """[(tab, label, before, after, how big from 0 to 1, is it part of the bones)]"""
    out = []
    for tab, rows in CONTROLS[new["kind"]].items():
        for key, label, *spec in rows:
            a, b = old.get(key), new.get(key)
            if a == b or key in ("pose", "tilt"):
                continue
            if not spec:
                size, show = 0.2 if tab in ("Tech", "Magic") else 0.5, lambda v: "Yes" if v else "No"
            elif isinstance(spec[0], list):
                size, show = 0.5, str
            else:
                size, unit = min(1, 0.1 + 1.5 * abs(a - b) / max(abs(a), abs(b), 1e-9)), spec[3]
                show = lambda v, u=unit: f"{v:g}{'' if u in ('%', '°') else ' '}{u}".strip()
            bone = key in FIXED and old["kind"] not in SMALL and (not spec or isinstance(spec[0], list) or abs(a - b) > 0.05 * max(abs(a), abs(b)))
            out.append((tab, label.split(" (")[0], show(a), show(b), size, bone))
    return out


def price(old, new):
    """What it takes to turn one old into one new. Returns (work, work to enchant it, why it can't be done or None)."""
    if old["kind"] != new["kind"]:
        return 0, 0, f"A {old['kind'].lower()} can't be turned into a {new['kind'].lower()}."
    what = changes(old, new)
    if not what:
        return 0, 0, "They're the same."
    bones = [c for c in what if c[5]]
    if bones:
        return 0, 0, f"That needs a new one, not a refit: {bones[0][1][0].lower() + bones[0][1][1:]} would have to go from {bones[0][2]} to {bones[0][3]}."
    f, had = facts(new, calculate(new)), facts(old, calculate(old))
    part = 0.03 if any(c[0] != "Magic" for c in what) else 0.001
    for tab in {c[0] for c in what}:
        rows = [c[4] for c in what if c[0] == tab]
        part += SHARE.get(tab, 0.15) * min(1, max(rows) * 0.6 + sum(rows) / max(3, len(CONTROLS[new["kind"]][tab])) * 0.8)
    part = min(0.9, part)
    return f.work * part, max(0.0, f.magic - had.magic), None  # new enchantments are 1 for 1, like on something new


# --- history -----------------------------------------------------------------------------------------------------
def versions(d):
    return d.get("versions") or []


def keep(d, note=""):
    """Adds the design as it is now to its own history. Returns the design with it."""
    old = versions(d)
    n = max([v["mark"] for v in old], default=0) + 1
    snap = {k: v for k, v in d.items() if k != "versions"}
    return dict(d, versions=[*old, {"mark": n, "year": research.STATE["year"], "note": note[:80], "design": snap}][-KEEP:])


def now(d):
    """What to call the design as it is: "Mk 2", or "Mk 2, changed since"."""
    old = versions(d)
    if not old:
        return ""
    for v in reversed(old):
        if same(v["design"], d):
            return f"Mk {v['mark']}"
    return f"Mk {old[-1]['mark']}, changed since"


def back(d, i):
    """The design as it was in version i, still with its whole history."""
    v = versions(d)[i]["design"]
    return dict(v, name=d["name"], nation=d["nation"], versions=versions(d))


def read(raw, kind, clean):
    """Checks the history in a saved design. clean turns a raw design into a safe one."""
    out = []
    for v in raw if isinstance(raw, list) else []:
        if not isinstance(v, dict) or not isinstance(v.get("design"), dict):
            continue
        mark, year = v.get("mark"), v.get("year")
        whole = lambda x, spare: int(x) if isinstance(x, int) and not isinstance(x, bool) and 0 < x < 100000 else spare
        d = clean(dict(v["design"], kind=kind))
        out.append({"mark": whole(mark, len(out) + 1), "year": whole(year, research.START), "note": str(v.get("note") or "")[:80], "design": d})
    return out[-KEEP:]
