"""Each nation's industry: its workers, what they're making, and what it owns. Shares its calendar with the Research window.

Everything is paid for in work, straight from the worker sheet (industry.txt). The workers are a share of the population,
4%, 6% or 8% by the economy picked in the Research window.
"""
import json
import math
import re
from pathlib import Path

import industry
import munitions
import refit
import research
from common import read_raw
from kinds import KINDS, NATIONS, calculate

FILE = Path(__file__).resolve().parent / "economy.json"
MOST = 200  # jobs in one queue
MAGES = 0.01  # educated mages, for each worker in industry, until someone types a better number
STATE = {}


def blank():
    return {"people": None, "mages": None, "queue": [], "owned": []}


def of(nation):
    return STATE.setdefault(nation, blank())


def usual(nation):
    """The population that goes with the size picked in the Research window."""
    m = re.search(r"\((\d+)M\)", research.of(nation)["power"])
    return int(m.group(1)) * 1e6 if m else 4e7


def people(nation):
    v = STATE.get(nation, blank())["people"]
    return usual(nation) if v is None else v


def share(nation):
    return industry.POOLS.get(research.of(nation)["focus"], 0.06)


def workers(nation):
    return people(nation) * share(nation)


def mages(nation):
    v = STATE.get(nation, blank())["mages"]
    return round(workers(nation) * MAGES) if v is None else v


def machinery(nation):
    """Sets of enchanted machinery it owns. Each helps 1,000 workers."""
    return sum(o["n"] for o in STATE.get(nation, blank())["owned"] if o.get("item") and o["item"] == industry.line("machinery").name)


def faster(sets, hands):
    """How much each worker gets done with that many sets of machinery between them: 1 is normal, 1.5 is everyone helped."""
    return 1 + industry.FASTER * min(1, sets * industry.SET / hands) if hands else 1


# --- orders ------------------------------------------------------------------------------------------------------
def job(what, name, work, magic, n=1, keep=False, hands=None, **more):
    """work and magic are for one. magic is only what needs educated mages: other enchanting is ordinary work."""
    return {"what": what, "name": name, "n": n, "work": work, "magic": magic, "keep": keep, "hands": hands, "done": 0.0, "cast": 0.0, "made": 0, "design": None, "old": None, "item": None, "fine": False, "state": "", "used": 0.0, **more}


def split(work, magic, educated):
    return (work, magic) if educated else (work + magic, 0.0)


def plain(d, nation):
    """The design as it would come back from a file, without its history, so two of the same always match."""
    return read_raw({k: v for k, v in dict(d, nation=nation).items() if k != "versions"})


def quote(d):
    """(work by ordinary workers, work by educated mages) for one."""
    r = calculate(d)
    return split(r["work"], r["magic"], r["educated"])


def quote_item(x, fine=False):
    fine = fine and not x.only  # machinery is enchanted already, for the price on the sheet
    return split(x.work, x.work * fine, x.work > industry.EDUCATED)


def order(nation, d, n=1, keep=False, hands=None):
    """Puts n of a design in the queue, or keeps making it until someone stops it."""
    d = plain(d, nation)
    of(nation)["queue"].append(job("build", d["name"], *quote(d), n, keep, hands, design=d))


def order_item(nation, x, n=1, keep=False, hands=None, fine=False):
    """The same for a line on the worker sheet, like boots or locomotives."""
    fine = fine or x.only
    of(nation)["queue"].append(job("build", item_name(x.name, fine), *quote_item(x, fine), n, keep, hands, item=x.name, fine=fine))


def item_name(name, fine):
    return f"{name} (enchanted)" if fine else name


def order_refit(nation, i, n, new):
    """Sends n of owned item i to be refitted. They're away until it's done."""
    s = of(nation)
    item = s["owned"][i]
    work, magic, no = refit.price(item["design"], new)
    if no:
        raise ValueError(no)
    n = min(n, item["n"])
    new = plain(new, nation)
    s["queue"].append(job("refit", new["name"], *split(work, magic, calculate(new)["educated"]), n, design=new, old=item["design"]))
    item["n"] -= n
    if not item["n"]:
        del s["owned"][i]


def own(nation, d, n):
    """Adds finished things to what a nation has."""
    s = of(nation)
    for item in s["owned"]:
        if item.get("design") and item["design"]["name"] == d["name"] and item["design"]["kind"] == d["kind"] and refit.same(item["design"], d):
            item["n"] += n
            return
    s["owned"].append({"design": {k: v for k, v in d.items() if k != "versions"}, "n": n})


def own_item(nation, name, fine, n):
    s = of(nation)
    for item in s["owned"]:
        if item.get("item") == name and item["fine"] == fine:
            item["n"] += n
            return
    s["owned"].append({"design": None, "item": name, "fine": fine, "n": n})


def cancel(nation, i):
    """Stops a job. What's finished has already been handed over; anything still being refitted goes back as it was."""
    j = of(nation)["queue"].pop(i)
    if j["old"]:
        own(nation, j["old"], j["n"] - j["made"])


# --- time --------------------------------------------------------------------------------------------------------
def run(jobs, hands, boost, wise):
    """One week of work, in the order of the queue. Changes the jobs, and returns ([(job, how many it finished)], workers left over)."""
    out = []
    for j in jobs:
        # workers and mages can each get a little ahead of the other, but not by more than a week or one whole item
        ahead = 1 + (wise / j["magic"] if j["magic"] else 0)
        top = j["cast"] / j["magic"] + ahead if j["magic"] else math.inf
        left = min(math.inf if j["keep"] else j["n"], top) * j["work"] - j["done"]
        j["used"] = max(0.0, min(hands, left / boost, math.inf if j["hands"] is None else j["hands"]))
        hands -= j["used"]
        j["done"] += j["used"] * boost
        cast = 0.0
        if j["magic"]:
            top = min(math.inf if j["keep"] else j["n"], j["done"] / j["work"] + 1)
            cast = max(0.0, min(wise, top * j["magic"] - j["cast"]))
            wise -= cast
            j["cast"] += cast
        got = math.floor(min(j["done"] / j["work"], j["cast"] / j["magic"] if j["magic"] else math.inf) * (1 + 1e-12) + 1e-7)
        got = (got if j["keep"] else min(j["n"], got)) - j["made"]
        j["made"] += got
        j["state"] = ("Refitting" if j["what"] == "refit" else "Making more" if j["keep"] else "Building") if j["used"] > 0 else "Being enchanted" if cast else "Waiting for mages" if j["magic"] and j["done"] > j["cast"] / j["magic"] * j["work"] else "Waiting for workers"
        if got:
            out.append((j, got))
    return out, hands


def settle(nation):
    """Works out what each job gets this week, without doing the week. Returns the workers left over."""
    jobs = of(nation)["queue"]
    copy = [dict(j) for j in jobs]
    hands = workers(nation)
    _, left = run(copy, hands, faster(machinery(nation), hands), mages(nation))
    for j, c in zip(jobs, copy):
        j["state"], j["used"], j["rate"] = c["state"], c["used"], c["used"] * faster(machinery(nation), hands) / j["work"]
    return left


def week(nation):
    """One week goes by. Returns {what was finished: how many}."""
    s, news, hands = of(nation), {}, workers(nation)
    done, _ = run(s["queue"], hands, faster(machinery(nation), hands), mages(nation))
    for j, n in done:
        if j["design"]:
            own(nation, j["design"], n)
        else:
            own_item(nation, j["item"], j["fine"], n)
        name = j["name"] + (" (refit)" if j["what"] == "refit" else "")
        news[name] = news.get(name, 0) + n
    s["queue"] = [j for j in s["queue"] if j["keep"] or j["made"] < j["n"]]
    return news


def advance(weeks):
    """Moves every nation that has any industry on by some weeks. Returns {nation: [what was finished]}."""
    out = {}
    for n in NATIONS:
        if n not in STATE:
            continue
        news = {}
        for _ in range(weeks):
            if not STATE[n]["queue"]:
                break
            for name, k in week(n).items():
                news[name] = news.get(name, 0) + k
        settle(n)
        if news:
            out[n] = [(f"{k:,} × " if k > 1 else "") + name for name, k in news.items()]
    return out


def forecast(nation, most=3000):
    """Plays the queue forward to see when each job will be done, without changing anything. Weeks from now, or None."""
    jobs = [dict(j) for j in of(nation)["queue"]]
    out, live, idle = [None] * len(jobs), list(range(len(jobs))), 0
    hands, wise, sets, tool = workers(nation), mages(nation), machinery(nation), industry.line("machinery").name
    for t in range(1, most + 1):
        if all(jobs[i]["keep"] for i in live) or idle > 60:
            break
        before = sum(jobs[i]["done"] + jobs[i]["cast"] for i in live if not jobs[i]["keep"])
        done, _ = run([jobs[i] for i in live], hands, faster(sets, hands), wise)
        sets += sum(n for j, n in done if j["item"] == tool)
        idle = 0 if sum(jobs[i]["done"] + jobs[i]["cast"] for i in live if not jobs[i]["keep"]) > before else idle + 1
        for i in list(live):
            if not jobs[i]["keep"] and jobs[i]["made"] >= jobs[i]["n"]:
                out[i] = t
                live.remove(i)
    return out


# --- keeping it --------------------------------------------------------------------------------------------------
def num(v, spare=0.0, top=1e15):
    return min(top, max(0.0, float(v))) if isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) else spare


def load_state():
    """Reads economy.json, checking every value. Returns a message if the file was unreadable."""
    STATE.clear()
    try:
        raw = json.loads(FILE.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None
    except (OSError, ValueError, RecursionError):
        raw = None
    if not isinstance(raw, dict):
        try:
            FILE.replace(FILE.with_name("economy-broken.json"))
        except OSError:
            pass
        return "economy.json couldn't be read, so I started every nation's industry afresh and kept the old file as economy-broken.json."

    def design(x):
        try:
            return read_raw(x) if isinstance(x, dict) and x.get("kind") in KINDS else None
        except (ValueError, TypeError, KeyError):
            return None

    maybe = lambda r, k, top: None if r.get(k) is None else num(r[k], top=top)
    for nation, r in (raw.get("nations").items() if isinstance(raw.get("nations"), dict) else []):
        if not isinstance(r, dict):
            continue
        s = STATE[nation] = blank()
        s["people"], s["mages"] = maybe(r, "people", 1e12), maybe(r, "mages", 1e12)
        for j in (r["queue"] if isinstance(r.get("queue"), list) else [])[:MOST]:
            if not isinstance(j, dict) or j.get("what") not in ("build", "refit"):
                continue
            d, old, x = design(j.get("design")), design(j.get("old")), industry.SHEET.get(str(j.get("item")))
            if not d and not x or j["what"] == "refit" and not (d and old):
                continue
            fine = j.get("fine") is True or bool(x and x.only and not d)
            work, magic = split(*refit.price(old, d)[:2], calculate(d)["educated"]) if j["what"] == "refit" else quote(d) if d else quote_item(x, fine)
            if work <= 0:
                own(nation, old or d, max(1, int(num(j.get("n"), 1, 1e9))))
                continue
            new = job(j["what"], d["name"] if d else item_name(x.name, fine), work, magic, max(1, int(num(j.get("n"), 1, 1e12))), j.get("keep") is True and not old, maybe(j, "hands", 1e12), design=d, old=old, item=None if d else x.name, fine=fine)
            if "made" in j:  # files from before the worker sheet counted money instead, so those jobs start again
                new["made"] = int(num(j["made"], top=1e15 if new["keep"] else new["n"] - 1))
                new["done"] = max(new["made"] * work, num(j.get("done"), top=math.inf if new["keep"] else new["n"] * work))
                new["cast"] = max(new["made"] * magic, num(j.get("cast"), top=math.inf if new["keep"] else new["n"] * magic))
            s["queue"].append(new)
        for o in r["owned"] if isinstance(r.get("owned"), list) else []:
            d = design(o.get("design")) if isinstance(o, dict) else None
            n = int(num(o.get("n"), 0, 1e15)) if isinstance(o, dict) else 0
            if d and n:
                s["owned"].append({"design": d, "n": n})
            elif n and isinstance(o.get("item"), str) and o["item"].strip():
                s["owned"].append({"design": None, "item": o["item"][:80], "fine": o.get("fine") is True, "n": n})
    return None


def save_state():
    pack = lambda d: munitions.pack({k: v for k, v in d.items() if k != "versions"}) if d else None
    keep = ("what", "name", "n", "keep", "hands", "done", "cast", "made", "item", "fine")
    out = {n: dict(s, queue=[dict({k: j[k] for k in keep}, design=pack(j["design"]), old=pack(j["old"])) for j in s["queue"]], owned=[dict(o, design=pack(o["design"])) for o in s["owned"]]) for n, s in STATE.items()}
    spare = FILE.with_name("economy.json.new")
    spare.write_text(json.dumps({"nations": out}, indent=1, ensure_ascii=False), encoding="utf-8")
    spare.replace(FILE)
