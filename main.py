#!/usr/bin/env python3
"""news-image-20261203: sum up Thursday 3 December 2026 in one image.

Pure Python 3.13 standard library. Draws a 1024x1024 newspaper-style
front page into a pixel buffer and encodes it as a deterministic PNG
(no timestamps, no randomness, no network, no file reads).

Stories (verified 3 Dec 2026 from BBC / Reuters / AFP-Copernicus / KCNA):
  1. KYIV - Russian strikes kill 24 across Ukraine; a drone damages the
     German embassy in Kyiv (8 dead in the capital, 6 at Kharkiv bus
     station). The lead story of the 3 Dec morning news.
  2. TIANJIN - Kim Jong Un visits Tianjin on the final day of his first
     state visit to China, then heads home to Pyongyang (Reuters, 3 Dec).
  3. CLIMATE - November 2026 is the first month ever past +2C above
     pre-industrial levels: 2.05C (Copernicus data, analysed by AFP).
  4. MAURITANIA - Migrant boat from Senegal capsizes off Nouadhibou:
     at least 224 dead, 171 survivors of 395 aboard (BBC, 2 Dec toll).
  5. WASHINGTON - The US Senate sends the Epstein files bill to Trump.
Footer: Zelensky offers a ceasefire along the front line; Gukesh draws
Game 7 of the World Chess Championship; the world's largest wildlife
crossing opens in California.

Run: MAKEFUN_OUTPUT_DIR=out python3 main.py  ->  out/entry.png
"""

import math
import os
import struct
import sys
import zlib

W, H = 1024, 1024

# ---------------------------------------------------------------- palette
PAPER = (246, 241, 231)
INK = (22, 35, 63)
NAVY = (27, 42, 74)
NAVY_DK = (16, 26, 48)
RED = (193, 39, 45)
TEAL = (14, 124, 123)
AMBER = (232, 163, 23)
SKY = (127, 179, 213)
BLUE = (46, 111, 180)
WHITE = (255, 255, 255)
GREY = (90, 96, 110)
LIGHT = (226, 220, 205)
GOLD = (212, 175, 55)
ORANGE = (240, 120, 40)
DARKRED = (140, 28, 32)

# ---------------------------------------------------------------- 5x7 font
# Each glyph: 7 rows of 5 bits, "1" = ink. Uppercase + digits + punctuation.
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "10101", "01010"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "+": ("00000", "00100", "00100", "01110", "00100", "00100", "00000"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    "\u00b0": ("01100", "10010", "10010", "01100", "00000", "00000", "00000"),
    "\u2022": ("00000", "00000", "01100", "01100", "01100", "00000", "00000"),
}


class Canvas:
    """A plain RGB pixel buffer with tiny vector drawing helpers."""

    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.px = bytearray(w * h * 3)
        self.fill_rect(0, 0, w, h, bg)

    def _idx(self, x, y):
        return (y * self.w + x) * 3

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = self._idx(x, y)
            self.px[i], self.px[i + 1], self.px[i + 2] = c

    def fill_rect(self, x, y, w, h, c):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        for yy in range(y0, y1):
            i = self._idx(x0, yy)
            for xx in range(x0, x1):
                self.px[i], self.px[i + 1], self.px[i + 2] = c
                i += 3

    def rect(self, x, y, w, h, c, t=1):
        self.fill_rect(x, y, w, t, c)
        self.fill_rect(x, y + h - t, w, t, c)
        self.fill_rect(x, y, t, h, c)
        self.fill_rect(x + w - t, y, t, h, c)

    def line(self, x0, y0, x1, y1, c, t=1):
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        x, y = x0, y0
        while True:
            self.fill_rect(x - t // 2, y - t // 2, t, t, c)
            if x == x1 and y == y1:
                return
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x += sx
            if e2 < dx:
                err += dx
                y += sy

    def disc(self, cx, cy, r, c):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                if (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r:
                    self.set(xx, yy, c)

    def ring(self, cx, cy, r, c, t=2):
        for yy in range(cy - r - t, cy + r + t + 1):
            for xx in range(cx - r - t, cx + r + t + 1):
                d = ((xx - cx) ** 2 + (yy - cy) ** 2) ** 0.5
                if r - t <= d <= r:
                    self.set(xx, yy, c)

    def triangle(self, x0, y0, x1, y1, x2, y2, c):
        minx, maxx = min(x0, x1, x2), max(x0, x1, x2)
        miny, maxy = min(y0, y1, y2), max(y0, y1, y2)
        d = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
        if d == 0:
            return
        for yy in range(miny, maxy + 1):
            for xx in range(minx, maxx + 1):
                a = ((y1 - y2) * (xx - x2) + (x2 - x1) * (yy - y2)) / d
                b = ((y2 - y0) * (xx - x2) + (x0 - x2) * (yy - y2)) / d
                cc = 1 - a - b
                if a >= 0 and b >= 0 and cc >= 0:
                    self.set(xx, yy, c)

    # ------------------------------------------------------------- text
    def text_width(self, s, scale):
        return len(s) * 6 * scale - scale

    def draw_text(self, x, y, s, scale, c):
        cx = x
        for ch in s:
            glyph = FONT.get(ch, FONT["?"])
            for row in range(7):
                bits = glyph[row]
                for col in range(5):
                    if bits[col] == "1":
                        self.fill_rect(cx + col * scale, y + row * scale,
                                       scale, scale, c)
            cx += 6 * scale
        return cx

    def draw_text_center(self, cx, y, s, scale, c):
        self.draw_text(cx - self.text_width(s, scale) // 2, y, s, scale, c)

    def draw_para(self, x, y, s, scale, c, max_w, line_h=None):
        """Word-wrap a paragraph; returns y after the last line."""
        if line_h is None:
            line_h = 9 * scale
        max_chars = max(1, max_w // (6 * scale))
        words, lines, cur = s.split(" "), [], ""
        for word in words:
            trial = (cur + " " + word).strip()
            if len(trial) <= max_chars:
                cur = trial
            else:
                if cur:
                    lines.append(cur)
                cur = word
        if cur:
            lines.append(cur)
        for line in lines:
            self.draw_text(x, y, line, scale, c)
            y += line_h
        return y


# ------------------------------------------------------------------ icons
def draw_drone(cv, cx, cy, s, body, accent):
    """A small quadcopter drone, drawn from rectangles and discs."""
    cv.fill_rect(cx - 14 * s, cy - 3 * s, 28 * s, 6 * s, body)
    cv.fill_rect(cx - 4 * s, cy - 6 * s, 8 * s, 12 * s, body)
    cv.disc(cx, cy, 3 * s, accent)
    for sx in (-1, 1):
        for sy in (-1, 1):
            ax, ay = cx + sx * 18 * s, cy + sy * 8 * s
            cv.line(ax - 8 * s, ay, ax + 8 * s, ay, body, 2 * s)
            cv.disc(ax, ay, 2 * s, body)


def draw_burst(cv, cx, cy, r, core, mid):
    """An explosion starburst: spikes plus a bright core."""
    for k in range(12):
        ang = k * 30
        x1 = cx + int(r * 0.45 * math.cos(math.radians(ang)))
        y1 = cy + int(r * 0.45 * math.sin(math.radians(ang)))
        x2 = cx + int(r * math.cos(math.radians(ang + 12)))
        y2 = cy + int(r * math.sin(math.radians(ang + 12)))
        cv.triangle(cx, cy, x1, y1, x2, y2, mid)
    cv.disc(cx, cy, r // 2, core)
    cv.disc(cx, cy, r // 4, WHITE)


def draw_train(cv, x, y, w, h, body, accent):
    cv.fill_rect(x, y, w, h, body)
    cv.fill_rect(x, y, w, 8, accent)
    for i in range(4):
        wx = x + 14 + i * ((w - 28) // 4)
        cv.fill_rect(wx, y + 22, (w - 28) // 4 - 10, 26, WHITE)
    cv.disc(x + 30, y + h - 4, 10, INK)
    cv.disc(x + w - 30, y + h - 4, 10, INK)
    cv.fill_rect(x - 10, y + h + 12, w + 20, 4, INK)
    cv.fill_rect(x - 10, y + h + 22, w + 20, 4, INK)


def draw_thermometer(cv, x, y, h, tube, fill):
    cv.fill_rect(x + 8, y, 14, h - 26, tube)
    cv.ring(x + 15, y + h - 22, 18, tube, 4)
    cv.disc(x + 15, y + h - 22, 14, fill)
    cv.fill_rect(x + 11, y + h // 2, 8, h // 2 - 10, fill)


def draw_boat(cv, x, y, w, sea, hull):
    for i in range(3):
        yy = y + 50 + i * 12
        cv.fill_rect(x, yy, w, 6, sea)
    cv.fill_rect(x + 18, y + 40, w - 36, 14, hull)
    cv.line(x + w // 2, y + 40, x + w // 2, y + 6, INK, 3)
    cv.triangle(x + w // 2 + 3, y + 8, x + w // 2 + 3, y + 38,
                x + w - 30, y + 38, RED)


def draw_capitol(cv, cx, base_y, s, c):
    cv.fill_rect(cx - 52 * s, base_y, 104 * s, 10 * s, c)
    cv.fill_rect(cx - 44 * s, base_y - 26 * s, 88 * s, 26 * s, c)
    for i in range(5):
        px = cx - 36 * s + i * 16 * s
        cv.fill_rect(px, base_y - 24 * s, 6 * s, 24 * s, PAPER)
    cv.fill_rect(cx - 30 * s, base_y - 34 * s, 60 * s, 8 * s, c)
    cv.disc(cx, base_y - 34 * s, 22 * s, c)
    cv.fill_rect(cx - 3 * s, base_y - 62 * s, 6 * s, 12 * s, c)


# ------------------------------------------------------------------- page
def build():
    cv = Canvas(W, H, PAPER)

    # ---- masthead ------------------------------------------------------
    cv.fill_rect(0, 0, W, 148, NAVY)
    cv.fill_rect(0, 148, W, 6, RED)
    cv.draw_text_center(W // 2, 22, "THURSDAY  -  THE WORLD IN ONE DAY", 2,
                        SKY)
    cv.draw_text_center(W // 2, 52, "3 DECEMBER 2026", 6, WHITE)
    cv.draw_text_center(W // 2, 112, "FIVE STORIES THAT DEFINED THE DAY",
                        2, GOLD)
    cv.draw_text_center(W // 2, 132, "BBC - REUTERS - AFP - COPERNICUS - KCNA",
                        1, SKY)

    # ---- hero: Kyiv ----------------------------------------------------
    hx, hy, hw, hh = 28, 172, 968, 268
    cv.fill_rect(hx, hy, hw, hh, WHITE)
    cv.rect(hx, hy, hw, hh, INK, 3)
    # night skyline scene, left half
    sx, sy, sw, sh = hx + 10, hy + 10, 400, hh - 20
    cv.fill_rect(sx, sy, sw, sh, NAVY_DK)
    for bx, bw, bh in ((0, 70, 150), (80, 60, 190), (150, 80, 130),
                       (240, 60, 175), (310, 90, 140)):
        cv.fill_rect(sx + bx, sy + sh - bh, bw, bh, INK)
        for wy in range(sy + sh - bh + 12, sy + sh - 12, 22):
            for wx in range(sx + bx + 10, sx + bx + bw - 8, 20):
                if (wx + wy) % 40 == 0:
                    cv.fill_rect(wx, wy, 7, 9, AMBER)
    draw_burst(cv, sx + 300, sy + 70, 46, ORANGE, AMBER)
    draw_drone(cv, sx + 110, sy + 62, 2, GREY, RED)
    cv.draw_text(sx + 16, sy + sh - 34, "KYIV AT NIGHT", 2, WHITE)
    # hero text, right half
    tx = hx + 440
    cv.draw_text(tx, hy + 22, "UKRAINE  -  EUROPE", 2, RED)
    cv.draw_text(tx, hy + 52, "RUSSIAN STRIKES", 3, INK)
    cv.draw_text(tx, hy + 82, "KILL 24 ACROSS", 3, INK)
    cv.draw_text(tx, hy + 112, "UKRAINE", 3, INK)
    cv.draw_para(tx, hy + 152,
                 "A DRONE DAMAGES THE GERMAN EMBASSY IN KYIV. 8 DEAD IN "
                 "THE CAPITAL, 6 AT KHARKIV BUS STATION.", 2, INK, 500)
    cv.draw_text(tx, hy + 224, "24 DEAD  -  90+ WOUNDED", 2, DARKRED)

    # ---- 2x2 grid ------------------------------------------------------
    gy, gh, gap = 464, 236, 24
    gw = (968 - gap) // 2
    panels = [
        # (x, kicker, kicker colour, headline lines, body, icon)
        (28, "ASIA  -  DIPLOMACY", TEAL,
         ("KIM ENDS CHINA", "STATE VISIT"),
         "VISITS TIANJIN ON THE FINAL DAY, THEN HEADS HOME TO PYONGYANG.",
         "train"),
        (28 + gw + gap, "CLIMATE  -  SCIENCE", DARKRED,
         ("NOVEMBER: FIRST", "MONTH PAST +2C"),
         "GLOBAL AVERAGE 2.05C ABOVE PRE-INDUSTRIAL LEVELS.", "thermo"),
        (28, "AFRICA  -  MIGRATION", BLUE,
         ("224 DEAD OFF", "MAURITANIA"),
         "MIGRANT BOAT FROM SENEGAL CAPSIZES NEAR NOUADHIBOU.",
         "boat"),
        (28 + gw + gap, "UNITED STATES  -  POLITICS", NAVY,
         ("EPSTEIN FILES BILL", "GOES TO TRUMP"),
         "THE JUSTICE DEPT. MUST RELEASE THE FILES.", "capitol"),
    ]
    for i, (px, kick, kcol, head, body, icon) in enumerate(panels):
        py = gy + (i // 2) * (gh + gap)
        cv.fill_rect(px, py, gw, gh, WHITE)
        cv.rect(px, py, gw, gh, INK, 3)
        cv.fill_rect(px, py, gw, 8, kcol)
        cv.draw_text(px + 18, py + 20, kick, 2, kcol)
        hyy = py + 48
        for line in head:
            cv.draw_text(px + 18, hyy, line, 3, INK)
            hyy += 30
        # icon strip at the bottom of the panel
        iy = py + gh - 88
        if icon == "train":
            draw_train(cv, px + 24, iy + 6, 190, 46, TEAL, GOLD)
            cv.draw_text(px + 240, iy + 18, "TIANJIN", 3, TEAL)
            cv.draw_text(px + 240, iy + 48, "3 DEC", 3, INK)
        elif icon == "thermo":
            draw_thermometer(cv, px + 30, iy, 78, INK, RED)
            cv.draw_text(px + 80, iy + 10, "+2.05", 4, DARKRED)
            cv.draw_text(px + 80, iy + 46, "DEGREES C", 2, INK)
        elif icon == "boat":
            draw_boat(cv, px + 24, iy, 190, BLUE, INK)
            cv.draw_text(px + 240, iy + 18, "395 ABOARD", 3, BLUE)
            cv.draw_text(px + 240, iy + 48, "171 SURVIVE", 3, INK)
        elif icon == "capitol":
            draw_capitol(cv, px + 110, iy + 78, 1, NAVY)
            cv.draw_text(px + 200, iy + 18, "SENATE", 3, NAVY)
            cv.draw_text(px + 200, iy + 48, "CLEARS BILL", 3, INK)
        cv.draw_para(px + 18, hyy + 6, body, 2, INK, gw - 36)

    # ---- footer ---------------------------------------------------------
    fy = 976
    cv.fill_rect(0, 962, W, 62, NAVY)
    cv.draw_text(28, 976,
                 "ALSO: ZELENSKY OFFERS CEASEFIRE ALONG THE FRONT LINE",
                 2, WHITE)
    cv.draw_text(28, 1000,
                 "GUKESH DRAWS GAME 7 IN WORLD CHESS - WILDLIFE CROSSING "
                 "OPENS IN CALIFORNIA", 2, SKY)
    return cv


def chunk(ctype, data):
    out = struct.pack(">I", len(data)) + ctype + data
    out += struct.pack(">I", zlib.crc32(ctype + data) & 0xFFFFFFFF)
    return out


def write_png(cv, path):
    raw = bytearray()
    for y in range(cv.h):
        raw.append(0)  # filter: none
        raw += cv.px[y * cv.w * 3:(y + 1) * cv.w * 3]
    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    cv = build()
    path = os.path.join(out_dir, "entry.png")
    size = write_png(cv, path)
    print(f"wrote {path}: {cv.w}x{cv.h}, {size} bytes")
    if size > 1048576:
        print("ERROR: over the 1 MiB cap", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
