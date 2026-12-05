"""A tiny dependency-free raster canvas and PNG writer.

Everything here is standard library only, so the pipeline runs on any machine
that can run Python 3 — no Pillow, no numpy, no network. The drawing is
deliberately simple: the benchmark needs controlled geometry, not beauty.
"""

from __future__ import annotations

import math
import struct
import zlib

# ---------------------------------------------------------------- PNG output


def _chunk(tag: bytes, data: bytes) -> bytes:
    return (struct.pack(">I", len(data)) + tag + data
            + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))


def write_png(path: str, width: int, height: int, rgb: bytearray) -> None:
    """Write an RGB bytearray as a PNG (filter 0, one zlib stream)."""
    stride = width * 3
    raw = bytearray()
    for y in range(height):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]
    body = (_chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
            + _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + _chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(b"\x89PNG\r\n\x1a\n" + body)


# ---------------------------------------------------------------- 5x7 font

_GLYPHS = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("11111", "00100", "00100", "00100", "00100", "00100", "11111"),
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
    "2": ("01110", "10001", "00001", "00010", "00100", "01000", "11111"),
    "3": ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "00110", "00110", "00100"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    "-": ("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "<": ("00010", "00100", "01000", "10000", "01000", "00100", "00010"),
    ">": ("01000", "00100", "00010", "00001", "00010", "00100", "01000"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    "°": ("01100", "10010", "10010", "01100", "00000", "00000", "00000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    ";": ("00000", "01100", "01100", "00000", "01100", "01100", "01000"),
    "*": ("00000", "10101", "01110", "11111", "01110", "10101", "00000"),
}

GLYPH_W, GLYPH_H = 5, 7

# Accented capitals: base glyph plus a mark, so Latin-script languages (ES, DE,
# TR) can be rendered without shipping a font file. Non-Latin scripts are not
# supported at all — `Canvas.missing` records anything that would be tofu, and
# vtf/selftest.py fails if that set is ever non-empty.
_ACCENTED = {
    "Á": ("A", "acute"), "É": ("E", "acute"), "Í": ("I", "acute"),
    "Ó": ("O", "acute"), "Ú": ("U", "acute"),
    "Ä": ("A", "diaeresis"), "Ö": ("O", "diaeresis"), "Ü": ("U", "diaeresis"),
    "Ñ": ("N", "tilde"), "Ã": ("A", "tilde"),
    "Ç": ("C", "cedilla"), "Ş": ("S", "cedilla"),
    "Ğ": ("G", "breve"),
    "İ": ("I", "dot"),
}

_MARKS = {
    "acute": [(1, -3), (2, -4)],
    "diaeresis": [(0, -3), (2, -3)],
    "tilde": [(0, -3), (1, -4), (2, -3)],
    "breve": [(0, -3), (1, -4), (2, -3)],
    "cedilla": [(1, 7), (1, 8), (0, 8)],
    "dot": [(1, -3)],
}


def text_width(text: str, scale: int = 2) -> int:
    return len(text) * (GLYPH_W + 1) * scale - scale


# ---------------------------------------------------------------- colours


def clamp8(v: float) -> int:
    return 0 if v < 0 else (255 if v > 255 else int(round(v)))


def hex_rgb(value: str):
    value = value.lstrip("#")
    return (int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16))


def ramp(stops, n: int = 256):
    """Build an n-entry LUT by linear interpolation between (pos, rgb) stops."""
    stops = sorted(stops, key=lambda s: s[0])
    lut = []
    for i in range(n):
        t = i / (n - 1)
        lo = stops[0]
        hi = stops[-1]
        for a, b in zip(stops, stops[1:]):
            if a[0] <= t <= b[0]:
                lo, hi = a, b
                break
        span = (hi[0] - lo[0]) or 1.0
        f = (t - lo[0]) / span
        lut.append(tuple(clamp8(lo[1][c] + (hi[1][c] - lo[1][c]) * f) for c in range(3)))
    return lut


# Colormaps roughly in the family of the ones the app uses for its canvases.
THERMAL = ramp([(0.0, hex_rgb("0b1020")), (0.25, hex_rgb("1d3a8f")), (0.45, hex_rgb("1aa7c8")),
                (0.62, hex_rgb("f2d13a")), (0.82, hex_rgb("e8662b")), (1.0, hex_rgb("fdeaea"))])
OCEAN = ramp([(0.0, hex_rgb("06121f")), (0.5, hex_rgb("0e3b52")), (0.78, hex_rgb("2f8fa8")),
              (1.0, hex_rgb("d8f0f6"))])
GREY = ramp([(0.0, (6, 8, 12)), (1.0, (250, 252, 255))])
LAND = hex_rgb("2f5d3a")
SEA = hex_rgb("0a1d33")
INK = hex_rgb("e8eef7")
MUTED = hex_rgb("9fb0c6")
GRID = hex_rgb("243244")
PANEL = hex_rgb("0f1626")
WHITE = (255, 255, 255)


# ---------------------------------------------------------------- canvas


class Canvas:
    """A flat RGB buffer with the handful of primitives the tasks need."""

    def __init__(self, width: int, height: int, bg=(10, 14, 24)):
        self.w, self.h = width, height
        self.buf = bytearray(bytes(bg) * (width * height))
        self.missing = set()      # characters the font cannot draw

    # -- pixels ---------------------------------------------------------
    def px(self, x: int, y: int, color) -> None:
        x, y = int(x), int(y)
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.buf[i:i + 3] = bytes(color)

    def blend(self, x: int, y: int, color, alpha: float) -> None:
        if not (0 <= x < self.w and 0 <= y < self.h):
            return
        i = (y * self.w + x) * 3
        for c in range(3):
            self.buf[i + c] = clamp8(self.buf[i + c] * (1 - alpha) + color[c] * alpha)

    def get(self, x: int, y: int):
        i = (y * self.w + x) * 3
        return (self.buf[i], self.buf[i + 1], self.buf[i + 2])

    # -- shapes ---------------------------------------------------------
    def fill_rect(self, x0: int, y0: int, x1: int, y1: int, color) -> None:
        x0, y0, x1, y1 = int(round(x0)), int(round(y0)), int(round(x1)), int(round(y1))
        x0, x1 = max(0, min(x0, x1)), min(self.w - 1, max(x0, x1))
        y0, y1 = max(0, min(y0, y1)), min(self.h - 1, max(y0, y1))
        row = bytes(color) * (x1 - x0 + 1)
        for y in range(y0, y1 + 1):
            i = (y * self.w + x0) * 3
            self.buf[i:i + len(row)] = row

    def rect(self, x0: int, y0: int, x1: int, y1: int, color) -> None:
        self.fill_rect(x0, y0, x1, y0, color)
        self.fill_rect(x0, y1, x1, y1, color)
        self.fill_rect(x0, y0, x0, y1, color)
        self.fill_rect(x1, y0, x1, y1, color)

    def hline(self, x0: int, x1: int, y: int, color) -> None:
        self.fill_rect(x0, y, x1, y, color)

    def vline(self, x: int, y0: int, y1: int, color) -> None:
        self.fill_rect(x, y0, x, y1, color)

    def disc(self, cx: float, cy: float, r: float, color, alpha: float = 1.0) -> None:
        r = max(0.0, r)
        x0, x1 = int(math.floor(cx - r)), int(math.ceil(cx + r))
        y0, y1 = int(math.floor(cy - r)), int(math.ceil(cy + r))
        for y in range(max(0, y0), min(self.h, y1 + 1)):
            for x in range(max(0, x0), min(self.w, x1 + 1)):
                if (x - cx) ** 2 + (y - cy) ** 2 <= r * r:
                    if alpha >= 1.0:
                        self.px(x, y, color)
                    else:
                        self.blend(x, y, color, alpha)

    def circle(self, cx: float, cy: float, r: float, color) -> None:
        steps = max(24, int(r * 6))
        for i in range(steps):
            a = 2 * math.pi * i / steps
            self.px(int(round(cx + r * math.cos(a))), int(round(cy + r * math.sin(a))), color)

    def line(self, x0: float, y0: float, x1: float, y1: float, color, width: float = 1.0) -> None:
        x0, y0, x1, y1 = int(round(x0)), int(round(y0)), int(round(x1)), int(round(y1))
        dx, dy = abs(x1 - x0), -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        half = max(0.0, (width - 1) / 2.0)
        while True:
            if half > 0:
                self.disc(x0, y0, half, color)
            else:
                self.px(x0, y0, color)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def text(self, x: int, y: int, text: str, color, scale: int = 2) -> None:
        """Uppercase text, left-aligned at (x, y).

        Characters the font cannot draw are recorded in `self.missing` so the
        test suite can fail instead of shipping tofu boxes.
        """
        cx = int(round(x))
        y = int(round(y))
        for raw in str(text).upper():
            mark = None
            ch = raw
            if ch in _ACCENTED:
                ch, mark = _ACCENTED[ch]
            glyph = _GLYPHS.get(ch)
            if glyph is None:
                self.missing.add(raw)
                glyph = _GLYPHS[" "]
            for gy, row in enumerate(glyph):
                for gx, bit in enumerate(row):
                    if bit == "1":
                        self.fill_rect(cx + gx * scale, y + gy * scale,
                                       cx + gx * scale + scale - 1, y + gy * scale + scale - 1, color)
            if mark:
                for dx, dy in _MARKS[mark]:
                    self.fill_rect(cx + dx * scale, y + dy * scale,
                                   cx + dx * scale + scale - 1, y + dy * scale + scale - 1, color)
            cx += (GLYPH_W + 1) * scale

    def text_center(self, cx: int, y: int, text: str, color, scale: int = 2) -> None:
        self.text(cx - text_width(text, scale) // 2, y, text, color, scale)

    def arrow(self, x0, y0, x1, y1, color, width=2.0, head=8.0) -> None:
        self.line(x0, y0, x1, y1, color, width)
        ang = math.atan2(y1 - y0, x1 - x0)
        for side in (+1, -1):
            a = ang + side * 2.6
            self.line(x1, y1, x1 + head * math.cos(a), y1 + head * math.sin(a), color, width)

    # -- utility --------------------------------------------------------
    def slice_field(self, x0: int, y0: int, w: int, h: int, value_fn, lut) -> None:
        """Fill a w×h block; value_fn(i, j) returns 0..1, mapped through lut."""
        last = len(lut) - 1
        for j in range(h):
            for i in range(w):
                v = value_fn(i, j)
                v = 0.0 if v < 0 else (1.0 if v > 1 else v)
                self.px(x0 + i, y0 + j, lut[int(round(v * last))])

    def blit_field(self, x0: int, y0: int, w: int, h: int, values, lut, scale: int = 1) -> None:
        """Fill a (w*scale)×(h*scale) block from a 2-D list of 0..1 values."""
        last = len(lut) - 1
        for j in range(h):
            row = values[j]
            out = bytearray()
            for i in range(w):
                v = row[i]
                v = 0.0 if v < 0 else (1.0 if v > 1 else v)
                out += bytes(lut[int(round(v * last))]) * scale
            if scale > 1:
                start = (y0 + j * scale) * self.w + x0
                for _ in range(scale):
                    y = y0 + j * scale + _
                    if 0 <= y < self.h:
                        s0 = (y * self.w + x0) * 3
                        self.buf[s0:s0 + len(out)] = out
            else:
                y = y0 + j
                if 0 <= y < self.h:
                    start = (y * self.w + x0) * 3
                    self.buf[start:start + len(out)] = out

    def shade_rect(self, x0: int, y0: int, x1: int, y1: int, color, alpha: float) -> None:
        """Multiply a rectangle towards `color` — cheap uniform dimming."""
        keep = 1 - alpha
        tint = bytes(clamp8(color[c] * alpha) for c in range(3))
        for y in range(max(0, y0), min(self.h, y1 + 1)):
            for x in range(max(0, x0), min(self.w, x1 + 1)):
                i = (y * self.w + x) * 3
                for c in range(3):
                    self.buf[i + c] = clamp8(self.buf[i + c] * keep + tint[c])

    def save(self, path: str) -> None:
        write_png(path, self.w, self.h, self.buf)

    # -- test hooks -----------------------------------------------------
    def variance(self) -> float:
        """Mean absolute deviation of the luminance — 0 for a blank canvas."""
        stride = self.w * self.h * 3
        n = self.w * self.h
        total = 0
        for i in range(0, stride, 3):
            total += self.buf[i] + self.buf[i + 1] + self.buf[i + 2]
        mean = total / (n * 3)
        acc = 0
        for i in range(0, stride, 3):
            acc += abs((self.buf[i] + self.buf[i + 1] + self.buf[i + 2]) / 3 - mean)
        return acc / n

    def sha(self) -> str:
        import hashlib
        return hashlib.sha256(bytes(self.buf)).hexdigest()
