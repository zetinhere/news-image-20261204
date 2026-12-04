#!/usr/bin/env python3
"""Friday 4 December 2026 in one picture -- a make.fun news-image entry.

The program paints a 1024x1024 broadsheet for Friday 4 December 2026
and saves it as PNG: the day in a masthead, two lead stories (Kyiv's
third day under Russian strikes; the winter storm drowning Gaza's tent
camps), a world map carrying seven numbered pins, six picture-led story
panels, a rail of the day's numbers, and a strip of sixteen more stories
-- thirty-plus real stories, dated where they belong to 2 or 3 December.

Everything is drawn from scratch with the standard library only: a
row-based RGB canvas, a hand-made 6x7 pixel font, and
a small zlib PNG writer. No network, no system fonts, no image files --
so running the program twice writes the same bytes twice. The picture
lands in /output/entry.png, or in $MAKEFUN_OUTPUT_DIR/entry.png.
"""

import math
import os
import struct
import zlib

W, H = 1024, 1024

# ---------------------------------------------------------------- palette
PAPER = (248, 244, 233)
INK = (18, 30, 58)
RED = (178, 16, 44)
RED_DK = (138, 11, 33)
TEAL = (28, 90, 108)
SEA = (196, 219, 227)
LAND = (214, 201, 162)
COAST = (148, 130, 90)
GOLD = (196, 140, 44)
GREY = (108, 108, 102)
WHITE = (255, 255, 255)
CARD = (255, 255, 255)


# ---------------------------------------------------------------- raster
class Screen:
    """An RGB canvas kept as one bytearray per row, with a drawing kit."""

    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        blank = bytes(bg) * w
        self.rows = [bytearray(blank) for _ in range(h)]

    def put(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            row = self.rows[y]
            row[x * 3:x * 3 + 3] = bytes(c)

    def fill(self, x, y, w, h, c):
        xa, ya = max(0, x), max(0, y)
        xb, yb = min(self.w, x + w), min(self.h, y + h)
        if xb <= xa or yb <= ya:
            return
        span = bytes(c) * (xb - xa)
        for yy in range(ya, yb):
            row = self.rows[yy]
            row[xa * 3:xb * 3] = span

    def hline(self, x, y, w, c):
        self.fill(x, y, w, 1, c)

    def vline(self, x, y, h, c):
        self.fill(x, y, 1, h, c)

    def seg(self, x0, y0, x1, y1, c):
        # Digital differential analyser: step along the longer axis.
        steps = max(abs(x1 - x0), abs(y1 - y0))
        if steps == 0:
            self.put(x0, y0, c)
            return
        for i in range(steps + 1):
            t = i / steps
            self.put(round(x0 + (x1 - x0) * t),
                     round(y0 + (y1 - y0) * t), c)

    def disc(self, cx, cy, r, c, solid=True):
        for dy in range(-r, r + 1):
            half = int(math.sqrt(max(0, r * r - dy * dy)))
            if solid:
                self.fill(cx - half, cy + dy, 2 * half + 1, 1, c)
            else:
                self.put(cx - half, cy + dy, c)
                self.put(cx + half, cy + dy, c)

    def fillpoly(self, pts, c):
        # Even-odd scanline fill from an edge table built up front.
        if len(pts) < 3:
            return
        edges = []
        n = len(pts)
        for i in range(n):
            ax, ay = pts[i]
            bx, by = pts[(i + 1) % n]
            if ay == by:
                continue
            lo, hi = (ay, by) if ay < by else (by, ay)
            x_at_lo = ax if ay < by else bx
            edges.append((lo, hi, x_at_lo, (bx - ax) / (by - ay)))
        top = min(e[0] for e in edges)
        bot = max(e[1] for e in edges)
        for y in range(max(0, top), min(self.h, bot)):
            cuts = sorted(e[2] + e[3] * (y - e[0])
                          for e in edges if e[0] <= y < e[1])
            for k in range(0, len(cuts) - 1, 2):
                xa, xb = int(cuts[k]), int(cuts[k + 1])
                if xb > xa:
                    self.fill(xa, y, xb - xa, 1, c)

    def outline(self, pts, c):
        for i in range(len(pts)):
            ax, ay = pts[i]
            bx, by = pts[(i + 1) % len(pts)]
            self.seg(ax, ay, bx, by, c)


# ---------------------------------------------------------------- PNG out
def _png_chunk(typ, data):
    body = struct.pack(">I", len(data)) + typ + data
    body += struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)
    return body


def save_png(sc, path):
    image = bytearray()
    for row in sc.rows:
        image.append(0)  # filter byte: none
        image += row
    png = bytearray(b"\x89PNG\r\n\x1a\n")
    png += _png_chunk(b"IHDR", struct.pack(">IIBBBBB", sc.w, sc.h, 8, 2, 0, 0, 0))
    png += _png_chunk(b"IDAT", zlib.compress(bytes(image), 9))
    png += _png_chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


# ---------------------------------------------------------------- 5x7 font
# Glyphs hand-drawn for this entry: 7 rows of 6 cells, '#' = ink.
FONT = {
    'A': ("#####.", "#...#.", "#...#.", "#####.", "#...#.", "#...#.", "#...#."),
    'B': ("####..", "#...#.", "#...#.", "####..", "#...#.", "#...#.", "####.."),
    'C': (".####.", "#.....", "#.....", "#.....", "#.....", "#.....", ".####."),
    'D': ("###...", "#..#..", "#...#.", "#...#.", "#...#.", "#..#..", "###..."),
    'E': ("#####.", "#.....", "#.....", "####..", "#.....", "#.....", "#####."),
    'F': ("#####.", "#.....", "#.....", "####..", "#.....", "#.....", "#....."),
    'G': (".####.", "#.....", "#.....", "#..##.", "#...#.", "#...#.", ".###.."),
    'H': ("#...#.", "#...#.", "#...#.", "#####.", "#...#.", "#...#.", "#...#."),
    'I': ("#####.", "..#...", "..#...", "..#...", "..#...", "..#...", "#####."),
    'J': ("..###.", "...#..", "...#..", "...#..", "...#..", "#..#..", ".##..."),
    'K': ("#...#.", "#..#..", "#.#...", "##....", "#.#...", "#..#..", "#...#."),
    'L': ("#.....", "#.....", "#.....", "#.....", "#.....", "#.....", "#####."),
    'M': ("#...#.", "##.##.", "#.#.#.", "#.#.#.", "#...#.", "#...#.", "#...#."),
    'N': ("#...#.", "#...#.", "##..#.", "#.#.#.", "#..##.", "#...#.", "#...#."),
    'O': (".###..", "#...#.", "#...#.", "#...#.", "#...#.", "#...#.", ".###.."),
    'P': ("####..", "#...#.", "#...#.", "####..", "#.....", "#.....", "#....."),
    'Q': (".###..", "#...#.", "#...#.", "#...#.", "#.#.#.", "#..#..", ".##.#."),
    'R': ("####..", "#...#.", "#...#.", "####..", "#.#...", "#..#..", "#...#."),
    'S': (".####.", "#.....", "#.....", ".###..", "....#.", "....#.", "####.."),
    'T': ("#####.", "..#...", "..#...", "..#...", "..#...", "..#...", "..#..."),
    'U': ("#...#.", "#...#.", "#...#.", "#...#.", "#...#.", "#...#.", ".###.."),
    'V': ("#...#.", "#...#.", "#...#.", "#...#.", "#...#.", ".#.#..", "..#..."),
    'W': ("#...#.", "#...#.", "#...#.", "#.#.#.", "#.#.#.", "#.#.#.", ".#.#.."),
    'X': ("#...#.", ".#.#..", "..#...", "..#...", "..#...", ".#.#..", "#...#."),
    'Y': ("#...#.", "#...#.", ".#.#..", "..#...", "..#...", "..#...", "..#..."),
    'Z': ("#####.", "....#.", "...#..", "..#...", ".#....", "#.....", "#####."),
    '0': (".###..", "#..##.", "#.#.#.", "#.#.#.", "##..#.", "#...#.", ".###.."),
    '1': ("..#...", ".##...", "..#...", "..#...", "..#...", "..#...", ".###.."),
    '2': (".###..", "#...#.", "....#.", "...#..", "..#...", ".#....", "#####."),
    '3': ("####..", "....#.", "....#.", ".###..", "....#.", "....#.", "####.."),
    '4': ("...#..", "..##..", ".#.#..", "#..#..", "#####.", "...#..", "...#.."),
    '5': ("#####.", "#.....", "####..", "....#.", "....#.", "#...#.", ".###.."),
    '6': (".###..", "#.....", "#.....", "####..", "#...#.", "#...#.", ".###.."),
    '7': ("#####.", "....#.", "...#..", "...#..", "..#...", "..#...", "..#..."),
    '8': (".###..", "#...#.", "#...#.", ".###..", "#...#.", "#...#.", ".###.."),
    '9': (".###..", "#...#.", "#...#.", ".####.", "....#.", "....#.", ".###.."),
    '.': ("......", "......", "......", "......", "......", ".##...", ".##..."),
    ',': ("......", "......", "......", "......", ".##...", ".##...", ".#...."),
    ':': ("......", ".##...", ".##...", "......", ".##...", ".##...", "......"),
    ';': ("......", ".##...", ".##...", "......", ".##...", ".##...", ".#...."),
    '!': ("..#...", "..#...", "..#...", "..#...", "..#...", "......", "..#..."),
    '?': (".###..", "#...#.", "....#.", "...#..", "..#...", "......", "..#..."),
    "'": ("..#...", "..#...", ".#....", "......", "......", "......", "......"),
    '-': ("......", "......", "......", "#####.", "......", "......", "......"),
    '/': ("....#.", "...#..", "...#..", "..#...", ".#....", ".#....", "#....."),
    '(': ("...#..", "..#...", ".#....", ".#....", ".#....", "..#...", "...#.."),
    ')': (".#....", "..#...", "...#..", "...#..", "...#..", "..#...", ".#...."),
    '&': (".##...", "#..#..", "#.#...", ".#....", "#.#.#.", "#..#..", ".##.#."),
    '%': ("##..#.", "##.#..", "...#..", "..#...", ".#....", "#.#.#.", "#.###."),
    '+': ("......", "..#...", "..#...", "#####.", "..#...", "..#...", "......"),
    '=': ("......", "......", "#####.", "......", "#####.", "......", "......"),
    '*': ("......", "#.#.#.", ".###..", "#####.", ".###..", "#.#.#.", "......"),
    '"': (".#.#..", ".#.#..", ".#.#..", "......", "......", "......", "......"),
    '>': ("#.....", ".#....", "..#...", "...#..", "..#...", ".#....", "#....."),
    '<': ("....#.", "...#..", "..#...", ".#....", "..#...", "...#..", "....#."),
    '$': (".###..", "#.#.#.", "#.###.", ".###..", "##.#..", "#.#.#.", ".###.."),
    ' ': ("......", "......", "......", "......", "......", "......", "......"),
}


def str_w(s, sc):
    return len(s) * 7 * sc - sc


def put_text(sc, x, y, s, scale, color):
    """Draw text (upper-cased; unknown chars become blanks). Returns end x."""
    text = s.upper()
    cx = x
    for ch in text:
        rows = FONT.get(ch) or FONT[" "]
        for r in range(7):
            bits = rows[r]
            for col in range(6):
                if bits[col] == '#':
                    sc.fill(cx + col * scale, y + r * scale, scale, scale, color)
        cx += 7 * scale
    return cx


def put_centre(sc, x, y, w, s, scale, color):
    put_text(sc, x + (w - str_w(s, scale)) // 2, y, s, scale, color)


def _wrap(s, max_chars):
    lines = []
    current = []
    width = 0
    for word in s.split():
        extra = len(word) + (1 if current else 0)
        if width + extra > max_chars and current:
            lines.append(" ".join(current))
            current, width = [word], len(word)
        else:
            current.append(word)
            width += extra
    if current:
        lines.append(" ".join(current))
    return lines


def put_para(sc, x, y, w, s, scale, color, leading=None):
    """Draw a wrapped paragraph; returns y just below the last line."""
    gap = 7 * scale + 3 if leading is None else leading
    yy = y
    for ln in _wrap(s, max(1, w // (7 * scale))):
        put_text(sc, x, yy, ln, scale, color)
        yy = yy + gap
    return yy


# ---------------------------------------------------------------- pictograms
def pic_burst(sc, x, y, s, c):
    # Strike flash: eight spokes around a core.
    cx, cy = x + s // 2, y + s // 2
    for k in range(8):
        a = k * math.pi / 4
        r0 = s // 5 if k % 2 == 0 else s // 3
        sc.seg(int(cx + r0 * math.cos(a)), int(cy + r0 * math.sin(a)),
               int(cx + (s // 2) * math.cos(a)), int(cy + (s // 2) * math.sin(a)), c)
    sc.disc(cx, cy, s // 7, c)


def pic_storm(sc, x, y, s, c):
    # Tent under rain: triangle shelter, drops above, puddle below.
    u = s // 16
    sc.fillpoly([(x + 2 * u, y + 12 * u), (x + 8 * u, y + 5 * u),
                 (x + 14 * u, y + 12 * u)], c)
    sc.fill(x + 7 * u, y + 9 * u, 2 * u, 3 * u, PAPER)
    for dx in (3, 7, 11):
        sc.seg(x + dx * u, y + 1 * u, x + (dx - 1) * u, y + 3 * u, c)
    sc.hline(x + 1 * u, y + 14 * u, 14 * u, c)


def pic_talks(sc, x, y, s, c):
    # Two speech bubbles: a negotiation that just broke down.
    u = s // 16
    sc.fill(x + 1 * u, y + 2 * u, 7 * u, 5 * u, c)
    sc.fillpoly([(x + 3 * u, y + 7 * u), (x + 5 * u, y + 7 * u),
                 (x + 3 * u, y + 10 * u)], c)
    sc.fill(x + 9 * u, y + 8 * u, 6 * u, 5 * u, TEAL)
    sc.fillpoly([(x + 11 * u, y + 13 * u), (x + 13 * u, y + 13 * u),
                 (x + 13 * u, y + 15 * u)], TEAL)
    sc.seg(x + 10 * u, y + 5 * u, x + 13 * u, y + 2 * u, RED)
    sc.seg(x + 13 * u, y + 5 * u, x + 10 * u, y + 2 * u, RED)


def pic_elnino(sc, x, y, s, c):
    # Blazing sun over a rising wave: the strongest El Nino on record.
    u = s // 16
    cx, cy = x + 8 * u, y + 6 * u
    for k in range(8):
        a = k * math.pi / 4
        sc.seg(int(cx + 4 * u * math.cos(a)), int(cy + 4 * u * math.sin(a)),
               int(cx + 6 * u * math.cos(a)), int(cy + 6 * u * math.sin(a)), GOLD)
    sc.disc(cx, cy, 3 * u, GOLD)
    pts = [(x + 1 * u, y + 13 * u), (x + 4 * u, y + 10 * u), (x + 7 * u, y + 13 * u),
           (x + 10 * u, y + 10 * u), (x + 13 * u, y + 13 * u), (x + 15 * u, y + 11 * u),
           (x + 15 * u, y + 15 * u), (x + 1 * u, y + 15 * u)]
    sc.fillpoly(pts, TEAL)


def pic_medal(sc, x, y, s, c):
    # A prize medal with a crack through it: the Nobel row.
    u = s // 16
    cx, cy = x + 8 * u, y + 9 * u
    sc.seg(x + 5 * u, y + 1 * u, x + 8 * u, y + 4 * u, RED)
    sc.seg(x + 11 * u, y + 1 * u, x + 8 * u, y + 4 * u, RED)
    sc.disc(cx, cy, 6 * u, GOLD, solid=False)
    sc.disc(cx, cy, 4 * u, GOLD)
    sc.seg(cx - 2 * u, cy, cx + 2 * u, cy, INK)
    sc.seg(cx, cy - 2 * u, cx, cy + 2 * u, INK)


def pic_train(sc, x, y, s, c):
    # Armoured train front on rails: Kim's state visit to China.
    u = s // 16
    sc.fill(x + 3 * u, y + 2 * u, 10 * u, 8 * u, c)
    sc.fill(x + 5 * u, y + 4 * u, 2 * u, 2 * u, PAPER)
    sc.fill(x + 9 * u, y + 4 * u, 2 * u, 2 * u, PAPER)
    sc.fill(x + 4 * u, y + 11 * u, 2 * u, 2 * u, c)
    sc.fill(x + 10 * u, y + 11 * u, 2 * u, 2 * u, c)
    sc.hline(x + 1 * u, y + 14 * u, 14 * u, c)
    sc.hline(x + 1 * u, y + 15 * u, 14 * u, c)
    sc.seg(x + 6 * u, y + 2 * u, x + 6 * u, y, GOLD)
    sc.seg(x + 10 * u, y + 2 * u, x + 10 * u, y, GOLD)


def pic_dome(sc, x, y, s, c):
    # Parliament dome over columns: India's two big bills.
    u = s // 16
    sc.fill(x + 2 * u, y + 13 * u, 12 * u, 2 * u, c)
    for k in range(4):
        sc.fill(x + (3 + k * 3) * u, y + 9 * u, 1 * u, 4 * u, c)
    sc.fill(x + 2 * u, y + 8 * u, 12 * u, 1 * u, c)
    sc.fillpoly([(x + 4 * u, y + 8 * u), (x + 12 * u, y + 8 * u),
                 (x + 10 * u, y + 3 * u), (x + 6 * u, y + 3 * u)], c)
    sc.fill(x + 7 * u, y + 1 * u, 2 * u, 2 * u, c)


def pic_chess(sc, x, y, s, c):
    # 4x4 board with a knight's L-move: Gukesh draws game 7.
    u = s // 16
    for r in range(4):
        for col in range(4):
            if (r + col) % 2 == 0:
                sc.fill(x + (2 + col * 3) * u, y + (2 + r * 3) * u, 3 * u, 3 * u, c)
    sc.fill(x + 2 * u, y + 2 * u, 3 * u, 3 * u, RED)
    sc.seg(x + 3 * u, y + 3 * u, x + 12 * u, y + 3 * u, GOLD)
    sc.seg(x + 12 * u, y + 3 * u, x + 12 * u, y + 12 * u, GOLD)


# ---------------------------------------------------------------- world map
# Rough equirectangular continents for the map band (x0, y0, w, h).
def draw_map(sc, x0, y0, w, h):
    sc.fill(x0, y0, w, h, SEA)
    kx, ky = w / 360.0, h / 130.0
    proj = lambda lon, lat: (x0 + round((lon + 180) * kx),
                            y0 + round((75 - lat) * ky))

    def land(ll):
        sc.fillpoly([proj(lo, la) for lo, la in ll], LAND)

    # North America (with Alaska panhandle and Central America tail)
    land([(-166, 68), (-145, 70), (-125, 71), (-105, 69), (-90, 69),
          (-82, 70), (-75, 68), (-65, 60), (-58, 52), (-55, 47),
          (-65, 44), (-70, 42), (-76, 35), (-81, 31), (-81, 26),
          (-87, 21), (-92, 15), (-95, 16), (-100, 19), (-105, 21),
          (-110, 24), (-115, 29), (-120, 34), (-124, 42), (-124, 48),
          (-130, 55), (-140, 60), (-152, 58), (-160, 58), (-166, 60)])
    # Greenland
    land([(-55, 60), (-42, 60), (-32, 68), (-38, 74), (-50, 76),
          (-58, 75), (-60, 70), (-58, 64)])
    # South America
    land([(-78, 8), (-72, 12), (-62, 9), (-52, 5), (-44, -2),
          (-35, -7), (-38, -15), (-40, -22), (-48, -27), (-55, -34),
          (-62, -41), (-66, -47), (-69, -52), (-72, -50), (-73, -40),
          (-72, -30), (-71, -20), (-76, -14), (-80, -6), (-81, 1)])
    # Europe
    land([(-10, 37), (-9, 43), (-2, 48), (-1, 51), (3, 51), (7, 54),
          (8, 57), (10, 59), (13, 56), (18, 56), (21, 58), (25, 60),
          (29, 62), (31, 68), (35, 68), (42, 66), (45, 60), (42, 52),
          (38, 47), (33, 45), (28, 44), (23, 40), (20, 40), (15, 44),
          (10, 44), (7, 44), (3, 43), (0, 40), (-3, 36), (-8, 37)])
    # Africa
    land([(-16, 16), (-12, 28), (-6, 33), (0, 36), (9, 37), (15, 33),
          (22, 33), (30, 31), (32, 29), (35, 28), (37, 22), (39, 18),
          (43, 12), (48, 11), (51, 11), (48, 3), (42, -2), (40, -10),
          (38, -18), (35, -25), (32, -29), (27, -33), (20, -35),
          (17, -32), (15, -27), (13, -20), (12, -12), (10, -4), (9, 2),
          (5, 4), (-7, 4), (-12, 8), (-16, 11)])
    # Asia
    land([(30, 36), (36, 36), (40, 41), (44, 41), (48, 45), (50, 46),
          (55, 50), (60, 55), (65, 60), (68, 66), (75, 70), (85, 74),
          (100, 76), (115, 74), (130, 72), (145, 72), (158, 69),
          (168, 66), (178, 65), (172, 62), (162, 58), (158, 52),
          (152, 58), (143, 53), (141, 45), (138, 39), (133, 35),
          (129, 33), (126, 38), (122, 39), (120, 34), (118, 29),
          (113, 22), (109, 18), (106, 10), (103, 8), (100, 7),
          (98, 12), (95, 16), (91, 22), (88, 22), (84, 19), (80, 14),
          (77, 8), (75, 15), (72, 20), (68, 23), (64, 25), (60, 25),
          (56, 26), (52, 27), (49, 30), (46, 30), (42, 29), (38, 31),
          (35, 33), (32, 34)])
    # Japan
    land([(130, 31), (132, 33), (135, 34), (138, 36), (140, 38),
          (141, 41), (140, 43), (138, 40), (135, 37), (132, 35),
          (130, 33)])
    # Indonesia
    land([(95, 5), (98, 5), (101, 1), (104, -2), (106, -6), (110, -7),
          (114, -8), (118, -9), (120, -10), (119, -8), (116, -5),
          (112, -4), (108, -2), (105, 1), (101, 3), (97, 5)])
    land([(128, -1), (131, -1), (134, -3), (137, -4), (140, -8),
         (138, -7), (135, -4), (131, -2)])
    # Australia
    land([(113, -22), (113, -28), (115, -32), (118, -35), (124, -33),
          (129, -32), (133, -32), (137, -35), (140, -38), (144, -38),
          (148, -39), (150, -37), (153, -30), (153, -25), (150, -22),
          (146, -19), (143, -15), (142, -11), (138, -12), (134, -12),
          (130, -12), (126, -14), (122, -17), (118, -20), (114, -21)])
    # New Zealand
    land([(167, -45), (169, -43), (172, -41), (174, -39), (176, -38),
          (175, -40), (172, -42), (169, -44), (167, -46)])
    # Britain
    land([(-5, 50), (-4, 53), (-5, 56), (-3, 58), (-1, 57), (0, 53),
          (1, 51), (-2, 50)])
    return proj


def pin(sc, P, lon, lat, n, color=RED):
    x, y = P(lon, lat)
    sc.disc(x, y, 9, WHITE)
    sc.disc(x, y, 8, color)
    put_centre(sc, x - 5, y - 4, 10, str(n), 1, WHITE)


# ---------------------------------------------------------------- layout
M = 24
CW = W - 2 * M


def card(sc, x, y, w, h, num, title, body, icon=None, icon_color=INK):
    sc.fill(x, y, w, h, CARD)
    sc.fill(x, y, w, 2, RED)
    sc.fill(x, y, 22, 22, RED)
    put_centre(sc, x, y + 7, 22, str(num), 1, WHITE)
    put_text(sc, x + 28, y + 5, title, 2, INK)
    yy = y + 30
    if icon is not None:
        icon(sc, x + 8, yy, 40, icon_color)
        put_para(sc, x + 56, yy, w - 64, body, 1, INK)
    else:
        put_para(sc, x + 8, yy, w - 16, body, 1, INK)


def build():
    sc = Screen(W, H, PAPER)

    # ---- masthead ------------------------------------------------------
    put_centre(sc, M, 30, CW, "THE WORLD TODAY", 4, INK)
    sc.hline(M, 66, CW, INK)
    sc.hline(M, 69, CW, INK)
    put_centre(sc, M, 78, CW, "FRIDAY 4 DECEMBER 2026", 2, RED)
    put_centre(sc, M, 96, CW, "ONE DAY - ONE PAGE - THE WORLD'S NEWS", 1, GREY)
    sc.hline(M, 112, CW, INK)

    # ---- lead: Kyiv + Gaza ---------------------------------------------
    y = 122
    lx, lw = M, 600
    rx, rw = M + 616, 360
    sc.vline(M + 608, y, 136, INK)
    put_text(sc, lx, y, "KYIV MOURNS AS", 3, INK)
    put_text(sc, lx, y + 22, "STRIKES ENTER DAY 3", 3, INK)
    put_text(sc, lx, y + 46, "THIRD DAY OF RUSSIAN ATTACKS", 1, RED)
    put_para(sc, lx, y + 62, lw,
             "Kyiv declares today a day of mourning for 13 people killed in "
             "the capital on 2 and 3 December. A third straight day of "
             "Russian strikes hit a shopping mall in Kyiv's Obolon district "
             "on 3 December, killing four. At least 33 people have died "
             "across Ukraine in three days. Ukraine hits back overnight, "
             "launching hundreds of drones; Russia says it downed 918. "
             "Germany summons Moscow's ambassador after its Kyiv embassy "
             "was damaged.", 1, INK, leading=11)
    put_text(sc, rx, y, "GAZA DROWNS", 2, INK)
    put_text(sc, rx, y + 18, "IN THE RAIN", 2, INK)
    put_text(sc, rx, y + 36, "WINTER STORM FLOODS 20,000 TENTS", 1, RED)
    put_para(sc, rx, y + 52, rw,
             "A winter storm floods more than 20,000 tents at 67 "
             "displacement sites, forcing 4,902 families from their "
             "shelters. Five-year-old Samir al-Najjar drowns in a "
             "rain-filled pond near Khan Younis. Nasser Hospital suspends "
             "emergency and radiology care as rainwater floods its wards.",
             1, INK, leading=11)
    sc.hline(M, y + 136, CW, INK)

    # ---- map band + numbers rail ---------------------------------------
    y = 268
    map_w, map_h = 648, 204
    P = draw_map(sc, M, y, map_w, map_h)
    put_text(sc, M, y + map_h + 6,
             "WHERE TODAY HAPPENED - 1 KYIV  2 GAZA  3 BEIJING  4 KHARTOUM  "
             "5 NEW DELHI  6 GENEVA  7 WASHINGTON", 1, GREY)
    pin(sc, P, 30, 50, 1)      # Kyiv
    pin(sc, P, 34, 31, 2)      # Gaza
    pin(sc, P, 116, 40, 3)     # Beijing
    pin(sc, P, 32, 15, 4)      # Khartoum
    pin(sc, P, 77, 28, 5)      # New Delhi
    pin(sc, P, 6, 46, 6)       # Geneva
    pin(sc, P, -77, 39, 7)     # Washington

    nx, nw = M + 664, 312
    sc.vline(M + 656, y, 204, INK)
    put_text(sc, nx, y, "THE DAY IN NUMBERS", 2, INK)
    nums = [
        ("918", "DRONES DOWNED, RUSSIA SAYS"),
        ("20,000", "TENTS FLOODED IN GAZA"),
        ("33", "KILLED IN UKRAINE, 3 DAYS"),
        ("5.5", "QUAKE IN TURKEY"),
        ("5,366", "NEPAL FLOOD DEAD"),
        ("$2.8BN", "UN APPEAL, HORN OF AFRICA"),
    ]
    yy = y + 26
    for val, lab in nums:
        put_text(sc, nx, yy, val, 2, RED)
        put_text(sc, nx + 108, yy + 3, lab, 1, INK)
        yy += 20
    sc.hline(M, y + 220, CW, INK)

    # ---- six featured panels -------------------------------------------
    y = 500
    pw, ph = 320, 156
    gap = 8
    panels = [
        (1, "SUDAN: UAE QUITS QUAD", pic_talks, RED,
         "The UAE quits the US-led Quad seeking to end Sudan's civil war. "
         "Khartoum welcomes the exit and urges an end to interference. "
         "With ceasefire efforts stalled, the pullout leaves peace talks "
         "in doubt; the UAE faces claims it backed the RSF."),
        (2, "EL NINO: STRONGEST", pic_elnino, GOLD,
         "The UN says the strongest El Nino ever recorded is set to peak "
         "in December and January. The warming pattern threatens harvests "
         "and storms across the Pacific rim as agencies brace for floods, "
         "drought and heat."),
        (3, "NOBEL ROW", pic_medal, RED,
         "Norway's ruling party moves to axe the Nobel Peace Prize "
         "committee chief. Donald Trump cheers the ouster, saying it "
         "proves the prize is politically controlled, and repeats his "
         "claim he was denied it unfairly."),
        (4, "KIM LEAVES CHINA", pic_train, RED,
         "Kim Jong Un ends his state visit to China after talks with Xi "
         "Jinping, touring Tianjin and taking a cruise. His first state "
         "visit since 2019 signals a push to open his reclusive country "
         "to economic growth."),
        (5, "INDIA: TWO BIG BILLS", pic_dome, INK,
         "Parliament passes bills on women's reservation and "
         "delimitation, then the Rajya Sabha adjourns sine die. The "
         "women's quota law clears its final hurdle in a special "
         "session."),
        (6, "GUKESH DRAWS GAME 7", pic_chess, TEAL,
         "Defending champion D Gukesh draws game seven of the World "
         "Chess Championship in Geneva against Javokhir Sindarov of "
         "Uzbekistan. The match stays level at the halfway mark."),
    ]
    for i, (num, title, icon, icol, body) in enumerate(panels):
        px = M + (i % 3) * (pw + gap)
        py = y + (i // 3) * (ph + gap)
        card(sc, px, py, pw, ph, num, title, body, icon, icol)
    sc.hline(M, y + 2 * ph + gap + 8, CW, INK)

    # ---- also today ------------------------------------------------------
    y = 838
    put_text(sc, M, y, "ALSO TODAY", 2, RED)
    sc.hline(M, y + 20, CW, INK)
    strip = [
        "TURKEY: 5.5 QUAKE HITS CORUM PROVINCE",
        "NEPAL: AUGUST FLOOD DEATH TOLL REACHES 5,366",
        "SAUDI: HOUTHI ATTACK KILLS 4 SYRIAN OFFICERS",
        "NVIDIA: HUANG GRILLED BY THE US SENATE",
        "RIEMANN: AI-ASSISTED PROOF SPARKS $1M PRIZE DEBATE",
        "RUSSIA LAUNCHES RASSVET SATELLITES, ITS STARLINK RIVAL",
        "HARRY AND MEGHAN DENIED SPECIAL POLICE PROTECTION",
        "RBI DECIDES RATES TODAY, HIKE TO 5.75% EXPECTED",
        "FLIPKART NAMES ROHIT BHAGAT AS NEW CEO",
        "GERMAN EV SALES PASS HYBRIDS IN NOVEMBER",
        "CHILE FINES FRENCH RUNNERS OVER ANCIENT SITE DAMAGE",
        "MAN UTD SLIDE SPARKS RELEGATION TALK",
        "BERKSHIRE SHARES DIP AFTER BUFFETT DEATH (1 DEC)",
        "ADB APPROVES $350M EDUCATION PACKAGE FOR BANGLADESH",
        "GAGAN NARANG SET TO LEAD INDIAN OLYMPIC BODY",
        "NEPAL LAUNCHES KATHMANDU VALLEY VISION 2040",
    ]
    col_w = (CW - 24) // 2
    yy = y + 28
    for i, line in enumerate(strip):
        cx = M + (i % 2) * (col_w + 24)
        cy = yy + (i // 2) * 10
        sc.fill(cx, cy + 2, 3, 3, RED)
        put_text(sc, cx + 8, cy, line, 1, INK)

    # ---- footer ----------------------------------------------------------
    fy = 988
    sc.hline(M, fy - 6, CW, INK)
    put_centre(sc, M, fy, CW,
               "SOURCES: AP - REUTERS - AFP - BBC - NYT - UN NEWS - "
               "STRAITS TIMES - USGS - BLOOMBERG", 1, GREY)
    return sc


def main():
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(outdir, exist_ok=True)
    sc = build()
    path = os.path.join(outdir, "entry.png")
    n = save_png(sc, path)
    print("wrote %d bytes to %s" % (n, path))


if __name__ == "__main__":
    main()
