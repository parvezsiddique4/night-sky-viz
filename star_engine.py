import pandas as pd
from astropy.coordinates import SkyCoord, EarthLocation, AltAz
from astropy.time import Time
import astropy.units as u
from datetime import datetime, timezone

LAT =  37.652
LON = -77.603  # west is negative

print("Loading star database...")
df = pd.read_csv(r"C:\Users\siddi\hyg.csv")

# Keep only naked-eye visible stars
df = df[df["mag"] <= 6.5].copy()
print(f"Stars mag <= 6.5: {len(df)}")

# Observer setup
location = EarthLocation(lat=LAT * u.deg, lon=LON * u.deg, height=50 * u.m)
now = Time(datetime.now(timezone.utc), scale="utc")
frame = AltAz(obstime=now, location=location)

# ra in the HYG CSV is decimal hours
coords = SkyCoord(
    ra=df["ra"].values * u.hourangle,
    dec=df["dec"].values * u.deg,
    frame="icrs",
)

print("Calculating alt/az for all stars...")
altaz = coords.transform_to(frame)

df["alt"] = altaz.alt.deg
df["az"]  = altaz.az.deg

# Only above horizon
visible = df[df["alt"] > 0].copy()

# Sort brightest first (lower mag = brighter)
visible = visible.sort_values("mag")

print(f"\nObserver : {LAT}°N, {abs(LON)}°W")
print(f"UTC time : {now.iso}")
print(f"Visible  : {len(visible)} stars above horizon\n")

print(f"{'#':<4} {'Name':<18} {'Alt':>8} {'Az':>8} {'Mag':>6}")
print("-" * 50)

count = 0
for _, star in visible.iterrows():
    if count >= 20:
        break
    name = str(star["proper"]).strip() if pd.notna(star["proper"]) and str(star["proper"]).strip() else (
        f"HIP {int(star['hip'])}" if pd.notna(star["hip"]) else
        f"HD {int(star['hd'])}"  if pd.notna(star["hd"])  else "—"
    )
    print(f"{count+1:<4} {name:<18} {star['alt']:>7.2f}°  {star['az']:>7.2f}°  {star['mag']:>5.2f}")
    count += 1
