"""Draws shapes and letters into a PNG picture, and reads PNG pictures back. Needs nothing but Python itself."""
import functools
import json
import math
import struct
import zlib
from pathlib import Path

FONT_FILE = Path(__file__).resolve().parent / "card_font.dat"  # letter outlines made from the free DejaVu fonts
MAGIC = b"\x89PNG\r\n\x1a\n"
SUB = 4  # each row of pixels is measured this many times, for smooth edges


@functools.lru_cache(maxsize=None)
def fonts():
    return json.loads(zlib.decompress(FONT_FILE.read_bytes()).decode("utf-8"))


def rgb(c):
    return bytes(int(c[i:i + 2], 16) for i in (1, 3, 5))


def text_width(text, size, font="sans"):
    f = fonts()[font]
    return sum(f.get(c, f["?"])[0] for c in text) * size / 1000


def shorten(text, room, size, font="sans"):
    """Cuts text that is too long for its space."""
    if text_width(text, size, font) <= room:
        return text
    while text and text_width(text + "…", size, font) > room:
        text = text[:-1]
    return text.rstrip() + "…"


def wrap(text, room, size, font="sans"):
    lines = [""]
    for word in text.split():
        longer = f"{lines[-1]} {word}".strip()
        if lines[-1] and text_width(longer, size, font) > room:
            lines.append(word)
        else:
            lines[-1] = longer
    return [shorten(t, room, size, font) for t in lines]


def coverage(loops, evenodd, width, height):
    """How much of each pixel some closed loops cover: yields (row, first pixel, [0 to 1, ...] or a solid length)."""
    crossings = {}
    for pts in loops:
        for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
            if y0 == y1:
                continue
            way = 1
            if y0 > y1:
                x0, y0, x1, y1, way = x1, y1, x0, y0, -1
            a, b = max(0, math.ceil(y0 * SUB - 0.5)), min(height * SUB, math.ceil(y1 * SUB - 0.5))
            slope = (x1 - x0) / (y1 - y0)
            for j in range(a, b):
                crossings.setdefault(j, []).append((x0 + slope * ((j + 0.5) / SUB - y0), way))
    rows = {}
    for j, hits in crossings.items():
        hits.sort()
        wind, start = 0, 0.0
        for x, way in hits:
            before = wind % 2 if evenodd else wind
            wind += way
            after = wind % 2 if evenodd else wind
            if after and not before:
                start = x
            elif before and not after:
                a, b = max(0.0, start), min(float(width), x)
                if b > a:
                    rows.setdefault(j // SUB, []).append((a, b))
    for y, spans in rows.items():
        lo, hi = int(min(a for a, _ in spans)), min(width, math.ceil(max(b for _, b in spans)))
        solid = None
        if len(spans) == SUB and hi - lo > 12:  # one plain run: only its two ends need care
            s0, s1 = math.ceil(max(a for a, _ in spans)), int(min(b for _, b in spans))
            if s1 - s0 > 8:
                solid = s0, s1
        for u, v in ((lo, solid[0]), (solid[1], hi)) if solid else ((lo, hi),):
            if v <= u:
                continue
            part = [0.0] * (v - u)
            for a, b in spans:
                a, b = max(a, u), min(b, v)
                if b <= a:
                    continue
                i, k = int(a), int(b)
                if i == k:
                    part[i - u] += b - a
                    continue
                part[i - u] += i + 1 - a
                for q in range(i + 1, k):
                    part[q - u] += 1
                if k < v:
                    part[k - u] += b - k
            yield y, u, part
        if solid:
            yield y, solid[0], solid[1] - solid[0]


class Picture:
    def __init__(self, width, height, colour):
        self.w, self.h = width, height
        self.rows = [bytearray(rgb(colour) * width) for _ in range(height)]
        self.letters = {}

    def blend(self, y, x, part, c):
        row = self.rows[y]
        for i, v in enumerate(part, x):
            v = v / SUB
            if v > 0.996:
                row[3 * i:3 * i + 3] = c
            elif v > 0.004:
                for k in (0, 1, 2):
                    q = 3 * i + k
                    row[q] = round(row[q] + (c[k] - row[q]) * v)

    def fill(self, loops, colour, evenodd=False):
        c = rgb(colour)
        for y, x, part in coverage(loops, evenodd, self.w, self.h):
            if isinstance(part, int):
                self.rows[y][3 * x:3 * (x + part)] = c * part
            else:
                self.blend(y, x, part, c)

    def rect(self, x0, y0, x1, y1, colour):
        c = rgb(colour) * (x1 - x0)
        for y in range(y0, y1):
            self.rows[y][3 * x0:3 * x1] = c

    def stroke(self, pts, colour, width, closed=False):
        """A line of any width with rounded corners."""
        width = max(1.0, width)
        half, loops = width / 2, []
        ends = list(zip(pts, pts[1:] + pts[:1])) if closed else list(zip(pts, pts[1:]))
        for (x0, y0), (x1, y1) in ends:
            n = math.hypot(x1 - x0, y1 - y0)
            if n:
                a, b = (y0 - y1) / n * half, (x1 - x0) / n * half
                loops.append([(x0 + a, y0 + b), (x1 + a, y1 + b), (x1 - a, y1 - b), (x0 - a, y0 - b)])
        if len(ends) > 1 or closed:
            n = 6 if width < 4 else 14
            turn = [(half * math.cos(-2 * math.pi * i / n), half * math.sin(-2 * math.pi * i / n)) for i in range(n)]
            loops += [[(x + a, y + b) for a, b in turn] for x, y in (pts if closed else pts[1:-1])]
        self.fill(loops, colour)

    def text(self, x, y, text, size, colour, font="sans"):
        """Writes one line with its baseline at y. Gives back where it ended."""
        f, c = fonts()[font], rgb(colour)
        for ch in text:
            wide, loops = f.get(ch) or f["?"]
            sub = int(x * 3 % 3)
            key = ch, size, font, sub
            if key not in self.letters:
                k, up = size / 1000, math.ceil(size * 1.2)
                room = math.ceil(wide * k + size)
                pad = math.ceil(size * 0.3)
                shapes = [[(p[i] * k + pad + sub / 3, up - p[i + 1] * k) for i in range(0, len(p), 2)] for p in loops]
                self.letters[key] = [(b - up, a - pad, [SUB] * p if isinstance(p, int) else p) for b, a, p in coverage(shapes, False, room + pad, up + math.ceil(size * 0.45))]
            for dy, dx, part in self.letters[key]:
                px = int(x) + dx
                if 0 <= y + dy < self.h and px >= 0 and px + len(part) <= self.w:
                    self.blend(y + dy, px, part, c)
            x += wide * size / 1000
        return x

    def shapes(self, shapes, tx, ty, k, bold=1.0):
        """The same drawing shapes the window uses. y points up, k is pixels per metre."""
        for kind, p, *st in shapes:
            if kind == "frame":
                continue
            if kind == "oval":
                cx, cy, rx, ry = tx + k * (p[0] + p[2]) / 2, ty - k * (p[1] + p[3]) / 2, k * (p[2] - p[0]) / 2, k * (p[3] - p[1]) / 2
                n = max(10, min(72, int(4 * math.sqrt(max(rx, ry)) + 8)))
                pts = [(cx + rx * math.cos(2 * math.pi * i / n), cy + ry * math.sin(2 * math.pi * i / n)) for i in range(n)]
                kind = "poly"
            else:
                pts = [(tx + k * x, ty - k * y) for x, y in p]
            if kind == "poly":
                if st[0]:
                    self.fill([pts], st[0], evenodd=True)
                if st[2]:
                    self.stroke(pts, st[1], st[2] * bold, closed=True)
            else:
                self.stroke(pts, st[0], k * st[1] if kind == "thick" else st[1] * bold)

    def hide(self, data):
        """Tucks bytes into the picture by changing colours by one step, which nobody can see. Discord removes
        ordinary notes from pictures, but it can't remove this."""
        if len(data) * 8 > self.w * self.h * 3:
            raise ValueError("That's too much to fit in one picture.")
        i = 0
        for row in self.rows:
            for k in range(0, len(row)):
                if i >= len(data) * 8:
                    return
                row[k] = row[k] & 254 | data[i >> 3] >> (7 - (i & 7)) & 1
                i += 1

    def png(self):
        raw = b"".join(b"\0" + bytes(r) for r in self.rows)
        part = lambda name, body: struct.pack(">I", len(body)) + name + body + struct.pack(">I", zlib.crc32(name + body))
        return MAGIC + part(b"IHDR", struct.pack(">IIBBBBB", self.w, self.h, 8, 2, 0, 0, 0)) + part(b"IDAT", zlib.compress(raw, 9)) + part(b"IEND", b"")


def hidden_bytes(png):
    """Reads what hide() put in a picture, a piece at a time: yields bytes for as long as you ask."""
    if not png.startswith(MAGIC):
        raise ValueError("That isn't a PNG picture.")
    at, head, body = 8, None, []
    while at + 8 <= len(png):
        size, name = struct.unpack(">I4s", png[at:at + 8])
        chunk = png[at + 8:at + 8 + size]
        if name == b"IHDR" and len(chunk) == 13:
            head = struct.unpack(">IIBBBBB", chunk)
        elif name == b"IDAT":
            body.append(chunk)
        elif name == b"IEND":
            break
        at += size + 12
    if not head or not body or head[2] != 8 or head[3] not in (2, 6) or head[6] or not 0 < head[0] <= 20000 or not 0 < head[1] <= 20000:
        raise ValueError("There's no design in that picture.")
    step = 3 if head[3] == 2 else 4
    wide = head[0] * step
    unzip, feed = zlib.decompressobj(), b"".join(body)
    old, value, n = bytearray(wide), 0, 0
    for _ in range(head[1]):
        line = b""
        while len(line) < wide + 1:
            try:
                more = unzip.decompress(feed, wide + 1 - len(line))
            except zlib.error:
                raise ValueError("That picture is damaged.") from None
            feed = unzip.unconsumed_tail
            if not more:
                raise ValueError("That picture is damaged.")
            line += more
        how, row = line[0], bytearray(line[1:])
        for i in range(wide):  # undo the tricks PNG files use to shrink each row
            a, b, c = row[i - step] if i >= step else 0, old[i], old[i - step] if i >= step else 0
            if how == 1:
                row[i] = (row[i] + a) & 255
            elif how == 2:
                row[i] = (row[i] + b) & 255
            elif how == 3:
                row[i] = (row[i] + (a + b) // 2) & 255
            elif how == 4:
                pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                row[i] = (row[i] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        old = row
        for i in range(wide):
            if i % step < 3:
                value, n = value << 1 | row[i] & 1, n + 1
                if n == 8:
                    yield value
                    value = n = 0
