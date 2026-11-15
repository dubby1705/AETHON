# Crops the real HiRISE image to exactly the same square as your terrain, and saves ortho.png
import rasterio, json, numpy as np
from rasterio.windows import from_bounds
from PIL import Image

ORTHO = "PSP_001752_1750_RED_C_01_ORTHO.JP2"   # EDIT: the exact file name you downloaded (.JP2 or .tif)
m = json.load(open("meta.json"))
src = rasterio.open(ORTHO)
print("image bounds:", src.bounds, " pixel size:", src.res)
win = from_bounds(m["x0"], m["y_bottom"], m["x1"], m["y_top"], src.transform)
img = src.read(1, window=win, out_shape=(2048, 2048), boundless=True, fill_value=0).astype("float32")
valid = img > 0
print("coverage of your crop: %.0f%%" % (100 * valid.mean()))
if valid.any():
    lo, hi = np.percentile(img[valid], [1, 99])
    img = np.clip((img - lo) / (hi - lo + 1e-6), 0, 1)
Image.fromarray((img * 255).astype("uint8")).save("ortho.png")
print("saved ortho.png")
