import numpy as np
import sys

STL = sys.argv[1]
OUT = sys.argv[2]

raw = open(STL, "rb").read()

# Binary STL
if not (raw[:5] == b"solid" and b"facet" in raw[:2000]):
    dt = np.dtype([
        ("normal", "<f4", 3),
        ("v1", "<f4", 3),
        ("v2", "<f4", 3),
        ("v3", "<f4", 3),
        ("attr", "<u2"),
    ])
    n = int(np.frombuffer(raw, dtype="<u4", count=1, offset=80)[0])
    arr = np.frombuffer(raw, dtype=dt, count=n, offset=84)
    pts = np.stack([
        arr["v1"].astype(np.float64),
        arr["v2"].astype(np.float64),
        arr["v3"].astype(np.float64),
    ]).reshape(-1, 3)
else:
    txt = raw.decode("ascii", errors="ignore")
    pts = []
    for line in txt.splitlines():
        s = line.strip()
        if s.startswith("vertex"):
            pts.append([float(v) for v in s.split()[1:4]])
    pts = np.asarray(pts, dtype=np.float64)

x = pts[:, 0]
r = np.abs(pts[:, 1])   # CORRECT: radial coordinate is y; z is slab thickness

# Nozzle-wall-like points: upstream of x=0, radial band of the nozzle
nozzle = (
    (x <= 1e-6)
    & (x >= -0.2306)
    & (r > 0.015)
    & (r < 0.052)
    & (np.abs(x + 0.1998) > 1e-3)   # exclude jet-inlet patch
)

# Jet-inlet-like points
jet = (np.abs(x + 0.1998) < 1e-3) & (r < 0.045)

xn, rn = x[nozzle], r[nozzle]
xj, rj = x[jet], r[jet]

x_inlet = -0.1998
x_exit = 0.0
N = 40
xs = np.linspace(x_inlet, x_exit, N)

inner = []
outer = []
for xc in xs:
    sel = np.abs(xn - xc) < 0.006
    if np.count_nonzero(sel) < 4:
        rr = rn[np.argsort(np.abs(xn - xc))[:12]]
    else:
        rr = rn[sel]
    inner.append(rr.min())
    outer.append(rr.max())

inner = np.asarray(inner)
outer = np.asarray(outer)

# Jet-inlet radius is the authoritative inner radius at the inlet plane
if rj.size:
    inner[0] = rj.max()
    outer[0] = max(outer[0], rj.max())

# Light 3-point smoothing only. NO monotonic forcing.
def smooth(a):
    b = a.copy()
    for i in range(1, len(a)-1):
        b[i] = 0.25*a[i-1] + 0.5*a[i] + 0.25*a[i+1]
    return b

inner = smooth(inner)
outer = smooth(outer)
outer = np.maximum(outer, inner + 0.001)

# Extend solid upstream beyond the background mesh inlet
xs = np.concatenate(([-0.23], xs))
inner = np.concatenate(([inner[0]], inner))
outer = np.concatenate(([outer[0]], outer))

with open(OUT, "w") as f:
    f.write("# x_m r_inner_m r_outer_m status\n")
    for a, b, c in zip(xs, inner, outer):
        f.write(f"{a:.8f} {b:.8f} {c:.8f} inferred\n")

print(f"stations = {N}")
print(f"inlet  r_inner = {inner[0]:.6f} m")
print(f"min    r_inner = {inner.min():.6f} m at x = {xs[inner.argmin()]:.6f} m")
print(f"exit   r_inner = {inner[-1]:.6f} m")
print(f"exit   r_outer = {outer[-1]:.6f} m")
print(f"written: {OUT}")
