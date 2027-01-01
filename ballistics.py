"""Rough gun performance shared by tanks, walkers and towed guns. Rules of thumb for the setting, tuned to 1920s figures."""
import math

CANNON, HOWITZER = "Cannon (fast, flat shots)", "Howitzer (lobs heavy shells)"
GUN_TYPES = [CANNON, HOWITZER]


def mage_time(hours, mages):
    """Years for a team of educated mages working 2,500 hours a year each."""
    return hours / max(1, mages) / 2500


def speed(barrel, charge=1.0):
    """Shell speed in m/s from the barrel length in calibres and the strength of the charge (1 is a normal field gun)."""
    return 480 * math.sqrt(charge) * (barrel / 27) ** 0.42


def shot_range(cal, v, angle=45):
    """How far a shell flies, in km."""
    keep = min(0.95, min(0.72, 0.24 + 0.021 * cal) + max(0, (330 - v) / 330) * 0.6)
    return v * v / 9810 * keep * (1 if angle >= 45 else math.sin(math.radians(2 * max(1, angle))))


def punch(cal, v):
    """Armour beaten at 500 m, in mm."""
    return 11.2 * cal * (v / 760) ** 1.3 * 0.92


def tuning(d):
    """How an engine is set up: (speed, range, turning) against an even mix, where 1 is the same."""
    fast, agile = d.get("swift", 0), d.get("agile", 0)
    agile = min(agile, 34 - fast)  # the three add up to all of it
    return 1 + 0.5 * fast / 100, 1 - 0.9 * (fast + agile) / 100, 1 + 0.25 * agile / 100


TUNE = [("swift", "Engine set up for speed", -33, 67, 1, "%"), ("agile", "Engine set up for turning", -33, 67, 1, "%")]  # what's left goes to range

LIMIT, ROOM = 700, 400  # mm. The best battleship guns ever built beat about 700 mm


def beaten(mm):
    """Past 700 mm of steel a shell breaks up instead of going through, so a bigger gun gains less and less. Nothing gets past 1,100 mm."""
    return mm if mm <= LIMIT else LIMIT + (mm - LIMIT) / (1 + (mm - LIMIT) / ROOM)


def force_for(mm):
    """The other way round: how hard a shell has to hit to beat this much steel."""
    return mm if mm <= LIMIT else LIMIT + (mm - LIMIT) / (1 - (mm - LIMIT) / ROOM) if mm < LIMIT + ROOM - 1 else 1e9


def blast(shell_kg):
    """Danger radius of a shell, in metres."""
    return 14 * (max(0.01, shell_kg) / 7) ** 0.36


def aim(x, y, length, degrees):
    a = math.radians(degrees)
    return (x + length * math.cos(a), y + length * math.sin(a))
