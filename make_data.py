import rasterio, numpy as np, json, math
from rasterio.windows import Window
from scipy.ndimage import uniform_filter
from PIL import Image

DTM = "DTEEC_001488_1750_001752_1750_U02.IMG"   # your exact file name
R = 3396190.0                                   # Mars radius from the file's CRS
CENTER_LAT, CENTER_LON = None, None             # None = middle of the DTM
SIZE_M = 4000                                   # crop size in metres
BLOCK = 5                                       # route grid = 5 pixels (~5 m)

src = rasterio.open(DTM)
res = src.res[0]
b = src.bounds

if CENTER_LAT is None:
    cx, cy = (b.left + b.right) / 2, (b.bottom + b.top) / 2
else:
    cx = R * math.radians(CENTER_LON - 137.3)
    cy = R * math.radians(CENTER_LAT)

n = (int(SIZE_M / res) // BLOCK) * BLOCK
col0 = int((cx - SIZE_M / 2 - b.left) / res)
row0 = int((b.top - (cy + SIZE_M / 2)) / res)
col0 = max(0, min(col0, src.width - n))
row0 = max(0, min(row0, src.height - n))

dem = src.read(1, window=Window(col0, row0, n, n)).astype("float32")
bad = ~np.isfinite(dem) | (dem < -1e5) | (dem > 1e5)
print("bad pixels: %.1f%%" % (100 * bad.mean()))
dem[bad] = np.nanmedian(dem[~bad])

# bounds of the crop in metres and in lat/lon
x0 = b.left + col0 * res
ytop = b.top - row0 * res
x1, ybot = x0 + n * res, ytop - n * res
ll = lambda x, y: (math.degrees(y / R), 137.3 + math.degrees(x / R))

# slope on a lightly smoothed DEM
ds = uniform_filter(dem, 5)
dy, dx = np.gradient(ds, res)
slope = np.degrees(np.arctan(np.hypot(dx, dy)))

# roughness (boulder proxy) and hollow (sand-trap proxy)
detr = dem - uniform_filter(dem, 15)
rough = np.sqrt(np.maximum(uniform_filter(detr**2, 5) - uniform_filter(detr, 5)**2, 0))
rough_n = np.clip(rough / (np.percentile(rough, 99) + 1e-6), 0, 1)
hollow = (uniform_filter(dem, 31) - dem) > 0.5

# hillshade (sun from NW, 45 deg high)
az, alt = math.radians(315), math.radians(45)
gx, gn = dx, -dy
nrm = np.sqrt(gx**2 + gn**2 + 1)
L = (math.sin(az) * math.cos(alt), math.cos(az) * math.cos(alt), math.sin(alt))
hs = np.clip((-gx * L[0] - gn * L[1] + L[2]) / nrm, 0, 1)
half = n // 2
Image.fromarray((hs * 255).astype("uint8")).resize((half, half)).save("hillshade.png")

# colour slope map: green <10, yellow 10-20, red 20-30, black >30
rgb = np.zeros((n, n, 3), "uint8")
rgb[slope < 10] = (60, 180, 75)
rgb[(slope >= 10) & (slope < 20)] = (240, 220, 40)
rgb[(slope >= 20) & (slope < 30)] = (220, 50, 40)
rgb[slope >= 30] = (0, 0, 0)
Image.fromarray(rgb).resize((half, half), Image.NEAREST).save("slope.png")

# route cost grid, ~5 m cells
cost = 1 + (slope / 10) ** 2 + 2 * rough_n + 3 * hollow
nogo = slope > 20
g = n // BLOCK
cost_b = cost.reshape(g, BLOCK, g, BLOCK).mean(axis=(1, 3))
nogo_b = nogo.reshape(g, BLOCK, g, BLOCK).mean(axis=(1, 3)) > 0.25
cost_b[nogo_b] = 9999

json.dump({"w": g, "h": g, "cell_m": BLOCK * res, "cost": np.round(cost_b, 1).flatten().tolist()},
          open("grid.json", "w"))
json.dump({"x0": x0, "x1": x1, "y_top": ytop, "y_bottom": ybot, "px": n, "res_m": res,
           "lat_top": ll(x0, ytop)[0], "lat_bottom": ll(x0, ybot)[0],
           "lon_left": ll(x0, ytop)[1], "lon_right": ll(x1, ytop)[1]},
          open("meta.json", "w"), indent=1)

print("crop lat %.3f to %.3f, lon %.3f to %.3f" % (ll(x0, ybot)[0], ll(x0, ytop)[0], ll(x0, ytop)[1], ll(x1, ytop)[1]))
print("grid %d x %d cells" % (g, g))
print("max slope %.1f deg; area steeper than 20 deg: %.1f%%" % (slope.max(), 100 * nogo.mean()))
print("elevation range: %.0f to %.0f m" % (dem.min(), dem.max()))
H = n // 10
dem_small = dem[:H*10, :H*10].reshape(H, 10, H, 10).mean(axis=(1, 3))
json.dump({"n": H, "extent_m": float(H*10*res), "min": float(dem_small.min()),
           "h": np.round(dem_small, 1).flatten().tolist()}, open("height.json", "w"))
print("height.json written", H, "x", H)