"""A picture of a battle's result, for Discord."""
import fight
import raster
import share
from kinds import KINDS, calculate, layout

RED, BLUE, GREY = "#A3472D", "#1F4E79", "#B9AF97"


def picture(f, units):
    """units are the two lists of (design, how many) the fight was set up with."""
    names = [f.name(0), f.name(1)]
    W, pad, half, art = 1200, 32, 600, 230
    lines = []
    for t in f.reasons():
        for i, x in enumerate(raster.wrap(t, W - 2 * pad - 24, 22)):
            lines.append(("dot" if not i else "", x))
    tale = f.usual().log[-7:]
    H = 96 + art + 130 + 32 * len(lines) + 48 + 30 * len(tale) + 74
    p = raster.Picture(W, H, share.SHEET)
    p.rect(0, 96, W, 96 + art, share.PAPER)
    for i in (0, 1):
        x = pad + i * half
        p.rect(i * half, 0, (i + 1) * half, 8, (BLUE, RED)[i])
        p.text(x, 58, raster.shorten(names[i], half - 2 * pad, 36, "serif"), 36, share.INK, "serif")
        rest = ", ".join(f"{n:,} × {d['name']}" if n > 1 else d["name"] for d, n in units[i]) if len(units[i]) > 1 or f.names[i] else f"{calculate(units[i][0][0])['type']}, {units[i][0][0]['nation']}"
        p.text(x, 86, raster.shorten(rest, half - 2 * pad, 20), 20, share.SOFT)
        d = max(units[i], key=lambda u: calculate(u[0])["cost"] * u[1])[0]
        for tx, ty, k, shapes, water in layout(d, calculate(d), half - 40, art, KINDS[d["kind"]].views(d, calculate(d))[:1]):
            if water:
                p.rect(i * half + 14, round(96 + ty), (i + 1) * half - 14, round(96 + ty) + 2, "#4F86A6")
            p.shapes(shapes, tx + i * half + 20, 96 + ty, k, 1.1)
    p.rect(half - 1, 0, half + 1, 96 + art, share.LINE)
    y = 96 + art + 46
    p.text(pad, y, raster.shorten(f.verdict(), W - 2 * pad, 32, "bold"), 32, share.INK, "bold")
    a, b = f.odds()
    room, y = W - 2 * pad, y + 18
    x1, x2 = pad + round(room * a), W - pad - round(room * b)
    for x0, xe, c in ((pad, x1, BLUE), (x1, x2, GREY), (x2, W - pad, RED)):
        if xe > x0:
            p.rect(x0, y, xe, y + 34, c)
    for x0, xe, t, c in ((pad, x1, f"{a:.0%}", "#FFFFFF"), (x1, x2, f"Draw {1 - a - b:.0%}", share.INK), (x2, W - pad, f"{b:.0%}", "#FFFFFF")):
        wide = raster.text_width(t, 20, "bold")
        if xe - x0 > wide + 12:
            p.text((x0 + xe - wide) / 2, y + 25, t, 20, c, "bold")
    y += 78
    for dot, t in lines:
        if dot:
            p.rect(pad + 4, y - 11, pad + 11, y - 4, share.SOFT)
        p.text(pad + 24, y, t, 22, share.INK)
        y += 32
    y += 14
    p.text(pad, y, "How a typical battle goes", 22, share.SOFT, "bold")
    y += 32
    for t, text in tale:
        p.text(pad, y, fight.clock(t) if t else "Start", 20, share.SOFT)
        p.text(pad + 150, y, raster.shorten(text, W - 2 * pad - 150, 20), 20, share.INK)
        y += 30
    p.rect(0, H - 44, W, H, "#35444F")
    p.text(pad, H - 15, f"Ship Maker battle test. {f.sky}, starting {fight.far(f.start)} apart, fought {len(f.runs)} times.", 19, "#F3E6C8")
    return p.png()
