#!/usr/bin/env python3
"""Compare BASE_IDEAL and UND_150 cases at run label 1.0."""
from pathlib import Path
import re
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.interpolate import griddata
from scipy.signal import find_peaks

ROOT = Path(__file__).resolve().parents[2]
CASES = {
    "BASE_IDEAL": ROOT / "cases/SHOCK_SST_8_100k",
    "UND_150": ROOT / "cases/UND_150_8",
    "UND_200": ROOT / "cases/UND_200_8",
}
TIME = "1"
FIG = ROOT / "research_package/figures"
CSV = ROOT / "research_package/csv"
FIG.mkdir(parents=True, exist_ok=True)
CSV.mkdir(parents=True, exist_ok=True)


def vec(path):
    s = path.read_text()
    m = re.search(r"internalField\s+nonuniform\s+List<vector>\s*\d+\s*\((.*?)\)\s*;", s, re.S)
    if not m:
        return np.zeros((0, 3))
    return np.array([[float(v) for v in t.split()] for t in re.findall(r"\(([^()]*)\)", m.group(1))])


def scal(path):
    s = path.read_text()
    m = re.search(r"internalField\s+nonuniform\s+List<[^>]+>\s*\d+\s*\((.*?)\)\s*;", s, re.S)
    if not m:
        return np.array([])
    return np.array([float(x) for x in re.findall(r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?", m.group(1))])


def load(case):
    C, F = [], {k: [] for k in ("p", "Ma", "T", "rho", "U", "k", "omega", "nut")}
    for proc in sorted([q for q in case.iterdir() if q.is_dir() and q.name.startswith("processor")]):
        t = proc / TIME
        C.append(vec(t / "C"))
        for key in F:
            F[key].append(vec(t / key) if key == "U" else scal(t / key))
    return np.vstack(C), {k: np.concatenate(v) for k, v in F.items()}


def centreline(C, F):
    x, r = C[:, 0], np.hypot(C[:, 1], C[:, 2])
    sel = r < 0.006
    xs = np.round(x[sel], 6)
    ux = np.unique(xs)
    out = {"x": ux}
    for key in ("Ma", "p", "T", "rho", "k", "omega", "nut"):
        arr = np.array([np.mean(F[key][sel][xs == v]) for v in ux])
        out[key] = arr
    return out


def shocks(c, key="p"):
    g = np.gradient(c[key], c["x"])
    peaks, _ = find_peaks(g, prominence=np.std(g) * 0.2, distance=6)
    return c["x"][peaks], g[peaks]


def flux(case):
    d = {}
    for n in ("jetInletFlow", "inflowFlow", "outletFlow", "farFieldFlow"):
        rows = []
        for f in sorted((case / "postProcessing" / n).glob("*/surfaceFieldValue.dat")):
            for l in f.read_text().splitlines():
                if l.strip() and not l.startswith("#"):
                    q = l.split(); rows.append((float(q[0]), float(q[-1])))
        a = np.array(rows); a = a[np.argsort(a[:, 0])]
        _, idx = np.unique(a[:, 0], return_index=True)
        d[n] = a[np.sort(idx)]
    t = d["jetInletFlow"][:, 0]
    net = sum(d[n][:, 1] for n in d)
    inflow = np.abs(d["jetInletFlow"][:, 1]) + np.abs(d["inflowFlow"][:, 1])
    return d, t, net, 100 * net / inflow


data = {}
for name, case in CASES.items():
    C, F = load(case)
    data[name] = dict(C=C, F=F, cent=centreline(C, F), flux=flux(case))
    sx, sg = shocks(data[name]["cent"])
    data[name]["shock_x"] = sx
    print(name, "shocks", sx.tolist())

# Centreline comparison
fig, axs = plt.subplots(2, 1, figsize=(10, 7), sharex=True)
for name, d in data.items():
    c = d["cent"]
    axs[0].plot(c["x"], c["Ma"], label=name)
    axs[1].plot(c["x"], c["p"] / 1000, label=name)
axs[0].axhline(1, color="k", ls="--", lw=0.7)
axs[0].set_ylabel("Mach")
axs[1].set_ylabel("p [kPa]")
axs[1].set_xlabel("x [m]")
for ax in axs: ax.grid(alpha=0.3); ax.legend()
fig.suptitle("BASE_IDEAL vs UND_150 — centreline comparison at label 1.0")
fig.tight_layout()
fig.savefig(FIG / "08_config_centreline.png", dpi=180)
plt.close(fig)

# Pressure-gradient shock comparison
fig, ax = plt.subplots(figsize=(10, 4))
for name, d in data.items():
    c = d["cent"]
    ax.plot(c["x"], np.gradient(c["p"], c["x"]), label=name)
    ax.plot(d["shock_x"], np.gradient(c["p"], c["x"])[np.searchsorted(c["x"], d["shock_x"])], "o", ms=4)
ax.axhline(0, color="k", lw=0.6)
ax.set_xlim(0, 0.7); ax.set_xlabel("x [m]"); ax.set_ylabel("dp/dx [Pa/m]")
ax.set_title("Shock-cell pressure-gradient comparison")
ax.grid(alpha=0.3); ax.legend()
fig.tight_layout()
fig.savefig(FIG / "09_config_shock_cells.png", dpi=180)
plt.close(fig)

# Mass-balance comparison
fig, ax = plt.subplots(figsize=(10, 4))
for name, d in data.items():
    _, t, _, imb = d["flux"]
    ax.plot(t, imb, label=name)
ax.axhline(0.5, color="k", ls="--", lw=0.7)
ax.axhline(-0.5, color="k", ls="--", lw=0.7)
ax.set_xlabel("run label"); ax.set_ylabel("mass imbalance [%]")
ax.set_title("Instantaneous mass-balance history")
ax.grid(alpha=0.3); ax.legend()
fig.tight_layout()
fig.savefig(FIG / "10_config_mass_balance.png", dpi=180)
plt.close(fig)

# Plume side-by-side
xi = np.linspace(0, 0.6, 360); ri = np.linspace(-0.2, 0.2, 180)
Xi, Ri = np.meshgrid(xi, ri)
fig, axs = plt.subplots(1, 2, figsize=(14, 5), sharex=True, sharey=True)
for ax, (name, d) in zip(axs, data.items()):
    C, F = d["C"], d["F"]
    x, r = C[:, 0], np.hypot(C[:, 1], C[:, 2])
    near = x <= 0.6
    V = griddata((np.concatenate([x[near], x[near]]), np.concatenate([r[near], -r[near]])),
                 np.concatenate([F["Ma"][near], F["Ma"][near]]), (Xi, Ri), method="linear")
    cf = ax.pcolormesh(Xi, Ri, V, shading="auto", cmap="turbo", vmin=0.4, vmax=2.45)
    ax.axhline(0, color="k", lw=0.4, alpha=0.5)
    ax.set_title(name); ax.set_xlabel("x [m]")
    plt.colorbar(cf, ax=ax, shrink=0.8)
axs[0].set_ylabel("r [m]")
fig.suptitle("Mach plume comparison at label 1.0")
fig.tight_layout()
fig.savefig(FIG / "11_config_plume_mach.png", dpi=180)
plt.close(fig)

with open(CSV / "config_comparison.csv", "w") as fh:
    fh.write("config,final_imbalance_pct,jet_flow,final_peak_Ma,max_p_Pa,supersonic_core_end_m\n")
    for name, d in data.items():
        c = d["cent"]
        sup = c["x"][c["Ma"] >= 1]
        fh.write(f"{name},{d['flux'][3][-1]:.4f},{d['flux'][0]['jetInletFlow'][-1,1]:.6f},{c['Ma'].max():.4f},{c['p'].max():.2f},{sup.max():.4f}\n")
print("COMPARE_FIGURES_OK")
