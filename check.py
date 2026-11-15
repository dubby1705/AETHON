import rasterio
src = rasterio.open("DTEEC_001488_1750_001752_1750_U02.IMG")   # use your exact file name
print("size:", src.width, "x", src.height)
print("pixel size (m):", src.res)
print("bounds:", src.bounds)
print("crs:", src.crs)