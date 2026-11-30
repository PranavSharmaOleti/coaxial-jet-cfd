#!/usr/bin/env python3
"""Vortex-identification figure and plume-evolution animation."""
from pathlib import Path
import re
import subprocess
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.interpolate import griddata

ROOT = Path(__file__).resolve().parents[2]
CASE = ROOT / "cases/SHOCK_SST_8"
FIG = ROOT / "research_package/figures"
ANIM = ROOT / "research_package/animations"
FRAMES = ANIM / "frames"
FIG.mkdir(parents=True, exist_ok=True)
ANIM.mkdir(parents=True, exist_ok=True)
FRAMES.mkdir(parents=True, exist_ok=True)


def scal(path):
    s = path.read_text()
    m = re.search(r"internalField\s+nonuniform\s+List<[^>]+>\s*\d+\s*\((.*?)\)\s*;", s, re.S)
    if not m:
        return np.array([])
    return np.array([float(x) for x in re.findall(r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?", m.group(1))])


def vec(path):
    s = path.read_text()
    m = re.search(r"internalField\s+nonuniform\s+List<vector>\s*\d+\s*\((.*?)\)\s*;", s, re.S)
    if not m:
        return np.zeros((0, 3))
    return np.array([[float(v) for v in t.split()] for t in re.findall(r"\(([^()]*)\)", m.group(1))])


def load(proc, t):
    d = CASE / proc / t
    C = vec(d / "C") if (d / "C").is_file() else np.zeros((0, 3))
    out = {}
    for n in ("Ma", "Q", "Lambda2"):
        if (d / n).is_file():
            out[n] = scal(d / n)
    if (d / "vorticity").is_file():
        out["vorticity"] = vec(d / "vorticity")
    return C, out


procs = sorted([p.name for p in CASE.iterdir() if p.is_dir() and p.name.startswith("processor")])
C, f0 = load(procs[0], "0.5")
for p in procs[1:]:
    Cp, _ = load(p, "0.5")
    C = np.vstack([C, Cp])
x = C[:, 0]
r = np.sqrt(C[:, 1] ** 2 + C[:, 2] ** 2)

# Assemble final-time vortex quantities.
fields = {n: [] for n in ("Q", "Lambda2", "vortmag")}
for p in procs:
    Cp, fp = load(p, "0.5")
    if "Q" in fp:
        fields["Q"].append(fp["Q"])
    if "Lambda2" in fp:
        fields["Lambda2"].append(fp["Lambda2"])
    if "vorticity" in fp:
        fields["vortmag"].append(np.linalg.norm(fp["vorticity"], axis=1))
fields = {k: np.concatenate(v) for k, v in fields.items() if v}
near = x <= 0.4
xi = np.linspace(0, 0.4, 360)
ri = np.linspace(-0.16, 0.16, 180)
Xi, Ri = np.meshgrid(xi, ri)


def grid(val):
    return griddata((np.concatenate([x[near], x[near]]),
                     np.concatenate([r[near], -r[near]])),
                    np.concatenate([val[near], val[near]]), (Xi, Ri), method="linear")


fig, axs = plt.subplots(3, 1, figsize=(10, 9))
for ax, (key, title, cmap) in zip(axs, [
        ("vortmag", r"|vorticity| [1/s]", "magma"),
        ("Q", "Q criterion", "RdBu_r"),
        ("Lambda2", "Lambda-2", "RdBu_r")]):
    V = grid(fields[key])
    cf = ax.pcolormesh(Xi, Ri, V, shading="auto", cmap=cmap)
    ax.axhline(0, color="k", lw=0.4, alpha=0.5)
    ax.set_ylabel("r [m]")
    ax.set_title(title)
    plt.colorbar(cf, ax=ax, shrink=0.85)
axs[-1].set_xlabel("x [m]")
fig.suptitle("Vortex identification in the near jet plume")
fig.tight_layout()
fig.savefig(FIG / "07_vortex_identification.png", dpi=180)
plt.close(fig)

# Animation frames from written time labels.
times = sorted([p.name for p in (CASE / procs[0]).iterdir()
                if p.is_dir() and re.fullmatch(r"\d+\.\d+", p.name)], key=float)
for t in times:
    vals = []
    for p in procs:
        Cp, fp = load(p, t)
        vals.append(fp["Ma"])
    ma = np.concatenate(vals)
    V = grid(ma)
    fig, ax = plt.subplots(figsize=(9, 4.2))
    cf = ax.pcolormesh(Xi, Ri, V, shading="auto", cmap="turbo", vmin=0.4, vmax=1.85)
    ax.axhline(0, color="k", lw=0.4, alpha=0.5)
    ax.set_xlim(0, 0.4); ax.set_ylim(-0.16, 0.16)
    ax.set_xlabel("x [m]"); ax.set_ylabel("r [m]")
    ax.set_title(f"Mach field — run label {t}")
    plt.colorbar(cf, ax=ax)
    fig.tight_layout()
    fig.savefig(FRAMES / f"mach_{float(t):05.2f}.png", dpi=120)
    plt.close(fig)

ffmpeg = subprocess.run([
    "ffmpeg", "-y", "-framerate", "4",
    "-pattern_type", "glob", "-i", str(FRAMES / "mach_*.png"),
    "-pix_fmt", "yuv420p", "-movflags", "+faststart",
    str(ANIM / "plume_mach_evolution.mp4")], capture_output=True, text=True)
print("FFMPEG_EXIT", ffmpeg.returncode)
print("FRAMES", len(times), "TIMES", times)
