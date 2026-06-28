import sys
import math
import re
import numpy as np
import pandas as pd
import pygame
from datetime import datetime, timezone

LAT, LON     = 37.652, -77.603
CSV          = r"C:\Users\siddi\hyg.csv"
WIDTH, HEIGHT = 900, 900
SKY_RADIUS   = 420
CX, CY       = WIDTH // 2, HEIGHT // 2

# Constellation lines: ((bayer_letter, con), (bayer_letter, con))
# bayer_letter strips numeric suffix so "Alp1"→"Alp", "Mu1"→"Mu"
CONSTELLATIONS = {
    "Ursa Major": [
        (("Alp","UMa"),("Bet","UMa")),(("Bet","UMa"),("Gam","UMa")),
        (("Gam","UMa"),("Del","UMa")),(("Del","UMa"),("Alp","UMa")),
        (("Del","UMa"),("Eps","UMa")),(("Eps","UMa"),("Zet","UMa")),
        (("Zet","UMa"),("Eta","UMa")),
    ],
    "Ursa Minor": [
        (("Alp","UMi"),("Zet","UMi")),(("Zet","UMi"),("Eps","UMi")),
        (("Eps","UMi"),("Del","UMi")),(("Del","UMi"),("Gam","UMi")),
        (("Gam","UMi"),("Bet","UMi")),(("Bet","UMi"),("Eta","UMi")),
        (("Eta","UMi"),("Del","UMi")),
    ],
    "Orion": [
        (("Lam","Ori"),("Alp","Ori")),(("Lam","Ori"),("Gam","Ori")),
        (("Alp","Ori"),("Zet","Ori")),(("Gam","Ori"),("Del","Ori")),
        (("Zet","Ori"),("Eps","Ori")),(("Eps","Ori"),("Del","Ori")),
        (("Zet","Ori"),("Kap","Ori")),(("Del","Ori"),("Bet","Ori")),
        (("Kap","Ori"),("Bet","Ori")),
    ],
    "Cassiopeia": [
        (("Bet","Cas"),("Alp","Cas")),(("Alp","Cas"),("Gam","Cas")),
        (("Gam","Cas"),("Del","Cas")),(("Del","Cas"),("Eps","Cas")),
    ],
    "Leo": [
        (("Alp","Leo"),("Eta","Leo")),(("Eta","Leo"),("Zet","Leo")),
        (("Zet","Leo"),("Gam","Leo")),(("Gam","Leo"),("Mu","Leo")),
        (("Mu","Leo"),("Eps","Leo")),(("Gam","Leo"),("Del","Leo")),
        (("Del","Leo"),("Bet","Leo")),(("Del","Leo"),("The","Leo")),
        (("The","Leo"),("Alp","Leo")),
    ],
    "Scorpius": [
        (("Bet","Sco"),("Del","Sco")),(("Del","Sco"),("Alp","Sco")),
        (("Alp","Sco"),("Tau","Sco")),(("Tau","Sco"),("Eps","Sco")),
        (("Eps","Sco"),("Mu","Sco")),(("Mu","Sco"),("Zet","Sco")),
        (("Zet","Sco"),("Eta","Sco")),(("Eta","Sco"),("The","Sco")),
        (("The","Sco"),("Iot","Sco")),(("Iot","Sco"),("Kap","Sco")),
        (("Kap","Sco"),("Lam","Sco")),
    ],
    "Cygnus": [
        (("Alp","Cyg"),("Gam","Cyg")),(("Gam","Cyg"),("Bet","Cyg")),
        (("Del","Cyg"),("Gam","Cyg")),(("Gam","Cyg"),("Eps","Cyg")),
    ],
    "Gemini": [
        (("Alp","Gem"),("Bet","Gem")),(("Alp","Gem"),("Eps","Gem")),
        (("Eps","Gem"),("Eta","Gem")),(("Bet","Gem"),("Del","Gem")),
        (("Del","Gem"),("Gam","Gem")),(("Eps","Gem"),("Del","Gem")),
        (("Eta","Gem"),("Mu","Gem")),(("Mu","Gem"),("Gam","Gem")),
    ],
    "Taurus": [
        (("Alp","Tau"),("Del","Tau")),(("Del","Tau"),("Gam","Tau")),
        (("Gam","Tau"),("Eps","Tau")),(("Alp","Tau"),("Bet","Tau")),
        (("Del","Tau"),("Zet","Tau")),
    ],
    "Virgo": [
        (("Bet","Vir"),("Gam","Vir")),(("Gam","Vir"),("Del","Vir")),
        (("Del","Vir"),("Alp","Vir")),(("Gam","Vir"),("Eps","Vir")),
        (("Eps","Vir"),("Zet","Vir")),
    ],
    "Sagittarius": [
        (("Gam","Sgr"),("Del","Sgr")),(("Del","Sgr"),("Eps","Sgr")),
        (("Eps","Sgr"),("Gam","Sgr")),(("Del","Sgr"),("Lam","Sgr")),
        (("Lam","Sgr"),("Sig","Sgr")),(("Sig","Sgr"),("Zet","Sgr")),
        (("Zet","Sgr"),("Eps","Sgr")),
    ],
    "Aquila": [
        (("Gam","Aql"),("Alp","Aql")),(("Alp","Aql"),("Bet","Aql")),
        (("Alp","Aql"),("Zet","Aql")),(("Zet","Aql"),("Del","Aql")),
    ],
}

# ── Load stars ────────────────────────────────────────────────────
print("Loading stars...")
df = pd.read_csv(CSV)
df = df[df["mag"] <= 6.5].copy().reset_index(drop=True)

RA_RAD  = np.radians(df["ra"].values * 15.0)
DEC_RAD = np.radians(df["dec"].values)
MAG     = df["mag"].values

# Star display names
proper = df["proper"].fillna("").astype(str).str.strip()
bayer  = df["bayer"].fillna("").astype(str).str.strip()
con_f  = df["con"].fillna("").astype(str).str.strip()
NAMES  = np.where(
    (proper != "") & (proper != "nan"),
    proper,
    np.where((bayer != "") & (con_f != ""), bayer + " " + con_f, "")
)

# Bayer+con → positional array index
BAYER_IDX = {}
for i, (b, c) in enumerate(zip(bayer.values, con_f.values)):
    if b and c:
        letter = re.sub(r'\d+', '', b).strip()
        key = (letter, c)
        if key not in BAYER_IDX:
            BAYER_IDX[key] = i

print(f"Loaded {len(df)} stars | {len(BAYER_IDX)} bayer-keyed")

# ── Alt/Az (pure numpy) ───────────────────────────────────────────
_LAT_RAD = math.radians(LAT)
_J2000   = datetime(2000, 1, 1, 12, 0, 0, tzinfo=timezone.utc)

def calc_altaz(utc_dt):
    d       = (utc_dt - _J2000).total_seconds() / 86400.0
    gmst_h  = (18.697374558 + 24.06570982441908 * d) % 24
    lst_rad = math.radians(((gmst_h + LON / 15.0) % 24) * 15.0)
    ha      = lst_rad - RA_RAD
    sin_alt = (np.sin(DEC_RAD) * math.sin(_LAT_RAD)
               + np.cos(DEC_RAD) * math.cos(_LAT_RAD) * np.cos(ha))
    alt_rad = np.arcsin(np.clip(sin_alt, -1.0, 1.0))
    cos_alt = np.cos(alt_rad)
    eps     = np.where(np.abs(cos_alt) < 1e-9, 1e-9, cos_alt)
    sin_az  = -np.cos(DEC_RAD) * np.sin(ha) / eps
    cos_az  = (np.sin(DEC_RAD) - np.sin(alt_rad) * math.sin(_LAT_RAD)) / (eps * math.cos(_LAT_RAD))
    return np.degrees(alt_rad), np.degrees(np.arctan2(sin_az, cos_az) % (2 * math.pi))

def sky_to_screen(alt_deg, az_deg):
    r = (90.0 - alt_deg) / 90.0 * SKY_RADIUS
    a = math.radians(az_deg)
    return int(CX + r * math.sin(a)), int(CY - r * math.cos(a))

def make_background():
    s = pygame.Surface((WIDTH, HEIGHT))
    s.fill((0, 0, 0))
    pygame.draw.circle(s, (12, 12, 38), (CX, CY), SKY_RADIUS)
    pygame.draw.circle(s, (45, 45, 90), (CX, CY), SKY_RADIUS, 1)
    return s

# ── Draw passes ───────────────────────────────────────────────────
def draw_constellation_lines(alt_arr, az_arr):
    for lines in CONSTELLATIONS.values():
        for (b1, c1), (b2, c2) in lines:
            i1 = BAYER_IDX.get((b1, c1))
            i2 = BAYER_IDX.get((b2, c2))
            if i1 is None or i2 is None:
                continue
            if alt_arr[i1] < 2 or alt_arr[i2] < 2:
                continue
            pygame.draw.line(screen, (40, 40, 105),
                             sky_to_screen(alt_arr[i1], az_arr[i1]),
                             sky_to_screen(alt_arr[i2], az_arr[i2]), 1)

def draw_stars(alt_arr, az_arr):
    above = alt_arr > 0
    r      = (90.0 - alt_arr[above]) / 90.0 * SKY_RADIUS
    az_rad = np.radians(az_arr[above])
    xs = (CX + r * np.sin(az_rad)).astype(np.int32)
    ys = (CY - r * np.cos(az_rad)).astype(np.int32)
    mags = MAG[above]
    ok   = (xs >= 0) & (xs < WIDTH) & (ys >= 0) & (ys < HEIGHT)
    xs, ys, mags = xs[ok], ys[ok], mags[ok]
    sizes = np.maximum(1, ((6.5 - mags) / 1.5).astype(int))
    sm = sizes == 1
    if sm.any():
        pxa = pygame.surfarray.pixels3d(screen)
        b   = np.clip(255 - ((mags[sm] + 1.5) / 8.0 * 110), 140, 255).astype(np.uint8)
        pxa[xs[sm], ys[sm], 0] = b
        pxa[xs[sm], ys[sm], 1] = b
        pxa[xs[sm], ys[sm], 2] = b
        del pxa
    for x, y, m, sz in zip(xs[~sm], ys[~sm], mags[~sm], sizes[~sm]):
        bv = int(255 - max(0.0, float(m) + 1.5) / 8.0 * 110)
        pygame.draw.circle(screen, (bv, bv, bv), (int(x), int(y)), int(sz))

def draw_labels(alt_arr, az_arr):
    vis = np.where(alt_arr > 5)[0]
    if not len(vis):
        return
    for idx in vis[np.argsort(MAG[vis])[:20]]:
        name = NAMES[idx]
        if not name:
            continue
        x, y = sky_to_screen(alt_arr[idx], az_arr[idx])
        sz   = max(1, int((6.5 - MAG[idx]) / 1.5))
        screen.blit(font_label.render(name, True, (255, 215, 70)), (x + sz + 4, y - 6))

def draw_hud(utc_dt):
    for label, az in (("N", 0), ("E", 90), ("S", 180), ("W", 270)):
        a  = math.radians(az)
        r  = SKY_RADIUS + 24
        sx = int(CX + r * math.sin(a))
        sy = int(CY - r * math.cos(a))
        s  = font_compass.render(label, True, (180, 180, 60))
        screen.blit(s, s.get_rect(center=(sx, sy)))
    screen.blit(font_hud.render(utc_dt.strftime("UTC  %H:%M:%S"), True, (120, 200, 120)), (14, 10))
    screen.blit(font_hud.render(f"{LAT}N   {abs(LON)}W",          True, (120, 200, 120)), (14, 28))

# ── Main ──────────────────────────────────────────────────────────
pygame.init()
screen  = pygame.display.set_mode((WIDTH, HEIGHT))
BG      = make_background()
font_label   = pygame.font.SysFont("consolas", 11)
font_compass = pygame.font.SysFont("consolas", 16, bold=True)
font_hud     = pygame.font.SysFont("consolas", 13)
clock   = pygame.time.Clock()
pygame.display.set_caption("Night Sky -- Richmond, VA  |  Esc to quit")
print("Live. Constellation lines + labels + HUD active.")

frame = 0
running = True
while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            running = False

    now = datetime.now(timezone.utc)
    alt, az = calc_altaz(now)

    screen.blit(BG, (0, 0))
    draw_constellation_lines(alt, az)
    draw_stars(alt, az)
    draw_labels(alt, az)
    draw_hud(now)
    pygame.display.flip()

    frame += 1
    if frame % 180 == 0:
        print(f"{now.strftime('%H:%M:%S')} UTC  fps={clock.get_fps():.1f}")

    clock.tick(30)

pygame.quit()
sys.exit()
