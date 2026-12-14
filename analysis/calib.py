"""Kalibrasyon analizi: mesafeye gore alim orani (PDR) ve R_max adaylari."""
import sys
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

csv, outdir = sys.argv[1], sys.argv[2]
BINW = 10.0
d = pd.read_csv(csv)
s = d[(d["type"] == "scalar") & d["module"].astype(str).str.endswith("calibStats")].copy()
s["value"] = pd.to_numeric(s["value"])
s["cfg"] = s["run"].str.split("-").str[0]

fig, ax = plt.subplots(figsize=(8, 4.5))
for cfg, g in s.groupby("cfg"):
    print(f"\n=========== {cfg} ({g['run'].nunique()} kosu) ===========")
    for r, gr in g.groupby("run"):
        v = gr.set_index("name")["value"]
        print(f"  {r[:34]:34s} gonderilen={v.get('calibSent', np.nan):7.0f} alinan={v.get('calibReceived', np.nan):8.0f}"
              f" maxRxDist={v.get('maxRxDist', np.nan):7.1f} m  x=[{v.get('posMinX', np.nan):.1f}, {v.get('posMaxX', np.nan):.1f}]"
              f" y=[{v.get('posMinY', np.nan):.1f}, {v.get('posMaxY', np.nan):.1f}]")
    pb = g[g["name"].str.startswith("pairs_")].copy()
    rb = g[g["name"].str.startswith("rx_")].copy()
    pb["bin"] = pb["name"].str[6:].astype(int)
    rb["bin"] = rb["name"].str[3:].astype(int)
    P = pb.groupby("bin")["value"].sum()
    R = rb.groupby("bin")["value"].sum()
    idx = sorted(set(P.index) | set(R.index))
    P = P.reindex(idx, fill_value=0)
    R = R.reindex(idx, fill_value=0)
    dist = np.array(idx) * BINW + BINW / 2
    pdr = np.where(P.values > 0, R.values / np.maximum(P.values, 1), np.nan)
    ax.plot(dist, pdr, label=cfg, lw=1.2)

    hundred = (np.array(idx) * BINW // 100 * 100).astype(int)
    agg = pd.DataFrame({"P": P.values, "R": R.values}, index=hundred).groupby(level=0).sum()
    agg["PDR"] = agg["R"] / agg["P"].where(agg["P"] > 0)
    print("  aralik(m)        cift      alim    PDR")
    for lo, row in agg.iterrows():
        if lo > 2600: break
        print(f"  {lo:5d}-{lo+100:<5d} {row.P:10.0f} {row.R:9.0f}   {row.PDR:6.3f}")
    for th in (0.9, 0.5, 0.1, 0.01):
        below = agg.index[(agg["PDR"] < th) & (agg["P"] > 0)]
        print(f"  PDR ilk kez < {th:<4}: {below.min() if len(below) else 'yok'} m araliginda")
    cum = np.cumsum(R.values) / max(R.values.sum(), 1)
    for q in (0.99, 0.999, 1.0):
        k = int(np.searchsorted(cum, q - 1e-12))
        print(f"  alimlarin %{q*100:.1f}'i <= {dist[min(k, len(dist)-1)] + BINW/2:.0f} m")
    print(f"  gozlenen en uzak basarili alim (tum kosular): {g.loc[g['name']=='maxRxDist','value'].max():.1f} m")

ax.set_xlabel("Verici-alici mesafesi (m)")
ax.set_ylabel("Alim orani (PDR)")
ax.set_xlim(0, 2600)
ax.set_ylim(0, 1.02)
ax.grid(alpha=0.3)
ax.legend()
ax.set_title("Kalibrasyon: mesafeye gore alim orani")
fig.tight_layout()
fig.savefig(f"{outdir}/calib_pdr.png", dpi=150)
print(f"\nGrafik: {outdir}/calib_pdr.png")
