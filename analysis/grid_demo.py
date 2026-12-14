"""Manhattan izgarasi gosterimi: A, B, C haritasi ve gosterim karti duraklari.

Kullanim: python3 grid_demo.py <highway_dizini> <cikti_dizini>
Izler: logs/demo/grid_trace_A.log, grid_trace_B.log, grid_trace_C.log (t milisaniye).
"""
import json, os, re, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon

plt.rcParams.update({"font.size": 9, "axes.titlesize": 9.5, "legend.fontsize": 8})
H, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
LOG = os.path.join(H, "logs", "demo")
PAT = re.compile(r"^GNTRACE (.*)$")
RUNS = [("A", "A: Release 2"), ("B", "B: koşulsuz yükseltme"), ("C", "C: önerilen kural")]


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
    gen = [e for e in ev if e["ev"] == "gen"][0]
    return [e for e in ev if e.get("sn") == gen["sn"] or e["ev"] == "gen"], gen


geo = json.load(open(os.path.join(H, "urban_geo.json")))["grid"]
x0, y0, x1, y1 = geo["convBoundary"]
to_o = lambda x, y: (x - x0 + 25, y1 - y + 25)
roads = [[to_o(*map(float, p.split(","))) for p in m.group(1).split()]
         for m in re.finditer(r'<lane [^>]*shape="([^"]+)"', open(os.path.join(H, "grid.net.xml")).read())]
blds = [[to_o(*map(float, p.split(","))) for p in m.group(1).split()]
        for m in re.finditer(r'shape="([^"]+)"', open(os.path.join(H, "grid.poly.xml")).read())]
src, att = geo["src"], geo["attK"]
text = []
fig, axs = plt.subplots(1, 3, figsize=(15, 5.6))
for ax, (k, lab) in zip(axs, RUNS):
    ev, gen = parse(os.path.join(LOG, f"grid_trace_{k}.log"))
    t0 = gen["t"]
    raised = {e["n"] for e in ev if e["ev"] in ("C_raise", "B_raise")}
    vict = {e["n"] for e in ev if e["ev"] == "buffer" and e.get("taint") == "1"}
    got = [e for e in ev if e["ev"] == "deliver" and e.get("first") == "1"]
    fw = [e for e in ev if e["ev"] == "fwd"]
    tai = [e for e in fw if e.get("taint") == "1"]
    rec = [e for e in fw if e["n"] in raised]
    for b in blds:
        if len(b) >= 3:
            ax.add_patch(Polygon(b, closed=True, fc="#e3dfda", ec="none"))
    for p in roads:
        ax.plot(*zip(*p), color="#c4cad3", lw=0.5, zorder=1)
    for name, sel, kw in [
        ("mesajı alan araç", got, dict(s=6, color="#2CA02C", zorder=2)),
        ("meşru iletim", [e for e in fw if e["n"] not in raised and e.get("taint") != "1"], dict(s=18, color="#1F5FBF", zorder=3)),
        ("kurbanın düşürülmüş bütçeyle iletimi", tai, dict(s=26, color="#C2189C", zorder=4)),
        ("kurtarılan kurbanın iletimi", rec, dict(s=80, marker="*", color="#F28C00", zorder=5)),
    ]:
        pts = [(e["px"], e["py"]) for e in sel if "py" in e]
        if pts:
            ax.scatter(*zip(*pts), label=name, **kw)
    ax.scatter([src[0]], [src[1]], s=150, marker="*", color="#24364B", zorder=6, label="kaynak (kaza)")
    ax.scatter([att[0]], [att[1]], s=100, marker="X", color="#D62728", zorder=6, label="saldırgan (RHL 3)")
    ax.set_xlim(0, x1 - x0 + 50); ax.set_ylim(y1 - y0 + 50, 0); ax.set_aspect("equal")
    ax.set_xticks([]); ax.set_yticks([])
    ax.set_title(f"{lab}\n{len(got)} araç aldı; kurban iletimi {len(tai)}, kurtarılan {len(rec)}", fontsize=10)
    last = max((e["t"] for e in got), default=t0)
    attr = [e for e in ev if e["ev"] == "att_relay"]
    vb = sorted([e for e in ev if e["ev"] == "buffer" and e.get("taint") == "1"], key=lambda e: e["t"])
    rz = sorted([e for e in ev if e["ev"] in ("C_raise", "B_raise")], key=lambda e: e["t"])
    text.append(f"Izgara {lab}: alan {len(got)}; iletim {len(fw)}; kurban {len(vict)}; kurban iletimi {len(tai)}; "
                f"kurtarilan {len(rec)}; son teslim {last - t0:.0f} ms (Run Until {(last + 50) / 1000:.2f} s)")
    if attr:
        text.append(f"   saldirgan yayini {attr[0]['t'] / 1000:.3f} s")
    if vb:
        text.append(f"   ilk kurban {vb[0]['n']} {vb[0]['t'] / 1000:.3f} s")
    if rz:
        text.append(f"   ilk yukseltme {rz[0]['n']} {rz[0]['t'] / 1000:.3f} s ({rz[0]['ev']})")
    if rec:
        r0 = min(rec, key=lambda e: e["t"])
        text.append(f"   ilk kurtarilan iletim {r0['n']} {r0['t'] / 1000:.3f} s")
    if tai:
        t1 = min(tai, key=lambda e: e["t"])
        text.append(f"   ilk kurban iletimi {t1['n']} {t1['t'] / 1000:.3f} s")
h, l = axs[2].get_legend_handles_labels()
fig.legend(h, l, loc="lower center", ncol=6, fontsize=9, frameon=False)
fig.tight_layout(rect=(0, 0.06, 1, 0.97))
for ext in ("pdf", "png"):
    fig.savefig(os.path.join(OUT, f"fig_grid_demo_ABC.{ext}"), dpi=150, bbox_inches="tight", pad_inches=0.08)
open(os.path.join(OUT, "grid_demo_ozet.txt"), "w").write("\n".join(text) + "\n")
print("\n".join(text))
