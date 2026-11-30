from pathlib import Path
import re
import sys

case = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("cases/BASE_v2_smoke")
proc = case / "processor0"
t = case / "processor0/100"
mesh = proc / "constant/polyMesh"

def body_after_count(path):
    lines = path.read_text().splitlines()
    i = next(i for i, l in enumerate(lines) if l.strip().isdigit())
    assert lines[i + 1].strip() == "(", f"bad list start in {path}"
    out = []
    for l in lines[i + 2:]:
        if l.strip() == ")":
            break
        out.append(l)
    return "\n".join(out)

pts = []
for m in re.finditer(r"\(([^()]*)\)", body_after_count(mesh / "points")):
    pts.append(tuple(float(x) for x in m.group(1).split()))

faces = []
for m in re.finditer(r"\d+\s*\(([^()]*)\)", body_after_count(mesh / "faces")):
    faces.append([int(x) for x in m.group(1).split()])

def int_list(path):
    return [int(x) for x in re.findall(r"-?\d+", body_after_count(path))]

owner = int_list(mesh / "owner")
neighbour = int_list(mesh / "neighbour")

cell_vertices = [set() for _ in range(max(owner) + 1)]
for fi, verts in enumerate(faces):
    cell_vertices[owner[fi]].update(verts)
    if fi < len(neighbour):
        cell_vertices[neighbour[fi]].update(verts)

centres = []
for verts in cell_vertices:
    if not verts:
        centres.append((float("nan"),) * 3)
    else:
        centres.append(tuple(sum(pts[v][j] for v in verts) / len(verts) for j in range(3)))

def scalar_values(name):
    s = (t / name).read_text()
    m = re.search(r"internalField\s+nonuniform\s+List<scalar>\s*\d+\s*\((.*?)\)\s*;", s, re.S)
    if not m:
        return None
    return [float(x) for x in re.findall(r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?", m.group(1))]

def vector_values(name):
    s = (t / name).read_text()
    m = re.search(r"internalField\s+nonuniform\s+List<vector>\s*\d+\s*\((.*?)\)\s*;", s, re.S)
    if not m:
        return None
    return [tuple(float(x) for x in v.split()) for v in re.findall(r"\(([^()]*)\)", m.group(1))]

def show(label, vals, key=lambda v: v, n=3):
    if vals is None:
        print(f"{label}: missing/uniform")
        return
    pairs = [(key(v), i) for i, v in enumerate(vals)]
    low = sorted(pairs, key=lambda p: p[0])[:n]
    high = sorted(pairs, key=lambda p: p[0], reverse=True)[:n]
    print(f"{label}:")
    for tag, group in (("low", low), ("high", high)):
        for value, i in group:
            c = centres[i]
            print(f"  {tag} value={value:.8g} cell={i} centre=({c[0]:.6g} {c[1]:.6g} {c[2]:.6g})")

U = vector_values("U")
if U:
    show("Ux", U, key=lambda v: v[0])
    show("Uy", U, key=lambda v: v[1])
    show("Uz", U, key=lambda v: v[2])
for name in ("p", "T", "k", "omega", "nut"):
    show(name, scalar_values(name))
