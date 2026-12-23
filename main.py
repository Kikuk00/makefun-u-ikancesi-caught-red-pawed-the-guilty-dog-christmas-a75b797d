#!/usr/bin/env python3
"""Caught red-pawed: a guilty dog on the ruined Christmas dinner table.
Hand-authored vector-style scene, rasterised with the standard library only
at 2x supersampling, then box-downsampled to exactly 1024x1024 PNG."""
import math, os, random, struct, zlib

S = 2                      # supersample factor
W = H = 1024 * S
buf = bytearray(W * H * 3)
rng = random.Random(1225)

def C(h):
    return (int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16))

def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))

def put(x, y, col):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        buf[i:i+3] = bytes(col)

def blend(x, y, col, a):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        for k in range(3):
            buf[i+k] = int(buf[i+k] * (1 - a) + col[k] * a)

def rect(x0, y0, x1, y1, col):
    x0, y0, x1, y1 = int(x0*S), int(y0*S), int(x1*S), int(y1*S)
    row = bytes(col) * max(0, x1 - x0)
    for y in range(max(0, y0), min(H, y1)):
        i = (y * W + max(0, x0)) * 3
        buf[i:i+len(row)] = row

def ellipse(cx, cy, rx, ry, col, alpha=1.0):
    cx, cy, rx, ry = cx*S, cy*S, rx*S, ry*S
    for yy in range(int(cy-ry), int(cy+ry)+1):
        if yy < 0 or yy >= H:
            continue
        t = (yy - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t*t)
        x0, x1 = max(0, int(cx-dx)), min(W-1, int(cx+dx))
        if alpha >= 1.0:
            i = (yy * W + x0) * 3
            buf[i:i+(x1-x0+1)*3] = bytes(col) * (x1-x0+1)
        else:
            for xx in range(x0, x1+1):
                blend(xx, yy, col, alpha)

def poly(pts, col, alpha=1.0):
    p = [(x*S, y*S) for x, y in pts]
    ys = [q[1] for q in p]
    for yy in range(max(0, int(min(ys))), min(H-1, int(max(ys)))+1):
        nodes = []
        for i in range(len(p)):
            x1, y1 = p[i]; x2, y2 = p[(i+1) % len(p)]
            if (y1 <= yy < y2) or (y2 <= yy < y1):
                nodes.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes)-1, 2):
            x0, x1 = max(0, int(nodes[i])), min(W-1, int(nodes[i+1]))
            if x1 < x0:
                continue
            if alpha >= 1.0:
                j = (yy * W + x0) * 3
                buf[j:j+(x1-x0+1)*3] = bytes(col) * (x1-x0+1)
            else:
                for xx in range(x0, x1+1):
                    blend(xx, yy, col, alpha)

def rellipse(cx, cy, rx, ry, ang, col, alpha=1.0):
    a = math.radians(ang); ca, sa = math.cos(a), math.sin(a)
    pts = []
    for i in range(56):
        t = 2 * math.pi * i / 56
        ex, ey = rx * math.cos(t), ry * math.sin(t)
        pts.append((cx + ex*ca - ey*sa, cy + ex*sa + ey*ca))
    poly(pts, col, alpha)

def disc(cx, cy, r, col, alpha=1.0):
    ellipse(cx, cy, r, r, col, alpha)

def line(x1, y1, x2, y2, w, col, alpha=1.0):
    d = math.hypot(x2-x1, y2-y1)
    n = max(2, int(d / max(1.0, w*0.35)))
    for i in range(n+1):
        t = i / n
        disc(x1 + (x2-x1)*t, y1 + (y2-y1)*t, w/2, col, alpha)

def bez(p0, p1, p2, w, col, alpha=1.0):
    prev = p0
    for i in range(1, 41):
        t = i / 40
        x = (1-t)**2*p0[0] + 2*(1-t)*t*p1[0] + t*t*p2[0]
        y = (1-t)**2*p0[1] + 2*(1-t)*t*p1[1] + t*t*p2[1]
        line(prev[0], prev[1], x, y, w, col, alpha)
        prev = (x, y)

def ring(cx, cy, rx, ry, w, col, alpha=1.0):
    for i in range(90):
        t = 2 * math.pi * i / 90
        disc(cx + rx*math.cos(t), cy + ry*math.sin(t), w/2, col, alpha)

# ---------------- palette ----------------
WALL_T, WALL_B = C('#123b3a'), C('#1d5a4e')
FLOOR, FLOOR_D = C('#6b3d22'), C('#4e2a16')
CREAM, PAPER = C('#fff6e3'), C('#f7ead0')
GOLD, GOLD_D, GOLD_L = C('#d99a4e'), C('#a96a2e'), C('#f2c078')
BROWN, DARK = C('#6e4423'), C('#2b1a10')
RED, RED_D = C('#c62828'), C('#8e1616')
GREEN, GREEN_D, GREEN_L = C('#1e7a46'), C('#12512f'), C('#35a35f')
GRAVY, GRAVY_L = C('#7a4a1e'), C('#a06a30')
TURKEY, TURKEY_D = C('#b06a2c'), C('#7c451a')
PINK = C('#e88ca0')

# ---------------- room ----------------
for y in range(0, 1024):
    t = y / 1024
    rect(0, y, 1024, y+1, mix(WALL_T, WALL_B, t) if y < 800 else mix(FLOOR, FLOOR_D, (y-800)/224))
# wallpaper dots
for gx in range(40, 1024, 92):
    for gy in range(40, 780, 92):
        disc(gx + (46 if (gy//92) % 2 else 0), gy, 4, C('#ffffff'), 0.05)
# floor boards
for x in range(-200, 1200, 150):
    line(x, 800, x-120, 1024, 4, FLOOR_D, 0.6)
line(0, 800, 1024, 800, 8, C('#0d2b29'))
# warm spotlight behind dog
for r, a in [(430, .10), (350, .10), (275, .12)]:
    ellipse(512, 430, r, r*0.92, C('#ffd98a'), a)

# garland across the top with lights
bez((-20, 30), (260, 130), (512, 42), 16, GREEN_D)
bez((512, 42), (770, 130), (1044, 30), 16, GREEN_D)
light_cols = [C('#ffd54f'), C('#ef5350'), C('#4fc3f7'), C('#ba68c8'), C('#81c784')]
for i in range(26):
    t = i / 25
    x = -10 + 1044 * t
    y = 36 + 74 * math.sin(math.pi * (t*2 % 1)) + 8
    col = light_cols[i % 5]
    disc(x, y, 15, col, 0.25)
    disc(x, y, 7, col)
    disc(x-2, y-2, 2.5, C('#ffffff'))

# ---------------- Christmas tree (left) ----------------
poly([(88, 800), (150, 800), (150, 850), (88, 850)], BROWN)
for i, (cy, hw) in enumerate([(690, 150), (575, 128), (465, 104), (360, 78), (265, 50)]):
    poly([(150-hw, cy+95), (150+hw, cy+95), (150, cy-95)], GREEN_D if i % 2 else GREEN)
    poly([(150-hw, cy+95), (150, cy-95), (150, cy+95)], GREEN_L, 0.35)
for i in range(46):
    x = 150 + rng.uniform(-1, 1) * rng.uniform(10, 125)
    y = rng.uniform(250, 770)
    if abs(x-150) < (790-y) * 0.24:
        col = light_cols[i % 5]
        disc(x, y, 11, col, 0.3); disc(x, y, 5.5, col)
for (x, y, col) in [(105, 640, RED), (205, 585, C('#ffd54f')), (130, 480, C('#4fc3f7')),
                    (195, 420, RED), (150, 330, C('#ba68c8'))]:
    disc(x, y, 15, col); disc(x-5, y-5, 4.5, C('#ffffff'), 0.85)
# star
sx, sy = 150, 168
star = []
for i in range(10):
    r = 34 if i % 2 == 0 else 15
    a = -math.pi/2 + i * math.pi/5
    star.append((sx + r*math.cos(a), sy + r*math.sin(a)))
poly(star, C('#ffd54f')); disc(sx, sy, 40, C('#ffd54f'), 0.18)

# window with snow (right)
rect(806, 120, 982, 470, C('#0e2a3d'))
rect(806, 120, 982, 470, C('#ffffff'), ) if False else None
for i in range(70):
    disc(rng.uniform(816, 972), rng.uniform(130, 460), rng.uniform(2, 4.5), C('#ffffff'), 0.9)
disc(930, 185, 30, C('#f5eeda')); disc(918, 176, 26, C('#0e2a3d'))
poly([(806, 470), (982, 470), (982, 420), (900, 448), (806, 428)], C('#e8f2f8'))
for (x0, y0, x1, y1) in [(800, 114, 988, 128), (800, 462, 988, 478), (800, 114, 814, 478),
                          (974, 114, 988, 478), (887, 114, 901, 478), (800, 288, 988, 302)]:
    rect(x0, y0, x1, y1, C('#5d3a1e'))
# wreath on wall right of dog
ring(742, 205, 52, 52, 26, GREEN)
ring(742, 205, 52, 52, 10, GREEN_L, 0.7)
for i in range(10):
    a = i * 2 * math.pi / 10
    disc(742+52*math.cos(a), 205+52*math.sin(a), 7, RED)
poly([(742, 258), (712, 232), (714, 272)], RED); poly([(742, 258), (772, 232), (770, 272)], RED)
disc(742, 258, 9, RED_D)

# ---------------- table ----------------
ellipse(512, 965, 480, 46, C('#000000'), 0.30)
# cloth front (draped, wavy hem)
hem = [(70, 742), (954, 742), (940, 930)]
for i in range(12, -1, -1):
    x = 84 + i * 71
    hem.append((x, 952 + (16 if i % 2 else -6)))
hem.append((84, 930))
poly(hem, PAPER)
for x in range(140, 940, 92):                      # cloth fold shading
    bez((x, 760), (x-14, 850), (x, 938), 10, C('#d9c49c'), 0.55)
# red runner stripe down the front
poly([(452, 742), (572, 742), (566, 946), (458, 946)], RED, 0.9)
# table top
poly([(46, 742), (150, 648), (874, 648), (978, 742)], CREAM)
poly([(46, 742), (978, 742), (978, 758), (46, 758)], C('#e3d0a8'))
# runner on top, dragged askew
poly([(430, 648), (600, 648), (640, 742), (400, 742)], RED, 0.92)

# ---------------- the ruined dinner (behind dog) ----------------
# big gravy spill + splatters across cloth
rellipse(300, 712, 150, 30, -6, GRAVY, 0.9)
rellipse(720, 718, 130, 26, 5, GRAVY, 0.85)
for (x, y, r) in [(170, 700, 16), (430, 726, 13), (610, 700, 15), (855, 700, 17), (250, 660, 10), (790, 662, 11)]:
    ellipse(x, y, r, r*0.45, GRAVY_L, 0.9)
# scattered peas & carrots
for i in range(70):
    x, y = rng.uniform(90, 940), rng.uniform(655, 738)
    if rng.random() < 0.62:
        disc(x, y, 6, C('#57a639')); disc(x-2, y-2, 2, C('#a5d68a'))
    else:
        rellipse(x, y, 13, 5, rng.uniform(0, 180), C('#e67e22'))
# toppled plates left & right
for (cx, cy, ang) in [(150, 712, -14), (880, 716, 12), (228, 676, 8)]:
    rellipse(cx, cy+7, 74, 24, ang, C('#c9b489'))
    rellipse(cx, cy, 74, 24, ang, C('#fdfaf2'))
    rellipse(cx, cy, 52, 16, ang, C('#e8e2d2'))
    rellipse(cx, cy, 40, 12, ang, C('#f5efe0'))
# plate shards
for pts in [[(120, 748), (168, 736), (150, 762)], [(856, 750), (906, 740), (888, 766)],
            [(300, 752), (338, 742), (326, 764)]]:
    poly(pts, C('#fdfaf2')); line(pts[0][0], pts[0][1], pts[1][0], pts[1][1], 3, C('#c9b489'))
# fallen Christmas pudding (right), holly on top, slice cut out
ellipse(838, 668, 66, 20, C('#c9b489'))
rellipse(838, 640, 58, 42, 8, C('#4a2c17'))
rellipse(820, 618, 40, 24, -10, C('#5d3a20'))
ellipse(838, 612, 34, 15, C('#fff6e3'))           # icing cap sliding off
for (x, y) in [(824, 600), (852, 598)]:
    poly([(x, y), (x-20, y-14), (x-6, y+2), (x-22, y+8)], GREEN)
    poly([(x, y), (x+20, y-14), (x+6, y+2), (x+22, y+8)], GREEN)
disc(838, 600, 8, RED); disc(826, 606, 6, RED); disc(850, 606, 6, RED)
poly([(884, 656), (930, 676), (892, 690)], C('#4a2c17'))   # fallen slice
# tipped gravy boat (left) pouring a trail
rellipse(238, 648, 56, 30, 38, C('#fdfaf2'))
rellipse(238, 648, 42, 20, 38, GRAVY)
bez((268, 668), (300, 700), (345, 714), 15, GRAVY)
bez((268, 668), (300, 700), (345, 714), 7, GRAVY_L)
# toppled wine glass + red spill (right)
rellipse(700, 690, 62, 17, 4, C('#8e1616'), 0.9)
line(648, 664, 700, 648, 7, C('#cfe8ef'))
rellipse(716, 644, 30, 20, -24, C('#cfe8ef'), 0.75)
rellipse(716, 644, 21, 13, -24, C('#a31f2b'), 0.9)
ellipse(640, 668, 20, 8, C('#cfe8ef'))
# burst Christmas crackers
for (cx, cy, ang, col) in [(330, 690, -30, RED), (660, 726, 18, C('#7b1fa2'))]:
    a = math.radians(ang)
    for sgn in (-1, 1):
        ex, ey = cx + sgn*52*math.cos(a), cy + sgn*52*math.sin(a)
        line(cx + sgn*12*math.cos(a), cy + sgn*12*math.sin(a), ex, ey, 26, col)
        disc(ex, ey, 13, col)
    disc(cx, cy, 12, C('#ffd54f'))
# gravy paw-print trail across the cloth toward the dog
def paw(cx, cy, s, ang, col, alpha=0.95):
    a = math.radians(ang)
    def rot(dx, dy):
        return (cx + (dx*math.cos(a) - dy*math.sin(a))*s,
                cy + (dx*math.sin(a) + dy*math.cos(a))*s)
    px, py = rot(0, 6); rellipse(px, py, 15*s, 12*s, ang, col, alpha)
    for dx, dy in [(-16, -8), (-6, -15), (6, -15), (16, -8)]:
        px, py = rot(dx, dy); ellipse(px, py, 6*s, 8*s, col, alpha)
paw(180, 728, 0.9, -20, GRAVY); paw(282, 706, 0.95, 14, GRAVY)
paw(392, 728, 1.0, -12, GRAVY); paw(640, 730, 1.0, 16, GRAVY)
paw(748, 706, 0.95, -14, GRAVY); paw(848, 730, 0.9, 20, GRAVY)

# ---------------- ruined turkey (left of dog) ----------------
ellipse(322, 692, 128, 34, C('#c9b489'))
ellipse(322, 684, 128, 34, C('#fdfaf2'))
ellipse(322, 684, 104, 26, C('#e8e2d2'))
rellipse(318, 640, 96, 58, -8, TURKEY)            # body, mostly eaten
rellipse(292, 618, 62, 38, -14, C('#c47f3a'))
ellipse(356, 626, 44, 30, C('#f3e2c2'))           # carved-open pale meat
for i in range(4):                                 # exposed rib bones
    bez((330+i*16, 648), (338+i*16, 616), (352+i*15, 600), 7, C('#fff6e3'))
# (the surviving drumstick is drawn with the foreground turkey)
# bite scallops out of the turkey
for (x, y, r) in [(398, 606, 20), (410, 634, 18), (392, 660, 16)]:
    disc(x, y, r, CREAM)
# holly garnish knocked aside
for (x, y) in [(420, 692), (448, 706)]:
    poly([(x, y), (x-24, y-12), (x-8, y+4), (x-26, y+10)], GREEN)
    disc(x+4, y, 7, RED)

# ---------------- THE DOG (sitting on the table) ----------------
ellipse(512, 726, 210, 36, C('#8a6a3c'), 0.35)     # contact shadow
# tail thumping guiltily behind, curled round the side
bez((640, 690), (760, 712), (786, 648), 44, GOLD_D)
bez((640, 690), (760, 712), (786, 648), 30, GOLD)
disc(788, 642, 24, GOLD_L)
# haunches / sitting body
rellipse(512, 618, 168, 138, 0, GOLD)
rellipse(512, 640, 128, 108, 0, GOLD_L, 0.55)
ellipse(512, 648, 96, 96, CREAM)                   # chest bib
for i in range(26):                                # chest fluff scallops
    a = math.pi * (0.15 + 0.7 * i / 25)
    disc(512 + 92*math.cos(a), 648 + 92*math.sin(a), 17, CREAM)
# hind paws splayed on the cloth, gravy-smeared
for sgn in (-1, 1):
    rellipse(512 + sgn*168, 714, 62, 30, sgn*14, GOLD)
    rellipse(512 + sgn*182, 718, 40, 21, sgn*14, CREAM)
    for t in range(3):
        line(512 + sgn*(196+t*4), 700+t*13, 512 + sgn*(216+t*4), 702+t*13, 4, GOLD_D)
    paw(512 + sgn*178, 716, 0.85, sgn*20, GRAVY, 0.8)
# (raised "who, me?" leg is drawn later, in front of the ear)
# RIGHT front leg planted IN the gravy spill
bez((616, 600), (668, 660), (676, 706), 58, GOLD)
bez((616, 600), (668, 660), (676, 706), 40, GOLD_L)
rellipse(680, 716, 46, 24, 8, CREAM)
paw(680, 714, 1.0, 10, GRAVY, 0.9)
for t in range(3):
    line(700+t*12, 702, 706+t*12, 720, 4, GOLD_D)

# ears pinned back flat (guilt!)
rellipse(338, 392, 62, 128, 26, BROWN)
rellipse(686, 392, 62, 128, -26, BROWN)
rellipse(348, 400, 38, 98, 26, C('#8a5a30'))
rellipse(676, 400, 38, 98, -26, C('#8a5a30'))
# head
ellipse(512, 372, 196, 178, GOLD)
ellipse(512, 330, 172, 140, GOLD_L, 0.5)
# forehead tuft
for (x, y, r) in [(468, 208, 34), (512, 196, 38), (556, 208, 34)]:
    disc(x, y, r, GOLD)
# cream muzzle, big
ellipse(512, 452, 118, 84, CREAM)
ellipse(512, 478, 92, 58, C('#fffaf0'))
# gravy smeared all over the muzzle
rellipse(446, 470, 40, 22, -18, GRAVY, 0.9)
rellipse(582, 458, 34, 19, 14, GRAVY, 0.9)
bez((470, 512), (486, 540), (478, 562), 12, GRAVY)   # drip off chin
disc(478, 568, 9, GRAVY)
bez((556, 506), (566, 530), (560, 548), 10, GRAVY_L)
disc(560, 554, 8, GRAVY_L)
# nose, shiny, with gravy on it
rellipse(512, 424, 46, 32, 0, DARK)
ellipse(496, 412, 16, 9, C('#ffffff'), 0.75)
rellipse(540, 438, 18, 10, 20, GRAVY_L, 0.95)
# guilty wavy mouth, clamped shut round a drumstick bone
bez((512, 452), (512, 478), (512, 490), 6, DARK)
pts = [(512 + dx, 496 + (7 if (dx//18) % 2 else -7)) for dx in range(-72, 73, 12)]
for i in range(len(pts)-1):
    line(pts[i][0], pts[i][1], pts[i+1][0], pts[i+1][1], 7, DARK)
# drumstick bone sticking out of the corner of the mouth, big and obvious
line(578, 496, 690, 436, 22, C('#fff6e3'))
disc(704, 428, 25, C('#fff6e3')); disc(684, 406, 22, C('#fff6e3'))
disc(704, 428, 10, C('#e8dcc2')); disc(684, 406, 9, C('#e8dcc2'))
rellipse(600, 488, 28, 17, -24, TURKEY_D)          # last scrap of meat on it
# cheeks: gravy paw smear + blush of shame
paw(398, 452, 0.8, -30, GRAVY, 0.75)
ellipse(392, 478, 34, 18, PINK, 0.45)
ellipse(632, 478, 34, 18, PINK, 0.45)
# WIDE guilty eyes, pupils slid hard sideways (away from the turkey)
for sgn in (-1, 1):
    ex = 512 + sgn*88
    ellipse(ex, 344, 52, 58, C('#ffffff'))
    ring(ex, 344, 52, 58, 5, GOLD_D, 0.8)
    disc(ex-30, 352, 25, C('#4a2c14'))             # iris shoved to the corner
    disc(ex-30, 352, 14, DARK)
    disc(ex-38, 342, 7, C('#ffffff'))
    disc(ex-22, 362, 3.5, C('#ffffff'))
    # eyelid only slightly lowered: wide-eyed panic, not sleepy
    rellipse(ex, 288, 56, 20, sgn*-8, GOLD)
    bez((ex-52, 304), (ex, 290), (ex+52, 304), 7, GOLD_D)
# raised, tilted worried brows
bez((368, 262), (424, 238), (478, 252), 15, BROWN)
bez((656, 262), (600, 238), (546, 252), 15, BROWN)
# sweat drops of panic
for (x, y, s) in [(322, 300, 1.0), (702, 292, 1.15), (352, 228, 0.8)]:
    poly([(x, y-26*s), (x-14*s, y+8*s), (x+14*s, y+8*s)], C('#7fd4f7'))
    disc(x, y+8*s, 14*s, C('#7fd4f7'))
    disc(x-5*s, y+2*s, 4*s, C('#ffffff'), 0.9)
# Santa hat knocked askew, sliding off one ear
rellipse(596, 196, 128, 44, -24, C('#ffffff'))     # fluffy brim
bez((520, 196), (640, 96), (788, 150), 92, RED)    # floppy cone
bez((520, 196), (640, 96), (788, 150), 58, C('#d93a3a'))
rellipse(596, 196, 128, 44, -24, C('#ffffff'))
for i in range(9):
    a = i * math.pi / 8
    disc(596 + 122*math.cos(a+2.6), 196 + 40*math.sin(a+2.6), 20, C('#ffffff'))
disc(796, 156, 36, C('#ffffff')); disc(784, 144, 12, C('#e8e2d2'))
# collar with bell, tag flipped
bez((404, 540), (512, 586), (620, 540), 30, RED)
disc(512, 580, 24, C('#ffd54f')); disc(504, 572, 7, C('#fff3c4'))
line(496, 588, 528, 588, 5, C('#b8860b'))
# fur speckle, kept off the face so the expression stays clean
for i in range(110):
    x, y = rng.uniform(330, 694), rng.uniform(210, 700)
    if ((x-512)/190)**2 + ((y-420)/280)**2 < 1 and not (370 < x < 654 and 260 < y < 540):
        line(x, y, x+rng.uniform(-6, 6), y+9, 3, GOLD_D, 0.28)

# ---- foreground: raised innocent paw, in front of the ear ----
bez((420, 610), (320, 580), (262, 478), 62, GOLD)
bez((420, 610), (320, 580), (262, 478), 42, GOLD_L)
rellipse(254, 446, 50, 58, -12, CREAM)             # pad facing the viewer
ellipse(254, 460, 27, 21, PINK)
for (dx, dy) in [(-34, -38), (-12, -50), (12, -50), (33, -36)]:
    ellipse(254+dx, 446+dy, 12, 17, PINK)
paw(254, 448, 0.75, -8, GRAVY, 0.5)

# ---- foreground ruined turkey, front-left, impossible to miss ----
ellipse(216, 726, 150, 38, C('#c9b489'))
ellipse(216, 717, 150, 38, C('#fdfaf2'))
ellipse(216, 717, 124, 30, C('#e8e2d2'))
rellipse(212, 666, 112, 66, -8, TURKEY)
rellipse(182, 640, 72, 44, -14, C('#c47f3a'))
ellipse(258, 652, 52, 36, C('#f3e2c2'))            # carved-open pale meat
for i in range(4):                                  # picked-clean rib bones
    bez((232+i*18, 676), (240+i*18, 640), (256+i*17, 622), 9, C('#d9c49c'))
    bez((232+i*18, 676), (240+i*18, 640), (256+i*17, 622), 5, C('#fff6e3'))
rellipse(124, 632, 38, 54, 34, TURKEY_D)           # last drumstick
line(106, 590, 88, 552, 15, C('#fff6e3'))
disc(82, 544, 15, C('#fff6e3')); disc(100, 542, 14, C('#fff6e3'))
for (x, y, r) in [(308, 630, 23), (320, 660, 20), (302, 688, 18)]:   # bite scallops
    disc(x, y, r, CREAM)
rellipse(216, 700, 90, 20, 0, GRAVY, 0.55)         # gravy pooling on platter

# ---- foreground fallen pudding, front-right ----
ellipse(822, 728, 92, 26, C('#c9b489'))
ellipse(822, 720, 92, 26, C('#fdfaf2'))
rellipse(822, 682, 72, 52, 10, C('#4a2c17'))
rellipse(800, 656, 50, 30, -10, C('#5d3a20'))
ellipse(826, 646, 42, 18, C('#fff6e3'))
for (x, y) in [(808, 632), (844, 630)]:
    poly([(x, y), (x-24, y-16), (x-7, y+2), (x-26, y+10)], GREEN)
    poly([(x, y), (x+24, y-16), (x+7, y+2), (x+26, y+10)], GREEN)
disc(826, 632, 10, RED); disc(812, 639, 7, RED); disc(840, 639, 7, RED)
poly([(884, 700), (940, 724), (894, 742)], C('#4a2c17'))
# toppled glass + wine spill beside the pudding
rellipse(716, 734, 66, 16, 3, C('#8e1616'), 0.9)
line(664, 712, 716, 694, 7, C('#cfe8ef'))
rellipse(734, 690, 32, 21, -24, C('#cfe8ef'), 0.8)
rellipse(734, 690, 22, 14, -24, C('#a31f2b'), 0.9)
# gravy dripping down the tablecloth front + paw prints on it
for (x, ln) in [(210, 120), (330, 78), (700, 104), (826, 140)]:
    bez((x, 756), (x+8, 756+ln*0.6), (x, 756+ln), 17, GRAVY, 0.9)
    disc(x, 762+ln, 11, GRAVY, 0.9)
paw(392, 856, 1.05, -16, GRAVY, 0.85)
paw(646, 824, 1.0, 14, GRAVY, 0.85)

# foreground mess on the floor: fallen bauble, bone, pudding splat
disc(150, 918, 30, RED); disc(140, 906, 9, C('#ffffff'), 0.85)
line(150, 888, 150, 874, 8, C('#ffd54f'))
line(836, 930, 906, 906, 16, C('#fff6e3'))
disc(826, 934, 16, C('#fff6e3')); disc(830, 916, 14, C('#fff6e3'))
disc(914, 902, 16, C('#fff6e3')); disc(918, 920, 14, C('#fff6e3'))
ellipse(300, 946, 70, 18, GRAVY, 0.85)
paw(700, 950, 1.1, -18, GRAVY, 0.9); paw(596, 922, 1.0, 12, GRAVY, 0.85)
# vignette
for r in range(1024, 640, -28):
    ring(512, 512, r, r, 30, C('#000000'), 0.05)

# ---------------- downsample + PNG ----------------
out = bytearray(1024 * 1024 * 3)
for y in range(1024):
    for x in range(1024):
        i = (y*1024 + x) * 3
        a = ((2*y)*W + 2*x) * 3; b = a + 3; c = a + W*3; d = c + 3
        for k in range(3):
            out[i+k] = (buf[a+k] + buf[b+k] + buf[c+k] + buf[d+k]) // 4

def chunk(tag, data):
    return (struct.pack('>I', len(data)) + tag + data +
            struct.pack('>I', zlib.crc32(tag + data) & 0xffffffff))

raw = b''.join(b'\x00' + bytes(out[y*3072:(y+1)*3072]) for y in range(1024))
png = (b'\x89PNG\r\n\x1a\n' +
       chunk(b'IHDR', struct.pack('>IIBBBBB', 1024, 1024, 8, 2, 0, 0, 0)) +
       chunk(b'IDAT', zlib.compress(raw, 9)) +
       chunk(b'IEND', b''))
dest_dir = os.environ.get('MAKEFUN_OUTPUT_DIR') or '/output'
os.makedirs(dest_dir, exist_ok=True)
with open(os.path.join(dest_dir, 'entry.png'), 'wb') as f:
    f.write(png)
print('wrote', len(png), 'bytes')
