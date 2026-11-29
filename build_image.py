#!/usr/bin/env python3
"""Draw the 28 Nov 2026 world-news broadsheet (1024x1024 PNG) in code.

No photographs, no downloaded images, no AI generation: every panel is drawn
with PIL primitives and every word is typeset from the verified story list.
Deterministic: same input, same bytes, every run.
"""
import hashlib
import sys
from PIL import Image, ImageDraw, ImageFont

W, H = 1024, 1024
PAPER = (253, 251, 245)
INK = (18, 18, 18)
RED = (176, 28, 28)
NAVY = (30, 58, 95)
GREY = (105, 105, 100)
FAINT = (232, 228, 218)

SERIF_B = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
SANS_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def font(path, size):
    return ImageFont.truetype(path, size)


def wrap(d, text, fnt, max_w):
    """Greedy word wrap; returns a list of lines that fit max_w."""
    lines, cur = [], ""
    for word in text.split(" "):
        trial = word if not cur else cur + " " + word
        if d.textlength(trial, font=fnt) <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def tracked(d, xy, text, fnt, fill, tracking=2):
    """Draw text with extra letter spacing; returns total width."""
    x, y = xy
    for ch in text:
        d.text((x, y), ch, font=fnt, fill=fill)
        x += d.textlength(ch, font=fnt) + tracking
    return x - xy[0] - tracking


def center_tracked(d, cx, y, text, fnt, fill, tracking=2):
    widths = [d.textlength(ch, font=fnt) + tracking for ch in text]
    total = sum(widths) - tracking
    tracked(d, (cx - total / 2, y), text, fnt, fill, tracking)


def badge(d, x, y, num, r=11):
    """Red numbered circle."""
    d.ellipse([x, y, x + 2 * r, y + 2 * r], fill=RED)
    f = font(SANS_B, 13)
    t = str(num)
    tw = d.textlength(t, font=f)
    d.text((x + r - tw / 2, y + r - 7), t, font=f, fill=(255, 255, 255))


def burst(d, cx, cy, r, color, color2):
    """Flat starburst: 12 spikes alternating long/short."""
    import math

    pts = []
    for i in range(24):
        ang = math.pi * i / 12
        rr = r if i % 2 == 0 else r * 0.45
        pts.append((cx + rr * math.cos(ang), cy + rr * math.sin(ang)))
    d.polygon(pts, fill=color)
    d.ellipse([cx - r * 0.45, cy - r * 0.45, cx + r * 0.45, cy + r * 0.45], fill=color2)


def draw_lead_art(d, box):
    """Kunar: school building + explosion burst + smoke."""
    x0, y0, x1, y1 = box
    d.rectangle(box, fill=(238, 232, 220))
    # ground
    d.rectangle([x0, y1 - 26, x1, y1], fill=(203, 192, 172))
    # school building
    bx0, by0, bx1, by1 = x0 + 28, y0 + 78, x0 + 190, y1 - 26
    d.rectangle([bx0, by0, bx1, by1], fill=(250, 247, 238))
    d.polygon([(bx0 - 8, by0), (bx0 + (bx1 - bx0) / 2, by0 - 34), (bx1 + 8, by0)], fill=RED)
    for wx in range(bx0 + 18, bx1 - 14, 34):
        d.rectangle([wx, by0 + 18, wx + 18, by0 + 40], fill=NAVY)
    d.rectangle([bx0 + 66, by1 - 34, bx0 + 96, by1], fill=(60, 50, 40))
    # explosion burst top right
    burst(d, x1 - 62, y0 + 62, 52, (245, 166, 30), (232, 90, 20))
    # smoke puffs
    for cx, cy, r in [(x1 - 120, y0 + 40, 16), (x1 - 96, y0 + 26, 12), (x1 - 140, y0 + 62, 12)]:
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(150, 148, 142))
    # small flag on the roof
    d.line([bx0 + (bx1 - bx0) / 2, by0 - 34, bx0 + (bx1 - bx0) / 2, by0 - 58], fill=INK, width=2)
    d.polygon([(bx0 + (bx1 - bx0) / 2, by0 - 58), (bx0 + (bx1 - bx0) / 2 + 22, by0 - 51), (bx0 + (bx1 - bx0) / 2, by0 - 44)], fill=RED)


def draw_drones(d, box):
    x0, y0, x1, y1 = box
    d.rectangle(box, fill=NAVY)
    # stars
    for sx, sy in [(20, 18), (60, 34), (120, 14), (180, 28), (210, 16), (90, 44), (150, 52)]:
        d.ellipse([x0 + sx - 1, y0 + sy - 1, x0 + sx + 1, y0 + sy + 1], fill=(255, 255, 255))
    # dashed flight path
    for i in range(0, 180, 14):
        d.line([x0 + 14 + i, y0 + 66 - i * 0.12, x0 + 22 + i, y0 + 66 - i * 0.12 - 1], fill=(180, 200, 230), width=2)
    # drones: body + 4 rotors
    for cx, cy, s in [(60, 46, 9), (130, 30, 11), (185, 56, 8)]:
        d.ellipse([x0 + cx - s, y0 + cy - s * 0.5, x0 + cx + s, y0 + cy + s * 0.5], fill=(240, 240, 240))
        for dx in (-s - 4, s + 4):
            d.line([x0 + cx + dx - 5, y0 + cy - 6, x0 + cx + dx + 5, y0 + cy - 6], fill=(200, 210, 225), width=2)
    # ground glow
    d.rectangle([x0, y1 - 12, x1, y1], fill=(22, 44, 74))


def draw_taiwan(d, box):
    x0, y0, x1, y1 = box
    d.rectangle(box, fill=(214, 230, 245))
    # ballot box
    bx0, by0, bx1, by1 = x0 + 78, y0 + 40, x0 + 156, y1 - 14
    d.rectangle([bx0, by0, bx1, by1], fill=(255, 255, 255))
    d.rectangle([bx0, by0, bx1, by0 + 8], fill=RED)
    d.rectangle([bx0 + 22, by0 + 2, bx0 + 56, by0 + 6], fill=(60, 60, 60))
    # ballot paper going in
    d.polygon([(bx0 + 28, by0 - 26), (bx0 + 52, by0 - 26), (bx0 + 48, by0 + 2), (bx0 + 30, by0 + 2)], fill=(255, 255, 255), outline=INK)
    d.line([bx0 + 33, by0 - 18, bx0 + 47, by0 - 18], fill=RED, width=2)
    d.line([bx0 + 33, by0 - 12, bx0 + 43, by0 - 12], fill=GREY, width=2)
    # check mark on the box
    d.line([bx0 + 26, by1 - 34, bx0 + 36, by1 - 24], fill=RED, width=4)
    d.line([bx0 + 36, by1 - 24, bx0 + 56, by1 - 46], fill=RED, width=4)
    # sun dots (ballot slips)
    for sx, sy in [(24, 22), (200, 30), (30, 70), (206, 68)]:
        d.ellipse([x0 + sx - 3, y0 + sy - 3, x0 + sx + 3, y0 + sy + 3], fill=(180, 200, 225))


def draw_victoria(d, box):
    x0, y0, x1, y1 = box
    d.rectangle(box, fill=(222, 235, 220))
    # parliament: base + columns + dome
    px0, py1 = x0 + 34, y1 - 12
    d.rectangle([px0, py1 - 34, x1 - 34, py1], fill=(250, 248, 240))
    for cx in range(px0 + 18, x1 - 44, 30):
        d.rectangle([cx, py1 - 30, cx + 8, py1 - 4], fill=(120, 110, 90))
    d.rectangle([px0, py1 - 40, x1 - 34, py1 - 34], fill=(176, 160, 120))
    d.pieslice([x0 + 82, y0 + 8, x0 + 152, y0 + 56], 180, 360, fill=(90, 120, 80))
    d.rectangle([x0 + 112, y0 + 2, x0 + 122, y0 + 14], fill=(90, 120, 80))
    # flag
    d.line([x0 + 117, y0 + 2, x0 + 117, y0 - 12], fill=INK, width=2)


def draw_riyadh(d, box):
    x0, y0, x1, y1 = box
    d.rectangle(box, fill=(245, 222, 196))
    # skyline
    for bx, bw, bh in [(8, 26, 26), (40, 18, 40), (64, 30, 22), (100, 16, 48), (122, 24, 30), (152, 20, 42), (178, 26, 24), (208, 18, 34)]:
        d.rectangle([x0 + bx, y1 - 10 - bh, x0 + bx + bw, y1 - 10], fill=(90, 80, 74))
    # missile arc (dashed)
    for i in range(0, 150, 16):
        t = i / 150
        ax = x0 + 20 + i
        ay = y0 + 62 - int(46 * 4 * t * (1 - t) * 1.4)
        d.ellipse([ax - 2, ay - 2, ax + 2, ay + 2], fill=(120, 90, 60))
    # interception burst
    burst(d, x0 + 168, y0 + 30, 20, (245, 166, 30), (232, 90, 20))
    # ground
    d.rectangle([x0, y1 - 10, x1, y1], fill=(70, 62, 58))


def draw_gaza(d, box):
    x0, y0, x1, y1 = box
    d.rectangle(box, fill=(235, 235, 235))
    # clinic building
    cx0, cy0, cx1, cy1 = x0 + 62, y0 + 22, x0 + 172, y1 - 12
    d.rectangle([cx0, cy0, cx1, cy1], fill=(255, 255, 255))
    d.rectangle([cx0, cy0, cx1, cy0 + 10], fill=NAVY)
    for wx in range(cx0 + 14, cx1 - 10, 26):
        d.rectangle([wx, cy0 + 20, wx + 14, cy0 + 36], fill=(180, 200, 220))
    # red cross emblem
    d.rectangle([cx0 + 46, cy0 + 48, cx0 + 64, cy0 + 56], fill=RED)
    d.rectangle([cx0 + 52, cy0 + 42, cx0 + 58, cy0 + 62], fill=RED)
    # small white dove line (roof edge)
    d.line([cx0 - 20, y1 - 12, cx1 + 20, y1 - 12], fill=GREY, width=2)


def draw_kenya(d, box):
    x0, y0, x1, y1 = box
    d.rectangle(box, fill=(240, 230, 210))
    # scales of justice
    mx = x0 + 117
    d.line([mx, y0 + 16, mx, y1 - 18], fill=(90, 70, 50), width=4)
    d.line([mx - 52, y0 + 22, mx + 52, y0 + 22], fill=(90, 70, 50), width=4)
    for dx in (-52, 52):
        d.line([mx + dx, y0 + 22, mx + dx, y0 + 44], fill=(120, 95, 65), width=2)
        d.polygon([(mx + dx - 18, y0 + 44), (mx + dx + 18, y0 + 44), (mx + dx, y0 + 62)], fill=(176, 140, 90))
    d.ellipse([mx - 8, y0 + 10, mx + 8, y0 + 22], fill=(176, 140, 90))
    d.rectangle([mx - 34, y1 - 18, mx + 34, y1 - 12], fill=(90, 70, 50))


def draw_myanmar(d, box):
    x0, y0, x1, y1 = box
    d.rectangle(box, fill=(232, 230, 238))
    # wedding hall
    hx0, hy0, hx1, hy1 = x0 + 48, y0 + 34, x0 + 186, y1 - 12
    d.rectangle([hx0, hy0, hx1, hy1], fill=(250, 248, 244))
    d.polygon([(hx0 - 6, hy0), (hx0 + (hx1 - hx0) / 2, hy0 - 22), (hx1 + 6, hy0)], fill=(120, 110, 140))
    for ax in range(hx0 + 16, hx1 - 12, 34):
        d.pieslice([ax, hy0 + 14, ax + 22, hy0 + 40], 180, 360, fill=NAVY)
        d.rectangle([ax, hy0 + 27, ax + 22, hy0 + 52], fill=(200, 210, 230))
    # small burst, top right
    burst(d, x1 - 30, y0 + 24, 14, (245, 166, 30), (232, 90, 20))
    # two white doves (simple chevrons)
    for dx, dy in [(30, 26), (52, 16)]:
        d.line([x0 + dx, y0 + dy, x0 + dx + 10, y0 + dy - 6], fill=(255, 255, 255), width=3)
        d.line([x0 + dx + 10, y0 + dy - 6, x0 + dx + 20, y0 + dy], fill=(255, 255, 255), width=3)


# --- simplified world landmass, 5-degree cells: (col0, col1, row0, row1) ---
# col = (lon + 180) / 5, row = (90 - lat) / 5
LAND = [
    (0, 7, 4, 7), (5, 17, 3, 6), (8, 20, 7, 10), (10, 16, 10, 12), (15, 19, 12, 13),  # N America
    (18, 24, 2, 4),  # Greenland
    (19, 27, 14, 17), (20, 26, 18, 21), (21, 24, 22, 26), (22, 23, 27, 28),  # S America
    (36, 38, 5, 6), (38, 45, 4, 7), (39, 43, 2, 4),  # Europe
    (36, 47, 10, 13), (37, 46, 14, 16), (39, 44, 17, 20),  # Africa
    (46, 70, 2, 5), (48, 58, 6, 8), (56, 63, 8, 10), (52, 55, 10, 12),  # Asia
    (58, 62, 11, 13), (58, 67, 14, 15), (65, 67, 7, 9), (46, 51, 8, 10),  # SE Asia, Japan, Mideast
    (61, 68, 19, 22),  # Australia
]

PINS = [  # (number, lon, lat)
    (1, 69.5, 34.5), (2, 30.5, 50.4), (3, 121.0, 23.5), (4, 145.0, -37.8),
    (5, 46.7, 24.7), (6, 34.5, 31.5), (7, 39.7, -4.0), (8, 96.0, 21.0),
]


def draw_map(d, box):
    """Dotted world map with 8 numbered pins."""
    x0, y0, x1, y1 = box
    d.rectangle(box, fill=(255, 255, 255), outline=(200, 196, 188))
    mw, mh = x1 - x0, y1 - y0
    # land dots
    for c0, c1, r0, r1 in LAND:
        for c in range(c0, c1 + 1):
            for r in range(r0, r1 + 1):
                px = x0 + (c + 0.5) * mw / 72
                py = y0 + (r + 0.5) * mh / 36
                d.ellipse([px - 1.6, py - 1.6, px + 1.6, py + 1.6], fill=(120, 140, 165))
    # pins: red dot at the true position; the tight Europe/Middle-East cluster
    # (Kyiv, Gaza, Riyadh, Kunar) gets its number badges offset with a leader
    # line so the numbers do not pile onto one another at small sizes.
    f = font(SANS_B, 8)
    offsets = {1: (0, -14), 2: (-14, -10), 5: (14, 10), 6: (12, -12)}
    for num, lon, lat in PINS:
        px = x0 + (lon + 180) / 360 * mw
        py = y0 + (90 - lat) / 180 * mh
        dx, dy = offsets.get(num, (0, 0))
        if dx or dy:
            d.ellipse([px - 3.5, py - 3.5, px + 3.5, py + 3.5], fill=RED, outline=(255, 255, 255))
            bx, by = px + dx, py + dy
            d.line([px, py, bx, by], fill=(150, 150, 150), width=1)
        else:
            bx, by = px, py
        r = 7
        d.ellipse([bx - r, by - r, bx + r, by + r], fill=RED, outline=(255, 255, 255))
        t = str(num)
        tw = d.textlength(t, font=f)
        d.text((bx - tw / 2, by - 5), t, font=f, fill=(255, 255, 255))


CARDS = [
    # (num, headline, caption, draw_fn)
    (2, "1,246 DRONES DOWNED",
     "Russia claims 1,246 drones downed in a night; nine killed in Ukraine, seven in Nizhyn.",
     draw_drones),
    (3, "KMT HOLDS TAIPEI",
     "KMT holds Taipei; DPP gains in its best result in a decade; nuclear vote passes.",
     draw_taiwan),
    (4, "LABOR'S 12-YEAR RULE ENDS",
     "The Liberal-National Coalition wins at least 49 of 88 seats, ending 12 years of Labor rule.",
     draw_victoria),
    (5, "MISSILE AT RIYADH STOPPED",
     "Saudi defences stop a Houthi cruise missile at Riyadh as both sides trade strikes.",
     draw_riyadh),
    (6, "TWO MSF GUARDS KILLED",
     "An Israeli strike kills two MSF guards outside a Gaza clinic; 17 MSF staff killed in total.",
     draw_gaza),
    (7, "CULT LEADER GUILTY OF 123 DEATHS",
     "A Mombasa court convicts cult leader Paul Mackenzie of the manslaughter of 123 followers.",
     draw_kenya),
    (8, "WEDDING HIT IN MYANMAR",
     "Airstrikes kill dozens over several days; about 20 die at a wedding venue in the northeast.",
     draw_myanmar),
]

BRIEFS = [
    ("SPAIN", "Snap election Sunday; PP and Vox could oust Sánchez."),
    ("GERMANY", "Bundestag passes a record €556bn budget for 2027."),
    ("IRAN BLOCKADE", "US disables Pacific Archer; rial hits record low."),
    ("FALKLANDS", "Tribunal rejects Argentina's bid to halt drilling, 18–3."),
    ("PERU", "Air Force helicopter crashes in the VRAEM; 8 killed."),
    ("EL NIÑO", "Floods hit Peru and Ecuador; 34 dead in Ecuador."),
    ("ISRAEL", "Netanyahu offers a rotating premiership to Eisenkot."),
    ("KAMCHATKA", "Earthquake, magnitude 6.2–6.7."),
    ("EU BUDGET", "No 2028–2034 budget deal; Ukraine loan in limbo."),
    ("NEW ZEALAND", "Hung parliament; Opportunity Party kingmaker."),
    ("ALBANIA", "Student protests turn violent in Tirana; 30+ injured."),
    ("UGANDA", "Africa's first mRNA Ebola vaccine trial begins."),
    ("KUWAIT", "Iranian-made drone killed two Italians, Italy says."),
    ("WALL STREET", "S&P 500 gains 1.6%; online sales set a record."),
    ("UK ENERGY", "Household bills to rise 26% in January."),
    ("NORTH KOREA", "Hackers launder record $6.3bn crypto haul."),
]


def build():
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)
    M = 26
    CW = W - 2 * M  # 972

    # ---- masthead ----
    center_tracked(d, W / 2, 28, "THE WORLD IN ONE PICTURE", font(SANS_B, 19), RED, 4)
    date = "SATURDAY 28 NOVEMBER 2026"
    size = 58
    while size > 30:
        f_date = font(SERIF_B, size)
        if d.textlength(date, font=f_date) <= 960:
            break
        size -= 2
    tw = d.textlength(date, font=f_date)
    d.text(((W - tw) / 2, 50), date, font=f_date, fill=INK)
    d.line([M, 126, W - M, 126], fill=INK, width=3)
    d.line([M, 131, W - M, 131], fill=INK, width=1)
    f_sub = font(SANS, 15)
    sub = "8 illustrated stories  ·  world map  ·  16 briefs  —  24 stories from every continent"
    tw = d.textlength(sub, font=f_sub)
    d.text(((W - tw) / 2, 138), sub, font=f_sub, fill=GREY)

    # ---- lead story ----
    ly0, ly1 = 160, 370
    d.rectangle([M, ly0, W - M, ly1], outline=INK, width=2)
    draw_lead_art(d, (M + 2, ly0 + 2, M + 306, ly1 - 2))
    badge(d, M + 10, ly0 + 10, 1)
    tx = M + 322
    tw_text = W - M - 14 - tx
    d.text((tx, ly0 + 14), "KUNAR, AFGHANISTAN", font=font(SANS_B, 16), fill=RED)
    f_head = font(SANS_B, 32)
    head = "SCHOOL BLAST KILLS 10, MOSTLY STUDENTS"
    for i, line in enumerate(wrap(d, head, f_head, tw_text)):
        d.text((tx, ly0 + 40 + i * 38), line, font=f_head, fill=INK)
    f_cap = font(SANS, 15)
    cap = ("An explosion at a mining-explosives depot beside a middle school in Asadabad killed "
           "10 people, most of them students, and wounded 110.")
    for i, line in enumerate(wrap(d, cap, f_cap, tw_text)):
        d.text((tx, ly0 + 124 + i * 20), line, font=f_cap, fill=INK)
    d.line([tx, ly1 - 34, W - M - 14, ly1 - 34], fill=FAINT, width=1)
    f_stat = font(SANS_B, 14)
    d.text((tx, ly1 - 28), "10 KILLED  ·  110 WOUNDED  ·  NEGLIGENCE BLAMED", font=f_stat, fill=NAVY)

    # ---- story cards: 4 per row, 2 rows; last slot of row 2 is the map ----
    cw, ch, gap = 234, 176, 12
    cy0 = 382
    f_ch = font(SANS_B, 17)
    f_cc = font(SANS, 12)
    for idx, (num, head, cap, art) in enumerate(CARDS):
        row, col = divmod(idx, 4)
        x0 = M + col * (cw + gap)
        y0 = cy0 + row * (ch + gap)
        d.rectangle([x0, y0, x0 + cw, y0 + ch], outline=(200, 196, 188), width=1)
        art(d, (x0 + 1, y0 + 1, x0 + cw - 1, y0 + 85))
        badge(d, x0 + 7, y0 + 7, num)
        lines = wrap(d, head, f_ch, cw - 16)
        for i, line in enumerate(lines[:2]):
            d.text((x0 + 8, y0 + 90 + i * 20), line, font=f_ch, fill=INK)
        clines = wrap(d, cap, f_cc, cw - 16)
        for i, line in enumerate(clines[:3]):
            d.text((x0 + 8, y0 + 132 + i * 14), line, font=f_cc, fill=(60, 60, 60))
    # map panel in the 8th slot
    mx0 = M + 3 * (cw + gap)
    my0 = cy0 + (ch + gap)
    d.rectangle([mx0, my0, mx0 + cw, my0 + ch], outline=(200, 196, 188), width=1)
    f_mh = font(SANS_B, 13)
    d.text((mx0 + 8, my0 + 6), "THE WORLD — 8 STORIES", font=f_mh, fill=INK)
    draw_map(d, (mx0 + 8, my0 + 26, mx0 + cw - 8, my0 + 138))
    f_ml = font(SANS, 10)
    d.text((mx0 + 8, my0 + 142), "1 Kunar  2 Ukraine  3 Taiwan  4 Victoria", font=f_ml, fill=GREY)
    d.text((mx0 + 8, my0 + 156), "5 Riyadh  6 Gaza  7 Kenya  8 Myanmar", font=f_ml, fill=GREY)

    # ---- ticker: the day in brief ----
    ty0 = 754
    d.line([M, ty0, W - M, ty0], fill=INK, width=2)
    d.text((M, ty0 + 8), "THE DAY IN BRIEF", font=font(SANS_B, 16), fill=INK)
    d.text((W - M - 180, ty0 + 10), "ALL TIMES UTC", font=font(SANS, 12), fill=GREY)
    f_bp = font(SANS_B, 13)
    f_bt = font(SANS, 13)
    col_w = (CW - 24) // 2
    for i, (place, text) in enumerate(BRIEFS):
        col, row = divmod(i, 8)
        bx = M + col * (col_w + 24)
        by = ty0 + 36 + row * 22
        lead = place + " — "
        lw = d.textlength(lead, font=f_bp)
        line = text
        # every brief must fit on one line in its column; fail loudly otherwise
        assert d.textlength(line, font=f_bt) <= col_w - lw, f"brief too long: {place}"
        d.text((bx, by), lead, font=f_bp, fill=RED)
        d.text((bx + lw, by), line, font=f_bt, fill=INK)
    # ---- footer ----
    d.line([M, 972, W - M, 972], fill=INK, width=1)
    f_ft = font(SANS, 11)
    foot = "Sources: AP · Reuters · BBC · Guardian · OneTurn · MSF · Al Jazeera  —  Drawn in code; no photographs"
    tw = d.textlength(foot, font=f_ft)
    d.text(((W - tw) / 2, 980), foot, font=f_ft, fill=GREY)
    return img


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "entry.png"
    img = build()
    img.save(out, format="PNG", optimize=True)
    data = open(out, "rb").read()
    print(f"{out}: {len(data)} bytes, {img.size[0]}x{img.size[1]}, sha256={hashlib.sha256(data).hexdigest()[:16]}")


if __name__ == "__main__":
    main()
