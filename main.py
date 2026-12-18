#!/usr/bin/env python3
"""Brewed to Perfection: a sleepy owl barista's first latte art.

Pure-stdlib storybook illustration rendered at 2x and box-downsampled to
1024x1024, written as a PNG to /output/entry.png (or ./entry.png locally).
"""
import math
import os
import random
import struct
import zlib

SS = 2
W = H = 1024
CW, CH = W * SS, H * SS
px = bytearray(CW * CH * 3)


def blend(i, col, a):
    if a >= 1.0:
        px[i], px[i + 1], px[i + 2] = col
    elif a > 0.0:
        b = 1.0 - a
        px[i] = int(px[i] * b + col[0] * a)
        px[i + 1] = int(px[i + 1] * b + col[1] * a)
        px[i + 2] = int(px[i + 2] * b + col[2] * a)


def put(x, y, col, a=1.0):
    xi, yi = int(x), int(y)
    if 0 <= xi < CW and 0 <= yi < CH:
        blend((yi * CW + xi) * 3, col, a)


def rect(x0, y0, x1, y1, col, a=1.0):
    x0, y0, x1, y1 = [int(v * SS) for v in (x0, y0, x1, y1)]
    x0, x1 = max(0, x0), min(CW, x1)
    if a >= 1.0:
        row = bytes(col) * (x1 - x0)
        for y in range(max(0, y0), min(CH, y1)):
            i = (y * CW + x0) * 3
            px[i:i + len(row)] = row
        return
    for y in range(max(0, y0), min(CH, y1)):
        base = y * CW * 3
        for x in range(x0, x1):
            blend(base + x * 3, col, a)


def ellipse(cx, cy, rx, ry, col, a=1.0, rot=0.0):
    cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
    if rot == 0.0:
        for y in range(max(0, int(cy - ry)), min(CH, int(cy + ry) + 1)):
            t = (y - cy) / ry
            if abs(t) > 1:
                continue
            half = rx * math.sqrt(1 - t * t)
            xa, xb = max(0, int(cx - half)), min(CW, int(cx + half) + 1)
            base = y * CW * 3
            if a >= 1.0 and xb > xa:
                j = base + xa * 3
                px[j:j + (xb - xa) * 3] = bytes(col) * (xb - xa)
            else:
                for x in range(xa, xb):
                    blend(base + x * 3, col, a)
        return
    r = max(rx, ry) + 2
    cs, sn = math.cos(rot), math.sin(rot)
    for y in range(int(cy - r), int(cy + r) + 1):
        if y < 0 or y >= CH:
            continue
        base = y * CW * 3
        for x in range(int(cx - r), int(cx + r) + 1):
            if x < 0 or x >= CW:
                continue
            dx, dy = x - cx, y - cy
            u = (dx * cs + dy * sn) / rx
            v = (-dx * sn + dy * cs) / ry
            if u * u + v * v <= 1.0:
                blend(base + x * 3, col, a)


def poly(pts, col, a=1.0):
    p = [(x * SS, y * SS) for x, y in pts]
    ys = [q[1] for q in p]
    for y in range(max(0, int(min(ys))), min(CH, int(max(ys)) + 1)):
        nodes = []
        n = len(p)
        for i in range(n):
            x0, y0 = p[i]
            x1, y1 = p[(i + 1) % n]
            if (y0 <= y < y1) or (y1 <= y < y0):
                nodes.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
        nodes.sort()
        base = y * CW * 3
        for i in range(0, len(nodes) - 1, 2):
            xa, xb = max(0, int(nodes[i])), min(CW, int(nodes[i + 1]) + 1)
            if a >= 1.0 and xb > xa:
                j = base + xa * 3
                px[j:j + (xb - xa) * 3] = bytes(col) * (xb - xa)
            else:
                for x in range(xa, xb):
                    blend(base + x * 3, col, a)


def stamp(cx, cy, r, col, a=1.0):
    ellipse(cx, cy, r, r, col, a)


def line(pts, width, col, a=1.0):
    r = width / 2.0
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        d = math.hypot(x1 - x0, y1 - y0)
        steps = max(1, int(d / max(1.0, r * 0.45)))
        for s in range(steps + 1):
            t = s / steps
            stamp(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r, col, a)


def bez(p0, p1, p2, p3, n=48):
    out = []
    for i in range(n + 1):
        t = i / n
        u = 1 - t
        out.append((
            u**3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t**3 * p3[0],
            u**3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t**3 * p3[1],
        ))
    return out


def arc(cx, cy, rx, ry, a0, a1, n=48):
    return [(cx + rx * math.cos(a0 + (a1 - a0) * i / n),
             cy + ry * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]


def outline(pts, width, col, a=1.0):
    line(pts + [pts[0]], width, col, a)


# palette
INK = (74, 44, 32)
CREAM = (252, 240, 214)
WALL_T = (250, 226, 188)
WALL_B = (238, 196, 152)
WOOD = (154, 96, 58)
WOOD_D = (116, 68, 40)
OWL = (146, 96, 62)
OWL_D = (110, 68, 42)
OWL_L = (186, 138, 96)
FACE = (250, 231, 196)
AMBER = (240, 164, 52)
APRON = (96, 140, 124)
APRON_D = (70, 110, 96)
TERRA = (196, 92, 62)
TERRA_D = (156, 66, 44)
COFFEE = (84, 46, 30)
FOAM = (255, 246, 226)
STEEL = (196, 204, 208)
STEEL_D = (140, 152, 158)
PEACH = (255, 205, 150)
SKY = (255, 224, 178)
SAGE = (150, 176, 140)
BLUSH = (242, 150, 128)
ZZZ = (122, 96, 150)


def heart_pts(cx, cy, w, h, rot, bend=0.0):
    """Hand-drawn crooked heart: swollen left lobe, tiny right lobe,
    point bent sideways. Unit-space bezier outline, then transformed."""
    segs = [
        ((0.0, -0.16), (-0.20, -0.64), (-0.44, -0.70), (-0.62, -0.56)),
        ((-0.62, -0.56), (-0.88, -0.42), (-0.96, -0.16), (-0.86, 0.08)),
        ((-0.86, 0.08), (-0.72, 0.38), (-0.28, 0.50), (0.24, 0.66)),
        ((0.24, 0.66), (0.46, 0.34), (0.62, 0.14), (0.60, -0.08)),
        ((0.60, -0.08), (0.58, -0.32), (0.44, -0.46), (0.28, -0.42)),
        ((0.28, -0.42), (0.12, -0.34), (0.04, -0.24), (0.0, -0.16)),
    ]
    pts = []
    for p0, p1, p2, p3 in segs:
        pts += bez(p0, p1, p2, p3, 20)[:-1]
    out = []
    cs, sn = math.cos(rot), math.sin(rot)
    for x, y in pts:
        x += bend * max(0.0, y) * 0.22             # point curls sideways
        px_, py_ = x * (w / 2), y * (h / 2)
        out.append((cx + px_ * cs - py_ * sn, cy + px_ * sn + py_ * cs))
    return out


def draw():
    # ---- wall gradient ----
    for y in range(H):
        t = y / H
        col = tuple(int(WALL_T[i] + (WALL_B[i] - WALL_T[i]) * t) for i in range(3))
        rect(0, y, W, y + 1, col)

    # ---- arched morning window (left) ----
    win = [(78, 540), (78, 250)] + arc(208, 250, 130, 150, math.pi, 2 * math.pi) + [(338, 540)]
    poly(win, SKY)
    ellipse(150, 215, 52, 52, (255, 190, 96))                 # sun
    ellipse(150, 215, 74, 74, (255, 214, 140), 0.45)
    poly(bez((78, 478), (150, 408), (230, 420), (300, 448)) +
         bez((300, 448), (322, 458), (334, 462), (338, 466)) + [(338, 540), (78, 540)], SAGE)
    poly(bez((78, 518), (160, 468), (260, 478), (338, 502)) + [(338, 540), (78, 540)],
         (122, 156, 112))
    for bx, by in [(250, 190), (292, 160)]:                   # tiny birds
        line(bez((bx - 16, by), (bx - 6, by - 9), (bx - 2, by - 2), (bx, by)), 4, INK, 0.75)
        line(bez((bx, by), (bx + 3, by - 3), (bx + 8, by - 9), (bx + 17, by)), 4, INK, 0.75)
    outline(win, 13, WOOD_D)
    line([(208, 104), (208, 540)], 9, WOOD_D)
    line([(80, 330), (336, 330)], 9, WOOD_D)
    rect(58, 536, 358, 562, WOOD)
    outline([(58, 536), (358, 536), (358, 562), (58, 562)], 6, WOOD_D)
    # plant on sill
    poly([(282, 536), (292, 492), (330, 492), (340, 536)], TERRA)
    for ang in (-0.9, -0.45, 0.0, 0.45, 0.9):
        ex, ey = 311 + 44 * math.sin(ang), 492 - 52 * math.cos(ang)
        line(bez((311, 494), (311 + 20 * math.sin(ang), 468), (ex, ey + 16), (ex, ey)), 7, (86, 138, 84))
        ellipse(ex, ey, 13, 8, (104, 160, 96), rot=ang)

    # ---- shelf with cups/jars (right, kept quiet) ----
    rect(716, 322, 978, 340, WOOD)
    outline([(716, 322), (978, 322), (978, 340), (716, 340)], 5, WOOD_D)
    for jx, jc in [(742, (214, 160, 110)), (812, (170, 196, 188)), (882, (222, 178, 140))]:
        rect(jx, 262, jx + 52, 322, jc)
        rect(jx - 3, 250, jx + 55, 264, WOOD_D)
        ellipse(jx + 26, 292, 13, 16, COFFEE, 0.55)
    line([(734, 340), (734, 370), (762, 340)], 7, WOOD_D)
    line([(960, 340), (960, 370), (932, 340)], 7, WOOD_D)

    # ---- hanging lamp ----
    line([(838, 0), (838, 92)], 6, INK)
    ellipse(838, 196, 120, 66, (255, 220, 150), 0.35)
    poly([(778, 158), (898, 158), (866, 96), (810, 96)], APRON_D)
    outline([(778, 158), (898, 158), (866, 96), (810, 96)], 6, INK)
    ellipse(838, 162, 34, 15, (255, 226, 150))
    ellipse(838, 158, 60, 10, (60, 88, 78))

    # ---- counter ----
    rect(0, 772, W, H, WOOD)
    rect(0, 772, W, 800, (178, 118, 74))
    line([(0, 772), (W, 772)], 8, WOOD_D)
    for gx in range(90, W, 150):
        line([(gx, 806), (gx - 14, H)], 5, WOOD_D, 0.5)
    line([(0, 884), (W, 884)], 5, WOOD_D, 0.45)

    # soft shadows on counter
    ellipse(408, 800, 215, 30, (90, 52, 30), 0.30)
    ellipse(792, 918, 205, 30, (90, 52, 30), 0.35)

    # ================= OWL =================
    # tail feathers peeking left
    for i, ang in enumerate((-0.5, -0.15, 0.2)):
        bx, by = 232, 700 + i * 26
        poly([(bx, by), (bx - 74, by + 34 + ang * 40), (bx - 8, by + 44)], OWL_D)
    # body
    ellipse(408, 566, 208, 258, OWL)
    ellipse(408, 566, 208, 258, OWL_L, 0.0)
    # ruffled cheek / side feathers (zigzag tufts)
    for side in (-1, 1):
        for i in range(5):
            cy = 392 + i * 52
            bx = 408 + side * (196 - abs(i - 2) * 10)
            poly([(bx, cy - 24), (bx + side * 30, cy + 4), (bx - side * 8, cy + 28)],
                 OWL_D if i % 2 else OWL)
    # ear tufts, one flopped
    poly([(286, 352), (238, 262), (330, 320)], OWL_D)
    poly([(530, 352), (580, 272), (490, 322)], OWL_D)
    line(bez((300, 262), (330, 214), (372, 210), (388, 244)), 11, OWL_D)   # stray curl
    ellipse(390, 248, 12, 12, OWL_D)
    # belly
    ellipse(408, 640, 138, 168, FACE)
    for row in range(4):                                        # belly scallops
        for k in range(-2, 3):
            cx, cy = 408 + k * 48, 560 + row * 52
            if abs(k) * 48 < 120 - row * 8:
                line(arc(cx, cy, 24, 17, 0.15 * math.pi, 0.85 * math.pi), 5, (216, 182, 140), 0.8)
    # face disc
    ellipse(408, 452, 158, 138, FACE)
    ellipse(332, 452, 84, 96, FACE)
    ellipse(484, 452, 84, 96, FACE)

    # eyes: left half-shut (droopy lid), right wide, both gazing at mug
    for ex, lid in [(332, 0.68), (484, 0.16)]:
        ellipse(ex, 448, 56, 62, (255, 252, 244))
        ellipse(ex, 448, 56, 62, AMBER, 0.0)
        ellipse(ex, 452, 47, 53, AMBER)
        ellipse(ex + 15, 472, 25, 28, (46, 28, 22))             # pupil down-right
        ellipse(ex + 23, 460, 9, 11, (255, 255, 255))
        ellipse(ex + 6, 484, 5, 6, (255, 255, 255), 0.85)
        # eyelid
        lid_y = 448 - 62 + 124 * lid
        lid_pts = arc(ex, 448, 58, 64, math.pi, 2 * math.pi) + [(ex + 58, lid_y)]
        # lid as clipped cap: polygon of arc + sagging lower edge
        sag = bez((ex + 58, lid_y - 14), (ex + 20, lid_y + 16), (ex - 24, lid_y + 16), (ex - 58, lid_y - 14))
        poly(arc(ex, 448, 58, 64, math.pi, 2 * math.pi) + sag, OWL)
        line(sag, 8, INK)
        for lx in (-34, 0, 34):                                 # lashes
            line([(ex + lx, lid_y + 8), (ex + lx * 1.12, lid_y + 24)], 6, INK)
        line(arc(ex, 448, 58, 64, 0, 2 * math.pi), 5, INK, 0.55)
    # under-eye bag on sleepy side, brows
    line(arc(332, 512, 40, 18, 0.1 * math.pi, 0.9 * math.pi), 6, (196, 150, 112))
    line(bez((282, 372), (318, 358), (352, 362), (382, 378)), 10, OWL_D)   # droopy brow
    line(bez((438, 352), (472, 336), (508, 338), (534, 356)), 10, OWL_D)   # raised brow
    # blush
    ellipse(272, 528, 34, 19, BLUSH, 0.55, rot=-0.25)
    ellipse(544, 528, 34, 19, BLUSH, 0.55, rot=0.25)
    # beak + concentrating tongue
    poly([(408, 492), (372, 516), (408, 548), (444, 516)], (244, 156, 60))
    outline([(408, 492), (372, 516), (408, 548), (444, 516)], 6, INK)
    line([(376, 518), (440, 518)], 5, (196, 110, 40))
    ellipse(446, 540, 17, 11, (244, 130, 140), rot=0.5)
    line(bez((434, 532), (448, 538), (456, 544), (460, 550)), 4, (206, 96, 110))

    # ---- apron ----
    apron = (bez((306, 566), (380, 552), (436, 552), (510, 566)) +
             bez((510, 566), (536, 640), (544, 730), (538, 798)) +
             bez((538, 798), (460, 814), (356, 814), (278, 798)) +
             bez((278, 798), (272, 720), (282, 636), (306, 566)))
    poly(apron, APRON)
    outline(apron, 7, INK)
    ellipse(330, 592, 11, 11, (246, 214, 150))                  # apron buttons
    ellipse(486, 592, 11, 11, (246, 214, 150))
    line(bez((306, 566), (380, 592), (436, 592), (510, 566)), 7, APRON_D)
    rect(280, 700, 536, 726, APRON_D)                           # waistband
    for sx in range(306, 512, 26):                              # stitching
        line([(sx, 586), (sx + 13, 586)], 4, (214, 232, 220), 0.85)
    # pocket with crooked heart patch + spoon
    pocket = [(352, 736), (464, 736), (456, 800), (360, 800)]
    poly(pocket, (120, 164, 146))
    outline(pocket, 6, INK)
    poly(heart_pts(408, 766, 56, 52, -0.32, bend=0.8), (246, 214, 150))
    line([(472, 742), (492, 700)], 9, STEEL_D)
    ellipse(496, 692, 13, 17, STEEL, rot=0.45)
    ellipse(496, 692, 13, 17, STEEL_D, 0.0)
    # waist bow at left
    poly([(276, 712), (216, 682), (222, 736)], APRON_D)
    poly([(276, 712), (224, 748), (262, 762)], APRON_D)
    ellipse(278, 714, 15, 15, APRON_D)
    # name tag
    rect(462, 606, 522, 638, CREAM)
    outline([(462, 606), (522, 606), (522, 638), (462, 638)], 5, INK)
    poly(heart_pts(492, 622, 26, 24, 0.25, bend=0.6), TERRA)

    # left wing resting sleepily on counter, holding a towel
    wing_l = bez((268, 612), (210, 640), (188, 706), (204, 772)) + \
        bez((204, 772), (226, 806), (272, 802), (292, 752)) + \
        bez((292, 752), (300, 690), (292, 636), (268, 612))
    poly(wing_l, OWL_D)
    outline(wing_l, 6, INK)
    for i in range(3):
        line(bez((228 + i * 22, 700), (222 + i * 22, 748), (232 + i * 20, 778),
                 (246 + i * 18, 790)), 5, OWL, 0.8)
    towel = [(178, 794), (254, 794), (248, 888), (184, 888)]
    poly(towel, (246, 238, 222))
    outline(towel, 5, INK)
    line([(182, 856), (250, 856)], 7, TERRA, 0.85)
    line([(183, 872), (249, 872)], 5, TERRA, 0.6)

    # ================= PITCHER + POURING WING =================
    # wing reaching right, feather fingers on pitcher handle
    wing_r = bez((540, 606), (612, 560), (648, 520), (668, 486)) + \
        bez((668, 486), (700, 512), (694, 560), (648, 596)) + \
        bez((648, 596), (606, 632), (566, 630), (540, 606))
    poly(wing_r, OWL_D)
    outline(wing_r, 6, INK)
    for i in range(3):
        line(bez((586 + i * 26, 588 - i * 22), (622 + i * 22, 560 - i * 20),
                 (646 + i * 14, 532 - i * 16), (656 + i * 8, 508 - i * 12)), 5, OWL, 0.85)
    # pitcher (tilted, spout down-right toward mug)
    pitcher = [(648, 452), (736, 420), (772, 452), (748, 566), (672, 582), (640, 520)]
    poly(pitcher, STEEL)
    poly([(648, 452), (700, 436), (690, 580), (672, 582), (640, 520)], (222, 230, 234))
    outline(pitcher, 7, INK)
    ellipse(692, 438, 52, 17, (250, 248, 240), rot=-0.32)       # milk surface
    ellipse(692, 438, 52, 17, STEEL_D, 0.0)
    line(arc(692, 438, 54, 18, 0, 2 * math.pi), 6, STEEL_D)
    poly([(736, 420), (792, 446), (766, 478), (740, 462)], STEEL)   # spout
    outline([(736, 420), (792, 446), (766, 478), (740, 462)], 6, INK)
    line(bez((648, 470), (606, 492), (604, 548), (656, 566)), 13, STEEL_D)  # handle
    line(bez((648, 470), (606, 492), (604, 548), (656, 566)), 6, INK, 0.6)
    # feather fingers gripping handle
    for i in range(3):
        ellipse(626 + i * 8, 500 + i * 26, 20, 13, OWL_D, rot=0.5)
        line(arc(626 + i * 8, 500 + i * 26, 20, 13, 0, 2 * math.pi), 4, INK, 0.7)
    ellipse(778, 462, 15, 11, FOAM)                             # foam blob at spout

    # milk stream: bright arc from spout into the mug
    stream = bez((782, 470), (812, 548), (806, 626), (788, 696))
    line(stream, 15, (255, 252, 242))
    line(stream, 6, (255, 255, 255))
    ellipse(788, 700, 26, 10, FOAM, 0.9)
    for dx, dy, r in [(-38, -16, 6), (34, -22, 5), (48, 2, 4), (-52, 4, 4)]:
        ellipse(788 + dx, 700 + dy, r, r, FOAM, 0.95)          # splashes

    # ================= MUG (foreground) =================
    # handle first (behind body edge)
    line(bez((928, 742), (996, 756), (996, 848), (916, 866)), 30, TERRA_D)
    line(bez((928, 742), (996, 756), (996, 848), (916, 866)), 17, TERRA)
    body = bez((620, 700), (622, 806), (650, 892), (700, 908)) + \
        bez((700, 908), (760, 922), (840, 922), (892, 904)) + \
        bez((892, 904), (938, 884), (952, 800), (950, 700)) + [(620, 700)]
    poly(body, TERRA)
    poly([(620, 700), (668, 700), (676, 906), (700, 908), (650, 892), (622, 806)],
         (222, 130, 96), 0.85)                                  # glaze highlight
    outline(body, 8, INK)
    # crooked heart decal on mug body, echoing the gag
    poly(heart_pts(786, 818, 92, 86, 0.30, bend=-0.9), (250, 226, 196))
    # coffee surface
    ellipse(785, 700, 166, 50, COFFEE)
    ellipse(785, 700, 166, 50, (110, 64, 40), 0.0)
    line(arc(785, 700, 166, 50, 0, 2 * math.pi), 7, INK)
    ellipse(716, 686, 58, 15, (128, 82, 54), 0.8, rot=-0.12)    # crema sheen
    # THE crooked heart: big, rotated, lopsided, point bent, in perspective
    hp = heart_pts(0, 0, 204, 196, -0.16, bend=0.9)
    hp = [(785 + x, 700 + y * 0.50) for x, y in hp]
    poly(hp, (232, 204, 168))                                   # foam shadow edge
    hp2 = [(x - 3, y - 4) for x, y in hp]
    poly(hp2, FOAM)
    # failed tiny blob + foam dots around it
    poly([(x, y) for x, y in
          [(896 + a, 678 + b * 0.42) for a, b in
           [(p[0], p[1]) for p in heart_pts(0, 0, 44, 42, 0.7, bend=1.4)]]], FOAM, 0.95)
    for dx, dy, r in [(-118, 18, 7), (-96, 30, 5), (104, 26, 6), (66, -34, 5), (-60, -36, 4)]:
        ellipse(785 + dx, 702 + dy, r, r * 0.55, FOAM, 0.9)

    # steam curls, kept clear of the milk stream so they never read as pours
    for sx, ph, sh in [(918, 1.4, 104)]:
        pts = [(sx + 16 * math.sin(ph + t * 4.6), 656 - t * sh) for t in
               [i / 40 for i in range(41)]]
        line(pts, 8, (236, 224, 210), 0.5)

    # ---- Zzz drifting up-left from the sleepy eye ----
    def zed(cx, cy, s, col):
        line([(cx - s, cy - s), (cx + s, cy - s), (cx - s, cy + s), (cx + s, cy + s)],
             max(5, s * 0.34), col, 0.92)
    zed(196, 300, 17, ZZZ)
    zed(150, 238, 24, ZZZ)
    zed(96, 162, 33, ZZZ)

    # ---- small alarm clock on counter (morning!) ----
    ellipse(128, 716, 52, 52, CREAM)
    line(arc(128, 716, 52, 52, 0, 2 * math.pi), 9, TERRA_D)
    ellipse(92, 668, 15, 15, TERRA)
    ellipse(164, 668, 15, 15, TERRA)
    line([(128, 716), (128, 682)], 7, INK)
    line([(128, 716), (152, 728)], 7, INK)
    ellipse(128, 716, 7, 7, INK)
    line([(102, 762), (92, 786)], 8, INK)
    line([(154, 762), (164, 786)], 8, INK)

    # coffee beans scattered near mug
    for bx, by, rot in [(596, 912, 0.4), (640, 934, -0.5), (916, 934, 0.9), (560, 884, 1.2)]:
        ellipse(bx, by, 15, 11, (96, 56, 36), rot=rot)
        line([(bx - 11 * math.cos(rot), by - 11 * math.sin(rot)),
              (bx + 11 * math.cos(rot), by + 11 * math.sin(rot))], 4, (60, 34, 22))

    # warm light wash from window + vignette corners
    poly([(340, 120), (760, 300), (700, 760), (340, 560)], (255, 226, 170), 0.10)
    for cx, cy in [(0, 0), (W, 0), (0, H), (W, H)]:
        ellipse(cx, cy, 340, 340, (120, 70, 40), 0.10)

    # paper grain
    rnd = random.Random(20261217)
    for _ in range(26000):
        x, y = rnd.randrange(CW), rnd.randrange(CH)
        i = (y * CW + x) * 3
        d = rnd.choice((-7, -4, 4, 7))
        for k in range(3):
            px[i + k] = max(0, min(255, px[i + k] + d))


def downsample():
    out = bytearray(W * H * 3)
    for y in range(H):
        for x in range(W):
            i = (y * H + x) * 3
            for k in range(3):
                s = 0
                for dy in range(SS):
                    base = ((y * SS + dy) * CW + x * SS) * 3 + k
                    for dx in range(SS):
                        s += px[base + dx * 3]
                out[i + k] = s // (SS * SS)
    return bytes(out)


def write_png(path, rgb):
    raw = b"".join(b"\x00" + rgb[y * W * 3:(y + 1) * W * 3] for y in range(H))

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    draw()
    rgb = downsample()
    out = "/output/entry.png" if os.path.isdir("/output") else "entry.png"
    size = write_png(out, rgb)
    print(f"wrote {out}: {W}x{H}, {size} bytes")


if __name__ == "__main__":
    main()
