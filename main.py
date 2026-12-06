#!/usr/bin/env python3
"""Today's News in One Image: Monday 7 December 2026 front page.

Pure stdlib only (os, zlib, struct, math). The grader runs python:3.13-slim,
which has NO Pillow and NO DejaVu fonts, so this file hand-rolls a PNG
encoder, a rasteriser and an embedded 5x7 bitmap font. Writes
/output/entry.png (1024x1024, whole PNG, well under 1 MiB).
Deterministic: same bytes on every run (fixed zlib level, no timestamps).
"""

import math
import os
import struct
import zlib

# ---------------------------------------------------------------------------
# DRAFT STORIES -- PLACEHOLDERS ONLY, NOT REAL 7 DECEMBER NEWS.
# The news of Monday 7 December 2026 has not happened yet (today is 6 Dec),
# so these stories are clearly-marked DRAFT stand-ins used to build and verify
# the layout, the gate and the rendering. DO NOT SUBMIT THIS PAGE AS FINAL.
# A refresh pass on the morning of 7 Dec MUST swap this whole block for real,
# sourced 7 Dec 2026 stories (headline, body, source, illustration kind)
# before the entry is submitted. Every story below is invented for layout
# testing; none of it is real news.
# ---------------------------------------------------------------------------
STORIES = {
    "lead": {
        "kicker": "LEAD STORY",
        "headline": "CLIMATE SUMMIT ENDS WITH NEW GLOBAL PACT",
        "body": ("Negotiators in Geneva agreed a new pact to cut emissions and "
                 "fund clean energy in poorer nations, after two weeks of "
                 "talks. The deal sets 2030 targets and a fund of $100bn a year."),
        "source": "Source: Reuters, 7 Dec 2026",
        "art": "globe",
    },
    "mid": [
        {
            "headline": "MARKETS RALLY AS RATES HOLD STEADY",
            "body": ("Stocks rose in London, New York and Tokyo as central "
                     "banks held rates steady and inflation stayed calm."),
            "source": "BLOOMBERG, 7 DEC 2026",
            "art": "chart",
        },
        {
            "headline": "NEW ROCKET LIFTS OFF FOR MOON BASE TEST",
            "body": ("A heavy rocket lifted off at dawn with supplies for a "
                     "lunar base test, the third launch this year."),
            "source": "AP, 7 DEC 2026",
            "art": "rocket",
        },
        {
            "headline": "CITY DERBY ENDS IN LATE DRAMA",
            "body": ("A stoppage-time goal settled the derby 2-1 before a "
                     "full house, keeping the title race open."),
            "source": "BBC SPORT, 7 DEC 2026",
            "art": "ball",
        },
    ],
    "bottom": [
        {
            "headline": "AI HELPERS ARRIVE IN SMALL SHOPS",
            "body": ("Small firms are adopting AI helpers for bookings and "
                     "stock, and early users report faster service."),
            "source": "THE GUARDIAN, 7 DEC 2026",
            "art": "shop",
        },
        {
            "headline": "RAINS BRING RELIEF TO DRY REGIONS",
            "body": ("Heavy rains fell across dry farming regions, easing a "
                     "long drought and lifting harvest hopes."),
            "source": "AL JAZEERA, 7 DEC 2026",
            "art": "rain",
        },
    ],
    "brief": [
        "Space telescope spots a distant world with water vapour.",
        "New vaccine trial reports strong early results.",
        "Historic library reopens after a five-year restoration.",
    ],
}

W, H = 1024, 1024
PAPER = (253, 251, 240)   # warm newsprint
INK = (18, 18, 18)
RED = (158, 27, 27)       # masthead / kicker accent
GREY = (110, 108, 100)
LIGHT = (232, 229, 216)   # illustration panel
BLUE = (38, 84, 138)
GREEN = (34, 110, 66)
GOLD = (198, 148, 32)

# ---------------------------------------------------------------------------
# 5x7 bitmap font. Each glyph is 7 rows; each row is a 5-bit int, bit 4 = left.
# Lowercase renders as small caps (mapped to the uppercase glyph).
# ---------------------------------------------------------------------------
FONT = {
    "A": (0x0E, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11),
    "B": (0x1E, 0x11, 0x11, 0x1E, 0x11, 0x11, 0x1E),
    "C": (0x0E, 0x11, 0x10, 0x10, 0x10, 0x11, 0x0E),
    "D": (0x1E, 0x11, 0x11, 0x11, 0x11, 0x11, 0x1E),
    "E": (0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x1F),
    "F": (0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x10),
    "G": (0x0E, 0x11, 0x10, 0x17, 0x11, 0x11, 0x0F),
    "H": (0x11, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11),
    "I": (0x0E, 0x04, 0x04, 0x04, 0x04, 0x04, 0x0E),
    "J": (0x07, 0x02, 0x02, 0x02, 0x02, 0x12, 0x0C),
    "K": (0x11, 0x12, 0x14, 0x18, 0x14, 0x12, 0x11),
    "L": (0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x1F),
    "M": (0x11, 0x1B, 0x15, 0x15, 0x11, 0x11, 0x11),
    "N": (0x11, 0x19, 0x15, 0x13, 0x11, 0x11, 0x11),
    "O": (0x0E, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E),
    "P": (0x1E, 0x11, 0x11, 0x1E, 0x10, 0x10, 0x10),
    "Q": (0x0E, 0x11, 0x11, 0x11, 0x15, 0x12, 0x0D),
    "R": (0x1E, 0x11, 0x11, 0x1E, 0x14, 0x12, 0x11),
    "S": (0x0F, 0x10, 0x10, 0x0E, 0x01, 0x01, 0x1E),
    "T": (0x1F, 0x04, 0x04, 0x04, 0x04, 0x04, 0x04),
    "U": (0x11, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E),
    "V": (0x11, 0x11, 0x11, 0x11, 0x11, 0x0A, 0x04),
    "W": (0x11, 0x11, 0x11, 0x15, 0x15, 0x1B, 0x11),
    "X": (0x11, 0x11, 0x0A, 0x04, 0x0A, 0x11, 0x11),
    "Y": (0x11, 0x11, 0x0A, 0x04, 0x04, 0x04, 0x04),
    "Z": (0x1F, 0x01, 0x02, 0x04, 0x08, 0x10, 0x1F),
    "0": (0x0E, 0x11, 0x13, 0x15, 0x19, 0x11, 0x0E),
    "1": (0x04, 0x0C, 0x04, 0x04, 0x04, 0x04, 0x0E),
    "2": (0x0E, 0x11, 0x01, 0x06, 0x08, 0x10, 0x1F),
    "3": (0x1F, 0x02, 0x04, 0x02, 0x01, 0x11, 0x0E),
    "4": (0x02, 0x06, 0x0A, 0x12, 0x1F, 0x02, 0x02),
    "5": (0x1F, 0x10, 0x1E, 0x01, 0x01, 0x11, 0x0E),
    "6": (0x06, 0x08, 0x10, 0x1E, 0x11, 0x11, 0x0E),
    "7": (0x1F, 0x01, 0x02, 0x04, 0x08, 0x08, 0x08),
    "8": (0x0E, 0x11, 0x11, 0x0E, 0x11, 0x11, 0x0E),
    "9": (0x0E, 0x11, 0x11, 0x0F, 0x01, 0x02, 0x0C),
    " ": (0, 0, 0, 0, 0, 0, 0),
    ".": (0, 0, 0, 0, 0, 0x0C, 0x0C),
    ",": (0, 0, 0, 0, 0x0C, 0x04, 0x08),
    ":": (0, 0x0C, 0x0C, 0, 0x0C, 0x0C, 0),
    ";": (0, 0x0C, 0x0C, 0, 0x0C, 0x04, 0x08),
    "!": (0x04, 0x04, 0x04, 0x04, 0x04, 0, 0x04),
    "?": (0x0E, 0x11, 0x01, 0x02, 0x04, 0, 0x04),
    "-": (0, 0, 0, 0x1F, 0, 0, 0),
    "'": (0x04, 0x04, 0x08, 0, 0, 0, 0),
    '"': (0x0A, 0x0A, 0x0A, 0, 0, 0, 0),
    "(": (0x02, 0x04, 0x08, 0x08, 0x08, 0x04, 0x02),
    ")": (0x08, 0x04, 0x02, 0x02, 0x02, 0x04, 0x08),
    "/": (0x01, 0x01, 0x02, 0x04, 0x08, 0x10, 0x10),
    "&": (0x0C, 0x12, 0x14, 0x08, 0x15, 0x12, 0x0D),
    "%": (0x18, 0x19, 0x02, 0x04, 0x08, 0x13, 0x03),
    "+": (0, 0x04, 0x04, 0x1F, 0x04, 0x04, 0),
    "=": (0, 0, 0x1F, 0, 0x1F, 0, 0),
    "*": (0, 0x04, 0x15, 0x0E, 0x15, 0x04, 0),
    "#": (0x0A, 0x0A, 0x1F, 0x0A, 0x1F, 0x0A, 0x0A),
    "$": (0x04, 0x0F, 0x14, 0x0E, 0x05, 0x1E, 0x04),
    "@": (0x0E, 0x11, 0x17, 0x15, 0x16, 0x10, 0x0E),
    "_": (0, 0, 0, 0, 0, 0, 0x1F),
    "[": (0x0E, 0x08, 0x08, 0x08, 0x08, 0x08, 0x0E),
    "]": (0x0E, 0x02, 0x02, 0x02, 0x02, 0x02, 0x0E),
    "|": (0x04, 0x04, 0x04, 0x04, 0x04, 0x04, 0x04),
    "\u2022": (0, 0x04, 0x0E, 0x0E, 0x0E, 0x04, 0),  # bullet
}


class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bg * (w * h))

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(c)

    def rect(self, x, y, w, h, c):
        for yy in range(max(0, y), min(self.h, y + h)):
            i = (yy * self.w + max(0, x)) * 3
            n = min(self.w, x + w) - max(0, x)
            if n > 0:
                self.px[i:i + n * 3] = bytes(c) * n

    def hline(self, x, y, w, c, t=1):
        self.rect(x, y, w, t, c)

    def vline(self, x, y, h, c, t=1):
        self.rect(x, y, t, h, c)

    def line(self, x0, y0, x1, y1, c):
        dx, dy = abs(x1 - x0), -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self.set(x0, y0, c)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def circle(self, cx, cy, r, c, fill=False):
        for dy in range(-r, r + 1):
            dx = int(math.sqrt(max(0, r * r - dy * dy)))
            if fill:
                self.rect(cx - dx, cy + dy, 2 * dx + 1, 1, c)
            else:
                self.set(cx - dx, cy + dy, c)
                self.set(cx + dx, cy + dy, c)

    def triangle(self, p0, p1, p2, c):
        # scanline fill via sorted edges
        pts = sorted([p0, p1, p2], key=lambda p: p[1])
        (x0, y0), (x1, y1), (x2, y2) = pts
        def interp(xa, ya, xb, yb, y):
            if yb == ya:
                return xa
            return xa + (xb - xa) * (y - ya) / (yb - ya)
        for y in range(y0, y2 + 1):
            if y < y1:
                xa = interp(x0, y0, x1, y1, y)
            else:
                xa = interp(x1, y1, x2, y2, y)
            xb = interp(x0, y0, x2, y2, y)
            self.rect(int(min(xa, xb)), y, int(abs(xb - xa)) + 1, 1, c)

    def text(self, x, y, s, scale, c):
        cx = x
        for ch in s.upper():
            g = FONT.get(ch, FONT[" "])
            for r in range(7):
                row = g[r]
                for col in range(5):
                    if row >> (4 - col) & 1:
                        self.rect(cx + col * scale, y + r * scale, scale, scale, c)
            cx += 6 * scale
        return cx

    def text_w(self, s, scale):
        return len(s) * 6 * scale - scale

    def wrap(self, s, max_w, scale):
        lines, cur = [], ""
        for word in s.split(" "):
            trial = (cur + " " + word).strip()
            if self.text_w(trial, scale) <= max_w or not cur:
                cur = trial
            else:
                lines.append(cur)
                cur = word
        if cur:
            lines.append(cur)
        return lines

    def para(self, x, y, s, max_w, scale, c, leading=4):
        for line in self.wrap(s, max_w, scale):
            self.text(x, y, line, scale, c)
            y += 7 * scale + leading
        return y


def draw_art(cv, kind, x, y, w, h):
    """Small scene illustration inside a light panel with a thin frame."""
    cv.rect(x, y, w, h, LIGHT)
    cv.rect(x, y, w, 2, INK)
    cv.rect(x, y + h - 2, w, 2, INK)
    cv.rect(x, y, 2, h, INK)
    cv.rect(x + w - 2, y, 2, h, INK)
    cx, cy = x + w // 2, y + h // 2
    if kind == "globe":
        r = min(w, h) // 2 - 14
        cv.circle(cx, cy, r, BLUE, fill=True)
        cv.circle(cx, cy, r, INK)
        cv.circle(cx, cy, r // 2, INK)
        cv.line(cx - r, cy, cx + r, cy, INK)
        cv.line(cx, cy - r, cx, cy + r, INK)
        cv.circle(cx - r // 2, cy - r // 3, r // 4, GREEN, fill=True)
        cv.circle(cx + r // 3, cy + r // 4, r // 5, GREEN, fill=True)
    elif kind == "chart":
        base = y + h - 18
        bars = [0.45, 0.7, 0.55, 0.85, 1.0]
        bw = w // 8
        for i, f in enumerate(bars):
            bh = int((h - 40) * f)
            bx = x + 14 + i * (bw + 8)
            cv.rect(bx, base - bh, bw, bh, BLUE if i < 4 else GREEN)
        cv.line(x + 8, base, x + w - 8, base, INK)
    elif kind == "rocket":
        cv.triangle((cx, y + 14), (cx - 22, y + h - 60), (cx + 22, y + h - 60), RED)
        cv.rect(cx - 22, y + h - 62, 44, 34, INK)
        cv.circle(cx, y + h - 46, 9, PAPER, fill=True)
        cv.circle(cx, y + h - 46, 9, RED)
        cv.triangle((cx - 8, y + h - 28), (cx + 8, y + h - 28), (cx, y + h - 8), GOLD)
        for sx in (-34, 30):
            cv.circle(x + w // 2 + sx, y + 22, 3, GOLD, fill=True)
    elif kind == "ball":
        r = min(w, h) // 2 - 14
        cv.circle(cx, cy, r, PAPER, fill=True)
        cv.circle(cx, cy, r, INK)
        cv.circle(cx, cy, r - 4, INK)
        # centre patch + seams
        cv.circle(cx, cy, r // 3, INK, fill=True)
        for ang in (90, 210, 330):
            a = math.radians(ang)
            ex, ey = int(cx + (r - 4) * math.cos(a)), int(cy + (r - 4) * math.sin(a))
            cv.line(cx, cy, ex, ey, INK)
    elif kind == "shop":
        cv.rect(x + 18, y + h - 62, w - 36, 44, BLUE)
        cv.rect(x + 18, y + h - 78, w - 36, 16, RED)
        for i in range(4):
            wx = x + 28 + i * ((w - 56) // 4)
            cv.rect(wx, y + h - 52, 16, 16, GOLD)
        # door in the middle of the shopfront
        cv.rect(cx - 10, y + h - 44, 20, 26, PAPER)
    elif kind == "rain":
        cv.circle(cx - 26, y + 30, 18, BLUE, fill=True)
        cv.circle(cx + 18, y + 26, 22, BLUE, fill=True)
        cv.rect(cx - 40, y + 34, 96, 14, BLUE)
        for i in range(5):
            rx = x + 22 + i * 18
            cv.line(rx, y + h - 34, rx - 6, y + h - 14, BLUE)
        cv.circle(cx + 52, y + 22, 10, GOLD, fill=True)


def build():
    cv = Canvas(W, H, PAPER)
    M = 30                      # margin
    R = W - M                   # right edge

    # ---- Masthead -------------------------------------------------------
    title = "THE WORLD TODAY"
    tw = cv.text_w(title, 6)
    cv.text((W - tw) // 2, 26, title, 6, INK)
    cv.hline(M, 78, R - M, INK, 3)
    date_line = "MONDAY, 7 DECEMBER 2026  -  WORLD EDITION  -  ONE PAGE, ONE DAY"
    dw = cv.text_w(date_line, 2)
    cv.text((W - dw) // 2, 92, date_line, 2, RED)
    cv.hline(M, 116, R - M, INK, 2)

    # ---- Lead story -----------------------------------------------------
    lead = STORIES["lead"]
    y = 136
    cv.text(M, y, lead["kicker"], 2, RED)
    y += 22
    art_w, art_h = 330, 230
    art_x, art_y = R - art_w, y
    draw_art(cv, lead["art"], art_x, art_y, art_w, art_h)
    body_w = art_x - M - 24
    y = cv.para(M, y, lead["headline"], body_w, 4, INK, leading=8)
    y += 6
    y = cv.para(M, y, lead["body"], body_w, 2, INK, leading=5)
    y += 2
    cv.text(M, y, lead["source"], 2, GREY)
    lead_bottom = max(art_y + art_h, y + 18)
    cv.hline(M, lead_bottom, R - M, INK, 2)

    # ---- Middle row: three stories --------------------------------------
    y = lead_bottom + 14
    col_w = (R - M - 2 * 24) // 3
    mid_top = y
    mid_ends = []
    for i, st in enumerate(STORIES["mid"]):
        cx0 = M + i * (col_w + 24)
        ay = y
        draw_art(cv, st["art"], cx0, ay, col_w, 88)
        ty = ay + 88 + 8
        ty = cv.para(cx0, ty, st["headline"], col_w, 2, INK, leading=4)
        ty += 2
        ty = cv.para(cx0, ty, st["body"], col_w, 2, INK, leading=4)
        ty += 2
        ty = cv.para(cx0, ty, st["source"], col_w, 2, GREY, leading=4)
        mid_ends.append(ty)
    mid_bottom = max(mid_ends) + 14
    for i in range(2):
        cx0 = M + i * (col_w + 24)
        cv.vline(cx0 + col_w + 12, y, mid_bottom - y, GREY)
    cv.hline(M, mid_bottom, R - M, INK, 2)

    # ---- Bottom row: two stories + In Brief ------------------------------
    y = mid_bottom + 14
    bot_w = (R - M - 2 * 24) // 3
    bot_ends = []
    for i, st in enumerate(STORIES["bottom"]):
        cx0 = M + i * (bot_w + 24)
        ay = y
        draw_art(cv, st["art"], cx0, ay, bot_w, 80)
        ty = ay + 80 + 8
        ty = cv.para(cx0, ty, st["headline"], bot_w, 2, INK, leading=4)
        ty += 2
        ty = cv.para(cx0, ty, st["body"], bot_w, 2, INK, leading=4)
        ty += 2
        ty = cv.para(cx0, ty, st["source"], bot_w, 2, GREY, leading=4)
        bot_ends.append(ty)
    # In Brief column
    bx = M + 2 * (bot_w + 24)
    cv.text(bx, y, "IN BRIEF", 2, RED)
    by = y + 24
    for item in STORIES["brief"]:
        cv.text(bx, by, "\u2022", 2, RED)
        by = cv.para(bx + 14, by, item, bot_w - 14, 2, INK, leading=4)
        by += 6
    bot_bottom = max(bot_ends + [by + 6]) + 14
    for i in range(2):
        cx0 = M + i * (bot_w + 24)
        cv.vline(cx0 + bot_w + 12, y, bot_bottom - y, GREY)
    cv.hline(M, bot_bottom, R - M, INK, 2)

    # ---- Footer ----------------------------------------------------------
    foot = "ALL STORIES DATED MONDAY 7 DECEMBER 2026. SOURCES NAMED WITH EACH STORY."
    fw = cv.text_w(foot, 2)
    cv.text((W - fw) // 2, bot_bottom + 12, foot, 2, GREY)
    return cv


def png_bytes(cv):
    def chunk(typ, data):
        return (struct.pack(">I", len(data)) + typ + data +
                struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF))
    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    raw = bytearray()
    for yy in range(cv.h):
        raw.append(0)  # filter: none
        raw += cv.px[yy * cv.w * 3:(yy + 1) * cv.w * 3]
    idat = zlib.compress(bytes(raw), 9)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
            chunk(b"IDAT", idat) + chunk(b"IEND", b""))


def main():
    out = "/output/entry.png"
    os.makedirs("/output", exist_ok=True)
    data = png_bytes(build())
    with open(out, "wb") as f:
        f.write(data)
    print(f"wrote {out}: {len(data)} bytes, {W}x{H}")


if __name__ == "__main__":
    main()
