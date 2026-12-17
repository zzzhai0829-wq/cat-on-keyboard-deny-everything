#!/usr/bin/env python3
"""Deny Everything: The Cat on the Keyboard.

One-frame picture, drawn with the standard library only (no PIL in the
grader is guaranteed): a cat caught sitting on the keyboard, one paw
still planted on the glowing ENTER key, the other raised in denial,
while the monitor shows the gibberish e-mail it just sent to the boss.

Rendered at 2x and box-downscaled for anti-aliased edges, then written
as a 1024x1024 PNG to /output/entry.png.
"""
import math
import os
import struct
import zlib

S = 2                      # supersample factor
W = H = 1024 * S
buf = bytearray(W * H * 3)


def put(x, y, rgb):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        buf[i:i + 3] = bytes(rgb)


def span(y, x0, x1, rgb):
    """Fill a horizontal run on row y (canvas coords already scaled)."""
    if y < 0 or y >= H:
        return
    x0 = max(0, x0)
    x1 = min(W - 1, x1)
    if x1 < x0:
        return
    i = (y * W + x0) * 3
    buf[i:i + (x1 - x0 + 1) * 3] = bytes(rgb) * (x1 - x0 + 1)


def rect(x, y, w, h, rgb):
    for yy in range(int(y * S), int((y + h) * S)):
        span(yy, int(x * S), int((x + w) * S) - 1, rgb)


def ellipse(cx, cy, rx, ry, rgb):
    cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
    for yy in range(int(cy - ry), int(cy + ry) + 1):
        t = (yy - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        span(yy, int(cx - dx), int(cx + dx), rgb)


def rrect(x, y, w, h, r, rgb):
    rect(x + r, y, w - 2 * r, h, rgb)
    rect(x, y + r, w, h - 2 * r, rgb)
    for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                   (x + r, y + h - r), (x + w - r, y + h - r)):
        ellipse(cx, cy, r, r, rgb)


def poly(points, rgb):
    pts = [(x * S, y * S) for x, y in points]
    ys = [p[1] for p in pts]
    for yy in range(int(min(ys)), int(max(ys)) + 1):
        xs = []
        for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
            if (y0 <= yy < y1) or (y1 <= yy < y0):
                xs.append(x0 + (yy - y0) * (x1 - x0) / (y1 - y0))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            span(yy, int(xs[i]), int(xs[i + 1]), rgb)


def line(x0, y0, x1, y1, width, rgb):
    """Thick line: quad plus round caps."""
    dx, dy = x1 - x0, y1 - y0
    n = math.hypot(dx, dy) or 1
    px, py = -dy / n * width / 2, dx / n * width / 2
    poly([(x0 + px, y0 + py), (x1 + px, y1 + py),
          (x1 - px, y1 - py), (x0 - px, y0 - py)], rgb)
    ellipse(x0, y0, width / 2, width / 2, rgb)
    ellipse(x1, y1, width / 2, width / 2, rgb)


def curve(points, width, rgb):
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        line(x0, y0, x1, y1, width, rgb)


# 5x7 pixel font, rows top to bottom, '#' = ink.
FONT = {
    'A': ".###. #...# #...# ##### #...# #...# #...#",
    'B': "####. #...# #...# ####. #...# #...# ####.",
    'C': ".#### #.... #.... #.... #.... #.... .####",
    'D': "####. #...# #...# #...# #...# #...# ####.",
    'E': "##### #.... #.... ####. #.... #.... #####",
    'F': "##### #.... #.... ####. #.... #.... #....",
    'G': ".#### #.... #.... #.### #...# #...# .###.",
    'H': "#...# #...# #...# ##### #...# #...# #...#",
    'I': "##### ..#.. ..#.. ..#.. ..#.. ..#.. #####",
    'J': "..### ...#. ...#. ...#. ...#. #..#. .##..",
    'K': "#...# #..#. #.#.. ##... #.#.. #..#. #...#",
    'L': "#.... #.... #.... #.... #.... #.... #####",
    'M': "#...# ##.## #.#.# #.#.# #...# #...# #...#",
    'N': "#...# ##..# #.#.# #..## #...# #...# #...#",
    'O': ".###. #...# #...# #...# #...# #...# .###.",
    'P': "####. #...# #...# ####. #.... #.... #....",
    'Q': ".###. #...# #...# #...# #.#.# #..#. .##.#",
    'R': "####. #...# #...# ####. #.#.. #..#. #...#",
    'S': ".#### #.... #.... .###. ....# ....# ####.",
    'T': "##### ..#.. ..#.. ..#.. ..#.. ..#.. ..#..",
    'U': "#...# #...# #...# #...# #...# #...# .###.",
    'V': "#...# #...# #...# #...# #...# .#.#. ..#..",
    'W': "#...# #...# #...# #.#.# #.#.# ##.## #...#",
    'X': "#...# .#.#. ..#.. ..#.. ..#.. .#.#. #...#",
    'Y': "#...# #...# .#.#. ..#.. ..#.. ..#.. ..#..",
    'Z': "##### ....# ...#. ..#.. .#... #.... #####",
    '0': ".###. #..## #.#.# ##..# #...# #...# .###.",
    '1': "..#.. .##.. ..#.. ..#.. ..#.. ..#.. #####",
    '2': ".###. #...# ....# ...#. ..#.. .#... #####",
    '3': "##### ...#. ..#.. ...#. ....# #...# .###.",
    '4': "...#. ..##. .#.#. #..#. ##### ...#. ...#.",
    '5': "##### #.... ####. ....# ....# #...# .###.",
    '6': "..#.. .#... #.... ####. #...# #...# .###.",
    '7': "##### ....# ...#. ..#.. ..#.. ..#.. ..#..",
    '8': ".###. #...# #...# .###. #...# #...# .###.",
    '9': ".###. #...# #...# .#### ....# ...#. ..#..",
    '!': "..#.. ..#.. ..#.. ..#.. ..#.. ..... ..#..",
    '?': ".###. #...# ....# ...#. ..#.. ..... ..#..",
    '.': "..... ..... ..... ..... ..... ..... ..#..",
    ',': "..... ..... ..... ..... ..... ..#.. .#...",
    ';': "..... ..#.. ..... ..... ..#.. ..#.. .#...",
    ':': "..... ..#.. ..... ..... ..... ..#.. .....",
    "'": "..#.. ..#.. .#... ..... ..... ..... .....",
    '-': "..... ..... ..... ##### ..... ..... .....",
    '[': "..### ..#.. ..#.. ..#.. ..#.. ..#.. ..###",
    ']': "###.. ..#.. ..#.. ..#.. ..#.. ..#.. ###..",
    ' ': "..... ..... ..... ..... ..... ..... .....",
}


def text(x, y, s, scale, rgb, bold=False):
    """Draw pixel-font text; (x, y) is the top-left, scale = px per cell."""
    cx = x
    for ch in s.upper():
        glyph = FONT.get(ch, FONT[' ']).split()
        for row, linebits in enumerate(glyph):
            for col, bit in enumerate(linebits):
                if bit == '#':
                    rect(cx + col * scale, y + row * scale, scale, scale, rgb)
                    if bold:
                        rect(cx + col * scale + scale * 0.55,
                             y + row * scale, scale, scale, rgb)
        cx += 6 * scale
    return cx - x


def text_w(s, scale):
    return len(s) * 6 * scale - scale


# palette
INK = (43, 30, 32)          # outline brown-black
ORANGE = (245, 158, 66)
ORANGE_D = (214, 116, 40)
CREAM = (255, 240, 214)
PINK = (244, 143, 160)
RED = (226, 59, 59)
TEAL_D = (16, 42, 56)
SCREEN = (214, 246, 231)
KEY = (238, 232, 216)
KEY_D = (198, 188, 166)
BOARD = (52, 48, 74)


def background():
    top, bot = (23, 48, 72), (10, 18, 34)
    for yy in range(H):
        t = yy / H
        rgb = tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3))
        span(yy, 0, W - 1, rgb)
    # desk
    rect(0, 800, 1024, 224, (92, 58, 40))
    rect(0, 800, 1024, 10, (116, 76, 52))


def monitor():
    # glow halo
    rrect(66, 36, 892, 452, 44, (44, 92, 110))
    rrect(84, 52, 856, 420, 34, (30, 34, 48))          # frame
    rrect(108, 76, 808, 348, 20, SCREEN)               # screen
    rect(108, 76, 808, 58, (24, 74, 84))               # title bar
    ellipse(146, 105, 13, 13, RED)
    ellipse(186, 105, 13, 13, (250, 197, 66))
    ellipse(226, 105, 13, 13, (84, 199, 120))
    text(268, 88, "MAIL - SENT", 5, (235, 252, 244), bold=True)
    text(724, 88, "1 NEW", 5, (255, 214, 120), bold=True)
    ink = (24, 64, 70)
    text(140, 150, "TO: BOSS", 6, ink, bold=True)
    # the gibberish the cat typed
    text(140, 208, "ASDFGHJKL;;;;", 6, (70, 120, 116))
    text(140, 258, "QWERTYUIOP]]]", 6, (70, 120, 116))
    text(140, 312, "ZXCVBNM,,,", 6, (70, 120, 116))
    # the twist, stamped across the bottom of the screen
    rrect(552, 300, 344, 76, 14, RED)
    text(584, 316, "I QUIT!!!", 6, (255, 246, 230), bold=True)
    # stand
    poly([(462, 472), (562, 472), (592, 540), (432, 540)], (30, 34, 48))
    rrect(392, 532, 240, 26, 12, (30, 34, 48))


def keyboard():
    # board in slight perspective
    poly([(96, 748), (928, 748), (1006, 1010), (18, 1010)], BOARD)
    poly([(96, 748), (928, 748), (1006, 1010), (18, 1010)], BOARD)
    rows = [(772, 54), (838, 58), (906, 62)]
    for ri, (ry, kh) in enumerate(rows):
        spread = ri * 26
        x = 128 - spread
        while x < 880 + spread:
            kw = 62
            rrect(x, ry, kw, kh, 10, KEY_D)
            rrect(x + 4, ry + 4, kw - 8, kh - 12, 8, KEY)
            x += kw + 12
    # spacebar
    rrect(330, 968, 364, 40, 12, KEY_D)
    rrect(336, 972, 352, 30, 10, KEY)
    # the ENTER key, pressed and glowing under the paw
    rrect(744, 828, 182, 112, 14, (150, 30, 30))
    rrect(751, 834, 168, 98, 11, RED)
    text(792, 910, "ENTER", 3, (255, 240, 220), bold=True)


def cat():
    # tail curling round the left side onto the keys
    curve([(330, 830), (216, 856), (150, 918), (176, 972), (262, 986)],
          52, INK)
    curve([(330, 830), (216, 856), (150, 918), (176, 972), (262, 986)],
          38, ORANGE)
    for tx, ty in ((196, 884), (168, 940), (214, 978)):
        ellipse(tx, ty, 17, 13, ORANGE_D)
    # body
    ellipse(512, 782, 222, 186, INK)
    ellipse(512, 778, 212, 176, ORANGE)
    ellipse(512, 824, 128, 116, CREAM)                 # belly
    # raised denying paw (viewer's left), palm out
    line(372, 730, 272, 626, 96, INK)
    line(372, 730, 272, 626, 78, ORANGE)
    ellipse(258, 600, 66, 72, INK)
    ellipse(258, 600, 57, 63, ORANGE)
    ellipse(258, 622, 30, 26, PINK)                    # main pad
    for tx, ty in ((222, 562), (258, 548), (294, 562)):
        ellipse(tx, ty, 14, 17, PINK)                  # toe beans
    # arm down to the ENTER key (viewer's right)
    line(648, 748, 792, 856, 96, INK)
    line(648, 748, 792, 856, 78, ORANGE)
    # ears: one up, one flattened in guilt
    poly([(356, 452), (330, 300), (478, 386)], INK)
    poly([(366, 440), (348, 326), (460, 390)], ORANGE)
    poly([(382, 420), (370, 352), (438, 392)], PINK)
    poly([(668, 452), (760, 372), (560, 380)], INK)
    poly([(658, 440), (732, 388), (566, 392)], ORANGE)
    poly([(644, 424), (700, 398), (586, 398)], PINK)
    # head
    ellipse(512, 552, 214, 182, INK)
    ellipse(512, 548, 204, 172, ORANGE)
    # forehead stripes
    for sx in (452, 512, 572):
        line(sx, 396, sx + (sx - 512) // 6, 448, 20, ORANGE_D)
    for sx, sy, ex in ((330, 540, 386), (330, 596, 384),
                       (694, 540, 638), (694, 596, 640)):
        line(sx, sy, ex, sy + 12, 16, ORANGE_D)        # cheek stripes
    # muzzle
    ellipse(512, 640, 104, 66, CREAM)
    # eyes: huge, pupils slid sideways toward the screen
    for ex in (430, 594):
        ellipse(ex, 540, 52, 62, INK)
        ellipse(ex, 540, 45, 55, (255, 255, 255))
        ellipse(ex + 22, 522, 19, 26, INK)             # pupil, glancing up-right
        ellipse(ex + 29, 510, 7, 9, (255, 255, 255))
    # raised innocent brows
    line(382, 452, 470, 436, 15, INK)
    line(554, 436, 642, 452, 15, INK)
    # nose + small denying mouth
    poly([(488, 612), (536, 612), (512, 638)], (214, 84, 104))
    ellipse(512, 664, 17, 21, INK)                     # little "o" of protest
    ellipse(512, 668, 9, 12, (150, 60, 70))
    # whiskers
    for wy, tilt in ((612, -14), (640, 2), (668, 18)):
        line(408, wy, 282, wy + tilt, 6, (255, 248, 232))
        line(616, wy, 742, wy + tilt, 6, (255, 248, 232))
    # blush + sweat drop of the caught
    ellipse(372, 626, 34, 19, (248, 170, 150))
    ellipse(652, 626, 34, 19, (248, 170, 150))
    poly([(716, 452), (692, 512), (740, 512)], (120, 200, 245))
    ellipse(716, 514, 24, 22, (120, 200, 245))
    ellipse(706, 504, 7, 10, (220, 244, 255))
    # feet planted on the bottom row: it is sitting ON the keyboard
    for fx in (322, 690):
        ellipse(fx, 950, 72, 40, INK)
        ellipse(fx, 946, 63, 32, ORANGE)
        for tx in (fx - 34, fx, fx + 34):
            line(tx, 926, tx, 946, 5, ORANGE_D)
    # paw planted on ENTER, toes spread over the key
    ellipse(812, 870, 72, 44, INK)
    ellipse(812, 866, 63, 36, ORANGE)
    for tx in (770, 812, 854):
        ellipse(tx, 848, 17, 15, ORANGE)
        line(tx, 834, tx, 852, 5, ORANGE_D)
    # click burst where the paw lands
    for ang in (-70, -35, 0, 35):
        a = math.radians(ang)
        line(902 + 34 * math.cos(a), 826 + 34 * math.sin(a),
             902 + 62 * math.cos(a), 826 + 62 * math.sin(a),
             11, (255, 214, 90))


def bubble():
    rrect(26, 352, 288, 132, 34, INK)
    rrect(34, 360, 272, 116, 28, (255, 252, 240))
    poly([(262, 456), (336, 524), (200, 480)], (255, 252, 240))
    text(62, 380, "WASN'T", 6, INK, bold=True)
    text(122, 430, "ME!", 6, RED, bold=True)


def save_png(path):
    # box downscale 2x -> 1024x1024
    out = bytearray(1024 * 1024 * 3)
    row = W * 3
    for y in range(1024):
        r0 = (2 * y) * row
        r1 = r0 + row
        o = y * 1024 * 3
        for x in range(1024):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            j = o + 3 * x
            out[j] = (buf[i0] + buf[i0 + 3] + buf[i1] + buf[i1 + 3]) >> 2
            out[j + 1] = (buf[i0 + 1] + buf[i0 + 4] + buf[i1 + 1] + buf[i1 + 4]) >> 2
            out[j + 2] = (buf[i0 + 2] + buf[i0 + 5] + buf[i1 + 2] + buf[i1 + 5]) >> 2
    raw = b''.join(b'\x00' + bytes(out[y * 3072:(y + 1) * 3072])
                   for y in range(1024))

    def chunk(tag, data):
        c = struct.pack('>I', len(data)) + tag + data
        return c + struct.pack('>I', zlib.crc32(tag + data) & 0xffffffff)

    png = (b'\x89PNG\r\n\x1a\n'
           + chunk(b'IHDR', struct.pack('>IIBBBBB', 1024, 1024, 8, 2, 0, 0, 0))
           + chunk(b'IDAT', zlib.compress(raw, 9))
           + chunk(b'IEND', b''))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'wb') as f:
        f.write(png)
    return len(png)


def main():
    background()
    monitor()
    keyboard()
    cat()
    bubble()
    n = save_png('/output/entry.png')
    print(f'wrote /output/entry.png ({n} bytes, 1024x1024)')


if __name__ == '__main__':
    main()
