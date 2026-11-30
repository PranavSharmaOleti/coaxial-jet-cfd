import sys
import numpy as np

for f in sys.argv[1:]:
    lines = open(f, errors="ignore").read().splitlines()

    idx = None
    for k, line in enumerate(lines):
        if line.strip().startswith("POINTS"):
            idx = k
            break

    if idx is None:
        print(f, "-> no POINTS section")
        continue

    parts = lines[idx].split()
    n = int(parts[1])

    tokens = []
    k = idx + 1
    while len(tokens) < 3 * n and k < len(lines):
        tokens.extend(lines[k].split())
        k += 1

    pts = np.array(tokens[:3 * n], dtype=float).reshape(-1, 3)
    lo, hi = pts.min(axis=0), pts.max(axis=0)

    print(f)
    print(f"  points: {n}")
    print(f"  x: {lo[0]:.6f} .. {hi[0]:.6f}")
    print(f"  y: {lo[1]:.6f} .. {hi[1]:.6f}")
    print(f"  z: {lo[2]:.6f} .. {hi[2]:.6f}")
