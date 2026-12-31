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


def blast(shell_kg):
    """Danger radius of a shell, in metres."""
    return 14 * (max(0.01, shell_kg) / 7) ** 0.36


def aim(x, y, length, degrees):
    a = math.radians(degrees)
    return (x + length * math.cos(a), y + length * math.sin(a))
