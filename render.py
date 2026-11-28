#!/usr/bin/env python3
"""Saturday 28 November 2026 in one picture — dense newspaper front page.

Draws everything in code with Pillow (flat shapes, no photos). Deterministic:
same input -> byte-identical PNG. Run locally:  python3 render.py  (needs Pillow; writes output/entry.png,
which is committed as entry.png). The graded program is main.py (stdlib only).
"""
import hashlib
import os
from PIL import Image, ImageDraw, ImageFont

W, H = 1024, 1024
HERE = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.environ.get("MAKEFUN_OUTPUT_DIR") or os.path.join(HERE, "output")
OUT = os.path.join(OUT_DIR, "entry.png")

# ---------------------------------------------------------------- palette
CREAM   = (247, 241, 222)
PAPER   = (252, 248, 236)
NAVY    = (20, 38, 74)
NAVY2   = (32, 56, 102)
RED     = (179, 35, 27)
INK     = (26, 26, 26)
GREY    = (90, 88, 80)
LGREY   = (200, 194, 178)
CARD_BG = (255, 253, 245)
MAP_BG  = (214, 228, 226)
LAND    = (196, 178, 140)
LAND2   = (178, 158, 118)
SEA     = (214, 228, 226)

# region colours (also used for pins, kickers, legend)
REG = {
    "Europe":       (36, 86, 166),
    "Middle East":  (179, 35, 27),
    "North America":(30, 125, 70),
    "Latin America":(184, 134, 11),
    "Africa":       (106, 61, 154),
    "East Asia":    (194, 24, 91),
    "South Asia":   (15, 118, 110),
    "SE Asia":      (211, 84, 0),
    "Oceania":      (141, 110, 99),
}

# ---------------------------------------------------------------- fonts
# Round-3 fix (2026-11-28): the grader image does not ship the fonts this
# entry needs — round 1 used LiberationSerif-Italic, round 2 relied on the
# system DejaVu dir, and both grader runs exited 1. The 4 DejaVu files used
# here are bundled in fonts/ next to main.py and loaded from there first,
# so the render no longer depends on any system font directory. A system
# path is kept only as a fallback for local runs if fonts/ is absent.
FD = os.path.join(HERE, "fonts")
FD_SYS = "/usr/share/fonts/truetype/dejavu"
def F(name, size):
    _p = os.path.join(FD, name)
    if not os.path.exists(_p):
        _p = os.path.join(FD_SYS, name)
    return ImageFont.truetype(_p, size)

SERIF      = lambda s: F("DejaVuSerif-Bold.ttf", s)
def SERIF_IT(s):
    # No italic serif is bundled (DejaVuSerif-Italic is not installed here);
    # the regular serif is the same family and always present in fonts/.
    return F("DejaVuSerif.ttf", s)
SERIF_REG  = lambda s: F("DejaVuSerif.ttf", s)
SANS       = lambda s: F("DejaVuSans.ttf", s)
SANS_B     = lambda s: F("DejaVuSans-Bold.ttf", s)

# ---------------------------------------------------------------- text helpers
def tw(draw, text, font):
    b = draw.textbbox((0, 0), text, font=font)
    return b[2] - b[0]

def th(draw, text, font):
    b = draw.textbbox((0, 0), text, font=font)
    return b[3] - b[1]

def wrap(draw, text, font, width):
    """Greedy word wrap; returns list of lines."""
    lines, cur = [], ""
    for word in text.split(" "):
        trial = (cur + " " + word).strip()
        if tw(draw, trial, font) <= width or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines

def fit_lines(draw, text, font, width, max_lines, shrink_to=7):
    """Wrap text to max_lines, shrinking the font if needed (down to
    shrink_to), then truncating with an ellipsis. Returns (font, lines):
    callers MUST draw with the returned font, or the text will overflow."""
    f = font
    while True:
        lines = wrap(draw, text, f, width)
        if len(lines) <= max_lines or f.size <= shrink_to:
            break
        f = ImageFont.truetype(f.path, f.size - 1)
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        while lines and tw(draw, lines[-1] + "…", f) > width:
            lines[-1] = lines[-1][:-1]
        lines[-1] = lines[-1].rstrip() + "…"
    return f, lines

def draw_lines(draw, lines, x, y, font, fill, leading=None):
    lh = leading or int(font.size * 1.18)
    for ln in lines:
        draw.text((x, y), ln, font=font, fill=fill)
        y += lh
    return y

def badge(draw, x, y, text, color, size=8):
    """Confidence badge: coloured pill with white bold text. Returns width."""
    f = SANS_B(size)
    w = tw(draw, text, f) + 10
    h = 13 if size >= 8 else 12
    draw.rounded_rectangle([x, y, x + w, y + h], radius=6, fill=color)
    draw.text((x + 5, y + 2), text, font=f, fill=(255, 255, 255))
    return w

def badge_right(draw, x_right, y, text, color, max_w, size=8):
    """Right-aligned badge, shrinking/truncating text to fit max_w."""
    f = SANS_B(size)
    t = text
    while tw(draw, t, f) + 10 > max_w and len(t) > 8:
        t = t[:-1]
    if tw(draw, t, f) + 10 > max_w:
        t = t[:-1].rstrip() + "…"
    w = tw(draw, t, f) + 10
    badge(draw, x_right - w, y, t, color, size=size)
    return w

def num_disc(draw, cx, cy, n, color, r=9):
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=color,
                 outline=(255, 255, 255), width=1)
    f = SANS_B(9)
    t = str(n)
    draw.text((cx - tw(draw, t, f) / 2, cy - 5), t, font=f, fill=(255, 255, 255))

# ---------------------------------------------------------------- world map
# Simplified continent outlines as (lon, lat) polygons, equirectangular.
NA = [(-168,66),(-165,60),(-158,58),(-152,60),(-140,60),(-135,57),(-130,54),
      (-125,49),(-124,42),(-120,34),(-114,29),(-110,24),(-105,20),(-97,16),
      (-94,17),(-90,14),(-86,12),(-83,9),(-80,8),(-79,9),(-81,13),(-84,16),
      (-87,21),(-90,21),(-91,19),(-96,19),(-97,26),(-93,30),(-89,30),(-84,30),
      (-81,26),(-80,32),(-76,35),(-75,39),(-74,40),(-70,42),(-68,45),(-65,44),
      (-60,47),(-55,47),(-53,50),(-56,52),(-60,55),(-65,58),(-68,58),(-72,62),
      (-78,62),(-85,66),(-92,66),(-95,69),(-110,68),(-125,70),(-140,70),
      (-155,71),(-165,68)]
GREENLAND = [(-55,60),(-50,60),(-43,60),(-40,64),(-32,68),(-25,70),(-20,70),
             (-22,76),(-30,80),(-45,81),(-58,78),(-60,74),(-55,70),(-53,64)]
SA = [(-79,9),(-77,4),(-80,-3),(-81,-6),(-77,-12),(-72,-18),(-70,-23),(-70,-30),
      (-72,-37),(-73,-44),(-74,-50),(-70,-54),(-66,-55),(-68,-52),(-65,-45),
      (-62,-41),(-58,-35),(-52,-33),(-48,-28),(-41,-23),(-39,-17),(-35,-9),
      (-35,-6),(-40,-3),(-44,-2),(-50,0),(-53,4),(-58,6),(-62,9),(-68,11),
      (-72,12),(-75,10)]
AFRICA = [(-6,35),(-10,31),(-15,27),(-17,21),(-17,15),(-15,11),(-13,8),(-8,5),
          (-4,5),(0,6),(6,4),(9,4),(9,-1),(12,-5),(13,-10),(12,-17),(14,-22),
          (16,-28),(20,-35),(26,-34),(32,-26),(35,-24),(40,-16),(40,-10),
          (42,-4),(46,-1),(51,2),(51,11),(48,11),(44,11),(40,15),(38,18),
          (37,22),(34,27),(32,31),(30,31),(25,32),(20,32),(15,32),(11,34),
          (10,37),(6,37)]
EURASIA = [(-10,36),(-9,43),(-2,44),(-1,46),(-4,48),(-1,49),(2,51),(4,53),
           (8,55),(8,57),(10,59),(5,60),(5,62),(12,64),(18,69),(25,71),(30,70),
           (35,68),(40,68),(45,68),(55,69),(65,69),(70,72),(75,73),(80,73),
           (90,75),(100,76),(110,74),(120,73),(130,72),(140,72),(150,70),
           (160,69),(170,67),(178,65),(178,62),(170,60),(162,56),(158,52),
           (156,51),(150,59),(142,59),(140,53),(135,44),(130,42),(127,40),
           (122,38),(120,35),(122,31),(120,28),(115,23),(110,21),(108,18),
           (105,10),(103,8),(100,7),(98,10),(94,17),(92,21),(89,22),(86,20),
           (80,16),(77,8),(75,12),(72,20),(66,25),(61,25),(57,26),(56,27),
           (52,26),(50,29),(48,30),(44,29),(40,28),(39,24),(36,22),(35,20),
           (34,28),(36,36),(33,36),(30,36),(27,37),(23,36),(22,37),(19,40),
           (16,38),(15,40),(12,44),(8,44),(6,43),(3,42),(0,39),(-2,37),
           (-6,36),(-9,37)]
UK = [(-5,50),(-3,53),(-5,56),(-3,58),(-1,57),(0,53),(1,51)]
JAPAN = [(130,31),(132,33),(135,34),(137,35),(139,37),(140,39),(141,41),
         (142,44),(144,44),(141,42),(140,38),(137,36),(133,34)]
SEASIA = [(95,5),(98,3),(100,0),(103,-2),(105,-3),(108,-4),(110,-6),(112,-7),
          (114,-8),(116,-9),(118,-9),(120,-10),(122,-10),(124,-10),(126,-9),
          (128,-7),(130,-4),(131,-2),(132,-1),(130,0),(128,1),(126,2),(124,1),
          (122,1),(120,1),(118,0),(116,0),(114,0),(112,0),(110,0),(108,1),
          (106,2),(104,1),(102,1),(100,0),(98,2)]
NEWGUINEA = [(131,-1),(135,-2),(138,-3),(141,-3),(144,-4),(147,-6),(150,-8),
             (147,-9),(143,-8),(140,-8),(136,-4),(132,-2)]
AUSTRALIA = [(113,-22),(114,-30),(115,-33),(118,-35),(124,-33),(129,-32),
             (132,-32),(135,-35),(138,-35),(140,-38),(145,-38),(150,-37),
             (153,-32),(153,-27),(150,-23),(146,-19),(142,-15),(142,-11),
             (140,-17),(136,-15),(135,-12),(132,-11),(130,-13),(126,-14),
             (122,-17),(118,-20)]
NZ = [(167,-45),(170,-43),(173,-41),(175,-40),(177,-38),(178,-37),(176,-39),
      (174,-41),(172,-43),(169,-46)]
MADAGASCAR = [(44,-16),(47,-15),(50,-16),(49,-20),(47,-24),(44,-25),(43,-21)]
ICELAND = [(-22,64),(-18,63),(-15,64),(-14,66),(-18,66),(-22,65)]
CUBA = [(-85,23),(-80,23),(-75,21),(-74,20),(-70,19),(-68,18),(-72,19),
        (-76,20),(-80,22)]
CONTINENTS = [NA, GREENLAND, SA, AFRICA, EURASIA, UK, JAPAN, SEASIA,
              NEWGUINEA, AUSTRALIA, NZ, MADAGASCAR, ICELAND, CUBA]

def project(lon, lat, x0, y0, w, h):
    # equirectangular: lon -170..190, lat -58..84
    x = x0 + (lon + 170) / 360.0 * w
    y = y0 + (84 - lat) / 142.0 * h
    return (x, y)

def draw_map(draw, x0, y0, w, h):
    draw.rectangle([x0, y0, x0 + w, y0 + h], fill=MAP_BG,
                   outline=NAVY, width=1)
    for poly in CONTINENTS:
        pts = [project(lon, lat, x0, y0, w, h) for lon, lat in poly]
        draw.polygon(pts, fill=LAND, outline=(120, 105, 80))
    # graticule
    for lon in range(-150, 181, 30):
        x = x0 + (lon + 170) / 360.0 * w
        draw.line([x, y0, x, y0 + h], fill=(190, 205, 205), width=1)
    for lat in range(-45, 76, 30):
        y = y0 + (84 - lat) / 142.0 * h
        draw.line([x0, y, x0 + w, y], fill=(190, 205, 205), width=1)

# ---------------------------------------------------------------- story data
# confidence: CONFIRMED (2+ outlets) / OFFICIAL (on the record) / REPORTED (one outlet)
LEADS = [
    dict(n=1, place="ASADABAD, KUNAR, AFGHANISTAN", region="South Asia", field="DISASTER",
         conf="CONFIRMED · BBC", art="blast",
         head="Blast beside school kills 10, wounds about 110",
         dek="Most victims children; a depot holding mining explosives "
             "blew up. Officials blame carelessness.",
         src="BBC · NPR · CBC"),
    dict(n=2, place="KYIV, UKRAINE", region="Europe", field="WAR",
         conf="CLAIM · MOSCOW", art="drones",
         head="Russia claims record 1,246 drones downed",
         dek="Ukraine says 162 launched, 141 downed; 9 killed, 7 at "
             "Nizhyn. Kyiv offers a Black Sea ceasefire.",
         src="Reuters · Straits Times · SCMP"),
    dict(n=3, place="TAIPEI, TAIWAN", region="East Asia", field="POLITICS",
         conf="CONFIRMED · GUARDIAN", art="taiwan",
         head="KMT holds Taipei as DPP gains in local vote",
         dek="China sent 33 warplanes and 8 warships as Taiwan voted; "
             "a nuclear-power referendum was on the ballot.",
         src="Guardian · France 24 · SCMP"),
]

MIDS = [
    dict(n=4, place="MELBOURNE, AUSTRALIA", region="Oceania", field="POLITICS",
         conf="CONFIRMED · GUARDIAN", art="vic",
         head="Labor loses Victoria after 12 years",
         dek="Jess Wilson to be the state's first woman to win the "
             "premiership at an election.",
         src="Guardian · ABC"),
    dict(n=5, place="BRUSSELS, BELGIUM", region="Europe", field="POLITICS",
         conf="CONFIRMED · CNBC", art="eubudget",
         head="EU leaders fail to agree 2028–2034 budget",
         dek="Ukraine loans of about $64bn at stake; talks resume "
             "in December.",
         src="CNBC · Euronews · Straits Times"),
    dict(n=6, place="GULF OF OMAN", region="Middle East", field="CONFLICT",
         conf="CONFIRMED · CBS", art="ship",
         head="US disables second ship in Iran blockade",
         dek="Pacific Archer hit after warnings; Iran says it downed "
             "a drone over Hormuz.",
         src="CBS · PBS · Japan Times"),
    dict(n=7, place="MYANMAR", region="SE Asia", field="CONFLICT",
         conf="REPORTED · AL JAZEERA", art="wedding",
         head="Airstrike on wedding venue kills about 20",
         dek="Witnesses say children among the dead; a rights group "
             "puts the toll at at least 21.",
         src="Al Jazeera · SCMP · The Hindu"),
    dict(n=8, place="MALINDI, KENYA", region="Africa", field="JUSTICE",
         conf="CONFIRMED · BBC", art="cult",
         head="Cult leader convicted over 123 more deaths",
         dek="Paul Mackenzie guilty of manslaughter; already serving "
             "200 years for 191 murders.",
         src="BBC · Al Jazeera · RFI"),
    dict(n=9, place="VRAEM, PERU", region="Latin America", field="DISASTER",
         conf="CONFIRMED · BBC", art="heli",
         head="Military helicopter crash kills 8",
         dek="The pilot is the sole survivor of the rescue mission "
             "in the coca-growing valley.",
         src="BBC · Yonhap"),
    dict(n=10, place="TOKYO, JAPAN", region="East Asia", field="SPORT",
         conf="CONFIRMED · JAPAN TIMES", art="skate",
         head="Malinin sets short-program world record",
         dek="114.81 at the NHK Trophy, beating Nathan Chen's 113.97 "
             "from the 2022 Olympics.",
         src="Japan Times"),
    dict(n=11, place="NEW YORK, US", region="North America", field="MARKETS",
         conf="CONFIRMED · CNBC", art="chart",
         head="Stocks rebound as AI fears ease",
         dek="S&P 500 +1.6%; Black Friday online sales $13.1bn, "
             "up 11% on last year.",
         src="CNBC · UPI · Straits Times"),
]

# also one-liners: (place, text, source) — stories 12..48
ALSO = [
    ("Madrid", "Spain votes Sunday; PP leads polls", "Guardian"),
    ("Jerusalem", "Netanyahu offers rotating premiership to Eisenkot", "France 24"),
    ("Gaza City", "Israeli strike kills two MSF guards; IDF confirms", "BBC"),
    ("Sanaa", "Houthis, Saudis trade attacks; missile over Riyadh downed", "Africanews"),
    ("Kyiv", "Zelensky calls Trump-Putin friendship “strange”", "BBC"),
    ("Benghazi", "Zelensky: Libya strike not coordinated with allies", "Reuters"),
    ("Benghazi", "Russian flotilla turns back after warship sunk", "Reuters"),
    ("London", "UK energy bills to rise 26% in January", "BBC"),
    ("Paris", "S&P cuts France outlook to negative", "France 24"),
    ("Shanghai", "Stocks jump 3.7%; Hang Seng +2.1%", "CNBC"),
    ("Brasília", "Lula picks banker Trabuco as finance minister", "La Nación"),
    ("Bhopal", "India beat China 3-1, win women's Asian hockey title", "Apex"),
    ("Ottawa", "Canada top court upholds Quebec symbols ban", "BBC"),
    ("Ontario", "Prosecutors seek 25 years for poison seller Law", "BBC"),
    ("Tallinn", "Estonia to close Russia border on 1 Dec", "Euronews"),
    ("New Delhi", "India revives seats bill, women's quota", "BBC"),
    ("Shandong", "US blockade pushes Chinese refiners off Iranian oil", "BBC"),
    ("Vienna", "IAEA chief names Russian official to key post", "El País"),
    ("Ream", "Chinese radar seen at Cambodia naval base", "SCMP"),
    ("Christchurch", "NZ 356, India 116/6 on day 2; Akash Deep takes five", "IANS"),
    ("London", "New Zealand beat England 26-8 in rugby", "Sportradar"),
    ("Valencia", "Bezzecchi wins MotoGP sprint; Márquez penalised", "Asharq"),
    ("New Haven", "Yale: calorie cut lowers an aging immune protein", "ScienceDaily"),
    ("Longleat", "First hippo calf in 40 years at safari park", "BBC"),
    ("Manchester", "Take That's Dreamers tops UK albums; 10th No. 1", "BBC"),
    ("Tokyo", "Japan's births rise for first time in 11 years", "Japan Times"),
    ("Baghdad", "Baghdad moves to control Kurdish oil, borders", "France 24"),
    ("Entebbe", "Uganda starts Africa's first mRNA Ebola trial", "Africanews"),
    ("Juba", "South Sudan voter registration ends ahead of first polls", "UNMISS"),
    ("Piura", "El Niño floods hit Peru, Ecuador; at least 34 dead", "Al Jazeera"),
    ("Pennsylvania", "US storms cut power to ~700,000; Macy's parade held", "BBC"),
    ("New South Wales", "Storms flood Australia's east coast", "Guardian"),
    ("Ibiza", "Tanker with 7,000t diesel capsizes off Ibiza", "BBC"),
    ("Moscow", "Putin unveils new nuclear-powered submarine", "Al Jazeera"),
    ("San Francisco", "OpenAI countersues Apple over trade secrets", "BBC"),
    ("Gangwon", "South Korea breaks ground on major AI data centre", "Yonhap"),
    ("Mansfield", "US women qualify for 2027 World Cup with 8-0 win", "CBC"),
]

UTC_STRIP = [
    ("OVERNIGHT", "1,246 drones downed"),
    ("MORNING", "School blast kills 10"),
    ("c. 09:00", "Taiwan votes; jets fly"),
    ("AFTERNOON", "Labor loses Victoria"),
    ("AFTERNOON", "EU budget talks fail"),
    ("EVENING", "Black Friday $13.1bn"),
    ("EVENING", "Malinin world record"),
]

NUMBERS = [
    ("10", "killed at Afghan school"),
    ("1,246", "drones Russia claims downed"),
    ("33", "Chinese warplanes near Taiwan"),
    ("$13.1bn", "US Black Friday online sales"),
    ("3.73%", "Shanghai stocks jump"),
    ("77,000", "UK net migration, 30-yr low"),
]

REGION_COUNTS = [("Europe", 14), ("Middle East", 5), ("North America", 7),
                 ("Latin America", 3), ("Africa", 5), ("East Asia", 6),
                 ("South Asia", 3), ("SE Asia", 2), ("Oceania", 3)]

DATE_CHECK_LEFT = [
    ("Berlin", "Germany passes record €556bn budget, 317–260", "Fri 27 Nov"),
    ("Valencia", "Márquez quits MotoGP after eighth title", "Fri 27 Nov"),
    ("Frankfurt", "De Cos confirmed as next ECB chief", "Fri 27 Nov"),
    ("San José", "Costa Rica bars UN rapporteur Albanese", "Fri 27 Nov"),
    ("Caracas", "Venezuela to repeal opposition ban law", "Fri 27 Nov"),
    ("Rome", "UN names 16 hunger hotspots", "Fri 27 Nov"),
    ("Washington", "Reuters reports Cloud One hack at US Air Force", "Fri 27 Nov"),
    ("Kuwait", "two Italians killed in drone strike; Iran blamed", "Thu 26 Nov"),
]
DATE_CHECK_NEXT = [
    ("Madrid", "Spain general election", "Sun 29 Nov"),
    ("Valencia", "Márquez farewell race", "Sun 29 Nov"),
    ("Vienna", "OPEC+ meets on output", "Sun 29 Nov"),
    ("Brussels", "EU budget talks resume", "Dec"),
]

# map pins: story number -> (lon, lat)
PINS = {
    1: (69.5, 34.5), 2: (30.5, 50.45), 3: (121.5, 25.0),
    4: (145.0, -37.8), 5: (4.35, 50.85), 6: (57.0, 25.0),
    7: (96.2, 21.9), 8: (40.1, -3.2), 9: (-73.8, -12.5),
    10: (139.7, 35.7), 11: (-74.0, 40.7), 13: (35.2, 31.8),
    15: (44.2, 15.35), 17: (20.1, 32.1), 19: (-0.1, 51.5),
    21: (121.5, 31.2), 26: (24.75, 59.44), 31: (172.6, -43.5),
    41: (-80.6, -5.2), 45: (37.6, 55.75),
}
# story number -> region (for pin colour)
STORY_REGION = {}
for s in LEADS + MIDS:
    STORY_REGION[s["n"]] = s["region"]
ALSO_REGION = {
    12: "Europe", 13: "Middle East", 14: "Middle East", 15: "Middle East",
    16: "Europe", 17: "Africa", 18: "Africa", 19: "Europe",
    20: "Europe", 21: "East Asia", 22: "Latin America", 23: "South Asia",
    24: "North America", 25: "North America", 26: "Europe",
    27: "South Asia", 28: "East Asia", 29: "Europe", 30: "SE Asia",
    31: "Oceania", 32: "Europe", 33: "Europe", 34: "North America",
    35: "Europe", 36: "Europe", 37: "East Asia", 38: "Middle East",
    39: "Africa", 40: "Africa", 41: "Latin America", 42: "North America",
    43: "Oceania", 44: "Europe", 45: "Europe", 46: "North America",
    47: "East Asia", 48: "North America",
}
STORY_REGION.update(ALSO_REGION)

# ---------------------------------------------------------------- illustrations
# Every card illustration is drawn in code and carries one fact
# (big number / word overlay). Flat shapes only.

def ill_blast(draw, x, y, w, h):
    """School block + blast burst, big 10 KILLED."""
    draw.rectangle([x, y, x + w, y + h], fill=(40, 32, 28))
    # school block, left
    draw.rectangle([x + 12, y + h - 34, x + 96, y + h - 6], fill=(120, 105, 80))
    for i in range(4):
        draw.rectangle([x + 20 + i * 20, y + h - 28, x + 32 + i * 20, y + h - 16],
                       fill=(255, 220, 120))
    draw.polygon([(x + 8, y + h - 34), (x + 54, y + h - 48), (x + 100, y + h - 34)],
                 fill=(90, 78, 60))
    # blast starburst, top right, clear of the text
    import math
    cx, cy = x + w - 40, y + 24
    for i in range(12):
        a = math.pi * 2 * i / 12
        r1, r2 = 7, 18
        x1, y1 = cx + r1 * math.cos(a), cy + r1 * math.sin(a)
        x2, y2 = cx + r2 * math.cos(a + 0.26), cy + r2 * math.sin(a + 0.26)
        draw.polygon([(cx, cy), (x1, y1), (x2, y2)], fill=(255, 180, 40))
    draw.ellipse([cx - 12, cy - 12, cx + 12, cy + 12], fill=(255, 220, 120))
    f = SANS_B(34)
    draw.text((x + 12, y + 4), "10", font=f, fill=(255, 255, 255))
    f2 = SANS_B(12)
    draw.text((x + 76, y + 12), "KILLED", font=f2, fill=(255, 200, 60))
    draw.text((x + 76, y + 30), "~110 HURT", font=f2, fill=(255, 255, 255))

def ill_drones(draw, x, y, w, h):
    """Night sky, drone dots and intercept bursts, big 1,246."""
    draw.rectangle([x, y, x + w, y + h], fill=(16, 24, 48))
    # drone dots only in the top-right corner, clear of the text block
    for i in range(12):
        dx = x + 270 + (i * 11) % 40
        dy = y + 6 + (i * 7) % 16
        draw.ellipse([dx - 2, dy - 2, dx + 2, dy + 2], fill=(255, 220, 120))
    draw.ellipse([x + w - 40, y + 6, x + w - 16, y + 30], fill=(247, 241, 222))
    for i, bh in enumerate([26, 40, 30, 48, 22, 36]):
        bx = x + 14 + i * 46
        draw.rectangle([bx, y + h - bh, bx + 34, y + h], fill=(40, 52, 84))
        for wy in range(3):
            draw.rectangle([bx + 6, y + h - bh + 6 + wy * 10, bx + 12,
                            y + h - bh + 12 + wy * 10], fill=(255, 220, 120))
    f = SANS_B(30)
    draw.text((x + 12, y + 8), "1,246", font=f, fill=(255, 255, 255))
    f2 = SANS_B(11)
    draw.text((x + 150, y + 14), "DRONES CLAIMED", font=f2, fill=(255, 200, 60))
    draw.text((x + 150, y + 30), "DOWNED · 9 KILLED", font=f2, fill=(120, 220, 140))

def ill_taiwan(draw, x, y, w, h):
    """Ballot box + fighter jets overhead, big 33 JETS."""
    draw.rectangle([x, y, x + w, y + h], fill=(36, 86, 166))
    # jets: three triangles sweeping across the top
    for i, (jx, jy) in enumerate([(x + 150, y + 12), (x + 200, y + 22), (x + 250, y + 10)]):
        draw.polygon([(jx, jy), (jx + 26, jy + 6), (jx, jy + 12)], fill=(255, 255, 255))
        draw.line([jx - 14, jy + 6, jx, jy + 6], fill=(255, 200, 60), width=2)
    # ballot box
    bx, by = x + 16, y + 34
    draw.rectangle([bx, by, bx + 76, by + 30], fill=(255, 255, 255))
    draw.rectangle([bx + 28, by - 6, bx + 48, by], fill=(255, 255, 255))
    draw.line([bx + 10, by + 16, bx + 30, by + 26, bx + 66, by + 4],
              fill=(30, 125, 70), width=4)
    f = SANS_B(30)
    draw.text((x + 108, y + 34), "33", font=f, fill=(255, 255, 255))
    f2 = SANS_B(12)
    draw.text((x + 170, y + 42), "JETS", font=f2, fill=(255, 200, 60))
    f3 = SANS_B(10)
    draw.text((x + 108, y + 68), "KMT HOLDS TAIPEI", font=f3, fill=(255, 255, 255))

def ill_vic(draw, x, y, w, h):
    """Swing arrow red to blue, 12 YEARS OVER."""
    draw.rectangle([x, y, x + w, y + h], fill=(20, 38, 74))
    # arrow sweeping from red (left) to blue (right)
    draw.polygon([(x + 12, y + 34), (x + w - 60, y + 34), (x + w - 60, y + 24),
                  (x + w - 20, y + 40), (x + w - 60, y + 56), (x + w - 60, y + 46),
                  (x + 12, y + 46)], fill=(36, 86, 166))
    draw.rectangle([x + 12, y + 34, x + 70, y + 46], fill=(179, 35, 27))
    f = SANS_B(22)
    draw.text((x + 12, y + 4), "12", font=f, fill=(255, 255, 255))
    f2 = SANS_B(11)
    draw.text((x + 52, y + 10), "YEARS OF LABOR", font=f2, fill=(255, 200, 60))
    draw.text((x + 52, y + 24), "OVER", font=f2, fill=(255, 255, 255))

def ill_eubudget(draw, x, y, w, h):
    """EU stars circle with a NO DEAL stamp, $64bn at stake."""
    draw.rectangle([x, y, x + w, y + h], fill=(20, 38, 74))
    import math
    cx, cy, r = x + 40, y + h // 2, 20
    for i in range(12):
        a = math.pi * 2 * i / 12 - math.pi / 2
        sx, sy = cx + r * math.cos(a), cy + r * math.sin(a)
        draw.ellipse([sx - 2, sy - 2, sx + 2, sy + 2], fill=(247, 241, 222))
    f = SANS_B(16)
    draw.text((x + 74, y + 6), "NO DEAL", font=f, fill=(255, 200, 60))
    f2 = SANS_B(10)
    draw.text((x + 74, y + 28), "2028–34 BUDGET", font=f2, fill=(255, 255, 255))
    draw.text((x + 74, y + 42), "$64bn AT STAKE", font=f2, fill=(255, 200, 60))

def ill_ship(draw, x, y, w, h):
    """Ship silhouette hit by a strike burst, 2ND SHIP."""
    draw.rectangle([x, y, x + w, y + h], fill=(32, 56, 102))
    # sea
    draw.rectangle([x, y + h - 16, x + w, y + h], fill=(20, 38, 74))
    # ship hull
    draw.rectangle([x + 20, y + h - 34, x + 150, y + h - 16], fill=(200, 205, 215))
    draw.rectangle([x + 100, y + h - 48, x + 130, y + h - 34], fill=(200, 205, 215))
    for i in range(3):
        draw.rectangle([x + 34 + i * 36, y + h - 46, x + 60 + i * 36, y + h - 34],
                       fill=(179, 35, 27))
    # strike burst above the ship
    import math
    cx, cy = x + 190, y + 22
    for i in range(10):
        a = math.pi * 2 * i / 10
        x1, y1 = cx + 8 * math.cos(a), cy + 8 * math.sin(a)
        x2, y2 = cx + 20 * math.cos(a + 0.3), cy + 20 * math.sin(a + 0.3)
        draw.polygon([(cx, cy), (x1, y1), (x2, y2)], fill=(255, 200, 60))
    draw.ellipse([cx - 8, cy - 8, cx + 8, cy + 8], fill=(255, 220, 120))
    f = SANS_B(14)
    draw.text((x + 158, y + h - 14), "2ND SHIP HIT", font=SANS_B(9),
              fill=(255, 200, 60))

def ill_wedding(draw, x, y, w, h):
    """Damaged hall, broken roofline, big ≈20."""
    draw.rectangle([x, y, x + w, y + h], fill=(60, 30, 30))
    # hall outline with a broken roof
    draw.polygon([(x + 14, y + h - 8), (x + 14, y + 30), (x + 70, y + 14),
                  (x + 110, y + 30), (x + 150, y + 18), (x + 190, y + 30),
                  (x + 190, y + h - 8)], fill=(140, 110, 95))
    draw.rectangle([x + 30, y + h - 26, x + 60, y + h - 8], fill=(40, 25, 25))
    f = SANS_B(22)
    draw.text((x + 12, y + 4), "≈20", font=f, fill=(255, 255, 255))
    f2 = SANS_B(10)
    draw.text((x + 62, y + 10), "KILLED", font=f2, fill=(255, 200, 60))
    draw.text((x + 62, y + 24), "WEDDING HIT", font=f2, fill=(255, 255, 255))

def ill_cult(draw, x, y, w, h):
    """Scales of justice, big 123 GUILTY."""
    draw.rectangle([x, y, x + w, y + h], fill=(106, 61, 154))
    # scales: post + beam + two pans
    cx = x + 46
    draw.line([cx, y + 8, cx, y + h - 10], fill=(255, 255, 255), width=3)
    draw.line([cx - 28, y + 14, cx + 28, y + 14], fill=(255, 255, 255), width=3)
    draw.polygon([(cx - 34, y + 20), (cx - 14, y + 20), (cx - 24, y + 32)],
                 fill=(255, 200, 60))
    draw.polygon([(cx + 14, y + 20), (cx + 34, y + 20), (cx + 24, y + 32)],
                 fill=(255, 200, 60))
    draw.rectangle([cx - 30, y + h - 8, cx + 30, y + h - 4], fill=(255, 255, 255))
    f = SANS_B(24)
    draw.text((x + 92, y + 6), "123", font=f, fill=(255, 255, 255))
    f2 = SANS_B(11)
    draw.text((x + 92, y + 34), "MORE DEATHS", font=f2, fill=(255, 200, 60))
    draw.text((x + 92, y + 46), "GUILTY", font=f2, fill=(255, 255, 255))

def ill_heli(draw, x, y, w, h):
    """Helicopter silhouette over mountains, 8 KILLED."""
    draw.rectangle([x, y, x + w, y + h], fill=(15, 118, 110))
    # mountains
    draw.polygon([(x, y + h), (x + 60, y + 22), (x + 120, y + h)], fill=(20, 60, 56))
    draw.polygon([(x + 90, y + h), (x + 160, y + 30), (x + w, y + h)],
                 fill=(12, 45, 42))
    # helicopter body + rotor
    hx, hy = x + w - 70, y + 16
    draw.line([hx - 26, hy, hx + 26, hy], fill=(255, 255, 255), width=3)
    draw.ellipse([hx - 16, hy + 4, hx + 16, hy + 16], fill=(255, 255, 255))
    draw.line([hx + 14, hy + 10, hx + 34, hy + 4], fill=(255, 255, 255), width=3)
    draw.line([hx + 30, hy + 2, hx + 38, hy + 8], fill=(255, 255, 255), width=2)
    f = SANS_B(22)
    draw.text((x + 12, y + 4), "8", font=f, fill=(255, 255, 255))
    f2 = SANS_B(11)
    draw.text((x + 40, y + 10), "KILLED", font=f2, fill=(255, 200, 60))
    draw.text((x + 40, y + 24), "PILOT SURVIVES", font=f2, fill=(255, 255, 255))

def ill_skate(draw, x, y, w, h):
    """Figure skater mid-spin + scoreboard, 114.81."""
    draw.rectangle([x, y, x + w, y + h], fill=(194, 24, 91))
    # ice rink
    draw.rectangle([x, y + h - 14, x + w, y + h], fill=(220, 235, 245))
    # skater: head, torso, blade arc
    sx, sy = x + 52, y + 26
    draw.ellipse([sx - 6, sy - 6, sx + 6, sy + 6], fill=(255, 255, 255))
    draw.line([sx, sy + 6, sx + 4, sy + 22], fill=(255, 255, 255), width=4)
    draw.line([sx + 4, sy + 22, sx - 8, sy + 34], fill=(255, 255, 255), width=3)
    draw.line([sx + 4, sy + 22, sx + 16, sy + 30], fill=(255, 255, 255), width=3)
    draw.arc([sx - 22, sy + 26, sx + 22, sy + 44], 0, 180, fill=(255, 200, 60), width=2)
    f = SANS_B(20)
    draw.text((x + 96, y + 6), "114.81", font=f, fill=(255, 255, 255))
    f2 = SANS_B(10)
    draw.text((x + 96, y + 30), "WORLD RECORD", font=f2, fill=(255, 200, 60))
    draw.text((x + 96, y + 44), "SHORT PROGRAM", font=f2, fill=(255, 255, 255))

def ill_chart(draw, x, y, w, h):
    """Rising market line, S&P +1.6%."""
    draw.rectangle([x, y, x + w, y + h], fill=(30, 125, 70))
    pts = [(x + 12, y + 44), (x + 50, y + 46), (x + 90, y + 38),
           (x + 130, y + 40), (x + 170, y + 24), (x + 210, y + 12)]
    draw.line(pts, fill=(255, 255, 255), width=3)
    draw.ellipse([pts[-1][0] - 4, pts[-1][1] - 4, pts[-1][0] + 4, pts[-1][1] + 4],
                 fill=(255, 200, 60))
    f = SANS_B(16)
    draw.text((x + 12, y + 4), "S&P +1.6%", font=f, fill=(255, 255, 255))
    f2 = SANS_B(10)
    draw.text((x + 12, y + 26), "SHANGHAI +3.7%", font=f2, fill=(255, 200, 60))

ILL = {"blast": ill_blast, "drones": ill_drones, "taiwan": ill_taiwan,
       "vic": ill_vic, "eubudget": ill_eubudget, "ship": ill_ship,
       "wedding": ill_wedding, "cult": ill_cult, "heli": ill_heli,
       "skate": ill_skate, "chart": ill_chart}

# ---------------------------------------------------------------- cards
def draw_lead(draw, s, x, y, w, h):
    draw.rectangle([x, y, x + w, y + h], fill=CARD_BG, outline=NAVY, width=1)
    ih = 90
    ILL[s["art"]](draw, x + 1, y + 1, w - 2, ih)
    num_disc(draw, x + 16, y + ih + 14, s["n"], REG[s["region"]], r=10)
    ky = y + ih + 6
    f = SANS_B(9)
    draw.text((x + 30, ky), s["place"], font=f, fill=REG[s["region"]])
    draw.text((x + 30, ky + 12), s["field"], font=SANS_B(8), fill=GREY)
    badge_right(draw, x + w - 6, ky + 1, s["conf"], NAVY2, max_w=w - 30 - 150)
    hy = y + ih + 30
    hf, lines = fit_lines(draw, s["head"], SERIF(18), w - 16, 2)
    draw_lines(draw, lines, x + 8, hy, hf, INK, leading=22)
    dy = hy + len(lines) * 22 + 2
    df, dlines = fit_lines(draw, s["dek"], SANS(11), w - 16, 2)
    draw_lines(draw, dlines, x + 8, dy, df, (50, 50, 50), leading=12)
    sy = y + h - 14
    draw.text((x + 8, sy), s["src"], font=SANS(8), fill=GREY)
    return y + h

def draw_mid(draw, s, x, y, w, h):
    draw.rectangle([x, y, x + w, y + h], fill=CARD_BG, outline=NAVY, width=1)
    ih = 58
    ILL[s["art"]](draw, x + 1, y + 1, w - 2, ih)
    num_disc(draw, x + 13, y + ih + 11, s["n"], REG[s["region"]], r=8)
    ky = y + ih + 5
    f = SANS_B(8)
    kw = tw(draw, s["place"], f)
    draw.text((x + 25, ky), s["place"], font=f, fill=REG[s["region"]])
    badge_right(draw, x + w - 6, ky, s["conf"], NAVY2,
                max_w=w - 25 - kw - 10, size=7)
    hy = y + ih + 21
    hf, lines = fit_lines(draw, s["head"], SERIF(13), w - 12, 2)
    draw_lines(draw, lines, x + 6, hy, hf, INK, leading=15)
    dy = hy + len(lines) * 15 + 1
    df, dlines = fit_lines(draw, s["dek"], SANS(9), w - 12, 2)
    draw_lines(draw, dlines, x + 6, dy, df, (50, 50, 50), leading=11)
    sy = y + h - 11
    draw.text((x + 6, sy), s["src"], font=SANS(7), fill=GREY)
    return y + h

# ---------------------------------------------------------------- page layout
M = 14                      # side margin
CW = W - 2 * M              # 996 content width

def top_bar(draw):
    draw.rectangle([0, 0, W, 20], fill=NAVY)
    draw.text((M, 4), "THE WORLD IN ONE DAY", font=SANS_B(10),
              fill=(255, 255, 255))
    r = "48 STORIES · 9 REGIONS · 12 FIELDS · EVERY ONE FROM SATURDAY 28 NOVEMBER 2026"
    draw.text((W - M - tw(draw, r, SANS_B(10)), 4), r, font=SANS_B(10),
              fill=(255, 200, 60))

def masthead(draw):
    t = "Saturday 28 November 2026"
    f = SERIF(54)
    draw.text(((W - tw(draw, t, f)) / 2, 24), t, font=f, fill=NAVY)
    sub = ("Blast kills 10 beside Afghan school  ◆  Taiwan votes under "
           "Chinese jets  ◆  Russia claims 1,246 drones downed")
    f2 = SERIF_IT(15)
    draw.text(((W - tw(draw, sub, f2)) / 2, 88), sub, font=f2, fill=RED)

def utc_strip(draw, y):
    draw.rectangle([M, y, W - M, y + 32], fill=NAVY)
    lab = "THE DAY IN UTC"
    lf = SANS_B(10)
    draw.rectangle([M, y, M + tw(draw, lab, lf) + 16, y + 32], fill=RED)
    draw.text((M + 8, y + 10), lab, font=lf, fill=(255, 255, 255))
    x = M + tw(draw, lab, lf) + 26
    cell = (W - M - x - 4) / len(UTC_STRIP)
    for i, (tm, ev) in enumerate(UTC_STRIP):
        cx = x + i * cell
        if i:
            draw.line([cx - 4, y + 5, cx - 4, y + 27], fill=(90, 100, 130), width=1)
        draw.text((cx, y + 3), tm, font=SANS_B(10), fill=(255, 200, 60))
        ef, lines = fit_lines(draw, ev, SANS(9), cell - 8, 1)
        draw_lines(draw, lines, cx, y + 15, ef, (255, 255, 255), leading=10)

def numbers_strip(draw, y):
    draw.rectangle([M, y, W - M, y + 40], fill=PAPER, outline=NAVY, width=1)
    cell = CW / len(NUMBERS)
    for i, (num, lab) in enumerate(NUMBERS):
        cx = M + i * cell
        if i:
            draw.line([cx, y + 5, cx, y + 35], fill=LGREY, width=1)
        f = SANS_B(20)
        draw.text((cx + 10, y + 3), num, font=f, fill=NAVY)
        lf, lines = fit_lines(draw, lab, SANS(9), cell - 16, 1)
        draw.text((cx + 10, y + 26), lines[0], font=lf, fill=GREY)

def section_head(draw, y, text):
    draw.text((M, y), text, font=SANS_B(11), fill=NAVY)
    draw.line([M, y + 15, W - M, y + 15], fill=NAVY, width=1)
    return y + 19

def trim_to(draw, text, font, width):
    if tw(draw, text, font) <= width:
        return text
    # cut at a word boundary, then add an ellipsis
    words = text.split(" ")
    out = ""
    for wd in words:
        trial = (out + " " + wd).strip()
        if tw(draw, trial + " …", font) <= width:
            out = trial
        else:
            break
    if not out:
        out = text
        while out and tw(draw, out + "…", font) > width:
            out = out[:-1]
    return out.rstrip() + " …"

def also_section(draw, x, y, w, h):
    draw.text((x, y), "ALSO ON SATURDAY 28 NOVEMBER — 37 MORE STORIES",
              font=SANS_B(11), fill=NAVY)
    draw.line([x, y + 15, x + w, y + 15], fill=NAVY, width=1)
    col_w = (w - 16) / 2
    f = SANS(8)
    fnum = SANS_B(8)
    y0 = y + 20
    lh = 10.0
    for idx, (place, text, src) in enumerate(ALSO):
        col = 0 if idx < 19 else 1
        row = idx % 19 if col == 0 else idx - 19
        cx = x + col * (col_w + 16)
        cy = y0 + row * lh
        n = str(12 + idx)
        draw.text((cx, cy), n, font=fnum, fill=RED)
        nx = cx + tw(draw, n, fnum) + 3
        body = f"{place}: {text}"
        body = trim_to(draw, body, f, col_w - (nx - cx) - 58)
        draw.text((nx, cy), body, font=f, fill=INK)
        sx = cx + col_w - 56
        draw.text((sx, cy), src, font=SANS(8), fill=GREY)

def map_section(draw, x, y, w, h):
    draw.text((x, y), "WHERE IT HAPPENED — pin = story number",
              font=SANS_B(11), fill=NAVY)
    draw.line([x, y + 15, x + w, y + 15], fill=NAVY, width=1)
    mx, my, mw, mh = x, y + 20, w, 118
    draw_map(draw, mx, my, mw, mh)
    # display offsets (px) to de-cluster pins that share a neighbourhood
    OFF = {2: (0, -12), 5: (14, 8), 19: (-14, 6), 26: (-12, -8),
           45: (12, -10), 13: (0, 0), 17: (0, 0), 21: (0, 0),
           31: (0, 0), 41: (0, 0)}
    for n, (lon, lat) in PINS.items():
        px, py = project(lon, lat, mx, my, mw, mh)
        dx, dy = OFF.get(n, (0, 0))
        if (dx, dy) != (0, 0):
            draw.line([px, py, px + dx, py + dy], fill=INK, width=1)
        num_disc(draw, px + dx, py + dy, n, REG[STORY_REGION[n]], r=8)
    # region legend with counts, 3 columns x 3 rows
    ly = my + mh + 6
    f = SANS(9)
    col_w = w / 3
    for i, (reg, cnt) in enumerate(REGION_COUNTS):
        lx = x + (i % 3) * col_w
        lyy = ly + (i // 3) * 13
        draw.ellipse([lx, lyy + 1, lx + 8, lyy + 9], fill=REG[reg])
        draw.text((lx + 11, lyy), f"{reg} {cnt}", font=f, fill=INK)

def date_check(draw, y):
    draw.rectangle([M, y, W - M, y + 58], outline=RED, width=2, fill=PAPER)
    draw.rectangle([M, y, M + 62, y + 58], fill=RED)
    draw.text((M + 6, y + 10), "DATE", font=SANS_B(12), fill=(255, 255, 255))
    draw.text((M + 6, y + 26), "CHECK", font=SANS_B(12), fill=(255, 255, 255))
    tx = M + 72
    twd = W - M - tx - 8
    left = ("Left out — first reported on another day:  "
            + " · ".join(f"{p}: {t} ({d})" for p, t, d in DATE_CHECK_LEFT))
    lf, lines = fit_lines(draw, left, SANS(9), twd, 3)
    draw_lines(draw, lines, tx, y + 4, lf, INK, leading=11)
    ny = y + 4 + len(lines) * 11 + 1
    nxt = ("Not yet:  " + " · ".join(f"{p} — {t} ({d})"
                                     for p, t, d in DATE_CHECK_NEXT))
    nf, nlines = fit_lines(draw, nxt, SANS(9), twd, 1)
    draw.text((tx, ny), nlines[0], font=nf, fill=RED)

def footer(draw, y):
    leg = ("CONFIRMED 2+ outlets · OFFICIAL on the record · "
           "REPORTED one outlet · CLAIM one side's word")
    draw.text((M, y), leg, font=SANS(8), fill=GREY)
    r = "Times UTC; c. = approximate · pictures and map drawn in code, not photos"
    draw.text((W - M - tw(draw, r, SANS(8)), y), r, font=SANS(8), fill=GREY)

def main():
    img = Image.new("RGB", (W, H), CREAM)
    draw = ImageDraw.Draw(img)
    top_bar(draw)
    masthead(draw)
    utc_strip(draw, 108)
    numbers_strip(draw, 144)
    # leads
    ly, lh = 188, 208
    lw = 326
    for i, s in enumerate(LEADS):
        draw_lead(draw, s, M + i * (lw + 9), ly, lw, lh)
    y = section_head(draw, 400,
                     "THE DAY IN EIGHT MORE — Saturday's other big stories, "
                     "across eight regions")
    # mid grid: 4 cols x 2 rows
    mw, mh, gap = 244, 146, 8
    for i, s in enumerate(MIDS):
        col, row = i % 4, i // 4
        draw_mid(draw, s, M + col * (mw + gap), y + row * (mh + 4), mw, mh)
    by = y + 2 * mh + 4          # 720
    map_section(draw, M, by, 330, 208)
    also_section(draw, M + 338, by, CW - 338, 208)
    date_check(draw, 932)
    footer(draw, 996)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    img.save(OUT, format="PNG", optimize=True)
    data = open(OUT, "rb").read()
    print(f"wrote {OUT}  {len(data)} bytes  "
          f"sha256={hashlib.sha256(data).hexdigest()}")

if __name__ == "__main__":
    main()
