#!/usr/bin/env python3
"""Sleepy owl barista pouring a crooked-heart latte. Stdlib-only PNG renderer."""
import math, os, struct, zlib

S = 2                 # supersampling factor
W = H = 1024
SW, SH = W * S, H * S
buf = bytearray(SW * SH * 3)

def C(hexstr):
    h = hexstr.lstrip('#')
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))

def blend_span(y, x0, x1, col, alpha=255):
    if y < 0 or y >= SH:
        return
    x0 = max(0, x0); x1 = min(SW - 1, x1)
    if x1 < x0:
        return
    i = (y * SW + x0) * 3
    n = x1 - x0 + 1
    if alpha >= 255:
        buf[i:i + n * 3] = bytes(col) * n
    else:
        a = alpha / 255.0; ia = 1.0 - a
        r, g, b = col
        for k in range(i, i + n * 3, 3):
            buf[k] = int(buf[k] * ia + r * a)
            buf[k + 1] = int(buf[k + 1] * ia + g * a)
            buf[k + 2] = int(buf[k + 2] * ia + b * a)

def rect(x, y, w, h, col, alpha=255):
    for yy in range(int(y * S), int((y + h) * S)):
        blend_span(yy, int(x * S), int((x + w) * S) - 1, col, alpha)

def ellipse(cx, cy, rx, ry, col, alpha=255):
    y0, y1 = int((cy - ry) * S), int((cy + ry) * S)
    for yy in range(y0, y1 + 1):
        t = ((yy / S) - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(max(0.0, 1 - t * t))
        blend_span(yy, int((cx - dx) * S), int((cx + dx) * S), col, alpha)

def circle(cx, cy, r, col, alpha=255):
    ellipse(cx, cy, r, r, col, alpha)

def poly(pts, col, alpha=255):
    ys = [p[1] for p in pts]
    y0, y1 = int(min(ys) * S), int(max(ys) * S)
    n = len(pts)
    for yy in range(y0, y1 + 1):
        y = yy / S
        xs = []
        for i in range(n):
            x1, y1p = pts[i]; x2, y2p = pts[(i + 1) % n]
            if (y1p <= y < y2p) or (y2p <= y < y1p):
                xs.append(x1 + (y - y1p) * (x2 - x1) / (y2p - y1p))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            blend_span(yy, int(xs[i] * S), int(xs[i + 1] * S), col, alpha)

def rrect(x, y, w, h, r, col, alpha=255):
    rect(x + r, y, w - 2 * r, h, col, alpha)
    rect(x, y + r, w, h - 2 * r, col, alpha)
    for cx, cy in ((x + r, y + r), (x + w - r, y + r), (x + r, y + h - r), (x + w - r, y + h - r)):
        circle(cx, cy, r, col, alpha)

def line(x1, y1, x2, y2, w, col, alpha=255):
    d = max(1, int(math.hypot(x2 - x1, y2 - y1) * 2))
    for i in range(d + 1):
        t = i / d
        circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, w / 2, col, alpha)

def polyline(pts, w, col, alpha=255):
    for a, b in zip(pts, pts[1:]):
        line(a[0], a[1], b[0], b[1], w, col, alpha)

def bez(p0, p1, p2, p3, n=40):
    out = []
    for i in range(n + 1):
        t = i / n; u = 1 - t
        out.append((u**3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t**3 * p3[0],
                    u**3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t**3 * p3[1]))
    return out

def ring(cx, cy, rx, ry, w, col, a0=0, a1=360, alpha=255):
    steps = max(24, int(abs(a1 - a0) * 1.5))
    prev = None
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps)
        p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
        if prev:
            line(prev[0], prev[1], p[0], p[1], w, col, alpha)
        prev = p

# ---------- palette ----------
CREAM = C('#f7e3c2'); WALL1 = C('#f9e7c8'); WALL2 = C('#eecfa3')
WOOD = C('#8a5a36'); WOOD_D = C('#6b4226'); WOOD_L = C('#a87448')
BROWN = C('#7a4f30'); BROWN_D = C('#5d3a22'); BROWN_L = C('#9c6b42')
FACE = C('#f3ddba'); BELLY = C('#f8ecd2')
TEAL = C('#2e7d74'); TEAL_D = C('#22635c'); TEAL_L = C('#45a294')
INK = C('#38251a'); WHITE = C('#fffaf0'); MILK = C('#fff6e6')
COFFEE = C('#6b3d22'); COFFEE_L = C('#8a5732')
ORANGE = C('#e8893a'); PINK = C('#f2a08c'); GOLD = C('#f4b942')
RED = C('#c8553d'); SKY = C('#bfe3ea'); SUN = C('#ffd66e')

def draw():
    # wall gradient
    for y in range(0, H, 4):
        t = y / H
        col = tuple(int(WALL1[i] + (WALL2[i] - WALL1[i]) * t) for i in range(3))
        rect(0, y, W, 4, col)
    # subtle wall dots
    for gx in range(40, W, 86):
        for gy in range(36, 720, 86):
            circle(gx + (gy // 86 % 2) * 30, gy, 4, C('#e5c491'), 110)

    # ---- arched window, left ----
    rrect(52, 84, 300, 430, 140, WOOD_D)
    rrect(70, 102, 264, 394, 124, SKY)
    circle(150, 205, 52, SUN)
    circle(150, 205, 74, SUN, 60)
    ellipse(255, 190, 62, 24, WHITE, 220); ellipse(292, 176, 42, 20, WHITE, 220)
    poly([(70, 420), (180, 330), (280, 410), (334, 380), (334, 496), (70, 496)], C('#9fc98f'))
    poly([(70, 460), (200, 390), (334, 455), (334, 496), (70, 496)], C('#7db374'))
    rect(192, 102, 16, 394, WOOD_D); rect(70, 286, 264, 14, WOOD_D)
    # curtains
    poly([(52, 84), (128, 84), (104, 330), (66, 470), (52, 470)], RED)
    poly([(352, 84), (286, 84), (306, 330), (340, 470), (352, 470)], RED)
    for x in (78, 98):
        line(x, 110, x - 12, 430, 7, C('#a8432f'))
    for x in (318, 334):
        line(x, 110, x + 8, 430, 7, C('#a8432f'))
    rect(36, 70, 332, 18, WOOD_D)
    circle(36, 79, 15, GOLD); circle(368, 79, 15, GOLD)
    # morning light shaft
    poly([(120, 300), (340, 470), (620, 820), (300, 860)], SUN, 42)

    # ---- shelf with cups/jars, right ----
    rect(724, 196, 268, 16, WOOD); rect(724, 196, 268, 5, WOOD_L)
    for i, col in enumerate((TEAL, RED, GOLD)):
        x = 748 + i * 78
        rrect(x, 146, 52, 50, 8, col)
        ring(x + 56, 170, 13, 15, 7, col, -80, 80)
        rect(x + 6, 146, 40, 9, WHITE, 160)
    rect(724, 356, 268, 16, WOOD); rect(724, 356, 268, 5, WOOD_L)
    for i, col in enumerate((C('#d9a05b'), C('#7a4f30'), C('#b5654d'))):
        x = 744 + i * 82
        rrect(x, 282, 58, 74, 10, C('#f2e2c4'))
        rrect(x + 6, 306, 46, 44, 8, col)
        rect(x + 4, 274, 50, 14, WOOD_D)
    # hanging plant
    line(928, 0, 928, 92, 5, WOOD_D)
    poly([(886, 92), (970, 92), (950, 150), (906, 150)], RED)
    for dx, dy in ((-38, -14), (-14, -30), (12, -32), (36, -16), (0, -44)):
        ellipse(928 + dx, 92 + dy, 26, 13, C('#5e9c5a'))

    # ---- hanging lamps ----
    for lx in (478,):
        line(lx, 0, lx, 74, 6, INK)
        poly([(lx - 58, 132), (lx + 58, 132), (lx + 26, 74), (lx - 26, 74)], TEAL_D)
        ellipse(lx, 136, 58, 12, GOLD)
        circle(lx, 146, 17, SUN)
        circle(lx, 146, 46, SUN, 52)

    # small framed menu board on the wall (abstract lines, no text)
    rrect(618, 92, 92, 118, 8, WOOD_D)
    rrect(628, 102, 72, 98, 5, C('#fdf3dc'))
    circle(655, 126, 11, RED); circle(673, 126, 11, RED)
    poly([(645, 130), (683, 130), (664, 152)], RED)
    for i, wln in enumerate((46, 34, 42)):
        line(664 - wln // 2, 164 + i * 15, 664 + wln // 2, 164 + i * 15, 6, C('#c9a876'))

    # ================= OWL =================
    ox, oy = 408, 470   # body centre
    # tail feathers peeking left
    for a in (-28, 0, 28):
        poly([(ox - 150, oy + 190), (ox - 238, oy + 250 + a), (ox - 128, oy + 268)], BROWN_D)
    # feet on a stool hint (behind counter mostly hidden)
    # body
    ellipse(ox, oy + 60, 196, 248, BROWN)
    ellipse(ox, oy + 60, 196, 248, BROWN)  # solid base
    # side wing (left, droopy sleepy)
    wing = bez((ox - 168, oy - 30), (ox - 248, oy + 90), (ox - 226, oy + 230), (ox - 140, oy + 262), 30)
    wing += bez((ox - 140, oy + 262), (ox - 120, oy + 150), (ox - 120, oy + 40), (ox - 128, oy - 60), 30)
    poly(wing, BROWN_D)
    for i in range(3):
        polyline(bez((ox - 196 + i * 22, oy + 60 + i * 8), (ox - 210 + i * 22, oy + 150),
                     (ox - 196 + i * 22, oy + 210), (ox - 168 + i * 20, oy + 238), 20), 6, BROWN_L, 170)
    # belly
    ellipse(ox, oy + 150, 128, 150, BELLY)
    # head
    ellipse(ox, oy - 150, 188, 168, BROWN)
    # ruffled ear tufts + stray head feathers
    tufts = [(-168, -210, -200, -300, -96, -282), (-110, -282, -114, -344, -28, -312),
             (-34, -312, 0, -360, 66, -306), (58, -300, 112, -342, 140, -272),
             (128, -258, 190, -304, 176, -196)]
    for x1, y1, x2, y2, x3, y3 in tufts:
        poly([(ox + x1, oy + y1), (ox + x2, oy + y2), (ox + x3, oy + y3)], BROWN_D)
        line(ox + (x1 + x3) // 2, oy + (y1 + y3) // 2 + 16, ox + x2, oy + y2 + 14, 6, BROWN_L, 150)
    # cheek ruffles: soft overlapping feather scallops
    for side in (-1, 1):
        for i in range(3):
            ellipse(ox + side * 176, oy - 128 + i * 54, 32, 25, BROWN)
            ring(ox + side * 176, oy - 128 + i * 54, 30, 23, 5, BROWN_L,
                 20 if side > 0 else 110, 150 if side > 0 else 250)
    # face disc (two lobes)
    ellipse(ox - 72, oy - 158, 86, 96, FACE)
    ellipse(ox + 72, oy - 158, 86, 96, FACE)
    ellipse(ox, oy - 96, 96, 74, FACE)
    # brow feathers, droopy
    polyline(bez((ox - 138, oy - 238), (ox - 92, oy - 262), (ox - 48, oy - 256), (ox - 22, oy - 232), 20), 13, BROWN_D)
    polyline(bez((ox + 138, oy - 230), (ox + 94, oy - 250), (ox + 50, oy - 242), (ox + 24, oy - 224), 20), 13, BROWN_D)
    # LEFT eye: wide, trying hard
    circle(ox - 74, oy - 168, 46, WHITE)
    circle(ox - 66, oy - 162, 27, INK)
    circle(ox - 76, oy - 174, 10, WHITE)
    circle(ox - 54, oy - 148, 5, WHITE)
    ring(ox - 74, oy - 168, 47, 47, 6, BROWN_D)
    # RIGHT eye: half-shut, lid drooping with lashes
    circle(ox + 74, oy - 168, 46, FACE)
    # heavy lid covering top 60%
    lid = [(ox + 74 + 48 * math.cos(math.radians(a)), oy - 168 + 48 * math.sin(math.radians(a)))
           for a in range(180, 361, 6)]
    lid += [(ox + 118, oy - 150), (ox + 74, oy - 140), (ox + 30, oy - 150)]
    poly(lid, C('#e3bd8a'))
    # crease lines on the heavy lid
    polyline(bez((ox + 40, oy - 196), (ox + 66, oy - 182), (ox + 88, oy - 182), (ox + 108, oy - 196), 16), 5, C('#c69a63'))
    # pupil peeking out under the lid
    ellipse(ox + 82, oy - 138, 24, 14, INK)
    circle(ox + 74, oy - 142, 5, WHITE)
    polyline(bez((ox + 30, oy - 152), (ox + 62, oy - 136), (ox + 92, oy - 136), (ox + 118, oy - 152), 20), 9, BROWN_D)
    for dx in (-28, 0, 28):
        line(ox + 74 + dx, oy - 142, ox + 74 + dx * 1.2, oy - 130, 6, BROWN_D)
    ring(ox + 74, oy - 168, 47, 47, 6, BROWN_D, 0, 180)
    # beak: small, slightly open with effort
    poly([(ox - 26, oy - 104), (ox + 26, oy - 104), (ox + 4, oy - 62)], ORANGE)
    poly([(ox - 14, oy - 82), (ox + 16, oy - 82), (ox + 2, oy - 62)], C('#c96a28'))
    # blush
    ellipse(ox - 132, oy - 104, 30, 17, PINK, 190)
    ellipse(ox + 134, oy - 104, 30, 17, PINK, 190)
    # sleepy Zzz floating up-right of head
    def zed(cx, cy, s, col):
        polyline([(cx - s, cy - s), (cx + s, cy - s), (cx - s, cy + s), (cx + s, cy + s)], max(5, s // 3), col)
    zed(ox + 252, oy - 196, 15, TEAL)
    zed(ox + 292, oy - 244, 19, TEAL_L)

    # ---- apron ----
    apron = bez((ox - 104, oy + 2), (ox - 128, oy + 120), (ox - 142, oy + 220), (ox - 146, oy + 300), 20)
    apron += [(ox + 146, oy + 300)]
    apron += bez((ox + 146, oy + 300), (ox + 142, oy + 220), (ox + 128, oy + 120), (ox + 104, oy + 2), 20)
    apron += bez((ox + 104, oy + 2), (ox + 40, oy - 16), (ox - 40, oy - 16), (ox - 104, oy + 2), 16)
    poly(apron, TEAL)
    bib = bez((ox - 104, oy + 2), (ox - 112, oy + 30), (ox - 116, oy + 48), (ox - 118, oy + 58), 10)
    bib += [(ox + 118, oy + 58)]
    bib += bez((ox + 118, oy + 58), (ox + 116, oy + 48), (ox + 112, oy + 30), (ox + 104, oy + 2), 10)
    bib += bez((ox + 104, oy + 2), (ox + 40, oy - 16), (ox - 40, oy - 16), (ox - 104, oy + 2), 16)
    poly(bib, TEAL_L)
    # neck strap + bow
    polyline(bez((ox - 104, oy + 10), (ox - 88, oy - 66), (ox + 88, oy - 66), (ox + 104, oy + 10), 24), 13, TEAL_D)
    poly([(ox, oy - 38), (ox - 40, oy - 62), (ox - 42, oy - 14)], RED)
    poly([(ox, oy - 38), (ox + 40, oy - 62), (ox + 42, oy - 14)], RED)
    circle(ox, oy - 38, 13, C('#a8432f'))
    # waist tie
    rect(ox - 132, oy + 128, 264, 20, TEAL_D)
    # pocket with a spoon + heart stitch
    rrect(ox - 58, oy + 186, 116, 92, 14, C('#f3ddba'))
    rrect(ox - 58, oy + 186, 116, 26, 12, C('#e8cfa3'))
    line(ox + 34, oy + 196, ox + 52, oy + 150, 9, C('#c9ccd4'))
    ellipse(ox + 56, oy + 140, 13, 18, C('#dde1e8'))
    # tiny stitched heart on pocket (neat one, for contrast)
    hx, hy = ox - 22, oy + 238
    circle(hx - 13, hy - 8, 15, RED); circle(hx + 13, hy - 8, 15, RED)
    poly([(hx - 27, hy - 2), (hx + 27, hy - 2), (hx, hy + 34)], RED)
    # apron stitch dashes
    for i in range(9):
        x = ox - 128 + i * 32
        line(x, oy + 282, x + 16, oy + 282, 5, WHITE, 200)

    # ---- right wing reaching out holding pitcher (drawn over apron) ----
    arm = bez((ox + 96, oy + 44), (ox + 176, oy + 52), (ox + 224, oy + 76), (ox + 244, oy + 108), 20)
    arm += bez((ox + 244, oy + 108), (ox + 206, oy + 140), (ox + 140, oy + 146), (ox + 100, oy + 128), 20)
    arm += bez((ox + 100, oy + 128), (ox + 88, oy + 92), (ox + 88, oy + 64), (ox + 96, oy + 44), 12)
    poly(arm, BROWN_D)
    for i in range(3):
        polyline(bez((ox + 128 + i * 10, oy + 76 + i * 18), (ox + 180, oy + 84 + i * 16),
                     (ox + 216, oy + 98 + i * 12), (ox + 236, oy + 110 + i * 6), 14), 6, BROWN_L, 170)

    # ================= COUNTER =================
    rect(0, 806, W, 218, WOOD)
    rect(0, 782, W, 34, WOOD_L)
    rect(0, 782, W, 8, C('#c08d58'))
    for x in range(30, W, 128):
        rect(x, 840, 104, 150, WOOD_D, 90)
        rrect(x + 10, 852, 84, 126, 8, WOOD, 160)
    # counter props left: croissant plate + beans jar
    ellipse(128, 786, 104, 20, WHITE); ellipse(128, 782, 104, 20, C('#e8ddc8'))
    for dx, r in ((-46, 30), (-14, 38), (20, 38), (50, 28)):
        circle(128 + dx, 758, r, C('#d99a4e'))
        ring(128 + dx, 758, r - 8, r - 8, 6, C('#b87a34'), 200, 340)
    rrect(896, 668, 92, 116, 12, C('#f2e2c4'))
    rrect(904, 706, 76, 70, 10, C('#5d3a22'))
    for dx, dy in ((20, 24), (48, 18), (34, 46), (58, 48), (18, 58)):
        ellipse(904 + dx, 706 + dy, 11, 8, C('#8a5a36'))
    rect(902, 656, 80, 18, WOOD_D)

    # ================= MUG (foreground, big) =================
    mx, my = 712, 742        # mug top centre
    # saucer
    ellipse(mx, 958, 228, 34, TEAL_D)
    ellipse(mx, 948, 228, 34, TEAL)
    ellipse(mx, 946, 168, 24, TEAL_L)
    # handle behind body right
    ring(mx + 196, 852, 62, 74, 34, RED, -95, 95)
    ring(mx + 196, 852, 62, 74, 12, C('#e07a5f'), -95, 95)
    # body
    body = bez((mx - 188, my), (mx - 184, my + 150), (mx - 140, my + 206), (mx - 84, my + 212), 24)
    body += [(mx + 84, my + 212)]
    body += bez((mx + 84, my + 212), (mx + 140, my + 206), (mx + 184, my + 150), (mx + 188, my), 24)
    poly(body, RED)
    # mug shading + stripe
    poly(bez((mx - 188, my), (mx - 184, my + 150), (mx - 140, my + 206), (mx - 84, my + 212), 24) +
         [(mx - 40, my + 212)] + bez((mx - 96, my + 190), (mx - 128, my + 120), (mx - 132, my + 50), (mx - 130, my), 24),
         C('#e07a5f'), 200)
    ring(mx, my + 96, 182, 40, 16, C('#f3ddba'), 12, 168)
    # little cream dots on mug
    for dx, dy in ((-110, 150), (-40, 172), (36, 172), (108, 148)):
        circle(mx + dx, my + dy, 11, C('#f3ddba'))
    # coffee surface
    ellipse(mx, my, 190, 66, C('#f3ddba'))          # rim
    ellipse(mx, my, 174, 58, COFFEE)
    ellipse(mx, my - 5, 174, 55, COFFEE_L, 80)
    # ---- CROOKED heart latte art ----
    # Parametric heart, warped: fat left lobe, shrunken droopy right lobe,
    # tip bent sideways. Squashed to lie on the coffee surface.
    hx, hy = mx - 16, my - 12
    heart = []
    for i in range(90):
        t = 2 * math.pi * i / 90
        pxh = 16 * math.sin(t) ** 3
        pyh = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        if pxh < 0:
            pxh *= 1.18                      # left side swells
        else:
            pxh *= 0.72                      # right side shrinks
            pyh -= 2.2                       # ...and droops lower
        bend = max(0.0, (-pyh - 4) / 13.0)   # near the tip, bend right
        heart.append((hx + pxh * 8.0 + bend * bend * 44, hy - pyh * 3.35))
    poly(heart, MILK)
    # stray milk blobs that escaped the heart
    circle(hx + 128, hy + 26, 13, MILK)
    circle(hx - 140, hy + 18, 9, MILK)
    ellipse(hx - 62, hy - 26, 30, 9, WHITE)          # foam highlight on fat lobe
    # one soft steam curl, left of the pour
    pts = [(mx - 128 + 15 * math.sin(i / 7.0), my - 70 - i * 4.2) for i in range(32)]
    polyline(pts, 9, WHITE, 140)

    # ================= PITCHER + POUR =================
    # tilted steel pitcher above mug, spout pointing down-right
    px, py = 646, 560
    # handle
    ring(px - 66, py + 6, 40, 52, 20, C('#9aa3ae'), 95, 275)
    # body (trapezoid, tilted feel via asymmetric top)
    jug = [(px - 78, py - 66), (px + 66, py - 34), (px + 84, py + 66),
           (px + 40, py + 104), (px - 52, py + 104), (px - 88, py + 52)]
    poly(jug, C('#c9ccd4'))
    poly([(px - 78, py - 66), (px - 30, py - 56), (px - 22, py + 104), (px - 52, py + 104), (px - 88, py + 52)],
         C('#e6eaf0'))
    poly([(px + 30, py - 42), (px + 66, py - 34), (px + 84, py + 66), (px + 40, py + 104), (px + 18, py + 104)],
         C('#a7aeb9'))
    # milk surface inside tilted top
    ellipse(px - 6, py - 50, 70, 17, C('#8f97a3'))
    ellipse(px - 8, py - 51, 62, 13, MILK)
    # spout lip, reaching toward the mug
    poly([(px + 48, py - 42), (px + 112, py - 2), (px + 62, py + 10)], C('#dde1e8'))
    line(px + 56, py - 34, px + 104, py - 4, 6, C('#a7aeb9'))
    # wing-tip feathers gripping handle
    for i in range(3):
        fy = py - 30 + i * 36
        poly([(px - 118, fy - 13), (px - 52, fy - 4), (px - 46, fy + 8), (px - 112, fy + 16)], BROWN_D)
        line(px - 108, fy + 2, px - 60, fy + 4, 5, BROWN_L, 160)
    # milk stream: wobbly thin line from spout to heart, with droplets
    sx, sy = px + 108, py + 2
    tx, ty = hx + 34, hy - 14
    stream = [(sx + (tx - sx) * i / 30 + 5 * math.sin(i / 4.5), sy + (ty - sy) * i / 30) for i in range(31)]
    polyline(stream, 13, MILK)
    polyline(stream, 6, WHITE)
    for dx, dy, r in ((-26, 46, 8), (30, 78, 7), (-18, 112, 6)):
        circle(sx + dx, sy + dy, r, MILK)
    # splash ripples where stream lands
    ring(tx, ty + 6, 30, 10, 6, MILK, 0, 360, 220)
    ring(tx, ty + 6, 52, 16, 5, MILK, 0, 360, 140)

    # soft vignette corners
    for cx, cy in ((0, 0), (W, 0), (0, H), (W, H)):
        for r in range(340, 60, -40):
            circle(cx, cy, r, C('#7a4a26'), 14)

def write_png(path):
    raw = bytearray()
    # downsample 2x2
    for y in range(H):
        raw.append(0)
        r0 = (2 * y) * SW * 3
        r1 = (2 * y + 1) * SW * 3
        for x in range(W):
            i0 = r0 + 6 * x; i1 = r1 + 6 * x
            raw.append((buf[i0] + buf[i0 + 3] + buf[i1] + buf[i1 + 3]) >> 2)
            raw.append((buf[i0 + 1] + buf[i0 + 4] + buf[i1 + 1] + buf[i1 + 4]) >> 2)
            raw.append((buf[i0 + 2] + buf[i0 + 5] + buf[i1 + 2] + buf[i1 + 5]) >> 2)
    def chunk(tag, data):
        c = struct.pack('>I', len(data)) + tag + data
        return c + struct.pack('>I', zlib.crc32(tag + data) & 0xffffffff)
    png = b'\x89PNG\r\n\x1a\n'
    png += chunk(b'IHDR', struct.pack('>IIBBBBB', W, H, 8, 2, 0, 0, 0))
    png += chunk(b'IDAT', zlib.compress(bytes(raw), 9))
    png += chunk(b'IEND', b'')
    d = os.path.dirname(path)
    if d:
        os.makedirs(d, exist_ok=True)
    with open(path, 'wb') as f:
        f.write(png)
    try:
        os.chmod(path, 0o644)
    except OSError:
        pass

def main():
    draw()
    write_png(os.environ.get('OUTPUT_PATH', '/output/entry.png'))

if __name__ == '__main__':
    main()
