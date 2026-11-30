import numpy as np
import sys

CSV = sys.argv[1]
OUT = sys.argv[2]

data = np.genfromtxt(CSV, names=True, dtype=float)
xs = data["x_m"]
ri = data["r_inner_m"]
ro = data["r_outer_m"]

half = np.deg2rad(2.5)
ntheta = 25
thetas = np.linspace(-half, half, ntheta)

r_axis = 1e-5  # tiny axis radius to avoid degenerate cells

def p(x, r, t):
    return np.array([x, r*np.cos(t), r*np.sin(t)])

def tri(a, b, c):
    return [a, b, c]

tris = []

# Inner and outer revolved surfaces
for i in range(len(xs)-1):
    for j in range(ntheta-1):
        t0, t1 = thetas[j], thetas[j+1]

        # inner surface
        a = p(xs[i],   ri[i],   t0)
        b = p(xs[i+1], ri[i+1], t0)
        c = p(xs[i+1], ri[i+1], t1)
        d = p(xs[i],   ri[i],   t1)
        tris += [tri(a,b,c), tri(a,c,d)]

        # outer surface
        a = p(xs[i],   ro[i],   t0)
        b = p(xs[i+1], ro[i+1], t0)
        c = p(xs[i+1], ro[i+1], t1)
        d = p(xs[i],   ro[i],   t1)
        tris += [tri(a,d,c), tri(a,c,b)]

# Theta-end caps (annular sectors)
for t in (thetas[0], thetas[-1]):
    for i in range(len(xs)-1):
        a = p(xs[i],   ri[i],   t)
        b = p(xs[i+1], ri[i+1], t)
        c = p(xs[i+1], ro[i+1], t)
        d = p(xs[i],   ro[i],   t)
        tris += [tri(a,b,c), tri(a,c,d)]

# Inlet and exit annular caps
for i in (0, len(xs)-1):
    for j in range(ntheta-1):
        t0, t1 = thetas[j], thetas[j+1]
        a = p(xs[i], ri[i], t0)
        b = p(xs[i], ro[i], t0)
        c = p(xs[i], ro[i], t1)
        d = p(xs[i], ri[i], t1)
        tris += [tri(a,b,c), tri(a,c,d)]

with open(OUT, "w") as f:
    f.write("solid nozzleSolid\n")
    for a,b,c in tris:
        n = np.cross(b - a, c - a)
        nn = np.linalg.norm(n)
        if nn > 0:
            n = n / nn
        f.write(f"  facet normal {n[0]:.10e} {n[1]:.10e} {n[2]:.10e}\n    outer loop\n")
        for q in (a,b,c):
            f.write(f"      vertex {q[0]:.10e} {q[1]:.10e} {q[2]:.10e}\n")
        f.write("    endloop\n  endfacet\n")
    f.write("endsolid nozzleSolid\n")

print(f"wrote {len(tris)} triangles to {OUT}")
