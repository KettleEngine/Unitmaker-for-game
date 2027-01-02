"""Saves the settings on one tab (a hull, a set of legs, a turret, a wing) so you can put the same ones on another design."""
import json
import re
from pathlib import Path

from munitions import tidy

FOLDER = Path(__file__).resolve().parent / "parts"
SKIP = ("pose", "aim")  # only how the picture looks


def keys(rows):
    return [row[0] for row in rows if row[0] not in SKIP]


def clean(raw, rows):
    """The saved values that this tab can use, each one checked."""
    out = {}
    for key, _, *spec in rows:
        v = raw.get(key)
        if key in SKIP or v is None:
            continue
        if not spec:
            if isinstance(v, bool):
                out[key] = v
        elif isinstance(spec[0], list):
            if v in spec[0]:
                out[key] = v
        elif isinstance(v, (int, float)) and not isinstance(v, bool) and abs(v) < 1e9:
            out[key] = tidy(v, *spec[:3])
    for key in keys(rows):  # air wings saved before one could be repeated
        if key[0] == "w" and key[1:].isdigit() and f"n{key[1:]}" in out:
            out.setdefault(key, 1)
    return out


def every():
    """[(path, what's in it)] for each good file in the folder."""
    out = []
    for p in sorted(FOLDER.glob("*.json")) if FOLDER.is_dir() else []:
        try:
            raw = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError, RecursionError):
            continue
        if isinstance(raw, dict) and raw.get("kind") == "Tab" and isinstance(raw.get("values"), dict) and isinstance(raw.get("name"), str):
            out.append((p, raw))
    return out


def fitting(tab, rows):
    """{name: path and values} that fit this tab: saved from the same sort of tab, with most of the same controls."""
    mine, out = set(keys(rows)), {}
    for p, raw in every():
        both = mine & set(raw["values"])
        if raw.get("tab") == tab and len(both) >= 0.6 * max(len(mine), len(raw["values"])):
            out[raw["name"]] = (p, clean(raw["values"], rows))
    return out


def save(name, tab, rows, d):
    """Writes the tab's settings to the folder, over an older one with the same name for the same tab."""
    FOLDER.mkdir(exist_ok=True)
    name = " ".join(name.split())[:50]
    old = fitting(tab, rows).get(name)
    if old:
        p = old[0]
    else:
        stem, n = re.sub(r"[^\w \-]", "", f"{tab} {name}").strip() or "part", 2
        p = FOLDER / f"{stem}.json"
        while p.exists():
            p, n = FOLDER / f"{stem} {n}.json", n + 1
    p.write_text(json.dumps({"kind": "Tab", "tab": tab, "name": name, "from": d["kind"], "values": {k: d[k] for k in keys(rows) if k in d}}, indent=2, ensure_ascii=False), encoding="utf-8")
    return name


def forget(path):
    path.unlink()


# the air wings each nation puts on its new carriers ------------------------------------------------------------------
def air_file():
    try:
        raw = json.loads((FOLDER / "usual air wings.json").read_text(encoding="utf-8"))
        return raw if isinstance(raw, dict) else {}
    except (OSError, ValueError, RecursionError):
        return {}


def keep_air(**new):
    FOLDER.mkdir(exist_ok=True)
    (FOLDER / "usual air wings.json").write_text(json.dumps({**air_file(), "kind": "Air wings", **new}, indent=2, ensure_ascii=False), encoding="utf-8")


def usuals():
    have = air_file().get("nations")
    return {n: v for n, v in have.items() if isinstance(v, dict)} if isinstance(have, dict) else {}


def usual(nation, rows):
    return clean(usuals().get(nation, {}), rows)


def set_usual(nation, values):
    """Remembers them, or forgets them if there are none."""
    have = usuals()
    have.pop(nation, None)
    if values:
        have[nation] = values
    keep_air(nations=have)


def builtin():
    """Should the picture menu show the aircraft that come with the program?"""
    return air_file().get("builtin") is not False


def set_builtin(on):
    keep_air(builtin=bool(on))
