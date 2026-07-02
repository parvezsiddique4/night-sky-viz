# Night Sky Visualizer 🌌

A real-time, accurate night sky renderer for **Richmond, VA (37.652°N, 77.603°W)** built with Python and Pygame. Plots 8,900+ stars from the HYG star catalog with live positions that update every frame as Earth rotates.

---

## Features

- **Real-time star positions** — pure numpy math (GMST → LST → hour angle → alt/az), accurate to ~0.1° altitude
- **8,921 stars** from the HYG v4.1 catalog, filtered to naked-eye limit (mag ≤ 6.5)
- **Astrophoto-realistic colours** — deep blue-indigo sky, warm amber Milky Way centre, blue-purple outer arms
- **Milky Way rendering** — two-component profile (bright spine + diffuse halo), Great Rift dark lane, galactic structure from longitude brightness model
- **Atmospheric extinction** — stars near the horizon are correctly dimmed by the longer air path
- **Star colours from B-V index** — blue-white hot stars, orange/red cool giants, subtle tints matching actual stellar temperatures
- **Constellation lines** — 12 constellations (Ursa Major, Orion, Cassiopeia, Leo, Scorpius, Cygnus, Gemini, Taurus, Virgo, Sagittarius, Aquila, Ursa Minor)
- **Star labels** — top 20 brightest visible stars labelled in real time
- **Smooth motion** — 30 fps with full position recalculation every frame
- **Time-lapse export** — 12-hour night compressed to 90-second MP4

---

## Files

| File | Purpose |
|------|---------|
| `star_render.py` | Main real-time visualizer (run this) |
| `star_timelapse.py` | Renders 12-hour night to MP4 |
| `star_engine.py` | Console: prints top visible stars and their alt/az |

---

## Requirements

```
pip install pygame numpy pandas
```

You also need the **HYG Star Database v4.1**:

1. Download `hygdata_v41.csv` from [astronexus/HYG-Database](https://github.com/astronexus/HYG-Database)
2. Rename it to `hyg.csv` and place it in the same folder as the scripts

---

## Run

```bash
python star_render.py
```

Press **Esc** to quit. The window title shows UTC time. Compass labels N/E/S/W mark the horizon directions.

To render a time-lapse:
```bash
python star_timelapse.py
```
Outputs `night_sky_timelapse.mp4` (~90 seconds, 12 simulated hours).

---

## Accuracy

Verified against Astropy:

| Error | Value |
|-------|-------|
| Mean altitude error | ~0.11° |
| Mean azimuth error | ~0.39° |

Main source of error: precession not applied (J2000 coordinates used directly). For a visual renderer this is well within acceptable limits.

---

## Tech Stack

- **Python 3.11** — numpy, pandas, pygame
- **HYG Star Database v4.1** — 119,627 stars with B-V colour index, proper names, Bayer designations
- **Coordinate math** — GMST formula, spherical trig alt/az, IAU galactic pole constants for Milky Way projection
- **Rendering** — `pygame.surfarray` for bulk star writes, `BLEND_ADD` for Milky Way overlay, `smoothscale` for fast Milky Way upscaling
