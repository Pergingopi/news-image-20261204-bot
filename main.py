#!/usr/bin/env python3
"""THE WORLD TODAY - Friday, 4 December 2026.

A program that draws a 1024x1024 newspaper front page summing up the
world news of Friday 4 December 2026 and writes it to entry.png.

Standard library only: a 5x7 bitmap font and a hand-rolled PNG encoder,
no network, no image files. The program runs twice and writes the same
bytes both times (fully deterministic output). The output file is set
to mode 0644 so the grader, running as another user, can read it.

Stories (all reported 3-4 December 2026):
  Lead: Russian strikes hit Kyiv's National Opera House on the third
    straight day of attacks - 24 killed across Ukraine, 10 in Kyiv;
    the German embassy was damaged too.
  Riemann: an AI-assisted proof of the 167-year-old Riemann hypothesis
    was certified by checkers, but the Clay Institute has not decided
    whether its $1 million prize can go to a machine-assisted proof.
  El Nino: the UN says the strongest El Nino ever recorded is set to
    peak in December-January.
  UAE: Abu Dhabi quits the Quad group working on Sudan.
  Quake: a magnitude 5.5 earthquake shakes Corum province, Turkey.
  Ticker: UN seeks $2.8bn for hunger in the Horn of Africa; Nvidia
    chief Jensen Huang grilled by the US Senate; Gukesh draws Game 7
    of the World Chess Championship; Nepal flood toll rises to 5,366;
    Norway moves to axe the Nobel Peace Prize committee chief.

Run:  MAKEFUN_OUTPUT_DIR=out python3 main.py   (writes out/entry.png)
Grader: python3 main.py                        (writes /output/entry.png)
"""

import math
import os
import struct
import zlib

W, H = 1024, 1024
MX = 36                       # side margin
CW = W - 2 * MX               # content width = 952
BW = (CW - 20) // 2           # half-width story box = 466

PAPER = (247, 243, 232)
INK = (26, 26, 26)
RED = (192, 57, 43)
BLUE = (31, 78, 121)
GOLD = (176, 141, 60)
LIGHT = (232, 226, 210)

# 5x7 bitmap font, one row per string, '1' = ink.
FONT = {
    'A': ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    'B': ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    'C': ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    'D': ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    'E': ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    'F': ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    'G': ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    'H': ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    'I': ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    'J': ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    'K': ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    'L': ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    'M': ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    'N': ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    'O': ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    'P': ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    'Q': ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    'R': ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    'S': ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    'T': ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    'U': ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    'V': ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    'W': ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    'X': ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    'Y': ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    'Z': ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    '0': ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    '1': ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    '2': ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    '3': ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    '4': ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    '5': ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    '6': ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    '7': ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    '8': ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    '9': ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    ' ': ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    '.': ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ',': ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    ':': ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ';': ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    '-': ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    '!': ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    '?': ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    '$': ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    '%': ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    '/': ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    '(': ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ')': ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    '&': ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    '+': ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    '=': ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    '\u00b7': ("00000", "00000", "01100", "01100", "00000", "00000", "00000"),
    '\u2014': ("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
}


class Canvas:
    """An RGB raster with bitmap-font text and small vector helpers."""

    def __init__(self):
        self.px = bytearray(PAPER * W * H)

    def set(self, x, y, c):
        if 0 <= x < W and 0 <= y < H:
            i = (y * W + x) * 3
            self.px[i:i + 3] = bytes(c)

    def rect(self, x, y, w, h, c):
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                self.set(xx, yy, c)

    def hline(self, x, y, w, c):
        for xx in range(x, x + w):
            self.set(xx, y, c)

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

    def disc(self, cx, cy, r, c):
        for dy in range(-r, r + 1):
            dx = int(math.sqrt(r * r - dy * dy))
            self.hline(cx - dx, cy + dy, 2 * dx + 1, c)

    def ring(self, cx, cy, r, c, t=3):
        for dy in range(-r - t, r + t + 1):
            for dx in range(-r - t, r + t + 1):
                d = math.sqrt(dx * dx + dy * dy)
                if r - t <= d <= r + t:
                    self.set(cx + dx, cy + dy, c)

    def text(self, s, x, y, scale, c):
        cx = x
        for ch in s:
            g = FONT.get(ch, FONT[' '])
            for row in range(7):
                for col in range(5):
                    if g[row][col] == '1':
                        self.rect(cx + col * scale, y + row * scale,
                                  scale, scale, c)
            cx += 6 * scale
        return cx - x - scale

    def text_w(self, s, scale):
        return len(s) * 6 * scale - scale

    def fit_scale(self, s, maxw, start):
        """Largest scale <= start that fits s in maxw (never below 2)."""
        sc = start
        while sc > 2 and self.text_w(s, sc) > maxw:
            sc -= 1
        return sc

    def wrap(self, s, maxw, scale):
        lines, cur = [], ""
        for word in s.split(" "):
            trial = (cur + " " + word).strip()
            if self.text_w(trial, scale) <= maxw:
                cur = trial
            else:
                if cur:
                    lines.append(cur)
                cur = word
        if cur:
            lines.append(cur)
        return lines

    def body(self, s, x, y, maxw, scale=3, pitch=24, max_lines=3):
        """Wrapped paragraph; returns the y just below the last line."""
        lines = self.wrap(s, maxw, scale)[:max_lines]
        for ln in lines:
            self.text(ln, x, y, scale, INK)
            y += pitch
        return y


def chunk(tag, data):
    return (struct.pack(">I", len(data)) + tag + data +
            struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff))


def write_png(cv, path):
    raw = b"".join(b"\x00" + bytes(cv.px[y * W * 3:(y + 1) * W * 3])
                   for y in range(H))
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
           chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    os.chmod(path, 0o644)
    return len(png)


# ---- icons: each draws inside its own box, never over the text ----

def draw_opera(cv, ox, oy):
    """Opera house with a triangular pediment, columns, two broken
    windows and a blast starburst above the roof."""
    cv.line(ox + 8, oy + 42, ox + 100, oy + 2, GOLD)    # pediment left
    cv.line(ox + 192, oy + 42, ox + 100, oy + 2, GOLD)  # pediment right
    cv.line(ox + 8, oy + 42, ox + 192, oy + 42, GOLD)   # pediment base
    cv.rect(ox + 8, oy + 42, 184, 6, GOLD)
    for i in range(5):  # columns
        cv.rect(ox + 12 + i * 36, oy + 48, 14, 92, BLUE)
    cv.rect(ox + 8, oy + 140, 184, 8, BLUE)
    for wx in (ox + 34, ox + 134):  # broken windows
        cv.rect(wx, oy + 60, 20, 26, RED)
        cv.line(wx, oy + 60, wx + 20, oy + 86, INK)
        cv.line(wx + 20, oy + 60, wx, oy + 86, INK)
    bx, by = ox + 200, oy + 6
    for ang in range(0, 360, 30):
        a = math.radians(ang)
        cv.line(bx, by, bx + int(30 * math.cos(a)),
                by + int(30 * math.sin(a)), RED)
    cv.disc(bx, by, 9, RED)


def draw_sun_waves(cv, sx, sy, span):
    """Sun with rays, waves rolling to its right at the same height."""
    cv.disc(sx, sy, 15, GOLD)
    for ang in range(0, 360, 45):
        a = math.radians(ang)
        cv.line(sx + int(20 * math.cos(a)), sy + int(20 * math.sin(a)),
                sx + int(28 * math.cos(a)), sy + int(28 * math.sin(a)), GOLD)
    for k in range(3):
        for xx in range(sx + 40, sx + 40 + span, 8):
            yy = sy - 8 + k * 8 + int(3 * math.sin(xx / 12.0))
            cv.set(xx, yy, BLUE)


def draw_quad(cv, qx, qy):
    """Four members, the fourth broken away and crossed out."""
    for i in range(3):
        cv.rect(qx + i * 52, qy, 40, 40, BLUE)
    cx, cy = qx + 3 * 52 + 20, qy + 20
    cv.ring(cx, cy, 18, RED, 3)
    cv.line(cx - 14, cy - 14, cx + 14, cy + 14, RED)
    cv.line(cx + 14, cy - 14, cx - 14, cy + 14, RED)


def draw_quake(cv, cx0, cy0):
    """Cracked ground with a red magnitude label clear of the text."""
    pts = [(0, 0), (30, 16), (55, 2), (90, 24), (120, 8), (150, 28),
           (185, 12), (220, 32), (250, 16)]
    for (ax, ay), (bx2, by2) in zip(pts, pts[1:]):
        cv.line(cx0 + ax, cy0 + ay, cx0 + bx2, cy0 + by2, INK)
    cv.text("M5.5", cx0 + 285, cy0 - 6, 5, RED)


# ---- page sections ----

def draw_masthead(cv):
    cv.text("THE WORLD TODAY", MX + 72, 30, 9, INK)
    cv.text("FRIDAY, 4 DECEMBER 2026", MX + 190, 104, 4, RED)
    cv.hline(MX, 140, CW, RED)
    cv.hline(MX, 146, CW, INK)


def draw_lead(cv):
    ly = 164
    cv.text("KYIV OPERA HIT", MX, ly, 8, RED)
    cv.text("RUSSIA'S THIRD DAY OF STRIKES", MX, ly + 66, 4, INK)
    cv.body("24 KILLED ACROSS UKRAINE, 10 IN KYIV. DRONES HIT THE "
            "NATIONAL OPERA HOUSE AND DAMAGED THE GERMAN EMBASSY. "
            "A KHARKIV BUS STATION BLAST KILLED 6 MORE.",
            MX, ly + 104, 560, max_lines=5)
    draw_opera(cv, 720, ly + 104)


def draw_row2(cv):
    ry, bh = 448, 208
    cv.rect(MX, ry, BW, bh, LIGHT)
    cv.rect(MX + BW + 20, ry, BW, bh, LIGHT)
    cv.hline(MX, ry, BW, RED)
    cv.hline(MX + BW + 20, ry, BW, RED)
    # Riemann: primes strip lives at the bottom, body capped at 3 lines.
    cv.text("RIEMANN: $1M PRIZE", MX + 16, ry + 16, 4, INK)
    cv.text("IN LIMBO", MX + 16, ry + 48, 4, INK)
    cv.body("AI PROOF OF THE 167-YEAR-OLD PUZZLE CERTIFIED. "
            "$1M PENDING.",
            MX + 16, ry + 92, BW - 32, max_lines=3)
    cv.text("2 3 5 7 11 13 17 19 23 29", MX + 16, ry + 176, 3, GOLD)
    # El Nino: sun + waves as a bottom strip, clear of the body text.
    cv.text("STRONGEST EL NINO", MX + BW + 36, ry + 16, 4, INK)
    cv.text("EVER RECORDED", MX + BW + 36, ry + 48, 4, INK)
    cv.body("UN: THE STRONGEST EL NINO EVER IS SET TO PEAK "
            "IN DECEMBER-JANUARY.",
            MX + BW + 36, ry + 92, BW - 32, max_lines=3)
    draw_sun_waves(cv, MX + BW + 20 + 56, ry + 180, 300)


def draw_row3(cv):
    ry, bh = 676, 208
    cv.rect(MX, ry, BW, bh, LIGHT)
    cv.rect(MX + BW + 20, ry, BW, bh, LIGHT)
    cv.hline(MX, ry, BW, BLUE)
    cv.hline(MX + BW + 20, ry, BW, BLUE)
    sc = cv.fit_scale("UAE QUITS SUDAN QUAD", BW - 32, 4)
    cv.text("UAE QUITS SUDAN QUAD", MX + 16, ry + 16, sc, INK)
    cv.body("ABU DHABI WALKS OUT OF THE GROUP WORKING TO END "
            "SUDAN'S WAR.",
            MX + 16, ry + 60, BW - 32, max_lines=3)
    draw_quad(cv, MX + 16, ry + 152)
    cv.text("TURKEY M5.5 QUAKE", MX + BW + 36, ry + 16, 4, INK)
    cv.body("A MAGNITUDE 5.5 QUAKE SHAKES CORUM PROVINCE IN "
            "CENTRAL TURKEY.",
            MX + BW + 36, ry + 60, BW - 32, max_lines=3)
    draw_quake(cv, MX + BW + 36, ry + 158)


def draw_ticker(cv):
    ty = 900
    cv.hline(MX, ty, CW, INK)
    cv.text("ALSO TODAY:", MX, ty + 16, 4, RED)
    cv.body("UN SEEKS $2.8BN FOR HORN OF AFRICA HUNGER "
            "\u00b7 HUANG GRILLED BY US SENATE "
            "\u00b7 GUKESH DRAWS GAME 7 "
            "\u00b7 NEPAL FLOOD TOLL 5,366 "
            "\u00b7 NORWAY TO AXE NOBEL CHIEF",
            MX, ty + 52, CW, max_lines=3)


def main():
    cv = Canvas()
    draw_masthead(cv)
    draw_lead(cv)
    draw_row2(cv)
    draw_row3(cv)
    draw_ticker(cv)
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(outdir, exist_ok=True)
    path = os.path.join(outdir, "entry.png")
    n = write_png(cv, path)
    print(f"wrote {path} ({n} bytes, {W}x{H})")


if __name__ == "__main__":
    main()
