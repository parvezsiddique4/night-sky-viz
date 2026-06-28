"""
Night Sky Time-lapse
Simulates 12 hours of sky and encodes a ~90 second MP4.
No real waiting — runs as fast as your CPU can render.
"""
import sys, math, re, time
import numpy as np
import pandas as pd
import pygame
import cv2
from datetime import datetime, timezone, timedelta

# ── Config ────────────────────────────────────────────────────────
LAT, LON      = 37.652, -77.603
CSV           = r"C:\Users\siddi\hyg.csv"
WIDTH, HEIGHT = 900, 900
SKY_RADIUS    = 420
CX, CY        = WIDTH // 2, HEIGHT // 2

NIGHT_HOURS   = 12      # hours of sky to simulate
FPS           = 30
VIDEO_SECS    = 90      # target video length in seconds
OUTPUT        = r"C:\Users\siddi\night_sky_timelapse.mp4"

TOTAL_FRAMES  = FPS * VIDEO_SECS
TIME_STEP     = (NIGHT_HOURS * 3600) / TOTAL_FRAMES   # sim-seconds per frame

# ── Constellation lines ───────────────────────────────────────────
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

proper = df["proper"].fillna("").astype(str).str.strip()
bayer  = df["bayer"].fillna("").astype(str).str.strip()
con_f  = df["con"].fillna("").astype(str).str.strip()
NAMES  = np.where(
    (proper != "") & (proper != "nan"), proper,
    np.where((bayer != "") & (con_f != ""), bayer + " " + con_f, "")
)

BAYER_IDX = {}
for i, (b, c) in enumerate(zip(bayer.values, con_f.values)):
    if b and c:
        key = (re.sub(r'\d+', '', b).strip(), c)
        if key not in BAYER_IDX:
            BAYER_IDX[key] = i

print(f"Loaded {len(df)} stars")

# ── Alt/Az ────────────────────────────────────────────────────────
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

# ── Draw functions ────────────────────────────────────────────────
def make_background(surf):
    surf.fill((0, 0, 0))
    pygame.draw.circle(surf, (12, 12, 38), (CX, CY), SKY_RADIUS)
    pygame.draw.circle(surf, (45, 45, 90), (CX, CY), SKY_RADIUS, 1)

def draw_constellation_lines(surf, alt_arr, az_arr):
    for lines in CONSTELLATIONS.values():
        for (b1,c1),(b2,c2) in lines:
            i1 = BAYER_IDX.get((b1,c1))
            i2 = BAYER_IDX.get((b2,c2))
            if i1 is None or i2 is None:
                continue
            if alt_arr[i1] < 2 or alt_arr[i2] < 2:
                continue
            pygame.draw.line(surf, (40,40,105),
                             sky_to_screen(alt_arr[i1], az_arr[i1]),
                             sky_to_screen(alt_arr[i2], az_arr[i2]), 1)

def draw_stars(surf, alt_arr, az_arr):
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
        pxa = pygame.surfarray.pixels3d(surf)
        b   = np.clip(255 - ((mags[sm] + 1.5) / 8.0 * 110), 140, 255).astype(np.uint8)
        pxa[xs[sm], ys[sm], 0] = b
        pxa[xs[sm], ys[sm], 1] = b
        pxa[xs[sm], ys[sm], 2] = b
        del pxa
    for x, y, m, sz in zip(xs[~sm], ys[~sm], mags[~sm], sizes[~sm]):
        bv = int(255 - max(0.0, float(m) + 1.5) / 8.0 * 110)
        pygame.draw.circle(surf, (bv, bv, bv), (int(x), int(y)), int(sz))

def draw_labels(surf, alt_arr, az_arr):
    vis = np.where(alt_arr > 5)[0]
    if not len(vis):
        return
    for idx in vis[np.argsort(MAG[vis])[:20]]:
        name = NAMES[idx]
        if not name:
            continue
        x, y = sky_to_screen(alt_arr[idx], az_arr[idx])
        sz = max(1, int((6.5 - MAG[idx]) / 1.5))
        surf.blit(font_label.render(name, True, (255,215,70)), (x + sz + 4, y - 6))

def draw_hud(surf, sim_dt, frame_i):
    for label, az in (("N",0),("E",90),("S",180),("W",270)):
        a  = math.radians(az)
        r  = SKY_RADIUS + 24
        sx = int(CX + r * math.sin(a))
        sy = int(CY - r * math.cos(a))
        s  = font_compass.render(label, True, (180,180,60))
        surf.blit(s, s.get_rect(center=(sx, sy)))

    # Convert UTC to local (EDT = UTC-4)
    local_dt = sim_dt + timedelta(hours=-4)
    time_str = local_dt.strftime("%I:%M %p EDT  %b %d")
    pct_str  = f"Night: {frame_i/TOTAL_FRAMES*100:.0f}%  ({frame_i*TIME_STEP/3600:.1f}h)"
    surf.blit(font_hud.render(time_str, True, (120,200,120)), (14, 10))
    surf.blit(font_hud.render(pct_str,  True, (120,200,120)), (14, 28))
    surf.blit(font_hud.render(f"{LAT}N  {abs(LON)}W", True, (100,160,100)), (14, 46))

def draw_progress_bar(surf, frame_i):
    bar_w = WIDTH - 28
    pygame.draw.rect(surf, (30,30,30),  (14, HEIGHT-20, bar_w, 8))
    filled = int(bar_w * frame_i / TOTAL_FRAMES)
    pygame.draw.rect(surf, (80,140,80), (14, HEIGHT-20, filled, 8))

# ── Pygame & video setup ──────────────────────────────────────────
pygame.init()
canvas = pygame.Surface((WIDTH, HEIGHT))
BG_surf = pygame.Surface((WIDTH, HEIGHT))
make_background(BG_surf)

font_label   = pygame.font.SysFont("consolas", 11)
font_compass = pygame.font.SysFont("consolas", 16, bold=True)
font_hud     = pygame.font.SysFont("consolas", 13)

fourcc = cv2.VideoWriter_fourcc(*"mp4v")
writer = cv2.VideoWriter(OUTPUT, fourcc, FPS, (WIDTH, HEIGHT))
if not writer.isOpened():
    print("ERROR: Could not open video writer. Check OpenCV installation.")
    sys.exit(1)

# ── Render loop ───────────────────────────────────────────────────
START_UTC = datetime.now(timezone.utc)
print(f"\nTime-lapse plan:")
print(f"  Simulating : {NIGHT_HOURS} hours of sky")
print(f"  Output     : {VIDEO_SECS}s video @ {FPS}fps  ({TOTAL_FRAMES} frames)")
print(f"  Time step  : {TIME_STEP:.1f}s per frame  (1x = {TIME_STEP:.0f}s fast)")
print(f"  Start UTC  : {START_UTC.strftime('%Y-%m-%d %H:%M:%S')}")
print(f"  Output file: {OUTPUT}")
print(f"\nRendering...")

t_render_start = time.time()

for i in range(TOTAL_FRAMES):
    sim_time = START_UTC + timedelta(seconds=i * TIME_STEP)
    alt, az  = calc_altaz(sim_time)

    canvas.blit(BG_surf, (0, 0))
    draw_constellation_lines(canvas, alt, az)
    draw_stars(canvas, alt, az)
    draw_labels(canvas, alt, az)
    draw_hud(canvas, sim_time, i)
    draw_progress_bar(canvas, i)

    # Surface → numpy (pygame is x,y; cv2 needs y,x,bgr)
    arr = pygame.surfarray.array3d(canvas)          # shape: (W, H, 3) RGB
    arr = np.transpose(arr, (1, 0, 2))              # → (H, W, 3)
    writer.write(cv2.cvtColor(arr, cv2.COLOR_RGB2BGR))

    if (i + 1) % 300 == 0 or i == 0:
        elapsed  = time.time() - t_render_start
        done_pct = (i + 1) / TOTAL_FRAMES
        eta_secs = (elapsed / done_pct) * (1 - done_pct) if done_pct > 0 else 0
        sim_h    = (i + 1) * TIME_STEP / 3600
        print(f"  {done_pct*100:5.1f}%  |  {sim_h:.1f}h simulated  |  ETA {eta_secs/60:.1f} min")

writer.release()
pygame.quit()

total_time = time.time() - t_render_start
print(f"\nDone in {total_time/60:.1f} min")
print(f"Saved: {OUTPUT}")
