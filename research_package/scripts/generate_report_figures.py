#!/usr/bin/env python3
"""Generate report figures and CSV datasets from cases/SHOCK_SST_8 time 0.5."""
from pathlib import Path
import re
import sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.interpolate import griddata
from scipy.signal import find_peaks

ROOT = Path(__file__).resolve().parents[2]
CASE = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "cases/SHOCK_SST_8"
TIME = sys.argv[2] if len(sys.argv) > 2 else "0.5"
FIG = ROOT / "research_package/figures"
CSV = ROOT / "research_package/csv"
FIG.mkdir(parents=True, exist_ok=True)
CSV.mkdir(parents=True, exist_ok=True)


def scalar_values(path):
    s = path.read_text()
    m = re.search(r"internalField\s+nonuniform\s+List<[^>]+>\s*\d+\s*\((.*?)\)\s*;", s, re.S)
    if not m:
        m = re.search(r"internalField\s+uniform\s+([-\d.eE+]+)\s*;", s)
        return np.array([float(m.group(1))]) if m else np.array([])
    return np.array([float(x) for x in re.findall(r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?", m.group(1))])


def vector_values(path):
    s = path.read_text()
    m = re.search(r"internalField\s+nonuniform\s+List<vector>\s*\d+\s*\((.*?)\)\s*;", s, re.S)
    if not m:
        return np.zeros((0, 3))
    return np.array([[float(v) for v in t.split()] for t in re.findall(r"\(([^()]*)\)", m.group(1))])


def load_time():
    data = {}
    for proc in sorted([p for p in CASE.iterdir() if p.is_dir() and p.name.startswith("processor")]):
        t = proc / TIME
        if not t.is_dir():
            continue
        C = vector_values(t / "C")
        if len(C) == 0:
            continue
        fields = {name: scalar_values(t / name) for name in ("p", "rho", "T", "Ma", "k", "omega", "nut")}
        U = vector_values(t / "U")
        fields["Ux"] = U[:, 0]
        fields["Umag"] = np.linalg.norm(U, axis=1)
        data[proc.name] = (C, fields)
    if not data:
        raise SystemExit(f"No time {TIME} fields found in {CASE}")
    C = np.vstack([v[0] for v in data.values()])
    fields = {k: np.concatenate([v[1][k] for v in data.values()]) for k in next(iter(data.values()))[1]}
    return C, fields


def mirror_grid(x, r, val, xmax=2.032, rmax=0.35, nx=420, nr=220):
    xi = np.linspace(0, xmax, nx)
    ri = np.linspace(-rmax, rmax, nr)
    Xi, Ri = np.meshgrid(xi, ri)
    # Duplicate mirrored samples so tricontour is symmetric about the axis.
    xs = np.concatenate([x, x])
    rs = np.concatenate([r, -r])
    vs = np.concatenate([val, val])
    V = griddata((xs, rs), vs, (Xi, Ri), method="linear")
    return Xi, Ri, V


def contour_panel(ax, Xi, Ri, V, title, cmap, vmin=None, vmax=None, focus=True):
    cf = ax.pcolormesh(Xi, Ri, V, shading="auto", cmap=cmap, vmin=vmin, vmax=vmax)
    ax.axhline(0, color="k", lw=0.4, alpha=0.5)
    if focus:
        ax.axvline(0, color="w", lw=1.0, alpha=0.7)
    ax.set_xlabel("x [m]")
    ax.set_ylabel("r [m]")
    ax.set_title(title)
    plt.colorbar(cf, ax=ax, shrink=0.85)


def draw_nozzle(ax, scale=1.0):
    # Conceptual nozzle outline placed upstream of the exit plane x=0.
    x_noz = np.array([-0.16, -0.10, -0.04, 0.0])
    r_noz = np.array([0.075, 0.062, 0.041, 0.03935]) * scale
    ax.fill_betweenx(r_noz, x_noz, color="0.35", alpha=0.9)
    ax.fill_betweenx(-r_noz, x_noz, color="0.35", alpha=0.9)
    ax.plot([0, 2.032], [0.03935, 0.03935], "w--", lw=0.8, alpha=0.35)
    ax.plot([0, 2.032], [-0.03935, -0.03935], "w--", lw=0.8, alpha=0.35)


C, f = load_time()
x = C[:, 0]
r = np.sqrt(C[:, 1] ** 2 + C[:, 2] ** 2)
print("loaded cells:", len(x))

# Centreline CSV and plot
axis = r < 0.006
xc = x[axis]
order = np.argsort(xc)
cent = dict(x=xc[order])
for k in ("Ma", "p", "T", "rho", "Ux", "k", "omega", "nut"):
    cent[k] = f[k][axis][order]
import csv
with open(CSV / "centreline.csv", "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(cent.keys())
    w.writerows(zip(*cent.values()))

fig, axs = plt.subplots(3, 1, figsize=(9, 10), sharex=True)
axs[0].plot(cent["x"], cent["Ma"], color="tab:blue")
axs[0].axhline(1, color="k", ls="--", lw=0.8)
axs[0].set_ylabel("Mach")
axs[1].plot(cent["x"], cent["p"] / 1000, color="tab:red")
axs[1].set_ylabel("p [kPa]")
axs[2].plot(cent["x"], cent["Ux"], color="tab:green")
axs[2].plot(cent["x"], cent["T"], color="tab:orange")
axs[2].set_ylabel("Ux [m/s], T [K]")
axs[2].set_xlabel("x [m]")
for ax in axs:
    ax.grid(alpha=0.3)
fig.suptitle("SMC017 C0 — centreline evolution (8-rank, 50k LTS iterations)")
fig.tight_layout()
fig.savefig(FIG / "01_centreline_profiles.png", dpi=180)
plt.close(fig)

# Collapse duplicate axial samples before taking gradients.
ux, inv = np.unique(np.array(cent["x"]), return_inverse=True)
pc = np.zeros_like(ux)
for i, j in enumerate(inv):
    pc[j] += cent["p"][i]
counts = np.zeros_like(ux)
np.add.at(counts, inv, 1)
pc /= counts
grad = np.gradient(pc, ux)
peaks, props = find_peaks(grad, prominence=np.std(grad) * 0.2, distance=6)
shock_x = ux[peaks]
shock_g = grad[peaks]
cent["x"] = ux.tolist()
for key in list(cent.keys()):
    if key != "x":
        arr = np.array(cent[key], dtype=float)
        mean = np.zeros_like(ux)
        np.add.at(mean, inv, arr)
        cent[key] = (mean / counts).tolist()
with open(CSV / "shock_cells.csv", "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["x", "dp_dx"])
    w.writerows(zip(shock_x, shock_g))
fig, ax = plt.subplots(figsize=(9, 4))
ax.plot(cent["x"], grad, color="tab:purple")
ax.plot(shock_x, shock_g, "ro", ms=4)
ax.axhline(0, color="k", lw=0.6)
ax.set_xlabel("x [m]")
ax.set_ylabel("dp/dx [Pa/m]")
ax.set_title("Centreline pressure-gradient peaks (shock-cell candidates)")
ax.grid(alpha=0.3)
fig.tight_layout()
fig.savefig(FIG / "02_shock_cells.png", dpi=180)
plt.close(fig)

# Radial profiles at selected x stations
stations = [0.05, 0.2, 0.5, 1.0, 1.5, 2.0]
fig, axs = plt.subplots(2, 1, figsize=(9, 7), sharex=True)
rbins = np.linspace(0, 0.20, 41)
rcent = 0.5 * (rbins[:-1] + rbins[1:])
for xs in stations:
    sel = np.abs(x - xs) < 0.012
    ids = np.digitize(r[sel], rbins) - 1
    ma_bin = np.full(len(rcent), np.nan)
    t_bin = np.full(len(rcent), np.nan)
    for j in range(len(rcent)):
        m = ids == j
        if m.sum():
            ma_bin[j] = np.median(f["Ma"][sel][m])
            t_bin[j] = np.median(f["T"][sel][m])
    axs[0].plot(rcent, ma_bin, marker="o", ms=2.5, label=f"x={xs}")
    axs[1].plot(rcent, t_bin, marker="o", ms=2.5, label=f"x={xs}")
axs[0].set_ylabel("Mach")
axs[1].set_ylabel("T [K]")
axs[1].set_xlabel("r [m]")
axs[0].legend(ncol=3, fontsize=8)
axs[0].grid(alpha=0.3); axs[1].grid(alpha=0.3)
fig.suptitle("Radial profiles at axial stations")
fig.tight_layout()
fig.savefig(FIG / "03_radial_profiles.png", dpi=180)
plt.close(fig)

# Field contours (near-field)
near = x <= 0.6
for name, title, cmap in [("Ma", "Mach number", "turbo"),
                          ("p", "Static pressure [Pa]", "RdBu_r"),
                          ("T", "Temperature [K]", "inferno"),
                          ("rho", "Density [kg/m³]", "viridis")]:
    Xi, Ri, V = mirror_grid(x[near], r[near], f[name][near], xmax=0.6, rmax=0.25)
    fig, ax = plt.subplots(figsize=(10, 4.8))
    vmin = np.nanpercentile(f[name][near], 2)
    vmax = np.nanpercentile(f[name][near], 98)
    contour_panel(ax, Xi, Ri, V, title, cmap, vmin, vmax)
    ax.set_xlim(-0.03, 0.6); ax.set_ylim(-0.25, 0.25)
    fig.tight_layout()
    fig.savefig(FIG / f"field_{name}.png", dpi=180)
    plt.close(fig)

# Plume image with nozzle overlay
Xi, Ri, V = mirror_grid(x[near], r[near], f["Ma"][near], xmax=0.6, rmax=0.22)
fig, ax = plt.subplots(figsize=(11, 5.2))
cf = ax.pcolormesh(Xi, Ri, V, shading="auto", cmap="turbo", vmin=0.4, vmax=1.85)
draw_nozzle(ax)
ax.text(0.02, 0.105, "jet exit", color="white", fontsize=9)
ax.text(0.25, 0.008, "supersonic core", color="white", fontsize=9)
ax.text(0.05, -0.19, "ambient entrainment", color="white", fontsize=9)
ax.set_xlim(-0.18, 0.6); ax.set_ylim(-0.22, 0.22)
ax.set_xlabel("x [m]"); ax.set_ylabel("r [m]")
ax.set_title("SMC017 C0 jet exhaust/plume — Mach field (8-rank CFD)")
plt.colorbar(cf, ax=ax, label="Mach")
fig.tight_layout()
fig.savefig(FIG / "04_jet_plume_mach.png", dpi=200)
plt.close(fig)

# Turbulence/mixing overview
fig, axs = plt.subplots(3, 1, figsize=(9, 9), sharex=True)
for ax, key, lab in zip(axs, ("k", "omega", "nut"), ("k [m²/s²]", "omega [1/s]", "nut [m²/s]")):
    ax.plot(cent["x"], cent[key])
    ax.set_ylabel(lab)
    ax.grid(alpha=0.3)
axs[-1].set_xlabel("x [m]")
fig.suptitle("Turbulence fields on centreline")
fig.tight_layout()
fig.savefig(FIG / "05_turbulence_centreline.png", dpi=180)
plt.close(fig)

# Mass balance from patch flow histories
fig, ax = plt.subplots(figsize=(9, 4.5))
for name, color in [("jetInletFlow", "tab:blue"), ("inflowFlow", "tab:green"),
                    ("outletFlow", "tab:red"), ("farFieldFlow", "tab:orange")]:
    fp = CASE / "postProcessing" / name / "0/surfaceFieldValue.dat"
    lines = [l for l in fp.read_text().splitlines() if l.strip() and not l.startswith("#")]
    t = [float(l.split()[0]) for l in lines]
    v = [float(l.split()[-1]) for l in lines]
    ax.plot(t, v, label=name, color=color)
ax.set_xlabel("run-time label")
ax.set_ylabel("patch mass flow [kg/s]")
ax.legend(fontsize=8)
ax.grid(alpha=0.3)
ax.set_title("Patch mass-flux histories")
fig.tight_layout()
fig.savefig(FIG / "06_mass_balance.png", dpi=180)
plt.close(fig)

summary = {
    "cells": len(x),
    "Ma_max": float(np.nanmax(f["Ma"])),
    "p_min": float(np.nanmin(f["p"])),
    "p_max": float(np.nanmax(f["p"])),
    "T_max": float(np.nanmax(f["T"])),
    "nut_max": float(np.nanmax(f["nut"])),
    "shock_peaks": len(shock_x),
}
with open(CSV / "field_summary.csv", "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(summary.keys()); w.writerow(summary.values())
print("FIGURES_OK", len(list(FIG.glob("*.png"))), "PNG files")
print(summary)
