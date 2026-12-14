"""Luksemburg gosterim koslarinin (A ve C, ayni tohum) izinden harita sekli ve kisa hikaye.

Kullanim: python3 lux_demo.py <highway_dizini> <cikti_dizini>
"""
import json
import os
import re
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon

H, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
geo = json.load(open(os.path.join(H, "urban_geo.json")))["lux"]
x0, y0, x1, y1 = geo["convBoundary"]
to_o = lambda x, y: (x - x0 + 25, y1 - y + 25)
PAT = re.compile(r"^GNTRACE (.*)$")


def parse(path):
    ev = []
    for line in open(path, errors="replace"):
        m = PAT.match(line.strip())
        if not m:
            continue
        d = dict(kv.split("=", 1) for kv in m.group(1).split() if "=" in kv)
        d["t"] = float(d["t"])
        for k in ("px", "py"):
            if k in d:
                d[k] = float(d[k])
        ev.append(d)
    return ev


# harita (OMNeT koordinatinda)
roads = []
for m in re.finditer(r'<lane [^>]*shape="([^"]+)"', open(os.path.join(H, "lux.net.xml")).read()):
    pts = [to_o(*map(float, p.split(","))) for p in m.group(1).split()]
    roads.append(pts)
blds = []
for m in re.finditer(r'shape="([^"]+)"', open(os.path.join(H, "lux.poly.xml")).read()):
    pts = [to_o(*map(float, p.split(","))) for p in m.group(1).split()]
    if len(pts) >= 3:
        blds.append(pts)

src = geo.get("src2", geo["src"])
att = geo["attK"]
text = []
fig, axs = plt.subplots(1, 2, figsize=(12.5, 6.4))
for ax, r, lab in zip(axs, (0, 1), ("A: Release 2 (once)", "C: onerilen kural (sonra)")):
    ev = parse(os.path.join(H, "logs", "demo", f"lux_trace_r{r}.log"))
    gen = [e for e in ev if e["ev"] == "gen"][0]
    t0, sn = gen["t"], gen["sn"]
    ev = [e for e in ev if e.get("sn") == sn]
    for b in blds:
        ax.add_patch(Polygon(b, closed=True, fc="#e3dfda", ec="none"))
    for p in roads:
        xs, ys = zip(*p)
        ax.plot(xs, ys, color="#c4cad3", lw=0.5, zorder=1)
    raised = {e["n"] for e in ev if e["ev"] in ("C_raise", "B_raise")}
    got = [e for e in ev if e["ev"] == "deliver" and e.get("first") == "1" and "py" in e]
    ax.scatter([e["px"] for e in got], [e["py"] for e in got], s=7, color="#2CA02C", zorder=2, label="mesaji alan arac")
    fw = [e for e in ev if e["ev"] == "fwd" and "py" in e]
    leg = [e for e in fw if e["n"] not in raised and e.get("taint") != "1"]
    tai = [e for e in fw if e.get("taint") == "1"]
    rec = [e for e in fw if e["n"] in raised]
    ax.scatter([e["px"] for e in leg], [e["py"] for e in leg], s=22, color="#1F5FBF", zorder=3, label="mesru iletim")
    ax.scatter([e["px"] for e in tai], [e["py"] for e in tai], s=30, color="#C2189C", zorder=4, label="kurban iletimi (dusurulmus butce)")
    ax.scatter([e["px"] for e in rec], [e["py"] for e in rec], s=90, marker="*", color="#F28C00", zorder=5, label="kurtarilan kurbanin iletimi")
    ax.scatter([src[0]], [src[1]], s=160, marker="*", color="#24364B", zorder=6, label="kaynak (kaza)")
    ax.scatter([att[0]], [att[1]], s=110, marker="X", color="#D62728", zorder=6, label="saldirgan (RHL 3)")
    ax.set_xlim(0, x1 - x0 + 50)
    ax.set_ylim(y1 - y0 + 50, 0)
    ax.set_aspect("equal")
    ax.set_xticks([]); ax.set_yticks([])
    nvic = len({e["n"] for e in ev if e["ev"] == "buffer" and e.get("taint") == "1"})
    ax.set_title(f"{lab}\nmesaji alan {len(got)} arac, kurban {nvic}, kurban iletimi {len(tai)}", fontsize=10)
    # zaman cizelgesi
    rel = lambda e: 1000 * (e["t"] - t0)
    text.append(f"=== {lab} ===")
    text.append(f"  mesaj {gen['n']} tarafindan {t0:.3f} s'de uretildi (RHL {gen['rhl']})")
    for e in ev:
        if e["ev"] == "att_relay":
            text.append(f"  {rel(e):7.1f} ms  saldirgan yeniden yayinladi (RHL {e['rhl']})  -> Run Until {e['t']:.3f} s")
            break
    vb = [e for e in ev if e["ev"] == "buffer" and e.get("taint") == "1"]
    if vb:
        text.append(f"  {rel(vb[0]):7.1f} ms  ilk kurban {vb[0]['n']}; toplam {nvic} kurban")
    rs = [e for e in ev if e["ev"] in ("C_raise", "A_ignore")]
    if rs:
        e = rs[0]
        what = "C: butce yukseltildi" if e["ev"] == "C_raise" else "A: daha yuksek kopya yok sayildi"
        text.append(f"  {rel(e):7.1f} ms  {e['n']}: {what} ({e['rhlB']} -> gelen {e['rhlP']})  -> Run Until {e['t']:.3f} s")
    if tai:
        e = tai[0]
        text.append(f"  {rel(e):7.1f} ms  ilk kurban iletimi {e['n']} RHL {e['rhl']}  -> Run Until {e['t']:.3f} s")
    if rec:
        e = rec[0]
        text.append(f"  {rel(e):7.1f} ms  ilk kurtarilan iletim {e['n']} RHL {e['rhl']}  -> Run Until {e['t']:.3f} s")
    last = max((e["t"] for e in got), default=t0)
    text.append(f"  son teslim {1000*(last-t0):.0f} ms -> yayilim bitisi icin Run Until {last+0.05:.2f} s")
    text.append(f"  mesaji alan arac: {len(got)}; iletim: {len(fw)} (kurban {len(tai)}, kurtarilan {len(rec)})")
    text.append("")
h, l = axs[1].get_legend_handles_labels()
fig.legend(h, l, loc="lower center", ncol=6, fontsize=8.5, frameon=False)
fig.tight_layout(rect=(0, 0.05, 1, 1))
for ext in ("pdf", "png"):
    fig.savefig(os.path.join(OUT, f"fig_lux_demo.{ext}"), dpi=170)
open(os.path.join(OUT, "lux_demo_hikaye.txt"), "w").write("\n".join(text))
print("\n".join(text))
print("yazildi", os.path.join(OUT, "fig_lux_demo.png"))
