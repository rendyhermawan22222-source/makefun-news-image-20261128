#!/usr/bin/env python3
"""Draw the 28 November 2026 front page: 48 dated stories on one 1024x1024
newspaper page.  Everything on the page -- illustrations and the world map --
is drawn in code with Pillow; there are no photos.  Run locally:

    python3 render.py            # writes entry.png next to this file

Deterministic: the same input always produces the same PNG bytes.
"""

import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "entry.png")

W, H = 1024, 1024
MARGIN = 14
CW = W - 2 * MARGIN  # 996

# ---- palette ------------------------------------------------------------
CREAM = (247, 242, 230)
PAPER = (253, 250, 242)
NAVY = (18, 32, 63)
NAVY2 = (28, 48, 92)
RED = (178, 34, 28)
RED_DK = (140, 22, 18)
GOLD = (201, 162, 39)
TEAL = (14, 107, 107)
INK = (26, 26, 26)
GREY = (90, 90, 90)
LINE = (120, 110, 90)
OCEAN = (214, 232, 240)
LAND = (232, 217, 184)
LAND_EDGE = (176, 154, 106)

REGION_COLOURS = {
    "Europe": (31, 78, 156),
    "Middle East": (179, 38, 30),
    "South Asia": (46, 125, 50),
    "East Asia": (194, 24, 91),
    "SE Asia": (230, 81, 0),
    "Africa": (106, 27, 154),
    "North America": (0, 105, 92),
    "South America": (93, 64, 55),
    "Oceania": (69, 90, 100),
}

# ---- fonts --------------------------------------------------------------
def _font(name, size):
    for base in (os.path.join(HERE, "fonts"),
                 "/usr/share/fonts/truetype/dejavu"):
        path = os.path.join(base, name)
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def fonts():
    return {
        "mast": _font("DejaVuSerif-Bold.ttf", 54),
        "mast_sub": _font("DejaVuSerif.ttf", 17),
        "bar": _font("DejaVuSans-Bold.ttf", 11),
        "bar_sm": _font("DejaVuSans-Bold.ttf", 9),
        "utc_t": _font("DejaVuSans-Bold.ttf", 13),
        "utc_e": _font("DejaVuSans.ttf", 9),
        "num_big": _font("DejaVuSerif-Bold.ttf", 26),
        "num_lab": _font("DejaVuSans.ttf", 9),
        "kick": _font("DejaVuSans-Bold.ttf", 9),
        "badge": _font("DejaVuSans-Bold.ttf", 7),
        "head_l": _font("DejaVuSerif-Bold.ttf", 19),
        "head_m": _font("DejaVuSerif-Bold.ttf", 13),
        "dek_l": _font("DejaVuSans.ttf", 10),
        "dek_m": _font("DejaVuSans.ttf", 9),
        "src": _font("DejaVuSans.ttf", 8),
        "big_l": _font("DejaVuSans-Bold.ttf", 26),
        "big_m": _font("DejaVuSans-Bold.ttf", 15),
        "sect": _font("DejaVuSans-Bold.ttf", 11),
        "also": _font("DejaVuSans.ttf", 8),
        "also_n": _font("DejaVuSans-Bold.ttf", 8),
        "dc": _font("DejaVuSans.ttf", 8),
        "dc_h": _font("DejaVuSans-Bold.ttf", 11),
        "foot": _font("DejaVuSans.ttf", 8),
        "pin": _font("DejaVuSans-Bold.ttf", 8),
        "map_lab": _font("DejaVuSans-Bold.ttf", 7),
    }


F = fonts()

# ---- text helpers -------------------------------------------------------
def text_w(d, s, font):
    return d.textlength(s, font=font)


def wrap(d, s, font, max_w):
    """Greedy word wrap; returns a list of lines that fit max_w."""
    words = s.split()
    lines, cur = [], ""
    for word in words:
        trial = word if not cur else cur + " " + word
        if text_w(d, trial, font) <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def fit_font(d, s, font_name, size, max_w, floor=6):
    """Shrink a font until the string fits; returns (font, size)."""
    while size > floor:
        f = _font(font_name, size)
        if text_w(d, s, f) <= max_w:
            return f, size
        size -= 1
    return _font(font_name, floor), floor


def centre(d, x, y, w, s, font, fill):
    d.text((x + (w - text_w(d, s, font)) / 2, y), s, font=font, fill=fill)


def badge(d, x, y, label, colour):
    """Confidence badge: coloured pill with white text; returns its width."""
    pad = 4
    w = int(text_w(d, label, F["badge"])) + 2 * pad
    h = 12
    d.rounded_rectangle([x, y, x + w, y + h], radius=6, fill=colour)
    d.text((x + pad, y + 1), label, font=F["badge"], fill=(255, 255, 255))
    return w


CONF_COLOUR = {
    "CONFIRMED": (31, 78, 156),
    "OFFICIAL": (14, 107, 107),
    "REPORTED": (230, 81, 0),
    "CLAIM": (140, 22, 18),
}

# ---- the stories --------------------------------------------------------
# Each card: number, place, region, field, confidence, source-in-badge,
# headline, dek, sources line, scene kind, big overlay text, lat, lon.
LEADS = [
    dict(n=1, place="ASADABAD, KUNAR, AFGHANISTAN", region="South Asia",
         field="DISASTER", conf="CONFIRMED", badge_src="AP",
         head="Blast beside school kills 10, hurts about 110",
         dek="Most victims children; a depot holding mining explosives "
             "blew up. Officials blame carelessness.",
         src="AP · BBC · CNN", scene="school", big="10",
         big_sub="KILLED · ~110 HURT", lat=34.5, lon=71.1),
    dict(n=2, place="KYIV, UKRAINE", region="Europe",
         field="WAR", conf="CLAIM", badge_src="MOSCOW",
         head="Russia claims a record 1,246 drones downed",
         dek="Ukraine says 162 launched, 141 downed; 9 killed at Nizhyn. "
             "Kyiv offers a Black Sea ceasefire.",
         src="Reuters · RFE/RL", scene="drones", big="1,246",
         big_sub="DRONES CLAIMED DOWNED · 9 KILLED", lat=50.4, lon=30.5),
    dict(n=3, place="TAIPEI, TAIWAN", region="East Asia",
         field="POLITICS", conf="CONFIRMED", badge_src="REUTERS",
         head="DPP gains in local vote; KMT keeps Taipei",
         dek="Ruling party takes 9 of 22 cities and counties; Chiang beats "
             "Shen 54–46%. 33 warplanes circled the island.",
         src="Reuters · AP", scene="ballot", big="33",
         big_sub="JETS · KMT HOLDS TAIPEI", lat=25.0, lon=121.6),
]

MIDS = [
    dict(n=4, place="MELBOURNE, AUSTRALIA", region="Oceania",
         field="POLITICS", conf="CONFIRMED", badge_src="ABC",
         head="Labor loses Victoria after 12 years",
         dek="Jess Wilson to be the state's first woman premier; "
             "Carroll loses his seat.",
         src="ABC · Reuters", scene="arrow", big="12",
         big_sub="YEARS OF LABOR OVER", lat=-37.8, lon=145.0),
    dict(n=5, place="BRUSSELS, BELGIUM", region="Europe",
         field="POLITICS", conf="CONFIRMED", badge_src="CNBC",
         head="EU leaders fail to agree 2028–2034 budget",
         dek="Ukraine loans of about $64bn at stake; talks resume "
             "in December.",
         src="CNBC · Euronews", scene="stars", big="NO DEAL",
         big_sub="$64BN AT STAKE", lat=50.8, lon=4.4),
    dict(n=6, place="EL HIERRO, SPAIN", region="Europe",
         field="MIGRATION", conf="CONFIRMED", badge_src="EFE",
         head="14 dead on migrant boat off Canaries",
         dek="Boat carrying about 100 found adrift 72 km out; "
             "84 rescued alive.",
         src="EFE · Reuters", scene="boat", big="14",
         big_sub="DEAD · 84 RESCUED", lat=27.8, lon=-18.0),
    dict(n=7, place="MYANMAR", region="SE Asia",
         field="CONFLICT", conf="REPORTED", badge_src="AL JAZEERA",
         head="Airstrike on wedding venue kills about 20",
         dek="Witnesses say children among the dead; a rights group "
             "puts the toll at least 21.",
         src="Al Jazeera · BBC", scene="wedding", big="≈20",
         big_sub="KILLED · WEDDING HIT", lat=21.9, lon=96.0),
    dict(n=8, place="GAZA", region="Middle East",
         field="WAR", conf="REPORTED", badge_src="MSF",
         head="Strike kills two MSF staff in Gaza",
         dek="Doctors Without Borders says its colleagues were killed "
             "in an Israeli strike.",
         src="MSF · Reuters", scene="tent", big="2",
         big_sub="STAFF KILLED", lat=31.5, lon=34.5),
    dict(n=9, place="VRAEM, PERU", region="South America",
         field="DISASTER", conf="CONFIRMED", badge_src="BBC",
         head="Military helicopter crash kills 8",
         dek="The pilot is the sole survivor of the rescue mission "
             "in the coca-growing valley.",
         src="BBC · Reuters", scene="heli", big="8",
         big_sub="KILLED · PILOT SURVIVES", lat=-12.5, lon=-74.0),
    dict(n=10, place="NEW YORK, US", region="North America",
         field="CULTURE", conf="CONFIRMED", badge_src="AP",
         head="Macy's 100th parade marches a day late",
         dek="Storms pushed the centenary parade to Saturday; crowds "
             "line Sixth Avenue.",
         src="AP · NBC", scene="balloon", big="100TH",
         big_sub="PARADE · A DAY LATE", lat=40.9, lon=-73.8),
    dict(n=11, place="NEW YORK, US", region="North America",
         field="MARKETS", conf="CONFIRMED", badge_src="CNBC",
         head="Stocks rebound as AI fears ease",
         dek="S&P 500 +1.6%; Black Friday online sales $13.1bn, "
             "up 11% on last year.",
         src="CNBC · Adobe", scene="chart", big="S&P +1.6%",
         big_sub="WALL ST REBOUNDS", lat=40.5, lon=-74.2),
]

# One-liners 12-48: number, place, text, source, region, lat, lon.
ALSO = [
    (12, "Madrid", "Spain votes Sunday; polls put PP ahead", "Guardian",
     "Europe", 40.4, -3.7),
    (13, "Kyiv", "Ukraine offers Black Sea ceasefire to shield grain", "Reuters",
     "Europe", 50.4, 30.5),
    (14, "Moscow", "462 drones over Moscow region; airports curbed", "Reuters",
     "Europe", 55.8, 37.6),
    (15, "Riyadh", "Coalition downs 4 Houthi missiles aimed south", "SPA",
     "Middle East", 24.7, 46.7),
    (16, "Sanaa", "Houthis claim strikes on Jeddah and Jazan ports", "Houthis",
     "Middle East", 15.4, 44.2),
    (17, "Gulf of Aden", "Armed men quit seized cargo ship; crew safe", "UKMTO",
     "Middle East", 12.5, 45.0),
    (18, "Khasab", "Iran's Guard claims two tankers hit mines", "IRGC",
     "Middle East", 26.2, 56.2),
    (19, "Paris", "S&P cuts France's outlook to negative", "S&P",
     "Europe", 48.9, 2.3),
    (20, "Shanghai", "Stocks jump 3.73%; Hang Seng up 2.1%", "Reuters",
     "East Asia", 31.2, 121.5),
    (21, "Brasília", "Lula names banker Trabuco finance minister", "Reuters",
     "South America", -15.8, -47.9),
    (22, "Oslo", "Norse Atlantic files for bankruptcy", "One Turn",
     "Europe", 59.9, 10.7),
    (23, "Christchurch", "NZ 356 all out; India trail by 240", "IANS",
     "Oceania", -43.5, 172.6),
    (24, "London", "Brentford thrash Man Utd 4-0 at Old Trafford", "Sky Sports",
     "Europe", 51.5, -0.1),
    (25, "Twickenham", "All Blacks beat England 26-8", "Sky Sports",
     "Europe", 51.4, -0.3),
    (26, "Doha", "Pakistan A reach Rising Stars final", "IANS",
     "Middle East", 25.3, 51.5),
    (27, "Canberra", "Matildas beat Colombia 3-1", "ABC",
     "Oceania", -35.3, 149.1),
    (28, "Los Angeles", "USWNT seal World Cup spot, 8-0", "US Soccer",
     "North America", 34.0, -118.2),
    (29, "Lusail", "Russell takes Qatar GP pole", "Sky Sports",
     "Middle East", 25.5, 51.5),
    (30, "Johannesburg", "Africa Finance Corp pledges $2bn", "CNBC Africa",
     "Africa", -26.2, 28.0),
    (31, "Beijing", "Toyota launches extended-range EV in China", "Nikkei",
     "East Asia", 39.9, 116.4),
    (32, "New Delhi", "Trade minister says US deal is close", "Livemint",
     "South Asia", 28.6, 77.2),
    (33, "Maputo", "Eni starts drilling off Mozambique", "World Oil",
     "Africa", -25.9, 32.6),
    (34, "Washington", "Black Friday online sales pass $13bn", "Adobe",
     "North America", 38.9, -77.0),
    (35, "Benghazi", "Libya denies role in Russian-ship strike",
     "African Arguments", "Africa", 32.1, 20.1),
    (36, "Tigray", "Tigrayans in west fear abuses, displacement", "Arab News",
     "Africa", 13.5, 39.5),
    (37, "Mombasa", "Ex-Kenyan governor jailed 25 years for murder", "BBC",
     "Africa", -4.0, 39.7),
    (38, "Rome", "Ex-police chief denied mafia claims before death", "BBC",
     "Europe", 41.9, 12.5),
    (39, "London", "Kenyan man says Met Police ruined his life", "BBC",
     "Europe", 51.5, -0.1),
    (40, "London", "Chicken Shop Date bows out with cinema finale", "BBC",
     "Europe", 51.5, -0.1),
    (41, "Seattle", "Amazon's new Kindle brings back page-turn buttons", "Amazon",
     "North America", 47.6, -122.3),
    (42, "London", "Cyber incident hits UK benefits system", "DWP",
     "Europe", 51.5, -0.1),
    (43, "Auckland", "NZ name seven-man pace attack for Australia", "IANS",
     "Oceania", -36.8, 174.8),
    (44, "Mumbai", "Rohit: Mumbai Indians 'need a direction'", "Cricinfo",
     "South Asia", 19.1, 72.9),
    (45, "Melbourne", "Tryon's 56 off 17 sends Renegades to WBBL final",
     "Cricinfo", "Oceania", -37.8, 145.0),
    (46, "Kuala Lumpur", "Indonesia women win T20 tri-series final", "ACC",
     "SE Asia", 3.1, 101.7),
    (47, "Colombo", "Sri Lanka A beat India A by 8 wickets", "ACC",
     "South Asia", 6.9, 79.9),
    (48, "Seattle", "Garmin watch hits $300, lowest price of 2026", "Amazon",
     "North America", 47.6, -122.3),
]

UTC_STRIP = [
    ("OVERNIGHT", "1,246 drones downed"),
    ("05:30 UTC", "School blast kills 10"),
    ("09:00", "Taiwan votes; jets fly"),
    ("AFTERNOON", "Labor loses Victoria"),
    ("AFTERNOON", "EU budget talks fail"),
    ("EVENING", "Black Friday $13.1bn"),
    ("EVENING", "All Blacks beat England"),
]

NUMBERS = [
    ("10", "killed at Afghan school"),
    ("1,246", "drones Russia claims downed"),
    ("33", "Chinese warplanes near Taiwan"),
    ("$13.1bn", "US Black Friday online sales"),
    ("+3.73%", "Shanghai stocks jump"),
    ("14", "dead off the Canary Islands"),
]

DATE_CHECK_OUT = (
    "Berlin: Germany passes record €565bn budget (Thu 27 Nov) · Valencia: "
    "Márquez quits MotoGP (Fri 27 Nov) · Frankfurt: De Cos confirmed as next "
    "ECB chief (Fri 27 Nov) · San José: Costa Rica bars Albanese (Fri 27 Nov) · "
    "Caracas: Venezuela repeals opposition ban (Fri 27 Nov) · Rome: UN names "
    "16 hunger hotspots (Fri 27 Nov) · Washington: Cloud One hack "
    "(Fri 27 Nov) · Kuwait City: drone strike; Italy blames Iran "
    "(Fri 27 Nov) · Gulf: US disables ship in Iran blockade (Fri 27 Nov) · "
    "Mombasa: Mackenzie convicted over 123 deaths (Fri 27 Nov) · Ottawa: "
    "Quebec symbols ban upheld (Fri 27 Nov) · Severodvinsk: Perm submarine "
    "commissioned (Fri 27 Nov) · Tokyo: Malinin world record 114.81 "
    "(Fri 27 Nov) · London: UK net migration 77,000 (Thu 26 Nov)"
)
DATE_CHECK_NEXT = (
    "Madrid — Spain general election (Sun 29 Nov) · Valencia — Márquez "
    "farewell race (Sun 29 Nov) · Vienna — OPEC+ meets on output "
    "(Sun 29 Nov) · Brussels — EU budget talks resume (Dec)"
)

# ---- world map shapes (rough lon/lat outlines, equirectangular) ---------
CONTINENTS = [
    # North America
    [(-168, 66), (-140, 70), (-120, 72), (-95, 80), (-75, 73), (-60, 60),
     (-55, 47), (-70, 42), (-75, 35), (-80, 26), (-90, 21), (-97, 16),
     (-92, 14), (-83, 9), (-79, 9), (-85, 12), (-95, 16), (-105, 20),
     (-110, 24), (-117, 33), (-125, 40), (-125, 49), (-135, 58),
     (-155, 60), (-168, 66)],
    # South America
    [(-79, 9), (-72, 12), (-62, 10), (-52, 5), (-50, 0), (-44, -3),
     (-35, -8), (-40, -20), (-48, -28), (-58, -35), (-65, -40), (-70, -52),
     (-73, -50), (-70, -30), (-70, -18), (-77, -12), (-81, -5), (-79, 9)],
    # Africa
    [(-17, 15), (-10, 30), (-5, 35), (10, 37), (20, 32), (30, 31),
     (35, 28), (43, 12), (51, 11), (48, 2), (40, -10), (35, -18),
     (28, -33), (18, -35), (12, -18), (9, 4), (-8, 4), (-17, 15)],
    # Eurasia
    [(-10, 36), (-9, 43), (-2, 48), (-5, 50), (0, 51), (5, 53), (8, 57),
     (10, 59), (18, 56), (21, 55), (24, 58), (28, 60), (30, 62), (35, 65),
     (45, 68), (55, 68), (68, 73), (75, 73), (90, 75), (110, 76),
     (130, 72), (150, 70), (170, 67), (178, 65), (170, 60), (162, 56),
     (158, 52), (150, 60), (142, 55), (140, 45), (135, 35), (130, 33),
     (127, 35), (122, 38), (120, 32), (115, 23), (108, 18), (105, 10),
     (100, 8), (98, 12), (95, 16), (92, 21), (88, 22), (80, 15),
     (77, 8), (73, 20), (68, 23), (62, 25), (57, 26), (52, 28),
     (48, 30), (44, 29), (40, 36), (36, 36), (30, 36), (26, 38),
     (22, 37), (19, 40), (15, 44), (12, 44), (8, 44), (3, 43),
     (-1, 38), (-9, 37), (-10, 36)],
    # Australia
    [(113, -22), (114, -30), (115, -35), (124, -33), (132, -32), (137, -35),
     (140, -38), (146, -39), (150, -37), (153, -32), (153, -27),
     (146, -19), (142, -11), (135, -12), (130, -13), (126, -14),
     (122, -17), (118, -20), (113, -22)],
    # Greenland
    [(-45, 60), (-30, 68), (-20, 70), (-25, 76), (-40, 80), (-55, 76),
     (-58, 70), (-52, 64), (-45, 60)],
    # United Kingdom
    [(-5, 50), (-3, 53), (-5, 56), (-3, 58), (-1, 57), (0, 53), (-5, 50)],
    # Japan
    [(130, 31), (132, 33), (135, 34), (137, 35), (139, 37), (141, 39),
     (143, 42), (145, 44), (142, 44), (140, 41), (138, 38), (136, 36),
     (133, 34), (130, 31)],
    # New Zealand
    [(167, -45), (170, -43), (173, -41), (175, -38), (177, -38),
     (174, -41), (171, -43), (167, -45)],
    # Taiwan
    [(120, 22), (121, 23), (121, 25), (120, 25), (120, 22)],
]

# ---- flat illustrations ---------------------------------------------------
def _burst(d, cx, cy, r, fill):
    """Starburst: alternating long/short spikes around a centre."""
    import math
    pts = []
    for i in range(16):
        ang = math.pi * i / 8
        rr = r if i % 2 == 0 else r * 0.45
        pts.append((cx + rr * math.cos(ang), cy + rr * math.sin(ang)))
    d.polygon(pts, fill=fill)


def paint_scene(d, kind, x, y, w, h, story):
    """Draw one flat informative scene inside (x, y, w, h)."""
    if kind == "school":
        d.rectangle([x, y, x + w, y + h], fill=(58, 48, 38))
        d.ellipse([x + w - 52, y + 8, x + w - 22, y + 38], fill=GOLD)
        # schoolhouse
        d.rectangle([x + 14, y + h - 42, x + 86, y + h - 8], fill=(196, 164, 120))
        d.polygon([(x + 8, y + h - 42), (x + 50, y + h - 62),
                   (x + 92, y + h - 42)], fill=(122, 62, 40))
        for wx in (x + 24, x + 46, x + 68):
            d.rectangle([wx, y + h - 34, wx + 12, y + h - 20], fill=(40, 40, 60))
        d.rectangle([x + 44, y + h - 18, x + 56, y + h - 8], fill=(60, 40, 26))
        # blast burst at the depot, right of the school
        _burst(d, x + w - 78, y + h - 30, 26, (255, 170, 40))
        _burst(d, x + w - 78, y + h - 30, 14, (255, 230, 120))
        d.ellipse([x + w - 84, y + h - 36, x + w - 72, y + h - 24],
                  fill=(255, 255, 255))
    elif kind == "drones":
        d.rectangle([x, y, x + w, y + h], fill=(16, 24, 54))
        d.ellipse([x + w - 46, y + 6, x + w - 18, y + 34], fill=(240, 236, 210))
        # skyline
        import random
        rnd = random.Random(28)
        bx = x + 6
        while bx < x + w - 10:
            bw = rnd.randint(12, 22)
            bh = rnd.randint(18, 48)
            d.rectangle([bx, y + h - bh, bx + bw, y + h], fill=(32, 44, 84))
            for wy in range(y + h - bh + 5, y + h - 4, 9):
                if rnd.random() < 0.5:
                    d.rectangle([bx + 3, wy, bx + 7, wy + 4], fill=(255, 210, 90))
            bx += bw + 3
        # drones: dots with dotted trails
        for dx, dy in ((0.55, 0.18), (0.70, 0.30), (0.85, 0.14), (0.62, 0.42)):
            px, py = x + w * dx, y + h * dy
            for t in range(0, 18, 4):
                d.ellipse([px - t - 1, py - 1, px - t + 1, py + 1],
                          fill=(255, 220, 120))
            d.ellipse([px - 3, py - 3, px + 3, py + 3], fill=(255, 255, 255))
    elif kind == "ballot":
        d.rectangle([x, y, x + w, y + h], fill=(28, 68, 150))
        # jets: white triangles with trails
        for jx, jy, s in ((0.55, 0.22, 1.0), (0.72, 0.38, 0.8), (0.86, 0.16, 0.9)):
            px, py = x + w * jx, y + h * jy
            d.polygon([(px, py - 7 * s), (px + 22 * s, py), (px, py + 7 * s)],
                      fill=(255, 255, 255))
            d.line([px - 26 * s, py, px - 4 * s, py], fill=(255, 255, 255),
                   width=2)
        # ballot box with a green tick, kept clear of the overlay text
        d.rectangle([x + 12, y + h - 36, x + 66, y + h - 6], fill=(255, 255, 255))
        d.rectangle([x + 6, y + h - 46, x + 72, y + h - 34], fill=(220, 226, 240))
        d.line([x + 24, y + h - 22, x + 34, y + h - 12, x + 56, y + h - 30],
               fill=(34, 139, 34), width=5)
    elif kind == "arrow":
        d.rectangle([x, y, x + w, y + h], fill=NAVY2)
        # big red down arrow
        ax, ay = x + w - 62, y + 6
        d.polygon([(ax, ay), (ax + 34, ay), (ax + 34, ay + 20),
                   (ax + 48, ay + 20), (ax + 17, ay + 44),
                   (ax - 14, ay + 20), (ax, ay + 20)], fill=RED)
        # small ballot box
        d.rectangle([x + 10, y + h - 26, x + 44, y + h - 6], fill=(255, 255, 255))
        d.rectangle([x + 6, y + h - 31, x + 48, y + h - 23], fill=(220, 226, 240))
    elif kind == "stars":
        d.rectangle([x, y, x + w, y + h], fill=(16, 40, 110))
        import math
        cx, cy, r = x + w - 34, y + h / 2, 18
        for i in range(12):
            ang = 2 * math.pi * i / 12 - math.pi / 2
            sx, sy = cx + r * math.cos(ang), cy + r * math.sin(ang)
            d.ellipse([sx - 2, sy - 2, sx + 2, sy + 2], fill=GOLD)
        d.line([cx - 12, cy - 12, cx + 12, cy + 12], fill=RED, width=4)
        d.line([cx - 12, cy + 12, cx + 12, cy - 12], fill=RED, width=4)
    elif kind == "boat":
        d.rectangle([x, y, x + w, y + h], fill=(70, 130, 180))
        for wy in (y + h - 14, y + h - 8):
            d.line([x + 4, wy, x + w - 4, wy], fill=(255, 255, 255), width=2)
        # small boat with mast
        bx, by = x + w - 78, y + h - 30
        d.polygon([(bx, by), (bx + 52, by), (bx + 44, by + 12),
                   (bx + 8, by + 12)], fill=(122, 62, 40))
        d.line([bx + 26, by, bx + 26, by - 22], fill=(60, 40, 26), width=3)
        d.polygon([(bx + 28, by - 22), (bx + 28, by - 4), (bx + 44, by - 4)],
                  fill=(255, 255, 255))
    elif kind == "wedding":
        d.rectangle([x, y, x + w, y + h], fill=(240, 232, 214))
        # arch with flowers
        ax, ay = x + w - 62, y + 8
        d.arc([ax, ay, ax + 44, ay + 40], 180, 360, fill=(180, 140, 90),
              width=4)
        d.line([ax, ay + 20, ax, ay + 40], fill=(180, 140, 90), width=4)
        d.line([ax + 44, ay + 20, ax + 44, ay + 40], fill=(180, 140, 90),
               width=4)
        for fx, fy in ((ax + 4, ay + 6), (ax + 22, ay - 2), (ax + 40, ay + 6),
                       (ax, ay + 22), (ax + 44, ay + 22)):
            d.ellipse([fx - 3, fy - 3, fx + 3, fy + 3], fill=(220, 120, 160))
        # dark burst, bottom left, clear of the overlay text
        _burst(d, x + 16, y + h - 12, 10, (60, 60, 60))
    elif kind == "tent":
        d.rectangle([x, y, x + w, y + h], fill=(120, 160, 110))
        # medical tent
        tx, ty = x + w - 70, y + h - 34
        d.polygon([(tx, ty), (tx + 56, ty), (tx + 44, ty - 22),
                   (tx + 12, ty - 22)], fill=(255, 255, 255))
        d.rectangle([tx + 24, ty - 16, tx + 32, ty - 2], fill=RED)
        d.rectangle([tx + 19, ty - 11, tx + 37, ty - 7], fill=RED)
        d.line([x + 6, y + h - 4, x + w - 6, y + h - 4], fill=(90, 120, 80),
               width=3)
    elif kind == "heli":
        d.rectangle([x, y, x + w, y + h], fill=(150, 190, 210))
        # mountains
        d.polygon([(x, y + h), (x + 30, y + 12), (x + 60, y + h)],
                  fill=(110, 130, 150))
        d.polygon([(x + 40, y + h), (x + 78, y + 6), (x + w, y + h)],
                  fill=(90, 110, 130))
        d.polygon([(x + 66, y + 18), (x + 78, y + 6), (x + 90, y + 18)],
                  fill=(255, 255, 255))
        # helicopter silhouette
        hx, hy = x + w - 66, y + 12
        d.ellipse([hx, hy + 6, hx + 34, hy + 20], fill=(40, 40, 40))
        d.line([hx + 32, hy + 12, hx + 52, hy + 8], fill=(40, 40, 40), width=3)
        d.line([hx + 2, hy + 4, hx + 32, hy + 4], fill=(40, 40, 40), width=2)
        d.line([hx + 16, hy + 20, hx + 12, hy + 28], fill=(40, 40, 40),
               width=2)
        d.line([hx + 24, hy + 20, hx + 28, hy + 28], fill=(40, 40, 40),
               width=2)
    elif kind == "balloon":
        d.rectangle([x, y, x + w, y + h], fill=(150, 195, 225))
        # skyline
        for sx, sh in ((x + 4, 12), (x + 20, 18), (x + 38, 10), (x + 54, 16)):
            d.rectangle([sx, y + h - sh, sx + 14, y + h], fill=(90, 110, 140))
        # striped balloon
        bx, by = x + w - 52, y + 4
        d.ellipse([bx, by, bx + 34, by + 30], fill=(220, 60, 50))
        d.ellipse([bx + 11, by, bx + 23, by + 30], fill=(255, 255, 255))
        d.line([bx + 14, by + 30, bx + 12, by + 38], fill=(60, 60, 60), width=2)
        d.line([bx + 20, by + 30, bx + 22, by + 38], fill=(60, 60, 60), width=2)
        d.rectangle([bx + 10, by + 38, bx + 24, by + 44], fill=(122, 82, 40))
        # confetti
        for cx, cy, c in ((x + 8, y + 8, RED), (x + 22, y + 16, GOLD),
                          (x + 40, y + 6, TEAL), (x + 62, y + 12, RED),
                          (x + 76, y + 6, GOLD)):
            d.rectangle([cx, cy, cx + 4, cy + 2], fill=c)
    elif kind == "chart":
        d.rectangle([x, y, x + w, y + h], fill=(18, 110, 70))
        # bars
        for i, bh in enumerate((10, 16, 12, 22, 18, 30, 26)):
            bx = x + 8 + i * 11
            d.rectangle([bx, y + h - 6 - bh, bx + 7, y + h - 6],
                        fill=(120, 200, 160))
        # rising line
        pts = [(x + 8, y + h - 16), (x + 30, y + h - 26), (x + 52, y + h - 20),
               (x + 74, y + h - 32), (x + w - 10, y + h - 42)]
        d.line(pts, fill=(255, 255, 255), width=3)
        for px, py in pts:
            d.ellipse([px - 3, py - 3, px + 3, py + 3], fill=GOLD)

# ---- layout -----------------------------------------------------------------
def draw_topbar(d):
    d.rectangle([0, 0, W, 22], fill=NAVY)
    d.text((MARGIN, 5), "THE WORLD IN ONE DAY", font=F["bar"], fill=GOLD)
    right = ("48 STORIES · 9 REGIONS · 12 FIELDS · EVERY ONE FROM "
             "SATURDAY 28 NOVEMBER 2026")
    d.text((W - MARGIN - text_w(d, right, F["bar_sm"]), 6), right,
           font=F["bar_sm"], fill=(255, 255, 255))


def draw_masthead(d):
    title = "Saturday 28 November 2026"
    centre(d, 0, 26, W, title, F["mast"], NAVY)
    sub = ("Blast kills 10 beside Afghan school  ◆  Taiwan votes under "
           "Chinese jets  ◆  Russia claims 1,246 drones downed")
    centre(d, 0, 88, W, sub, F["mast_sub"], RED)


def draw_utc(d, y0):
    d.rectangle([MARGIN, y0, MARGIN + CW, y0 + 42], fill=NAVY)
    d.text((MARGIN + 8, y0 + 13), "THE DAY\nIN UTC", font=F["bar_sm"],
           fill=GOLD)
    x0 = MARGIN + 92
    cw = (CW - 92) // 7
    for i, (t, ev) in enumerate(UTC_STRIP):
        x = x0 + i * cw
        if i:
            d.line([x, y0 + 5, x, y0 + 37], fill=(90, 110, 150), width=1)
        d.text((x + 6, y0 + 4), t, font=F["utc_t"], fill=GOLD)
        for j, ln in enumerate(wrap(d, ev, F["utc_e"], cw - 12)):
            d.text((x + 6, y0 + 20 + j * 11), ln, font=F["utc_e"],
                   fill=(255, 255, 255))


def draw_numbers(d, y0):
    d.line([MARGIN, y0, MARGIN + CW, y0], fill=NAVY, width=2)
    d.line([MARGIN, y0 + 44, MARGIN + CW, y0 + 44], fill=NAVY, width=2)
    cw = CW // 6
    for i, (big, lab) in enumerate(NUMBERS):
        x = MARGIN + i * cw
        if i:
            d.line([x, y0 + 5, x, y0 + 39], fill=(200, 190, 170), width=1)
        centre(d, x, y0 + 2, cw, big, F["num_big"], NAVY)
        for j, ln in enumerate(wrap(d, lab, F["num_lab"], cw - 10)):
            centre(d, x, y0 + 30 + j * 10, cw, ln, F["num_lab"], GREY)


def num_circle(d, cx, cy, n, colour):
    d.ellipse([cx - 9, cy - 9, cx + 9, cy + 9], fill=(255, 255, 255),
              outline=colour, width=2)
    s = str(n)
    d.text((cx - text_w(d, s, F["pin"]) / 2, cy - 6), s, font=F["pin"],
           fill=NAVY)


def draw_lead(d, s, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=PAPER, outline=NAVY, width=1)
    paint_scene(d, s["scene"], x + 1, y + 1, w - 2, 96, s)
    col = REGION_COLOURS[s["region"]]
    # big overlay on the scene, white with a navy stroke so it reads anywhere
    d.text((x + 10, y + 8), s["big"], font=F["big_l"], fill=(255, 255, 255),
           stroke_width=2, stroke_fill=NAVY)
    d.text((x + 10, y + 40), s["big_sub"], font=F["kick"],
           fill=(255, 255, 255), stroke_width=2, stroke_fill=NAVY)
    ky = y + 102
    num_circle(d, x + 14, ky + 6, s["n"], col)
    px = x + 28
    # kicker line: place text, then the confidence badge at the right edge
    label = "%s · %s" % (s["conf"], s["badge_src"])
    bw = int(text_w(d, label, F["badge"])) + 8
    badge(d, x + w - 8 - bw, ky, label, CONF_COLOUR[s["conf"]])
    place = s["place"]
    pf, _ = fit_font(d, place, "DejaVuSans-Bold.ttf", 9,
                     x + w - 8 - bw - px - 6)
    d.text((px, ky + 1), place, font=pf, fill=col)
    hy = y + 120
    for j, ln in enumerate(wrap(d, s["head"], F["head_l"], w - 16)[:2]):
        d.text((x + 8, hy + j * 21), ln, font=F["head_l"], fill=INK)
    dy = y + 164
    for j, ln in enumerate(wrap(d, s["dek"], F["dek_l"], w - 16)[:2]):
        d.text((x + 8, dy + j * 12), ln, font=F["dek_l"], fill=(60, 60, 60))
    d.text((x + 8, y + h - 13), s["src"], font=F["src"], fill=GREY)


def draw_mid(d, s, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=PAPER, outline=NAVY, width=1)
    paint_scene(d, s["scene"], x + 1, y + 1, w - 2, 52, s)
    col = REGION_COLOURS[s["region"]]
    d.text((x + 8, y + 5), s["big"], font=F["big_m"], fill=(255, 255, 255),
           stroke_width=2, stroke_fill=NAVY)
    d.text((x + 8, y + 26), s["big_sub"], font=F["badge"],
           fill=(255, 255, 255), stroke_width=1, stroke_fill=NAVY)
    ky = y + 58
    num_circle(d, x + 12, ky + 6, s["n"], col)
    px = x + 26
    label = "%s · %s" % (s["conf"], s["badge_src"])
    bw = int(text_w(d, label, F["badge"])) + 8
    badge(d, x + w - 6 - bw, ky, label, CONF_COLOUR[s["conf"]])
    pf, _ = fit_font(d, s["place"], "DejaVuSans-Bold.ttf", 9,
                     x + w - 6 - bw - px - 4)
    d.text((px, ky + 1), s["place"], font=pf, fill=col)
    hy = y + 74
    for j, ln in enumerate(wrap(d, s["head"], F["head_m"], w - 14)[:2]):
        d.text((x + 7, hy + j * 16), ln, font=F["head_m"], fill=INK)
    dy = y + 108
    for j, ln in enumerate(wrap(d, s["dek"], F["dek_m"], w - 14)[:2]):
        d.text((x + 7, dy + j * 11), ln, font=F["dek_m"], fill=(60, 60, 60))
    d.text((x + 7, y + h - 12), s["src"], font=F["src"], fill=GREY)


def draw_map(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=PAPER, outline=NAVY, width=1)
    d.text((x + 8, y + 4), "WHERE IT HAPPENED — pin = story number",
           font=F["sect"], fill=NAVY)
    mx, my, mw, mh = x + 6, y + 20, w - 12, h - 52
    d.rectangle([mx, my, mx + mw, my + mh], fill=OCEAN)
    # equirectangular projection, uniform scale, centred
    lon0, lon1, lat0, lat1 = -170, 190, 78, -58
    sc = min(mw / (lon1 - lon0), mh / (lat0 - lat1))
    ox = mx + (mw - (lon1 - lon0) * sc) / 2
    oy = my + (mh - (lat0 - lat1) * sc) / 2

    def proj(lon, lat):
        return ox + (lon - lon0) * sc, oy + (lat0 - lat) * sc

    for poly in CONTINENTS:
        d.polygon([proj(lon, lat) for lon, lat in poly], fill=LAND,
                  outline=LAND_EDGE)
    # small dots for the one-liner stories
    for (n, place, text, src, region, lat, lon) in ALSO:
        px, py = proj(lon, lat)
        r = 2.5
        d.ellipse([px - r, py - r, px + r, py + r],
                  fill=REGION_COLOURS[region])
    # numbered pins for the 11 card stories
    offsets = {10: (-3, -13), 11: (13, 7)}
    for s in LEADS + MIDS:
        px, py = proj(s["lon"], s["lat"])
        dx, dy = offsets.get(s["n"], (0, 0))
        if (dx, dy) != (0, 0):
            d.line([px, py, px + dx, py + dy], fill=NAVY, width=1)
        num_circle(d, px + dx, py + dy, s["n"], REGION_COLOURS[s["region"]])
    # region legend with counts, wrapped to fit the box width
    counts = {}
    for s in LEADS + MIDS:
        counts[s["region"]] = counts.get(s["region"], 0) + 1
    for (n, place, text, src, region, lat, lon) in ALSO:
        counts[region] = counts.get(region, 0) + 1
    order = sorted(counts, key=lambda r: -counts[r])
    legend = ["%s %d" % (r, counts[r]) for r in order]
    rows, cur, cur_w = [], "", 0
    for lab in legend:
        add = (18 + int(text_w(d, lab, F["map_lab"]))) if cur else (
            18 + int(text_w(d, lab, F["map_lab"])))
        if cur and cur_w + add > w - 16:
            rows.append(cur)
            cur, cur_w = lab, add
        else:
            cur = (cur + "   " + lab) if cur else lab
            cur_w += add
    if cur:
        rows.append(cur)
    for ri, row in enumerate(rows[:2]):
        lx = x + 8
        ly = y + h - 26 + ri * 11
        for lab in row.split("   "):
            region = lab.rsplit(" ", 1)[0]
            d.ellipse([lx, ly + 1, lx + 7, ly + 8],
                      fill=REGION_COLOURS[region])
            d.text((lx + 10, ly), lab, font=F["map_lab"], fill=INK)
            lx += 10 + int(text_w(d, lab, F["map_lab"])) + 8


def draw_also(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=PAPER, outline=NAVY, width=1)
    d.text((x + 8, y + 4), "ALSO ON SATURDAY 28 NOVEMBER — 37 MORE STORIES",
           font=F["sect"], fill=NAVY)
    col_w = (w - 16 - 10) // 2
    row_h = 9.0
    top = y + 20
    for i, item in enumerate(ALSO):
        n, place, text, src, region, lat, lon = item
        col = i // 19
        row = i % 19
        lx = x + 8 + col * (col_w + 10)
        ly = top + row * row_h
        head = "%d %s: " % (n, place)
        tail = " — %s" % src
        # shrink the font, then trim the text, until the line fits
        size = 8
        font = _font("DejaVuSans.ttf", size)
        bfont = _font("DejaVuSans-Bold.ttf", size)
        while size > 6:
            tw = (text_w(d, head, bfont) + text_w(d, text, font)
                  + text_w(d, tail, font))
            if tw <= col_w:
                break
            size -= 1
            font = _font("DejaVuSans.ttf", size)
            bfont = _font("DejaVuSans-Bold.ttf", size)
        while (text_w(d, head, bfont) + text_w(d, text, font)
               + text_w(d, tail, font) > col_w and len(text) > 8):
            text = text[:-2].rstrip() + "…"
        d.text((lx, ly), head, font=bfont, fill=REGION_COLOURS[region])
        tx = lx + text_w(d, head, bfont)
        d.text((tx, ly), text, font=font, fill=INK)
        d.text((tx + text_w(d, text, font), ly), tail, font=font, fill=GREY)


def draw_datecheck(d, y0, h):
    d.rectangle([MARGIN, y0, MARGIN + CW, y0 + h], fill=PAPER,
                outline=NAVY, width=1)
    d.rectangle([MARGIN, y0, MARGIN + 92, y0 + h], fill=RED)
    d.text((MARGIN + 8, y0 + 12), "DATE", font=F["dc_h"], fill=(255, 255, 255))
    d.text((MARGIN + 8, y0 + 26), "CHECK", font=F["dc_h"],
           fill=(255, 255, 255))
    tx = MARGIN + 100
    tw = MARGIN + CW - 8 - tx
    lines = wrap(d, "Left out — first reported on another day: "
                 + DATE_CHECK_OUT, F["dc"], tw)
    lines += wrap(d, "Not yet: " + DATE_CHECK_NEXT, F["dc"], tw)
    for j, ln in enumerate(lines[:5]):
        d.text((tx, y0 + 4 + j * 10), ln, font=F["dc"], fill=INK)


def draw_footer(d, y0):
    left = ("CONFIRMED 2+ outlets · OFFICIAL on the record · REPORTED one "
            "outlet · CLAIM one side's word")
    d.text((MARGIN, y0), left, font=F["foot"], fill=GREY)
    right = "Times UTC; c. = approximate · pictures and map drawn in code, not photos"
    d.text((W - MARGIN - text_w(d, right, F["foot"]), y0), right,
           font=F["foot"], fill=GREY)


def build():
    img = Image.new("RGB", (W, H), CREAM)
    d = ImageDraw.Draw(img)
    draw_topbar(d)
    draw_masthead(d)
    draw_utc(d, 112)
    draw_numbers(d, 158)
    # three lead cards
    lw = (CW - 2 * 9) // 3
    for i, s in enumerate(LEADS):
        draw_lead(d, s, MARGIN + i * (lw + 9), 206, lw, 206)
    # section header
    d.text((MARGIN, 418), "THE DAY IN EIGHT MORE — Saturday's other big "
           "stories, across nine regions", font=F["sect"], fill=NAVY)
    d.text((W - MARGIN - text_w(d, "8 stories · 8 regions", F["foot"]), 420),
           "8 stories · 8 regions", font=F["foot"], fill=GREY)
    # eight mid cards, 4 x 2
    mw = (CW - 3 * 7) // 4
    for i, s in enumerate(MIDS):
        col, row = i % 4, i // 4
        draw_mid(d, s, MARGIN + col * (mw + 7), 436 + row * 154, mw, 146)
    # bottom band: map + also list
    draw_map(d, MARGIN, 742, 496, 196)
    draw_also(d, MARGIN + 496 + 8, 742, CW - 496 - 8, 196)
    draw_datecheck(d, 942, 54)
    draw_footer(d, 1002)
    img.save(OUT)
    print("wrote", OUT, img.size)


if __name__ == "__main__":
    build()
