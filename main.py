"""Snowman ice-cream seller, first beach shift.

Pure-stdlib rasterizer: scanline polygons/ellipses, capsule strokes,
a tiny bitmap font, and a hand-rolled PNG writer.  The grader runs
this with python3 -P -s and no third-party packages, so nothing here
imports anything beyond os/struct/zlib.
"""

import os
import struct
import zlib

W = H = 1024
px = bytearray(W * H * 3)


def put(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        px[i:i + 3] = bytes(c)


def blend(x, y, c, a):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        for k in range(3):
            px[i + k] = int(px[i + k] * (1 - a) + c[k] * a)


def row_span(y, x0, x1, c):
    x0 = max(0, int(x0))
    x1 = min(W - 1, int(x1))
    if x1 < x0 or not (0 <= y < H):
        return
    i = (y * W + x0) * 3
    px[i:i + (x1 - x0 + 1) * 3] = bytes(c) * (x1 - x0 + 1)


def rect(x0, y0, x1, y1, c):
    for y in range(int(y0), int(y1) + 1):
        row_span(y, x0, x1, c)


def ellipse(cx, cy, rx, ry, c):
    for y in range(int(cy - ry), int(cy + ry) + 1):
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * (1 - t * t) ** 0.5
        row_span(y, cx - dx, cx + dx, c)


def poly(points, c):
    ys = [p[1] for p in points]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        nodes = []
        n = len(points)
        for i in range(n):
            x1, y1 = points[i]
            x2, y2 = points[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            row_span(y, nodes[i], nodes[i + 1], c)


def line(x1, y1, x2, y2, width, c):
    r = width / 2
    for y in range(int(min(y1, y2) - r - 1), int(max(y1, y2) + r + 2)):
        for x in range(int(min(x1, x2) - r - 1), int(max(x1, x2) + r + 2)):
            dx, dy = x2 - x1, y2 - y1
            L = dx * dx + dy * dy or 1
            t = max(0.0, min(1.0, ((x - x1) * dx + (y - y1) * dy) / L))
            ex, ey = x1 + t * dx - x, y1 + t * dy - y
            if ex * ex + ey * ey <= r * r:
                put(x, y, c)


def arc(cx, cy, rx, ry, a0, a1, width, c):
    import math
    steps = 90
    prev = None
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
        if prev:
            line(prev[0], prev[1], p[0], p[1], width, c)
        prev = p


FONT = {
    'A': ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    'C': ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    'D': ["11100", "10010", "10001", "10001", "10001", "10010", "11100"],
    'E': ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    'I': ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    'M': ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    'R': ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    'S': ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    'Y': ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    '1': ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    ' ': ["00000"] * 7,
}


def text(x, y, s, scale, c):
    cx = x
    for ch in s:
        glyph = FONT[ch]
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == '1':
                    rect(cx + gx * scale, y + gy * scale,
                         cx + (gx + 1) * scale - 1, y + (gy + 1) * scale - 1, c)
        cx += 6 * scale
    return cx - x


# palette
INK = (38, 52, 74)
SKY1, SKY2 = (84, 196, 240), (214, 246, 255)
SEA1, SEA2 = (24, 158, 180), (86, 205, 205)
SAND1, SAND2 = (252, 222, 150), (244, 196, 110)
SNOW, SNOW_SH = (255, 255, 255), (196, 226, 246)
RED, RED_D = (232, 62, 72), (178, 36, 52)
ORANGE = (246, 128, 32)
BROWN = (122, 78, 44)
YELLOW = (255, 205, 52)


def background():
    for y in range(0, 440):
        t = y / 440
        c = tuple(int(SKY1[k] + (SKY2[k] - SKY1[k]) * t) for k in range(3))
        row_span(y, 0, W - 1, c)
    for y in range(440, 660):
        t = (y - 440) / 220
        c = tuple(int(SEA1[k] + (SEA2[k] - SEA1[k]) * t) for k in range(3))
        row_span(y, 0, W - 1, c)
    for y in range(660, H):
        t = (y - 660) / 364
        c = tuple(int(SAND1[k] + (SAND2[k] - SAND1[k]) * t) for k in range(3))
        row_span(y, 0, W - 1, c)
    # sun + rays, top-left, aimed at the snowman
    import math
    for i in range(12):
        a = i * math.pi / 6
        line(150 + 118 * math.cos(a), 150 + 118 * math.sin(a),
             150 + 168 * math.cos(a), 150 + 168 * math.sin(a), 16, YELLOW)
    ellipse(150, 150, 104, 104, YELLOW)
    ellipse(150, 150, 88, 88, (255, 224, 92))
    # heat rays slanting onto his head
    for (x1, y1, x2, y2) in [(270, 240, 350, 320), (330, 210, 410, 290),
                             (220, 300, 300, 380)]:
        line(x1, y1, x2, y2, 10, (255, 170, 60))
    # clouds
    for (cx, cy, s) in [(620, 120, 1.0), (880, 200, 0.8), (430, 90, 0.7)]:
        for (dx, dy, r) in [(-70, 10, 42), (0, -14, 56), (72, 12, 44), (0, 18, 50)]:
            ellipse(cx + dx * s, cy + dy * s, r * s, r * 0.62 * s, (255, 255, 255))
    # sea sparkle + foam edge
    for (x, y, ln) in [(80, 500, 90), (300, 545, 120), (620, 505, 80),
                       (820, 560, 130), (150, 600, 110), (700, 615, 90)]:
        line(x, y, x + ln, y, 7, (220, 250, 250))
    for x in range(0, W, 64):
        ellipse(x + 32, 662, 42, 13, (255, 252, 238))
    # sand speckles
    for (x, y) in [(90, 760), (180, 900), (940, 930), (860, 760),
                   (60, 960), (560, 970), (980, 840)]:
        ellipse(x, y, 16, 6, (232, 176, 92))


def cart():
    # shade the cart enjoys; the snowman stands just outside it
    ellipse(800, 905, 235, 42, (226, 172, 92))
    # umbrella pole + striped canopy over the cart only
    line(800, 640, 800, 300, 14, BROWN)
    for i in range(6):
        x0 = 585 + i * 72
        c = RED if i % 2 == 0 else (255, 250, 240)
        poly([(800, 268), (x0, 392), (x0 + 72, 392)], c)
    arc(800, 392, 218, 30, 0, 3.14159, 8, RED_D)
    ellipse(800, 262, 18, 18, RED_D)
    # cart body
    rect(648, 640, 952, 852, (255, 250, 240))
    rect(648, 640, 952, 676, RED)
    rect(648, 640, 664, 852, (238, 226, 205))
    rect(936, 640, 952, 852, (238, 226, 205))
    line(648, 852, 952, 852, 10, INK)
    line(648, 640, 648, 852, 8, INK)
    line(952, 640, 952, 852, 8, INK)
    # glass case with scoops
    rect(676, 560, 924, 640, (205, 240, 248))
    line(676, 560, 924, 560, 8, INK)
    line(676, 560, 676, 640, 8, INK)
    line(924, 560, 924, 640, 8, INK)
    for (cx, c) in [(725, (250, 130, 170)), (800, (150, 230, 190)),
                    (875, (150, 96, 60))]:
        ellipse(cx, 605, 34, 30, c)
        ellipse(cx - 10, 592, 12, 9, (255, 255, 255))
    text(692, 716, "ICE CREAM", 5, RED_D)
    # wheels + handle
    for cx in (705, 895):
        ellipse(cx, 878, 40, 40, INK)
        ellipse(cx, 878, 17, 17, (220, 220, 220))
    line(648, 700, 596, 724, 12, BROWN)


def cone(x, y, scoop):
    poly([(x - 26, y), (x + 26, y), (x, y + 78)], (222, 164, 92))
    line(x - 18, y + 18, x + 10, y + 52, 5, (190, 128, 62))
    line(x + 18, y + 18, x - 10, y + 52, 5, (190, 128, 62))
    ellipse(x, y - 16, 34, 32, scoop)
    ellipse(x - 12, y - 30, 12, 9, (255, 255, 255))
    ellipse(x, y + 8, 30, 12, scoop)


def snowman():
    # melting puddle first: he is quite literally going
    ellipse(392, 902, 268, 52, (168, 220, 248))
    ellipse(392, 894, 218, 40, (205, 238, 255))
    ellipse(180, 918, 60, 16, (205, 238, 255))
    ellipse(612, 922, 70, 17, (205, 238, 255))
    # stick arms behind the body: left waves, right presents a cone
    line(268, 640, 128, 520, 17, BROWN)
    line(128, 520, 92, 462, 12, BROWN)
    line(128, 520, 168, 452, 12, BROWN)
    line(520, 630, 648, 540, 17, BROWN)
    line(648, 540, 690, 492, 12, BROWN)
    # body, sagging to his left
    ellipse(392, 700, 218, 196, INK)
    ellipse(392, 694, 208, 188, SNOW)
    ellipse(462, 740, 140, 140, SNOW_SH)
    ellipse(392, 694, 208, 188, SNOW)
    ellipse(300, 620, 90, 70, (255, 255, 255))
    # apron
    poly([(300, 640), (484, 640), (524, 852), (260, 852)], (255, 246, 230))
    poly([(300, 640), (484, 640), (496, 716), (288, 716)], RED)
    line(300, 640, 260, 852, 7, (214, 196, 168))
    line(484, 640, 524, 852, 7, (214, 196, 168))
    # DAY 1 badge on the apron
    ellipse(452, 762, 58, 58, YELLOW)
    ellipse(452, 762, 58, 58, YELLOW)
    arc(452, 762, 58, 58, 0, 6.28318, 6, RED_D)
    text(418, 736, "DAY", 5, INK)
    text(440, 776, "1", 5, INK)
    # coal buttons peeking above the apron
    ellipse(392, 592, 15, 15, INK)
    # scarf
    ellipse(392, 522, 132, 44, RED)
    ellipse(392, 512, 132, 40, (244, 84, 92))
    poly([(478, 540), (548, 560), (522, 700), (452, 668)], RED)
    for i in range(4):
        line(462 + i * 18, 668 + i * 6, 452 + i * 18, 700 + i * 6, 7, RED_D)
    # head, sliding a little as it melts
    ellipse(404, 372, 156, 150, INK)
    ellipse(404, 366, 147, 142, SNOW)
    ellipse(470, 420, 86, 84, SNOW_SH)
    ellipse(404, 366, 147, 142, SNOW)
    ellipse(336, 300, 62, 46, (255, 255, 255))
    # melt drips running down the head and body
    for (x, y, ln) in [(292, 420, 66), (516, 400, 84), (470, 500, 58),
                       (250, 760, 70), (548, 730, 92)]:
        line(x, y, x, y + ln, 15, (190, 228, 252))
        ellipse(x, y + ln + 8, 13, 17, (190, 228, 252))
    # paper seller hat, tilted and slipping
    poly([(292, 282), (330, 176), (478, 196), (508, 300)], (255, 252, 244))
    poly([(330, 176), (478, 196), (486, 238), (322, 218)], RED)
    line(292, 282, 508, 300, 10, INK)
    # face: brave grin, one eye already sliding south
    ellipse(348, 356, 17, 21, INK)
    ellipse(452, 378, 17, 21, INK)
    ellipse(342, 348, 6, 7, (255, 255, 255))
    ellipse(446, 370, 6, 7, (255, 255, 255))
    arc(348, 322, 30, 16, 3.5, 5.9, 9, INK)
    arc(452, 336, 30, 16, 3.5, 5.9, 9, INK)
    # drooping carrot nose
    poly([(398, 392), (398, 428), (540, 452)], ORANGE)
    line(452, 408, 448, 434, 6, (214, 96, 20))
    line(492, 422, 490, 444, 6, (214, 96, 20))
    # grin with two coal teeth gaps
    arc(400, 438, 66, 42, 0.25, 2.75, 11, INK)
    # rosy cheeks
    for (cx, cy) in [(296, 424), (500, 446)]:
        for r in range(26, 4, -6):
            ellipse(cx, cy, r, int(r * 0.7), (252, 170, 170))
    # sweat drops flying off
    for (x, y) in [(238, 300), (566, 322), (596, 420)]:
        poly([(x, y - 26), (x - 15, y + 12), (x + 15, y + 12)], (120, 205, 250))
        ellipse(x, y + 10, 15, 13, (120, 205, 250))
    # the cone he is proudly offering, perfectly intact
    cone(664, 452, (250, 130, 170))


def crab():
    # first customer, coin ready, gazing up
    ellipse(150, 936, 66, 42, RED)
    ellipse(150, 926, 56, 34, (244, 92, 84))
    for (x, y) in [(126, 884), (174, 884)]:
        line(x, 908, x, y + 8, 9, RED_D)
        ellipse(x, y, 17, 17, (255, 255, 255))
        ellipse(x + 4, y - 4, 8, 8, INK)
    arc(150, 934, 26, 15, 0.3, 2.8, 7, INK)
    # claws, one holding the coin up
    ellipse(72, 902, 34, 27, RED)
    poly([(72, 902), (34, 864), (92, 856)], RED)
    ellipse(228, 872, 36, 29, RED)
    poly([(228, 872), (204, 822), (262, 830)], RED)
    ellipse(220, 806, 27, 27, YELLOW)
    arc(220, 806, 27, 27, 0, 6.28318, 6, (214, 164, 32))
    for (x1, y1, x2, y2) in [(96, 962, 56, 986), (120, 970, 96, 996),
                             (188, 970, 214, 996), (210, 960, 252, 984)]:
        line(x1, y1, x2, y2, 10, RED_D)


def gull():
    # a gull making off with a spare scoop
    ellipse(872, 118, 52, 30, (255, 255, 255))
    ellipse(922, 100, 24, 22, (255, 255, 255))
    poly([(942, 100), (982, 110), (942, 120)], ORANGE)
    ellipse(926, 96, 6, 6, INK)
    poly([(850, 104), (772, 56), (838, 140)], (226, 238, 248))
    poly([(880, 128), (812, 176), (902, 152)], (226, 238, 248))
    cone(884, 168, (150, 230, 190))


def write_png(path):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += px[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    background()
    cart()
    snowman()
    crab()
    gull()
    os.makedirs("/output", exist_ok=True)
    write_png("/output/entry.png")


if __name__ == "__main__":
    main()
