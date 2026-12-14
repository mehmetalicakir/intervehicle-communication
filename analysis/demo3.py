"""Uc kuralli (A, B, C) gosterim sekilleri ve kisa hikaye.

Kullanim: python3 demo3.py <highway_dizini> <cikti_dizini>
Otoyol izleri: logs/demo/trace_r0.log (A), trace_B.log (B), trace_r1.log (C)
Luksemburg izleri: logs/demo/lux_trace_r0.log (A), lux_trace_B.log (B), lux_trace_r1.log (C)
Iz zamani (t) milisaniyedir.
"""
import json
import os
import re
import sys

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


def summary(ev, gen):
    raised = {e["n"] for e in ev if e["ev"] in ("C_raise", "B_raise")}
    vict = {e["n"] for e in ev if e["ev"] == "buffer" and e.get("taint") == "1"}
    got = [e for e in ev if e["ev"] == "deliver" and e.get("first") == "1"]
    fw = [e for e in ev if e["ev"] == "fwd"]
    return dict(raised=raised, vict=vict, got=got, fw=fw,
                tai=[e for e in fw if e.get("taint") == "1"], rec=[e for e in fw if e["n"] in raised],
                cancel=sum(e["ev"] == "cancel" for e in ev))


text = []
# ---------- Otoyol: uzay-zaman ----------
hw_files = {"A": "trace_r0.log", "B": "trace_B.log", "C": "trace_r1.log"}
fig, axs = plt.subplots(3, 1, figsize=(7.2, 7.6), sharex=True)
ATT_X = 2525.0
for ax, (k, lab) in zip(axs, RUNS):
    ev, gen = parse(os.path.join(LOG, hw_files[k]))
    t0, sx = gen["t"], gen["px"]
    S = summary(ev, gen)
    km = lambda e: (e["px"] - sx) / 1000
    for name, sel, kw in [
        ("meşru iletim", [e for e in S["fw"] if e["n"] not in S["raised"] and e.get("taint") != "1"], dict(marker="o", color="#1f5fbf", s=18)),
        ("kurbanın düşürülmüş bütçeyle iletimi", S["tai"], dict(marker="o", color="#c2189c", s=26)),
        ("kurtarılan kurbanın iletimi", S["rec"], dict(marker="*", color="#f28c00", s=100)),
        ("iptal", [e for e in ev if e["ev"] == "cancel"], dict(marker="x", color="#999999", s=12, linewidths=0.8)),
    ]:
        pts = [(km(e), e["t"] - t0) for e in sel if "px" in e]
        if pts:
            ax.scatter(*zip(*pts), label=name, zorder=3, **kw)
    for a in [e for e in ev if e["ev"] == "att_relay"]:
        ax.scatter([(ATT_X - sx) / 1000], [a["t"] - t0], marker="X", color="#d62728", s=80, zorder=4, label="saldırgan (RHL 3)")
    far = max((km(e) for e in S["got"] if "px" in e), default=0)
    ax.axvline(far, color="#2ca02c", ls="--", lw=1)
    ax.text(far + 0.03, 20, f"en uzak alıcı\n{far:.2f} km", color="#2ca02c", fontsize=8)
    ax.set_title(f"{lab}: en uzak alıcı {far * 1000:.0f} m, kurban iletimi {len(S['tai'])}, kurtarılan {len(S['rec'])}")
    ax.set_ylabel("zaman (ms)")
    ax.grid(alpha=0.3)
    text.append(f"Otoyol {lab}: en uzak {far*1000:.0f} m; iletim {len(S['fw'])}; kurban {len(S['vict'])}; "
                f"kurban iletimi {len(S['tai'])}; kurtarilan {len(S['rec'])}; iptal {S['cancel']}")
axs[-1].set_xlabel("kaynaktan uzaklık (km)")
h, l = axs[0].get_legend_handles_labels()
seen = {}
for ax in axs:
    for hh, ll in zip(*ax.get_legend_handles_labels()):
        seen.setdefault(ll, hh)
fig.legend(seen.values(), seen.keys(), loc="lower center", ncol=3, frameon=False, bbox_to_anchor=(0.5, -0.01))
fig.tight_layout(rect=(0, 0.06, 1, 0.97))
for ext in ("pdf", "png"):
    fig.savefig(os.path.join(OUT, f"fig_demo_uzay_zaman_ABC.{ext}"), dpi=170)

# ---------- Luksemburg: harita ----------
geo = json.load(open(os.path.join(H, "urban_geo.json")))["lux"]
x0, y0, x1, y1 = geo["convBoundary"]
to_o = lambda x, y: (x - x0 + 25, y1 - y + 25)
roads = [[to_o(*map(float, p.split(","))) for p in m.group(1).split()]
         for m in re.finditer(r'<lane [^>]*shape="([^"]+)"', open(os.path.join(H, "lux.net.xml")).read())]
blds = [[to_o(*map(float, p.split(","))) for p in m.group(1).split()]
        for m in re.finditer(r'shape="([^"]+)"', open(os.path.join(H, "lux.poly.xml")).read())]
src, att = geo.get("src2", geo["src"]), geo["attK"]
lux_files = {"A": "lux_trace_r0.log", "B": "lux_trace_B.log", "C": "lux_trace_r1.log"}
fig, axs = plt.subplots(1, 3, figsize=(15, 5.6))
for ax, (k, lab) in zip(axs, RUNS):
    ev, gen = parse(os.path.join(LOG, lux_files[k]))
    t0 = gen["t"]
    S = summary(ev, gen)
    for b in blds:
        if len(b) >= 3:
            ax.add_patch(Polygon(b, closed=True, fc="#e3dfda", ec="none"))
    for p in roads:
        ax.plot(*zip(*p), color="#c4cad3", lw=0.5, zorder=1)
    for name, sel, kw in [
        ("mesajı alan araç", S["got"], dict(s=6, color="#2CA02C", zorder=2)),
        ("meşru iletim", [e for e in S["fw"] if e["n"] not in S["raised"] and e.get("taint") != "1"], dict(s=18, color="#1F5FBF", zorder=3)),
        ("kurbanın düşürülmüş bütçeyle iletimi", S["tai"], dict(s=26, color="#C2189C", zorder=4)),
        ("kurtarılan kurbanın iletimi", S["rec"], dict(s=80, marker="*", color="#F28C00", zorder=5)),
    ]:
        pts = [(e["px"], e["py"]) for e in sel if "py" in e]
        if pts:
            ax.scatter(*zip(*pts), label=name, **kw)
    ax.scatter([src[0]], [src[1]], s=150, marker="*", color="#24364B", zorder=6, label="kaynak (kaza)")
    ax.scatter([att[0]], [att[1]], s=100, marker="X", color="#D62728", zorder=6, label="saldırgan (RHL 3)")
    ax.set_xlim(0, x1 - x0 + 50); ax.set_ylim(y1 - y0 + 50, 0); ax.set_aspect("equal")
    ax.set_xticks([]); ax.set_yticks([])
    ax.set_title(f"{lab}\n{len(S['got'])} araç aldı; kurban iletimi {len(S['tai'])}, kurtarılan {len(S['rec'])}", fontsize=10)
    last = max((e["t"] for e in S["got"]), default=t0)
    text.append(f"Luksemburg {lab}: alan {len(S['got'])}; iletim {len(S['fw'])}; kurban {len(S['vict'])}; "
                f"kurban iletimi {len(S['tai'])}; kurtarilan {len(S['rec'])}; son teslim {last - t0:.0f} ms "
                f"(Run Until {(last + 50) / 1000:.2f} s)")
    rs = [e for e in S["fw"] if e["n"] in S["raised"]]
    if rs:
        text.append(f"   ilk kurtarilan iletim {rs[0]['n']} {rs[0]['t'] - t0:.1f} ms (Run Until {rs[0]['t'] / 1000:.3f} s)")
h, l = axs[2].get_legend_handles_labels()
fig.legend(h, l, loc="lower center", ncol=6, fontsize=9, frameon=False)
fig.tight_layout(rect=(0, 0.06, 1, 0.97))
for ext in ("pdf", "png"):
    fig.savefig(os.path.join(OUT, f"fig_lux_demo_ABC.{ext}"), dpi=150, bbox_inches="tight", pad_inches=0.08)
open(os.path.join(OUT, "demo_ABC_ozet.txt"), "w").write("\n".join(text) + "\n")
print("\n".join(text))
