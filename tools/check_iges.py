import re
import numpy as np

path = "phd_package/geometry/SMC017-221000-Geom.igs"
lines = open(path, errors="ignore").read().splitlines()

# IGES parameter rows end with "<de>P<seq>"; join continuation rows per DE.
groups = {}
for line in lines:
    m = re.search(r"(\d+)P\s+(\d+)\s*$", line)
    if not m:
        continue
    de = int(m.group(2))
    groups[de] = groups.get(de, "") + " " + line[:m.start()]

num_re = re.compile(r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[Ee][-+]?\d+)?")
pts = []

for de, body in groups.items():
    v = [float(x) for x in num_re.findall(body)]
    if not v or int(v[0]) != 110:       # LINE entity only
        continue
    # LINE parameters: x1 y1 z1 x2 y2 z2
    pts.append((v[1], v[2], v[3]))
    pts.append((v[4], v[5], v[6]))

pts = np.asarray(pts)
lo, hi = pts.min(axis=0), pts.max(axis=0)

print("LINE entities used:", sum(1 for b in groups.values()
      if [float(x) for x in num_re.findall(b)][:1] == [110.0]))
print("line endpoints:", len(pts))
print(f"x: {lo[0]:.8f} .. {hi[0]:.8f}")
print(f"y: {lo[1]:.8f} .. {hi[1]:.8f}")
print(f"z: {lo[2]:.8f} .. {hi[2]:.8f}")

lx = hi[0] - lo[0]
ly = hi[1] - lo[1]
print(f"x length = {lx:.8f} m ; /40 = {lx/40*1000:.3f} mm")
print(f"y length = {ly:.8f} m ; /30 = {ly/30*1000:.3f} mm")

for target in (0.03940556, 0.04935, 1.524, 2.032, -0.23051819870472):
    q = pts[np.argmin(np.abs(pts[:,1] - target))]
    print(f"near y={target:.8f}: x={q[0]:.8f}")
