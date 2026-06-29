"""
Night Sky Visualizer — Naked-Eye Edition
Richmond, VA  |  37.652N 77.603W
"""
import sys, math, re, time as _time
import numpy as np
import pandas as pd
import pygame
from datetime import datetime, timezone

LAT, LON      = 37.652, -77.603
CSV           = r"C:\Users\siddi\hyg.csv"
WIDTH, HEIGHT = 900, 900
SKY_RADIUS    = 420
CX, CY        = WIDTH // 2, HEIGHT // 2

RA_NGP  = math.radians(192.859508)
DEC_NGP = math.radians(27.128336)
L_NCP   = math.radians(122.932)
_LAT_RAD= math.radians(LAT)
_J2000  = datetime(2000, 1, 1, 12, 0, 0, tzinfo=timezone.utc)

# ── Constellations ────────────────────────────────────────────────
CONSTELLATIONS = {
    "Ursa Major": [(("Alp","UMa"),("Bet","UMa")),(("Bet","UMa"),("Gam","UMa")),
        (("Gam","UMa"),("Del","UMa")),(("Del","UMa"),("Alp","UMa")),
        (("Del","UMa"),("Eps","UMa")),(("Eps","UMa"),("Zet","UMa")),(("Zet","UMa"),("Eta","UMa"))],
    "Ursa Minor": [(("Alp","UMi"),("Zet","UMi")),(("Zet","UMi"),("Eps","UMi")),
        (("Eps","UMi"),("Del","UMi")),(("Del","UMi"),("Gam","UMi")),
        (("Gam","UMi"),("Bet","UMi")),(("Bet","UMi"),("Eta","UMi")),(("Eta","UMi"),("Del","UMi"))],
    "Orion":  [(("Lam","Ori"),("Alp","Ori")),(("Lam","Ori"),("Gam","Ori")),
        (("Alp","Ori"),("Zet","Ori")),(("Gam","Ori"),("Del","Ori")),
        (("Zet","Ori"),("Eps","Ori")),(("Eps","Ori"),("Del","Ori")),
        (("Zet","Ori"),("Kap","Ori")),(("Del","Ori"),("Bet","Ori")),(("Kap","Ori"),("Bet","Ori"))],
    "Cassiopeia": [(("Bet","Cas"),("Alp","Cas")),(("Alp","Cas"),("Gam","Cas")),
        (("Gam","Cas"),("Del","Cas")),(("Del","Cas"),("Eps","Cas"))],
    "Leo": [(("Alp","Leo"),("Eta","Leo")),(("Eta","Leo"),("Zet","Leo")),
        (("Zet","Leo"),("Gam","Leo")),(("Gam","Leo"),("Mu","Leo")),
        (("Mu","Leo"),("Eps","Leo")),(("Gam","Leo"),("Del","Leo")),
        (("Del","Leo"),("Bet","Leo")),(("Del","Leo"),("The","Leo")),(("The","Leo"),("Alp","Leo"))],
    "Scorpius": [(("Bet","Sco"),("Del","Sco")),(("Del","Sco"),("Alp","Sco")),
        (("Alp","Sco"),("Tau","Sco")),(("Tau","Sco"),("Eps","Sco")),
        (("Eps","Sco"),("Mu","Sco")),(("Mu","Sco"),("Zet","Sco")),
        (("Zet","Sco"),("Eta","Sco")),(("Eta","Sco"),("The","Sco")),
        (("The","Sco"),("Iot","Sco")),(("Iot","Sco"),("Kap","Sco")),(("Kap","Sco"),("Lam","Sco"))],
    "Cygnus": [(("Alp","Cyg"),("Gam","Cyg")),(("Gam","Cyg"),("Bet","Cyg")),
        (("Del","Cyg"),("Gam","Cyg")),(("Gam","Cyg"),("Eps","Cyg"))],
    "Gemini": [(("Alp","Gem"),("Bet","Gem")),(("Alp","Gem"),("Eps","Gem")),
        (("Eps","Gem"),("Eta","Gem")),(("Bet","Gem"),("Del","Gem")),
        (("Del","Gem"),("Gam","Gem")),(("Eps","Gem"),("Del","Gem")),
        (("Eta","Gem"),("Mu","Gem")),(("Mu","Gem"),("Gam","Gem"))],
    "Taurus": [(("Alp","Tau"),("Del","Tau")),(("Del","Tau"),("Gam","Tau")),
        (("Gam","Tau"),("Eps","Tau")),(("Alp","Tau"),("Bet","Tau")),(("Del","Tau"),("Zet","Tau"))],
    "Virgo":  [(("Bet","Vir"),("Gam","Vir")),(("Gam","Vir"),("Del","Vir")),
        (("Del","Vir"),("Alp","Vir")),(("Gam","Vir"),("Eps","Vir")),(("Eps","Vir"),("Zet","Vir"))],
    "Sagittarius": [(("Gam","Sgr"),("Del","Sgr")),(("Del","Sgr"),("Eps","Sgr")),
        (("Eps","Sgr"),("Gam","Sgr")),(("Del","Sgr"),("Lam","Sgr")),
        (("Lam","Sgr"),("Sig","Sgr")),(("Sig","Sgr"),("Zet","Sgr")),(("Zet","Sgr"),("Eps","Sgr"))],
    "Aquila": [(("Gam","Aql"),("Alp","Aql")),(("Alp","Aql"),("Bet","Aql")),
        (("Alp","Aql"),("Zet","Aql")),(("Zet","Aql"),("Del","Aql"))],
}

# ── B-V -> RGB: realistic tints, not oversaturated ────────────────
# Naked eye: colors are pastel hints, not vivid. Scale kept moderate.
def bv_to_rgb(bv):
    bv = float(np.clip(bv, -0.4, 2.0))
    if   bv < -0.2: r,g,b = 155, 170, 255          # hot blue-white (e.g. Spica)
    elif bv <  0.0: f=(bv+0.2)/0.2; r,g,b=int(155+f*95),int(170+f*65),255
    elif bv <  0.4: f=bv/0.4;       r,g,b=255,int(245+f*0),int(255-f*75)  # white
    elif bv <  0.8: f=(bv-.4)/.4;   r,g,b=255,int(245-f*40),int(180-f*80) # yellow-white
    elif bv <  1.2: f=(bv-.8)/.4;   r,g,b=255,int(205-f*55),int(100-f*55) # orange
    elif bv <  1.6: f=(bv-1.2)/.4;  r,g,b=255,int(150-f*65),int(45-f*30)  # orange-red
    else:           f=min((bv-1.6)/.4,1); r,g,b=255,int(85-f*45),15       # red
    return (r, g, b)

# ── Load stars ────────────────────────────────────────────────────
print("Loading stars...")
df      = pd.read_csv(CSV)
df      = df[df["mag"] <= 6.5].copy().reset_index(drop=True)
RA_RAD  = np.radians(df["ra"].values * 15.0)
DEC_RAD = np.radians(df["dec"].values)
MAG     = df["mag"].values
CI      = df["ci"].fillna(0.58).values

proper = df["proper"].fillna("").astype(str).str.strip()
bayer  = df["bayer"].fillna("").astype(str).str.strip()
con_f  = df["con"].fillna("").astype(str).str.strip()
NAMES  = np.where((proper != "") & (proper != "nan"), proper,
         np.where((bayer != "") & (con_f != ""), bayer+" "+con_f, ""))

BAYER_IDX = {}
for i,(b,c) in enumerate(zip(bayer.values, con_f.values)):
    if b and c:
        key = (re.sub(r'\d+','',b).strip(), c)
        if key not in BAYER_IDX: BAYER_IDX[key] = i

def make_star_color(bv, mag):
    base = bv_to_rgb(bv)
    # Color only noticeable to naked eye for stars brighter than ~mag 2
    # Even then it's a subtle tint, not a vivid hue
    sat   = max(0.0, min(1.0, (2.0 - mag) / 2.0)) * 0.55
    r = int(255 + (base[0]-255)*sat)
    g = int(255 + (base[1]-255)*sat)
    b = int(255 + (base[2]-255)*sat)
    bright = max(0.28, 1.0 - max(0.0, mag+1.0) / 7.5 * 0.72)
    return (int(r*bright), int(g*bright), int(b*bright))

print("Pre-computing star colours...")
COLORS = np.array([make_star_color(float(CI[i]), float(MAG[i])) for i in range(len(df))],
                  dtype=np.uint8)
print(f"Loaded {len(df)} stars")

# ── Alt/Az ────────────────────────────────────────────────────────
def calc_altaz(utc_dt):
    d      = (utc_dt - _J2000).total_seconds()/86400.0
    gmst_h = (18.697374558 + 24.06570982441908*d) % 24
    lst    = math.radians(((gmst_h + LON/15.0) % 24)*15.0)
    ha     = lst - RA_RAD
    sa     = np.sin(DEC_RAD)*math.sin(_LAT_RAD) + np.cos(DEC_RAD)*math.cos(_LAT_RAD)*np.cos(ha)
    alt_r  = np.arcsin(np.clip(sa,-1,1))
    ca     = np.cos(alt_r)
    eps    = np.where(np.abs(ca)<1e-9,1e-9,ca)
    sin_az = -np.cos(DEC_RAD)*np.sin(ha)/eps
    cos_az = (np.sin(DEC_RAD)-np.sin(alt_r)*math.sin(_LAT_RAD))/(eps*math.cos(_LAT_RAD))
    return np.degrees(alt_r), np.degrees(np.arctan2(sin_az,cos_az)%(2*math.pi))

def sky_to_screen(alt, az):
    r = (90.0-alt)/90.0*SKY_RADIUS
    a = math.radians(az)
    return int(CX+r*math.sin(a)), int(CY-r*math.cos(a))

# ── Milky Way: naked-eye realistic (pale milky white) ─────────────
# Photographs show warm orange/yellow but eyes see a soft white-grey band.
# Galactic center is barely warmer than arms — subtle, not vivid.
MW_RES = 280

def compute_milky_way(lst_rad):
    px = np.linspace(0,WIDTH-1, MW_RES)
    py = np.linspace(0,HEIGHT-1,MW_RES)
    xs,ys = np.meshgrid(px,py)
    dx=xs-CX; dy=CY-ys
    r      = np.sqrt(dx**2+dy**2)
    inside = r<=SKY_RADIUS
    az_rad  = np.arctan2(dx,dy)%(2*np.pi)
    alt_deg = 90.0*(1.0-r/SKY_RADIUS)
    alt_rad = np.radians(np.clip(alt_deg,0,90))

    # Screen -> equatorial (inverse projection)
    sd   = np.sin(alt_rad)*math.sin(_LAT_RAD) - np.cos(alt_rad)*math.cos(_LAT_RAD)*np.cos(az_rad)
    dec_r= np.arcsin(np.clip(sd,-1,1))
    cd   = np.cos(dec_r); eps=np.where(np.abs(cd)<1e-9,1e-9,cd)
    sha  = -np.cos(alt_rad)*np.sin(az_rad)/eps
    cha  = (np.sin(alt_rad)-np.sin(dec_r)*math.sin(_LAT_RAD))/(eps*math.cos(_LAT_RAD))
    ra_r = (lst_rad - np.arctan2(sha,cha))%(2*np.pi)

    # Equatorial -> galactic
    sb  = np.sin(dec_r)*math.sin(DEC_NGP)+np.cos(dec_r)*math.cos(DEC_NGP)*np.cos(ra_r-RA_NGP)
    b_r = np.arcsin(np.clip(sb,-1,1)); b_deg=np.degrees(b_r)
    cb  = np.cos(b_r); eps2=np.where(np.abs(cb)<1e-9,1e-9,cb)
    sl  = np.cos(dec_r)*np.sin(ra_r-RA_NGP)/eps2
    cl  = (np.sin(dec_r)-np.sin(b_r)*math.sin(DEC_NGP))/(eps2*math.cos(DEC_NGP))
    l_r = (L_NCP-np.arctan2(sl,cl))%(2*np.pi); l_deg=np.degrees(l_r)

    # Longitude profile: galactic centre + Cygnus arm + Perseus arm
    l_wrap  = np.minimum(l_deg, 360-l_deg)
    centre  = 0.75*np.exp(-(l_wrap/32)**2)
    cygnus  = 0.48*np.exp(-((l_deg-80)/22)**2)
    perseus = 0.22*np.exp(-((l_deg-150)/30)**2)
    lon_mod = np.clip(0.15+centre+cygnus+perseus, 0.08, 1.0)

    # Cross-section: narrow spine + wide diffuse halo
    w_disk = 24.0 - 9.0*np.cos(l_r)
    w_core = w_disk * 0.22
    spine  = np.exp(-(b_deg/w_core)**2) * 0.70
    halo   = np.exp(-(b_deg/w_disk)**2) * 0.32
    bright = (spine + halo) * lon_mod

    # Great Rift dark lane (l=20-80 deg, Cygnus to Aquila)
    rift_l = np.clip((l_deg-20)/50,0,1) * np.clip((80-l_deg)/50,0,1)
    rift   = rift_l * np.exp(-(b_deg/2.2)**2) * 0.72
    bright = np.clip(bright - rift, 0, 1)

    # Subtle mottling (real MW has lumpy structure)
    streak = 1.0 + 0.09*np.sin(l_r*12+b_deg*0.6) + 0.04*np.cos(l_r*5-b_deg*1.1)
    bright = np.clip(bright*streak, 0, 1)
    bright = np.where(inside & (alt_deg>0), bright, 0.0)

    # Colour: to naked eye the MW is pale white, galactic center barely warmer
    # warmth is confined to near the plane at centre only
    warmth = lon_mod * np.exp(-(b_deg/12)**2)
    r_ch = np.clip(bright * (172 + warmth*14), 0, 255).astype(np.uint8)
    g_ch = np.clip(bright * (170 + warmth*6),  0, 255).astype(np.uint8)
    b_ch = np.clip(bright * (168 - warmth*10), 0, 255).astype(np.uint8)

    rgb  = np.stack([r_ch,g_ch,b_ch], axis=2)
    surf = pygame.surfarray.make_surface(np.transpose(rgb,(1,0,2)))
    return pygame.transform.smoothscale(surf,(WIDTH,HEIGHT))

# ── Sky background: near-black, very subtle horizon gradient ──────
def make_background():
    s = pygame.Surface((WIDTH,HEIGHT))
    s.fill((0,0,0))
    # Real dark sky: nearly black everywhere, barely lighter near horizon
    for ri in range(SKY_RADIUS,0,-1):
        t   = 1.0 - ri/SKY_RADIUS   # 0 at zenith, 1 at horizon
        t2  = t**1.8
        # Very dim: at horizon max (6, 4, 14) — almost invisible gradient
        col = (int(t2*6), int(t2*4), int(t2*14))
        pygame.draw.circle(s, col, (CX,CY), ri, 1)
    # Faint horizon rim
    pygame.draw.circle(s,(35,35,65),(CX,CY),SKY_RADIUS,1)
    return s

# ── Constellation lines ───────────────────────────────────────────
def draw_constellation_lines(alt_arr, az_arr):
    for lines in CONSTELLATIONS.values():
        for (b1,c1),(b2,c2) in lines:
            i1=BAYER_IDX.get((b1,c1)); i2=BAYER_IDX.get((b2,c2))
            if i1 is None or i2 is None: continue
            if alt_arr[i1]<2 or alt_arr[i2]<2: continue
            pygame.draw.line(screen,(32,32,80),
                sky_to_screen(alt_arr[i1],az_arr[i1]),
                sky_to_screen(alt_arr[i2],az_arr[i2]),1)

# ── Draw stars ────────────────────────────────────────────────────
def draw_stars(alt_arr, az_arr):
    above_idx = np.where(alt_arr>0)[0]
    r      = (90.0-alt_arr[above_idx])/90.0*SKY_RADIUS
    az_rad = np.radians(az_arr[above_idx])
    xs     = (CX+r*np.sin(az_rad)).astype(np.int32)
    ys     = (CY-r*np.cos(az_rad)).astype(np.int32)
    ok     = (xs>=0)&(xs<WIDTH)&(ys>=0)&(ys<HEIGHT)
    xs,ys  = xs[ok],ys[ok]
    idx    = above_idx[ok]
    mags   = MAG[idx]
    cols   = COLORS[idx].astype(float)
    sizes  = np.maximum(1,((6.5-mags)/1.5).astype(int))
    alts   = alt_arr[idx]

    # Atmospheric extinction: more air at low altitude dims stars naturally
    # k=0.15 mag/airmass; brightness factor = 10^(-0.06/sin(alt))
    sin_alt    = np.maximum(np.sin(np.radians(alts)), 0.087)  # floor at ~5 deg
    airmass    = np.minimum(1.0/sin_alt, 12.0)
    ext_factor = 10.0**(-0.06 * airmass)                      # ~87% at zenith, 45% at 10 deg
    cols_ext   = cols * ext_factor[:,None]

    # Scintillation: real twinkle is subtle, only for low-altitude stars
    # Naked eye sees ±3-6% brightness variation in bad seeing, not 20%
    t_now = _time.time()
    scint = np.where(
        alts < 25,
        1.0 + np.sin(t_now*3.7 + idx*0.517) * 0.05 * (1.0-np.clip(alts/25, 0, 1)),
        1.0
    )
    cols_tw = np.clip(cols_ext * scint[:,None], 0, 255).astype(np.uint8)

    # Small soft irradiation halo for very bright stars only (mag < 1.5)
    # The eye's irradiation effect makes bright stars appear slightly bloomed,
    # but it's a gentle 2-3x glow, NOT the large halos cameras produce.
    bright_m = mags < 1.5
    if bright_m.any():
        glow_s = pygame.Surface((WIDTH,HEIGHT))
        glow_s.fill((0,0,0))
        for x,y,sz,col,mag in zip(xs[bright_m], ys[bright_m],
                                   sizes[bright_m], cols[bright_m].astype(int),
                                   mags[bright_m]):
            glow_r = max(4, int(sz)*3)   # max 3x star radius, not 10x
            for rg in range(glow_r,0,-1):
                f  = (1.0-rg/glow_r)**3.0 * 0.45   # very dim, fast falloff
                gc = (min(255,int(col[0]*f)), min(255,int(col[1]*f)), min(255,int(col[2]*f)))
                if any(v>2 for v in gc):
                    pygame.draw.circle(glow_s, gc, (x,y), rg)
        screen.blit(glow_s,(0,0),special_flags=pygame.BLEND_ADD)

    # No diffraction spikes — those are a telescope/camera artifact,
    # not visible to the naked eye.

    # Single-pixel stars via surfarray (fast bulk write)
    sm = sizes==1
    if sm.any():
        pxa = pygame.surfarray.pixels3d(screen)
        pxa[xs[sm],ys[sm],0] = cols_tw[sm,0]
        pxa[xs[sm],ys[sm],1] = cols_tw[sm,1]
        pxa[xs[sm],ys[sm],2] = cols_tw[sm,2]
        del pxa

    # Multi-pixel stars (brightest ~100)
    lg = ~sm
    for x,y,sz,col in zip(xs[lg],ys[lg],sizes[lg],cols_tw[lg]):
        pygame.draw.circle(screen,(int(col[0]),int(col[1]),int(col[2])),(int(x),int(y)),int(sz))

# ── Labels ────────────────────────────────────────────────────────
def draw_labels(alt_arr, az_arr):
    vis = np.where(alt_arr>5)[0]
    if not len(vis): return
    for i in vis[np.argsort(MAG[vis])[:20]]:
        name=NAMES[i]
        if not name: continue
        x,y=sky_to_screen(alt_arr[i],az_arr[i])
        sz=max(1,int((6.5-MAG[i])/1.5))
        screen.blit(font_label.render(name,True,(200,175,90)),(x+sz+4,y-6))

# ── HUD ───────────────────────────────────────────────────────────
def draw_hud(utc_dt):
    for label,az in (("N",0),("E",90),("S",180),("W",270)):
        a=math.radians(az); r=SKY_RADIUS+26
        sx=int(CX+r*math.sin(a)); sy=int(CY-r*math.cos(a))
        s=font_compass.render(label,True,(170,145,45))
        screen.blit(s,s.get_rect(center=(sx,sy)))
    screen.blit(font_hud.render(utc_dt.strftime("UTC  %H:%M:%S"),True,(70,180,90)),(14,10))
    screen.blit(font_hud.render(f"{LAT}N   {abs(LON)}W",         True,(70,180,90)),(14,28))

# ── Main ──────────────────────────────────────────────────────────
pygame.init()
screen       = pygame.display.set_mode((WIDTH,HEIGHT))
BG           = make_background()
font_label   = pygame.font.SysFont("consolas",11)
font_compass = pygame.font.SysFont("consolas",16,bold=True)
font_hud     = pygame.font.SysFont("consolas",13)
clock        = pygame.time.Clock()
pygame.display.set_caption("Night Sky — Richmond VA  |  Esc to quit")

print("Computing Milky Way...")
now   = datetime.now(timezone.utc)
d0    = (now-_J2000).total_seconds()/86400.0
gmst0 = (18.697374558+24.06570982441908*d0)%24
lst0  = math.radians(((gmst0+LON/15.0)%24)*15.0)
MW_SURF = compute_milky_way(lst0)
mw_last = 0

print("Live — Esc to quit.")
frame=0; running=True
while running:
    for ev in pygame.event.get():
        if ev.type==pygame.QUIT: running=False
        if ev.type==pygame.KEYDOWN and ev.key==pygame.K_ESCAPE: running=False

    now    = datetime.now(timezone.utc)
    alt,az = calc_altaz(now)

    if frame-mw_last >= 60:
        d    = (now-_J2000).total_seconds()/86400.0
        gmst = (18.697374558+24.06570982441908*d)%24
        lst  = math.radians(((gmst+LON/15.0)%24)*15.0)
        MW_SURF = compute_milky_way(lst)
        mw_last = frame

    screen.blit(BG,(0,0))
    screen.blit(MW_SURF,(0,0),special_flags=pygame.BLEND_ADD)
    draw_constellation_lines(alt,az)
    draw_stars(alt,az)
    draw_labels(alt,az)
    draw_hud(now)
    pygame.display.flip()

    frame+=1
    if frame%180==0:
        print(f"{now.strftime('%H:%M:%S')} UTC  fps={clock.get_fps():.1f}")
    clock.tick(30)

pygame.quit()
sys.exit()
