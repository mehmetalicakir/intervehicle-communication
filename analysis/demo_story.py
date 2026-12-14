"""Gosterim koslarinin (A ve C) izinden okunur hikaye ve uzay-zaman sekli uretir."""
import re
import sys
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

plt.rcParams.update({"font.size": 9, "axes.titlesize": 9, "legend.fontsize": 7.5,
                     "savefig.bbox": "tight", "savefig.dpi": 200})
LOGS, OUT = sys.argv[1], sys.argv[2]
ATT_X = float(sys.argv[3]) if len(sys.argv) > 3 else 2525.0
PAT = re.compile(r"^GNTRACE (.*)$")


def parse(path):
    ev = []
    for line in open(path, errors="replace"):
        m = PAT.match(line.strip())
        if not m:
            continue
        d = dict(kv.split("=", 1) for kv in m.group(1).split() if "=" in kv)
        d["t"] = float(d["t"])
        if "px" in d:
            d["px"] = float(d["px"])
        ev.append(d)
    return ev


def story(ev, label):
    L = []
    gen = [e for e in ev if e["ev"] == "gen"]
    if not gen:
        return ["(gen olayi yok)"], None
    g = gen[0]
    t0, sx, sn = g["t"], g["px"], g["sn"]
    ev = [e for e in ev if e.get("sn") == sn and e["t"] >= t0]
    rel = lambda e: e["t"] - t0
    dist = lambda e: e["px"] - sx
    L.append(f"=== {label} ===")
    L.append(f"{0:7.1f} ms  {g['n']} (kaynak, x={sx:.0f} m) mesaji RHL={g['rhl']} ile gonderdi")
    for e in ev:
        if e["ev"] == "att_relay":
            L.append(f"{rel(e):7.1f} ms  SALDIRGAN {e['n']} (x={ATT_X:.0f} m) kopyayi RHL={e['rhl']} ile yeniden yayinladi")
    victims = [e for e in ev if e["ev"] == "buffer" and e.get("taint") == "1"]
    vnames = {v["n"] for v in victims}
    L.append(f"Kurban sayisi (mesaji ilk kez saldirgan kopyasindan alan): {len(victims)}")
    for v in victims:
        L.append(f"  {rel(v):7.1f} ms  KURBAN {v['n']} (kaynaktan {dist(v):.0f} m) RHL={v['rhl']} ile tamponladi, "
                 f"bekleme {v['to']} ms")
        for e in ev:
            if e["n"] != v["n"] or e["t"] < v["t"]:
                continue
            if e["ev"] in ("A_ignore", "C_raise", "B_raise", "C_reject_bound", "C_reject_nopos"):
                ne = {"A_ignore": "Release 2: daha yuksek RHL'li mesru kopya geldi, YOK SAYILDI",
                      "C_raise": "kural C: mesru kopya sinirdan gecti, RHL YUKSELTILDI",
                      "B_raise": "kural B: kosulsuz yukseltildi",
                      "C_reject_bound": "kural C: sinir reddetti",
                      "C_reject_nopos": "kural C: konum gecersiz, reddedildi"}[e["ev"]]
                L.append(f"  {rel(e):7.1f} ms     {e['n']}: {ne} (gelen RHL={e['rhlP']}, tampondaki RHL={e['rhlB']}"
                         + (f", h_min={e['hmin']}" if "hmin" in e else "") + ")")
            elif e["ev"] == "fwd":
                L.append(f"  {rel(e):7.1f} ms     {e['n']}: ILETTI RHL={e['rhl']}"
                         + ("  <- saldirganin dusurdugu butce" if e.get("taint") == "1" else "  <- saglam butce"))
                break
            elif e["ev"] == "cancel":
                L.append(f"  {rel(e):7.1f} ms     {e['n']}: iptal etti ({e['from']} daha ileride iletti)")
                break
    # kurbanlarin iletimi yuzunden iptal eden mesru adaylar
    last_rx = {}
    caused = []
    for e in ev:
        if e["ev"] == "rx":
            last_rx[e["n"]] = e
        if e["ev"] == "cancel" and e["from"] in vnames:
            r = last_rx.get(e["n"], {})
            caused.append((e, r.get("rhl"), r.get("taint")))
    if caused:
        L.append(f"Kurbanlarin iletimini duyup IPTAL eden adaylar: {len(caused)}")
        for e, rhl, tn in caused[:8]:
            L.append(f"  {rel(e):7.1f} ms  {e['n']} (kaynaktan {dist(e):.0f} m) iptal etti; isi {e['from']} devraldi "
                     f"(duydugu kopya RHL={rhl}, saldirgan kaynakli={tn})")
        if len(caused) > 8:
            L.append(f"  ... ve {len(caused) - 8} tane daha")
    dl = [e for e in ev if e["ev"] == "deliver" and e.get("first") == "1"]
    far = max(dl, key=dist) if dl else None
    fw = [e for e in ev if e["ev"] == "fwd"]
    L.append(f"Toplam iletim: {len(fw)} (saldirgan butceli: {sum(e.get('taint') == '1' for e in fw)}), "
             f"iptal: {sum(e['ev'] == 'cancel' for e in ev)}")
    if far:
        L.append(f"SONUC: mesaja ulasilan en uzak arac {far['n']}, kaynaktan {dist(far):.0f} m, {rel(far):.1f} ms'de")
    return L, dict(ev=ev, t0=t0, sx=sx, victims=vnames, far=far)


def panel(ax, info, title):
    ev, t0, sx = info["ev"], info["t0"], info["sx"]
    km = lambda e: (e["px"] - sx) / 1000
    raised = {e["n"] for e in ev if e["ev"] in ("C_raise", "B_raise")}
    groups = {"mesru iletim": ([], dict(marker="o", color="#1f5fbf", s=22)),
              "saldirgan butceli iletim": ([], dict(marker="o", color="#c2189c", s=30)),
              "kurtarilan kurbanin iletimi": ([], dict(marker="*", color="#f28c00", s=110)),
              "iptal": ([], dict(marker="x", color="#999999", s=14, linewidths=0.8))}
    for e in ev:
        if e["ev"] == "fwd" and "px" in e:
            k = ("kurtarilan kurbanin iletimi" if e["n"] in raised else
                 "saldirgan butceli iletim" if e.get("taint") == "1" else "mesru iletim")
            groups[k][0].append((km(e), e["t"] - t0))
        elif e["ev"] == "cancel" and "px" in e:
            groups["iptal"][0].append((km(e), e["t"] - t0))
    for name, (pts, kw) in groups.items():
        if pts:
            ax.scatter([p[0] for p in pts], [p[1] for p in pts], label=name, zorder=3, **kw)
    att = [e for e in ev if e["ev"] == "att_relay"]
    for a in att:
        ax.scatter([(ATT_X - sx) / 1000], [a["t"] - t0], marker="X", color="#d62728", s=90, zorder=4,
                   label="saldirgan (RHL=3)")
    if info["far"]:
        d = km(info["far"])
        ax.axvline(d, color="#2ca02c", ls="--", lw=1)
        ax.text(d, ax.get_ylim()[1] * 0.95 if ax.get_ylim()[1] > 0 else 1, f" en uzak alici\n {d:.2f} km",
                color="#2ca02c", fontsize=7.5, va="top")
    ax.set_title(title)
    ax.set_ylabel("uretimden beri zaman (ms)")
    ax.grid(alpha=0.3)


infos, text = {}, []
for r, lab in ((0, "A: Release 2 (oncesi)"), (1, "C: onerilen kural (sonrasi)")):
    path = os.path.join(LOGS, f"trace_r{r}.log")
    L, info = story(parse(path), lab)
    text += L + [""]
    infos[r] = (info, lab)
print("\n".join(text))
os.makedirs(OUT, exist_ok=True)
open(os.path.join(OUT, "demo_hikaye.txt"), "w").write("\n".join(text))

fig, axs = plt.subplots(2, 1, figsize=(7.2, 5.6), sharex=True)
for ax, r in zip(axs, (0, 1)):
    info, lab = infos[r]
    if info:
        panel(ax, info, lab)
xmax = max((max((e["px"] - i[0]["sx"]) / 1000 for e in i[0]["ev"] if "px" in e) for i in infos.values() if i[0]), default=5)
for ax in axs:
    ax.set_xlim(-0.1, xmax + 0.2)
    ax.axvspan((ATT_X - infos[0][0]["sx"]) / 1000 - 0.75, (ATT_X - infos[0][0]["sx"]) / 1000 + 0.75,
               color="#d62728", alpha=0.06, lw=0)
h, l = axs[1].get_legend_handles_labels()
h0, l0 = axs[0].get_legend_handles_labels()
seen = {}
for hh, ll in list(zip(h0, l0)) + list(zip(h, l)):
    seen.setdefault(ll, hh)
fig.legend(seen.values(), seen.keys(), loc="lower center", ncol=3, bbox_to_anchor=(0.5, -0.07))
axs[1].set_xlabel("kaynaktan uzaklik (km)")
for ext in ("pdf", "png"):
    fig.savefig(os.path.join(OUT, f"fig_demo_uzay_zaman.{ext}"))
print("yazildi:", os.path.join(OUT, "fig_demo_uzay_zaman.pdf"))
