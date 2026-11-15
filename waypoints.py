import json

d = json.load(open("MSL_waypoints.json"))
feats = d["features"] if isinstance(d, dict) and "features" in d else d
print("records:", len(feats))
print("first record keys:", feats[0].get("properties", feats[0]).keys() if isinstance(feats[0], dict) else feats[0])

pts = []
for f in feats:
    p = f.get("properties", {})
    g = f.get("geometry", {})
    c = g.get("coordinates") if g else None
    sol = p.get("sol")
    if c and sol is not None:
        lon, lat = c[0], c[1]
        pts.append((int(sol), lat, lon))

pts.sort()
print("sols from", pts[0][0], "to", pts[-1][0])

# DTM footprint from the check.py output
LAT0, LAT1, LON0, LON1 = -4.95, -4.72, 137.24, 137.35
inside = [p for p in pts if LAT0 <= p[1] <= LAT1 and LON0 <= p[2] <= LON1]
print("waypoints inside the DTM:", len(inside))
if inside:
    print("sol range inside DTM:", inside[0][0], "to", inside[-1][0])

# the 2025 boxwork period
box = [p for p in pts if 4580 <= p[0] <= 4800]
print("waypoints sols 4580-4800:", len(box))
if box:
    print("  first:", box[0], " last:", box[-1])
    print("  mean lat %.3f, mean lon %.3f" % (sum(p[1] for p in box)/len(box), sum(p[2] for p in box)/len(box)))
else:
    print("  (none: file may end earlier. Last waypoint:", pts[-1], ")")