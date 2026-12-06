#!/usr/bin/env python3
"""THE WORLD IN ONE PAGE - Sunday 6 December 2026.

Pure-stdlib Python 3.13 program. Draws a newspaper front page summing up
the world news of Sunday 6 December 2026 as one 1024x1024 PNG and writes
it to $MAKEFUN_OUTPUT_DIR/entry.png (default /output/entry.png).

No network, no clock, no environment reads beyond the output directory:
fully deterministic - two runs produce byte-identical PNGs.

Text is rendered with a hand-built single-stroke vector font defined
below (glyphs are polylines on a 0..8 x 0..10 grid, baseline y=10,
descenders to y=13), so the program needs no font files and no Pillow.
"""

import os
import struct
import zlib

W, H = 1024, 1024

# ---------------------------------------------------------------- font ----
# Each glyph: (advance_units, "x,y x,y| x,y x,y ...") - strokes separated
# by "|", points by spaces. Grid: x 0..8, y 0..10 cap height, baseline 10.
GLYPHS = {
    "A": (9, "0,10 4,0 8,10|2,6 6,6"),
    "B": (8, "0,10 0,0 5,0 6,1 6,3 5,4 0,4|0,4 5,4 7,5 7,8 5,10 0,10"),
    "C": (8, "7,2 5,0 2,0 0,2 0,8 2,10 5,10 7,8"),
    "D": (8, "0,0 0,10 5,10 7,8 7,2 5,0 0,0"),
    "E": (7, "7,0 0,0 0,10 7,10|0,5 5,5"),
    "F": (7, "0,10 0,0 7,0|0,5 5,5"),
    "G": (8, "7,2 5,0 2,0 0,2 0,8 2,10 5,10 7,10 7,6 4,6"),
    "H": (9, "0,0 0,10|8,0 8,10|0,5 8,5"),
    "I": (6, "3,0 3,10|1,0 5,0|1,10 5,10"),
    "J": (7, "6,0 6,8 4,10 2,10 1,9"),
    "K": (8, "0,0 0,10|7,0 1,5|2,6 7,10"),
    "L": (7, "0,0 0,10 7,10"),
    "M": (10, "0,10 0,0 5,7 9,0 9,10"),
    "N": (9, "0,10 0,0 8,10 8,0"),
    "O": (9, "2,0 6,0 8,2 8,8 6,10 2,10 0,8 0,2 2,0"),
    "P": (8, "0,10 0,0 6,0 7,2 7,4 6,5 0,5"),
    "Q": (9, "2,0 6,0 8,2 8,8 6,10 2,10 0,8 0,2 2,0|5,7 8,10"),
    "R": (8, "0,10 0,0 6,0 7,2 7,4 6,5 0,5|2,5 7,10"),
    "S": (8, "7,2 5,0 2,0 0,2 0,4 2,5 5,5 7,7 7,8 5,10 2,10 0,8"),
    "T": (8, "0,0 8,0|4,0 4,10"),
    "U": (9, "0,0 0,8 2,10 6,10 8,8 8,0"),
    "V": (9, "0,0 4,10 8,0"),
    "W": (11, "0,0 2,10 5,4 8,10 10,0"),
    "X": (8, "0,0 8,10|8,0 0,10"),
    "Y": (8, "0,0 4,5 8,0|4,5 4,10"),
    "Z": (8, "0,0 8,0 0,10 8,10"),
    "a": (8, "1,6 1,9 3,10 6,10 7,9 7,6 6,5 3,5 1,6|7,5 7,10"),
    "b": (7, "0,0 0,10|0,5 4,5 6,7 6,9 4,10 0,10"),
    "c": (7, "6,6 4,5 2,5 0,7 0,9 2,10 4,10 6,9"),
    "d": (8, "7,0 7,10|7,5 3,5 1,7 1,9 3,10 7,10"),
    "e": (7, "0,8 6,8|6,6 5,5 3,5 1,6 0,8 1,10 3,10 5,10 6,9"),
    "f": (6, "5,0 3,0 2,2 2,10|1,3 5,3"),
    "g": (8, "1,6 1,9 3,10 6,10 7,9 7,6 6,5 3,5 1,6|7,5 7,11 5,13 3,13 1,12"),
    "h": (7, "0,0 0,10|0,5 3,5 5,6 5,10"),
    "i": (5, "2,5 2,10|2,2 3,2"),
    "j": (5, "3,5 3,11 2,13 1,13|3,2 4,2"),
    "k": (7, "0,0 0,10|5,5 1,8|2,8 6,10"),
    "l": (5, "2,0 2,10"),
    "m": (10, "0,10 0,5 2,5 4,6 4,10|4,6 6,5 8,6 8,10"),
    "n": (7, "0,10 0,5 3,5 5,6 5,10"),
    "o": (8, "2,5 4,5 6,6 6,9 4,10 2,10 0,9 0,6 2,5"),
    "p": (7, "0,5 0,13|0,5 4,5 6,7 6,9 4,10 0,10"),
    "q": (8, "7,5 7,13|7,5 3,5 1,7 1,9 3,10 7,10"),
    "r": (6, "0,10 0,5 3,5 5,6"),
    "s": (7, "6,6 4,5 2,5 1,7 2,8 4,8 6,9 6,10 4,10 2,10"),
    "t": (6, "3,0 3,9 2,10 4,10|1,3 5,3"),
    "u": (8, "0,5 0,9 2,10 5,10 6,9 6,5|6,5 6,10"),
    "v": (8, "0,5 3,10 6,5"),
    "w": (10, "0,5 2,10 4,6 6,10 8,5"),
    "x": (7, "0,5 6,10|6,5 0,10"),
    "y": (8, "0,5 3,10 6,5|3,10 3,13 2,13"),
    "z": (7, "0,5 6,5 0,10 6,10"),
    "0": (8, "2,0 6,0 8,2 8,8 6,10 2,10 0,8 0,2 2,0"),
    "1": (7, "4,0 4,10|2,2 4,0|1,10 6,10"),
    "2": (8, "1,2 2,0 6,0 7,2 7,4 5,6 1,10 7,10"),
    "3": (8, "1,1 3,0 6,0 7,2 7,4 5,5 7,6 7,8 6,10 3,10 1,9"),
    "4": (8, "5,0 5,10|0,6 6,6|5,0 0,6"),
    "5": (8, "7,0 1,0 1,4 5,4 7,6 7,8 5,10 1,10"),
    "6": (8, "6,1 4,0 2,1 1,3 1,7 2,10 5,10 7,8 7,6 5,5 2,5"),
    "7": (8, "0,0 8,0 4,10"),
    "8": (8, "2,0 6,0 8,2 8,4 6,5 2,5 0,4 0,2 2,0|0,5 0,8 2,10 6,10 8,8 8,6 6,5"),
    "9": (8, "2,0 5,0 7,2 7,6 6,9 4,10 2,10 1,8|7,0 7,5 2,5"),
    " ": (4, ""),
    ".": (4, "1,9 2,9"),
    ",": (4, "1,9 2,10 1,12"),
    ":": (4, "1,3 2,3|1,8 2,8"),
    ";": (4, "1,3 2,3|1,8 2,10 1,12"),
    "'": (4, "1,0 2,2"),
    "\u2019": (4, "1,0 2,2"),
    '"': (6, "1,0 2,2|4,0 5,2"),
    "!": (4, "2,0 2,7|1,9 2,9"),
    "?": (8, "1,2 3,0 6,0 7,2 7,4 5,6 4,7 4,8|3,9 4,9"),
    "-": (7, "1,5 6,5"),
    "\u2013": (9, "0,5 8,5"),
    "(": (5, "4,0 2,2 2,8 4,10"),
    ")": (5, "1,0 3,2 3,8 1,10"),
    "%": (10, "8,0 1,10|1,1 3,1 3,3 1,3 1,1|6,7 8,7 8,9 6,9 6,7"),
    "$": (8, "4,0 4,10|7,2 5,0 2,0 1,2 1,3 3,4 6,5 7,6 7,8 5,10 2,10 0,8"),
    "/": (6, "5,0 1,10"),
    "+": (8, "4,2 4,8|1,5 7,5"),
    "=": (8, "1,4 7,4|1,7 7,7"),
    "\u00b7": (4, "1,5 2,5"),
}


def _parse_glyphs():
    parsed = {}
    for ch, (adv, spec) in GLYPHS.items():
        strokes = []
        for stroke in spec.split("|"):
            stroke = stroke.strip()
            if not stroke:
                continue
            pts = []
            for tok in stroke.split():
                x, y = tok.split(",")
                pts.append((int(x), int(y)))
            strokes.append(pts)
        parsed[ch] = (adv, strokes)
    return parsed


PARSED = _parse_glyphs()


def text_width(s, scale):
    """Width in pixels of string s at the given scale."""
    w = 0.0
    for ch in s:
        adv, _ = PARSED.get(ch, PARSED["?"])
        w += adv * scale
    return w


def wrap_text(s, scale, max_w):
    """Greedy word wrap; returns list of lines fitting max_w pixels."""
    lines, cur = [], ""
    for word in s.split(" "):
        trial = word if not cur else cur + " " + word
        if text_width(trial, scale) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


# -------------------------------------------------------------- canvas ----
PAPER = (246, 241, 229)
INK = (25, 25, 25)
RED = (179, 32, 42)
DARKRED = (142, 26, 34)
BLUE = (31, 78, 121)
GOLD = (201, 151, 0)
DARKGOLD = (160, 118, 0)
GREY = (107, 107, 107)
LIGHTGREY = (201, 194, 176)
PANEL = (255, 253, 244)
WHITE = (255, 255, 255)


class Canvas:
    def __init__(self, w=W, h=H, bg=PAPER):
        self.w, self.h = w, h
        self.buf = bytearray(w * h * 3)
        self.fill_rect(0, 0, w, h, bg)

    def px(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.buf[i], self.buf[i + 1], self.buf[i + 2] = c

    def fill_rect(self, x, y, w, h, c):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                i = base + (xx - x0) * 3
                self.buf[i], self.buf[i + 1], self.buf[i + 2] = c

    def rect(self, x, y, w, h, c, t=1):
        self.fill_rect(x, y, w, t, c)
        self.fill_rect(x, y + h - t, w, t, c)
        self.fill_rect(x, y, t, h, c)
        self.fill_rect(x + w - t, y, t, h, c)

    def disc(self, cx, cy, r, c):
        for dy in range(-r, r + 1):
            for dx in range(-r, r + 1):
                if dx * dx + dy * dy <= r * r:
                    self.px(cx + dx, cy + dy, c)

    def line(self, x0, y0, x1, y1, c, w=1):
        """Bresenham line with round caps, width w."""
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err, x, y = dx - dy, x0, y0
        r = max(0, w // 2)
        while True:
            if r:
                self.disc(x, y, r, c)
            else:
                self.px(x, y, c)
            if x == x1 and y == y1:
                break
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x += sx
            if e2 < dx:
                err += dx
                y += sy

    def polyline(self, pts, c, w=1):
        for a, b in zip(pts, pts[1:]):
            self.line(a[0], a[1], b[0], b[1], c, w)

    def fill_poly(self, pts, c):
        """Scanline fill for a simple polygon (list of (x, y))."""
        if len(pts) < 3:
            return
        ys = [p[1] for p in pts]
        for y in range(max(0, min(ys)), min(self.h, max(ys) + 1)):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for j in range(0, len(xs) - 1, 2):
                for x in range(max(0, int(xs[j]) + 1), min(self.w, int(xs[j + 1]) + 1)):
                    self.px(x, y, c)

    def text(self, s, x, y, scale, c, align="l"):
        """Draw string; y is the top of the cap height. Returns width."""
        if align == "c":
            x -= text_width(s, scale) / 2
        elif align == "r":
            x -= text_width(s, scale)
        lw = max(1, round(scale * 1.15))
        cx = float(x)
        for ch in s:
            adv, strokes = PARSED.get(ch, PARSED["?"])
            for stroke in strokes:
                pts = [(round(cx + px * scale), round(y + py * scale))
                       for px, py in stroke]
                if len(pts) == 1:
                    self.disc(pts[0][0], pts[0][1], max(1, lw // 2), c)
                else:
                    self.polyline(pts, c, lw)
            cx += adv * scale
        return cx - x

    def para(self, s, x, y, scale, c, max_w, leading=None):
        """Wrapped paragraph; returns y after the last line."""
        lh = leading if leading is not None else round(scale * 15)
        for line in wrap_text(s, scale, max_w):
            self.text(line, x, y, scale, c)
            y += lh
        return y


# ----------------------------------------------------------------- PNG ----
def _chunk(kind, data):
    out = struct.pack(">I", len(data)) + kind + data
    out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    return out


def write_png(path, cv):
    raw = bytearray()
    for y in range(cv.h):
        raw.append(0)
        raw += cv.buf[y * cv.w * 3:(y + 1) * cv.w * 3]
    png = b"\x89PNG\r\n\x1a\n"
    png += _chunk(b"IHDR", struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0))
    png += _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += _chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


# --------------------------------------------------------- illustrations ----
def draw_gold_bars(cv, x, y, w, h):
    """Stack of gold ingots on a dark shelf."""
    cv.fill_rect(x, y, w, h, (38, 34, 26))
    cv.fill_rect(x, y + h - 10, w, 10, (24, 21, 15))
    bw, bh = w // 3 - 8, h // 3
    # bottom row: two bars
    for i, bx in enumerate((x + 8, x + 8 + bw + 6)):
        top = y + h - 10 - bh
        cv.fill_poly([(bx + 5, top), (bx + bw - 5, top),
                      (bx + bw, top + bh), (bx, top + bh)], GOLD)
        cv.line(bx + 5, top, bx + bw - 5, top, DARKGOLD, 2)
    # top bar centred
    bx = x + w // 2 - bw // 2
    top = y + h - 10 - 2 * bh - 2
    cv.fill_poly([(bx + 5, top), (bx + bw - 5, top),
                  (bx + bw, top + bh), (bx, top + bh)], GOLD)
    cv.line(bx + 5, top, bx + bw - 5, top, DARKGOLD, 2)
    # shine marks
    cv.line(x + 14, y + 14, x + 26, y + 26, (255, 230, 130), 2)
    cv.line(x + w - 26, y + 12, x + w - 14, y + 24, (255, 230, 130), 2)


def draw_flag(cv, x, y, w, h):
    """Simple US flag: stripes + blue canton with star dots."""
    stripe = h // 13
    for i in range(13):
        c = RED if i % 2 == 0 else WHITE
        cv.fill_rect(x, y + i * stripe, w, stripe + 1, c)
    cw, ch = int(w * 0.42), stripe * 7
    cv.fill_rect(x, y, cw, ch, BLUE)
    for r in range(4):
        for col in range(5):
            sx = x + 8 + col * (cw - 14) // 4
            sy = y + 6 + r * (ch - 12) // 3
            cv.disc(sx, sy, 2, WHITE)


def draw_tunnel(cv, x, y, w, h):
    """Expressway tunnel mouth with flames inside."""
    cv.fill_rect(x, y, w, h, (52, 52, 58))
    # tunnel arch (dark opening)
    cx, base = x + w // 2, y + h - 8
    rw, rh = w // 2 - 12, h - 26
    for yy in range(y + 12, base):
        t = (yy - (y + 12)) / max(1, base - (y + 12))
        half = rw * (1 - t * t) ** 0.5
        for xx in range(int(cx - half), int(cx + half) + 1):
            cv.px(xx, yy, (12, 12, 14))
    # road lines
    cv.line(x + 8, base - 2, x + w - 8, base - 2, (200, 200, 200), 2)
    # flames
    fx, fy = cx - 8, base - 16
    cv.fill_poly([(fx - 16, fy), (fx - 6, fy - 34), (fx + 2, fy - 12),
                  (fx + 10, fy - 30), (fx + 20, fy)], (240, 120, 20))
    cv.fill_poly([(fx - 6, fy), (fx - 2, fy - 18), (fx + 4, fy - 8),
                  (fx + 8, fy - 16), (fx + 12, fy)], (250, 200, 40))
    # smoke
    cv.disc(cx - 26, y + 22, 7, (120, 120, 120))
    cv.disc(cx - 14, y + 14, 9, (140, 140, 140))
    cv.disc(cx + 2, y + 20, 7, (120, 120, 120))


def draw_white_house(cv, x, y, w, h):
    """White House silhouette on a pale blue sky."""
    cv.fill_rect(x, y, w, h, (214, 228, 240))
    cv.fill_rect(x, y + h - 26, w, 26, (90, 120, 70))  # lawn
    bw = w - 24
    bx, by = x + 12, y + h - 26 - 44
    cv.fill_rect(bx, by, bw, 44, WHITE)               # main block
    cv.fill_rect(bx - 8, by + 44, bw + 16, 4, (180, 180, 180))
    # pediment
    cv.fill_poly([(bx + bw // 2 - 26, by), (bx + bw // 2 + 26, by),
                  (bx + bw // 2, by - 18)], WHITE)
    cv.line(bx + bw // 2 - 26, by, bx + bw // 2 + 26, by, (150, 150, 150), 2)
    # columns
    for i in range(5):
        colx = bx + 10 + i * (bw - 20) // 4
        cv.fill_rect(colx, by + 6, 5, 38, (210, 210, 210))
    # flag pole + flag
    cv.line(bx + bw // 2, by - 18, bx + bw // 2, by - 34, INK, 2)
    cv.fill_rect(bx + bw // 2, by - 34, 16, 9, RED)
    cv.fill_rect(bx + bw // 2, by - 34, 16, 3, WHITE)


# -------------------------------------------------------------- chart -----
def draw_btc_chart(cv, x, y, w, h):
    """Bitcoin 1-6 Dec 2026: $60,325 -> $41,700 low -> ~$43,671."""
    cv.fill_rect(x, y, w, h, PANEL)
    cv.rect(x, y, w, h, LIGHTGREY, 1)
    cv.text("BITCOIN 1-6 DEC 2026", x + 14, y + 12, 1.35, INK)
    cv.text("-28% IN FIVE DAYS", x + w - 14, y + 12, 1.35, RED, align="r")
    px0, px1 = x + 52, x + w - 16
    py0, py1 = y + 44, y + h - 44
    lo, hi = 38000.0, 62000.0

    def X(day):
        return px0 + (day - 1) / 5.0 * (px1 - px0)

    def Y(price):
        return py1 - (price - lo) / (hi - lo) * (py1 - py0)

    for val, lab in ((60000, "$60K"), (50000, "$50K"), (40000, "$40K")):
        gy = round(Y(val))
        cv.line(px0, gy, px1, gy, LIGHTGREY, 1)
        cv.text(lab, x + 8, gy - 6, 1.15, GREY)
    pts = [(1, 60325), (3, 52800), (4, 41700), (5, 43975), (6, 43671)]
    cv.polyline([(round(X(d)), round(Y(p))) for d, p in pts], RED, 4)
    for d, p in pts:
        cv.disc(round(X(d)), round(Y(p)), 5, RED)
        cv.disc(round(X(d)), round(Y(p)), 2, WHITE)
    cv.text("LOW $41,700", round(X(4)) - 4, round(Y(41700)) + 12, 1.25, DARKRED,
            align="c")
    for d, p in pts:
        cv.text("%d DEC" % d, round(X(d)), py1 + 10, 1.15, GREY, align="c")
    cv.text("BTC $43,671  -17.3% in 24h", x + 14, y + h - 18, 1.3, INK)


# ---------------------------------------------------------------- page -----
def draw_masthead(cv):
    cv.fill_rect(26, 22, 972, 3, INK)
    cv.text("THE WORLD IN ONE PAGE", 512, 34, 4.4, INK, align="c")
    cv.text("SUNDAY, 6 DECEMBER 2026", 26, 92, 1.6, INK)
    cv.text("WORLD EDITION", 998, 92, 1.6, INK, align="r")
    cv.fill_rect(26, 116, 972, 3, INK)


def draw_lead(cv):
    x0, y0, w, h = 26, 130, 972, 340
    cv.rect(x0, y0, w, h, INK, 2)
    cv.text("LEAD STORY  -  MARKETS", x0 + 14, y0 + 14, 1.5, RED)
    cv.text("BITCOIN CRASHES", x0 + 14, y0 + 42, 3.4, INK)
    cv.text("BELOW $42,000", x0 + 14, y0 + 84, 3.4, INK)
    body = ("Bitcoin traded near $43,700 on Sunday after plunging below "
            "$42,000 on Friday, its lowest since January 2024. More than "
            "$3.6bn of leveraged bets were liquidated and 530,000 traders "
            "wiped out. The sell-off followed a US warning on AI and "
            "encryption and $536m of ETF outflows.")
    cv.para(body, x0 + 14, y0 + 134, 1.4, INK, 520, leading=21)
    cv.text("BTC $43,671 -17.3%   ETH $1,303 -16.4%   GOLD $3,795 +1.6%",
            x0 + 14, y0 + 306, 1.3, INK)
    draw_btc_chart(cv, x0 + 556, y0 + 12, 402, 316)
    cv.text("Sources: CoinDesk, Reuters, CoinGlass  -  6 December 2026",
            x0 + 14, y0 + 268, 1.35, GREY)
    cv.fill_rect(x0 + 14, y0 + 292, 520, 2, RED)


def draw_card(cv, x, y, w, h, accent, kicker, headline, body, source, art):
    cv.fill_rect(x, y, w, 6, accent)
    cv.rect(x, y + 6, w, h - 6, LIGHTGREY, 1)
    cv.text(kicker, x + 14, y + 20, 1.3, accent)
    lines = wrap_text(headline, 2.0, w - 160)
    hy = y + 44
    for ln in lines[:2]:
        cv.text(ln, x + 14, hy, 2.0, INK)
        hy += 28
    by = hy + 6
    cv.para(body, x + 14, by, 1.4, INK, w - 160, leading=20)
    art(cv, x + w - 148, y + 44, 134, 96)
    cv.text(source, x + 14, y + h - 26, 1.25, GREY)


def build_page():
    cv = Canvas()
    draw_masthead(cv)
    draw_lead(cv)
    cards = [
        (26, 486, BLUE, "ECONOMY  -  GOLD",
         "GOLD SOARS AS US SHEDS 6,000 JOBS",
         "US employers cut 6,000 jobs in November, against forecasts "
         "of a 90,000 gain. Gold jumped to $3,795 an ounce.",
         "Source: Reuters, Bloomberg  -  6 December 2026", draw_gold_bars),
        (525, 486, DARKRED, "UNITED STATES",
         "FORT HOOD GUNMAN EXECUTED",
         "Former Army Major Nidal Hasan was executed by firing squad "
         "on Saturday at Fort Hood, 17 years after he killed 13 people "
         "there.",
         "Source: Associated Press  -  6 December 2026", draw_flag),
        (26, 739, (120, 60, 10), "CHINA",
         "26 KILLED IN CHINA TUNNEL BLAZE",
         "A fire in an expressway tunnel in eastern China killed 26 "
         "people trapped after a truck caught fire, state media reported "
         "on Saturday.",
         "Source: Xinhua  -  6 December 2026", draw_tunnel),
        (525, 739, BLUE, "WHITE HOUSE",
         "TRUMP PICKS WALTZ AS PRESS SECRETARY",
         "President Donald Trump has chosen UN Ambassador Mike Waltz as "
         "his next White House press secretary, starting on 1 January "
         "2027.",
         "Source: Associated Press  -  6 December 2026", draw_white_house),
    ]
    for (cx, cy, acc, kick, head, body, src, art) in cards:
        draw_card(cv, cx, cy, 473, 237, acc, kick, head, body, src, art)
    cv.fill_rect(26, 992, 972, 2, INK)
    cv.text("Compiled Sunday 6 December 2026, 07:00 UTC  -  every story "
            "names its source and date  -  prices as reported that morning",
            512, 1002, 1.2, GREY, align="c")
    return cv


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    size = write_png(path, build_page())
    print("entry.png OK: %d bytes, 1024x1024 pixels" % size)


if __name__ == "__main__":
    main()
