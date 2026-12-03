#!/usr/bin/env python3
"""Draw one image summing up world news of Thursday 3 December 2026.

Pure standard library. No network, no randomness, no time: the same
program run twice writes byte-identical PNG output.
"""
import os
import struct
import zlib

W = 1024
H = 1024

# 5x7 bitmap font, uppercase only. Each glyph is 7 rows of 5 cells.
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
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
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
    ".": ("00000", "00000", "00000", "00000", "00000", "00000", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    ":": ("00000", "01100", "00000", "00000", "00000", "01100", "00000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
}


def text_width(text, scale):
    return len(text) * 6 * scale - scale


def wrap_text(text, max_width, scale):
    words = text.split(" ")
    lines = []
    cur = ""
    for word in words:
        trial = word if not cur else cur + " " + word
        if text_width(trial, scale) <= max_width or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


class Canvas:
    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.px = bytearray(bg * (w * h))

    def set(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = color

    def fill_rect(self, x, y, w, h, color):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.w, x + w)
        y1 = min(self.h, y + h)
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                self.px[base:base + 3] = color
                base += 3

    def rect(self, x, y, w, h, color, t=2):
        self.fill_rect(x, y, w, t, color)
        self.fill_rect(x, y + h - t, w, t, color)
        self.fill_rect(x, y, t, h, color)
        self.fill_rect(x + w - t, y, t, h, color)

    def line(self, x0, y0, x1, y1, color, t=1):
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            for a in range(t):
                for b in range(t):
                    self.set(x0 + a, y0 + b, color)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def filled_circle(self, cx, cy, r, color):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                if (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r:
                    self.set(xx, yy, color)

    def filled_triangle(self, p1, p2, p3, color):
        xs = [p1[0], p2[0], p3[0]]
        ys = [p1[1], p2[1], p3[1]]
        for yy in range(min(ys), max(ys) + 1):
            for xx in range(min(xs), max(xs) + 1):
                d1 = (xx - p2[0]) * (p1[1] - p2[1]) - (p1[0] - p2[0]) * (yy - p2[1])
                d2 = (xx - p3[0]) * (p2[1] - p3[1]) - (p2[0] - p3[0]) * (yy - p3[1])
                d3 = (xx - p1[0]) * (p3[1] - p1[1]) - (p3[0] - p1[0]) * (yy - p1[1])
                if (d1 >= 0 and d2 >= 0 and d3 >= 0) or (d1 <= 0 and d2 <= 0 and d3 <= 0):
                    self.set(xx, yy, color)

    def starburst(self, cx, cy, r, color):
        # 8-point explosion star made of triangles.
        import math
        pts = []
        for k in range(16):
            ang = math.pi * k / 8.0
            rr = r if k % 2 == 0 else r // 3
            pts.append((int(cx + rr * math.cos(ang)), int(cy + rr * math.sin(ang))))
        for k in range(16):
            self.filled_triangle((cx, cy), pts[k], pts[(k + 1) % 16], color)

    def text(self, x, y, s, scale, color):
        # The bitmap font is uppercase only, so normalise here: any
        # mixed-case copy still renders in full instead of dropping
        # every lowercase letter to a blank.
        s = s.upper()
        cx = x
        for ch in s:
            glyph = FONT.get(ch, FONT[" "])
            for row in range(7):
                bits = glyph[row]
                for col in range(5):
                    if bits[col] == "1":
                        self.fill_rect(cx + col * scale, y + row * scale,
                                       scale, scale, color)
            cx += 6 * scale
        return cx

    def text_centred(self, y, s, scale, color):
        x = (self.w - text_width(s, scale)) // 2
        self.text(x, y, s, scale, color)


# Colours
PAPER = bytes((247, 243, 232))
NAVY = bytes((20, 33, 61))
NAVY2 = bytes((31, 52, 84))
GOLD = bytes((212, 175, 55))
WHITE = bytes((255, 255, 255))
BLACK = bytes((24, 24, 24))
GREY = bytes((90, 90, 90))
DARKGREY = bytes((60, 60, 60))
RED = bytes((178, 34, 34))
BLUE = bytes((31, 78, 121))
YELLOW = bytes((245, 197, 66))
ORANGE = bytes((230, 120, 30))
TEAL = bytes((15, 59, 77))
GREEN = bytes((11, 61, 46))
LIGHT = bytes((232, 228, 216))


def draw_icon(cv, kind, x, y, w, h):
    """Flat pictogram in a 108x108 box at (x, y)."""
    cx = x + w // 2
    cy = y + h // 2
    if kind == "kyiv":
        cv.fill_rect(x, y, w, h, NAVY2)
        cv.fill_rect(x, y + h - 26, w, 13, BLUE)
        cv.fill_rect(x, y + h - 13, w, 13, YELLOW)
        cv.fill_rect(x + 8, y + 58, 26, 38, BLACK)
        cv.fill_rect(x + 42, y + 44, 30, 52, BLACK)
        cv.fill_rect(x + 80, y + 64, 20, 32, BLACK)
        cv.starburst(cx - 6, y + 30, 22, ORANGE)
        cv.starburst(cx - 6, y + 30, 12, YELLOW)
        cv.filled_circle(cx - 6, y + 30, 5, WHITE)
    elif kind == "senate":
        cv.fill_rect(x, y, w, h, bytes((122, 31, 31)))
        cv.fill_rect(x, y + h - 14, w, 14, bytes((60, 20, 20)))
        cv.filled_circle(cx, y + 52, 26, WHITE)
        cv.fill_rect(x + 14, y + 52, 80, 10, WHITE)
        cv.fill_rect(x + 14, y + 62, 80, 6, WHITE)
        for dx in (-32, -16, 0, 16, 32):
            cv.fill_rect(cx + dx - 3, y + 68, 6, 26, WHITE)
        cv.fill_rect(x + 10, y + 94, 88, 4, WHITE)
        cv.fill_rect(cx - 3, y + 18, 6, 10, GOLD)
    elif kind == "beijing":
        cv.fill_rect(x, y, w, h, RED)
        cv.fill_rect(x + 8, y + 14, 44, 30, bytes((222, 41, 16)))
        cv.filled_circle(x + 18, y + 24, 4, YELLOW)
        cv.filled_circle(x + 32, y + 20, 2, YELLOW)
        cv.filled_circle(x + 38, y + 28, 2, YELLOW)
        cv.fill_rect(x + 56, y + 14, 44, 30, WHITE)
        cv.fill_rect(x + 56, y + 14, 44, 10, bytes((0, 71, 160)))
        cv.fill_rect(x + 56, y + 34, 44, 10, bytes((0, 71, 160)))
        cv.fill_rect(x + 56, y + 24, 44, 10, bytes((205, 0, 0)))
        cv.fill_rect(x + 8, y + 58, 92, 6, GOLD)
        cv.text(x + 8, y + 72, "XI - KIM", 2, WHITE)
    elif kind == "riyadh":
        cv.fill_rect(x, y, w, h, TEAL)
        cv.fill_rect(x + 10, y + 40, 20, 56, bytes((180, 190, 200)))
        cv.fill_rect(x + 36, y + 22, 24, 74, bytes((210, 220, 230)))
        cv.fill_rect(x + 66, y + 48, 18, 48, bytes((160, 172, 184)))
        cv.fill_rect(x + 88, y + 62, 12, 34, bytes((140, 152, 164)))
        cv.line(x + 14, y + 12, cx + 20, y + 34, ORANGE, 3)
        cv.starburst(cx + 22, y + 38, 16, ORANGE)
        cv.starburst(cx + 22, y + 38, 8, YELLOW)
    elif kind == "papua":
        cv.fill_rect(x, y, w, h, bytes((91, 42, 10)))
        cv.filled_triangle((x + 18, y + 96), (x + 38, y + 44), (x + 58, y + 96), ORANGE)
        cv.filled_triangle((x + 30, y + 96), (x + 48, y + 58), (x + 66, y + 96), YELLOW)
        cv.filled_triangle((x + 62, y + 96), (x + 80, y + 52), (x + 96, y + 96), ORANGE)
        cv.fill_rect(x + 8, y + 96, 92, 4, BLACK)
    elif kind == "nvidia":
        cv.fill_rect(x, y, w, h, GREEN)
        for dx in (-30, -10, 10, 30):
            cv.fill_rect(cx + dx - 2, y + 16, 4, 12, YELLOW)
            cv.fill_rect(cx + dx - 2, y + 80, 4, 12, YELLOW)
        for dy in (-30, -10, 10, 30):
            cv.fill_rect(x + 16, cy + dy - 2, 12, 4, YELLOW)
            cv.fill_rect(x + 80, cy + dy - 2, 12, 4, YELLOW)
        cv.fill_rect(cx - 26, cy - 26, 52, 52, BLACK)
        cv.rect(cx - 26, cy - 26, 52, 52, YELLOW, 2)
        cv.fill_rect(cx - 14, cy - 14, 28, 28, bytes((118, 185, 0)))
        cv.text(cx - 12, cy - 7, "AI", 2, BLACK)


STORIES = [
    {
        "kicker": "KYIV - UKRAINE",
        "accent": RED,
        "icon": "kyiv",
        "headline": "RUSSIAN STRIKES KILL AT LEAST 25",
        "body": "German embassy damaged in Kyiv. Kharkiv bus station hit. 90+ hurt.",
    },
    {
        "kicker": "WASHINGTON - USA",
        "accent": BLUE,
        "icon": "senate",
        "headline": "SENATE PASSES EPSTEIN FILES BILL",
        "body": "Unanimous vote sends Epstein Files Transparency Act II to Trump.",
    },
    {
        "kicker": "BEIJING - CHINA",
        "accent": RED,
        "icon": "beijing",
        "headline": "KIM ENDS FIRST STATE VISIT TO CHINA",
        "body": "Kim Jong Un meets Xi Jinping in Beijing. First state visit by a North Korean leader since 1982.",
    },
    {
        "kicker": "RIYADH - SAUDI ARABIA",
        "accent": TEAL,
        "icon": "riyadh",
        "headline": "HOUTHI DEBRIS HITS RIYADH TOWER",
        "body": "Intercepted cruise missile debris falls on an office tower. Four people hurt.",
    },
    {
        "kicker": "PAPUA - INDONESIA",
        "accent": ORANGE,
        "icon": "papua",
        "headline": "17 KILLED IN PAPUA UNREST",
        "body": "Mobs burn homes and shops in Papua. Prabowo urges forces to protect civilians.",
    },
    {
        "kicker": "WASHINGTON - TECH",
        "accent": GREEN,
        "icon": "nvidia",
        "headline": "NVIDIA CHIEF FACES SENATE",
        "body": "Jensen Huang testifies on AI chips reaching China. His lawyer's account differs.",
    },
]


def build():
    cv = Canvas(W, H, PAPER)
    # Masthead
    cv.fill_rect(0, 0, W, 158, NAVY)
    cv.fill_rect(0, 158, W, 6, GOLD)
    cv.text_centred(20, "THE WORLD IN ONE DAY", 2, GOLD)
    cv.text_centred(46, "3 DECEMBER 2026", 7, WHITE)
    cv.text_centred(118, "THURSDAY - SIX STORIES, FROM KYIV TO RIYADH", 2, bytes((200, 210, 225)))
    # Grid: 2 columns x 3 rows
    px, py = 16, 176
    pw, ph = 488, 248
    gap = 16
    for idx, st in enumerate(STORIES):
        col = idx % 2
        row = idx // 2
        x = px + col * (pw + gap)
        y = py + row * (ph + gap)
        cv.fill_rect(x, y, pw, ph, WHITE)
        cv.rect(x, y, pw, ph, NAVY, 2)
        cv.fill_rect(x, y, pw, 8, st["accent"])
        cv.text(x + 16, y + 20, st["kicker"], 2, st["accent"])
        # Icon top-right, 108x108
        draw_icon(cv, st["icon"], x + pw - 124, y + 44, 108, 108)
        # Headline, wrapped to the text column left of the icon
        lines = wrap_text(st["headline"], pw - 124 - 32, 3)
        hy = y + 46
        for ln in lines[:3]:
            cv.text(x + 16, hy, ln, 3, BLACK)
            hy += 24
        # Body, full width below the headline/icon block
        by = y + 164
        for ln in wrap_text(st["body"], pw - 32, 2)[:3]:
            cv.text(x + 16, by, ln, 2, DARKGREY)
            by += 18
    # Footer strip
    fy = 952
    cv.fill_rect(0, fy, W, H - fy, NAVY)
    cv.text(16, fy + 14, "ALSO: CALIFORNIA STORM FLOODS FREEWAYS - 1 DEAD, EMERGENCY DECLARED", 2, WHITE)
    cv.text(16, fy + 38, "ALL SIX STORIES REPORTED ON THURSDAY 3 DECEMBER 2026", 2, GOLD)
    return cv


def png_bytes(cv):
    raw = bytearray()
    for yy in range(cv.h):
        raw.append(0)
        raw.extend(cv.px[yy * cv.w * 3:(yy + 1) * cv.w * 3])

    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        out += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    return png


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    data = png_bytes(build())
    with open(os.path.join(out_dir, "entry.png"), "wb") as f:
        f.write(data)


if __name__ == "__main__":
    main()
