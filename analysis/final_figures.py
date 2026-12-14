"""Rapor icin son grafikler (Turkce etiketli, PDF + PNG), eslestirilmis istatistik ve gosterim tohumu secimi.

Kullanim: python3 final_figures.py <sonuc_klasoru> <cikti_klasoru>
"""
import os
import sys
import numpy as np
import pandas as pd
from scipy import stats
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from analyze import load, ci  # noqa: E402

plt.rcParams.update({"font.size": 9, "axes.titlesize": 9, "legend.fontsize": 8, "savefig.bbox": "tight", "savefig.dpi": 200})
RES, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
POLS = ["A", "B", "C"]
PCOL = {"A": "#c0392b", "B": "#e67e22", "C": "#27ae60"}
PLBL = {"A": "A: Release 2", "B": "B: koşulsuz yükseltme", "C": "C: önerilen kural"}
DENS_LBL = lambda d: f"{int(d)} araç/km/yön"


def save(fig, name):
    fig.savefig(os.path.join(OUT, name + ".pdf"))
    fig.savefig(os.path.join(OUT, name + ".png"))
    plt.close(fig)
    print("  sekil:", name)


def get(cfg):
    p = os.path.join(RES, cfg + ".csv")
    return load(p) if os.path.exists(p) else None


def mci(s):
    m, h, _ = ci(s)
    return m, (0 if np.isnan(h) else h)


# ------------------------------------------------------------ eslestirilmis istatistik
def paired(df, keys, metric, a, b):
    rows = []
    for k, g in df.groupby(keys):
        k = k if isinstance(k, tuple) else (k,)
        ga = g[g["pol"] == a].set_index("repetition")[metric]
        gb = g[g["pol"] == b].set_index("repetition")[metric]
        idx = ga.index.intersection(gb.index)
        d = (ga.loc[idx] - gb.loc[idx]).dropna()
        n = len(d)
        if n < 2:
            continue
        m = d.mean()
        sd = d.std(ddof=1)
        hw = stats.t.ppf(0.975, n - 1) * sd / np.sqrt(n)
        p = stats.ttest_rel(ga.loc[d.index], gb.loc[d.index]).pvalue if sd > 0 else (0.0 if m != 0 else 1.0)
        rows.append(dict(**dict(zip(keys, k)), metrik=metric, kiyas=f"{a}-{b}", n=n, fark=m, ga=hw, p=p))
    return pd.DataFrame(rows)


def calib_figure():
    p = os.path.join(RES, "calib.csv")
    if not os.path.exists(p):
        print("  calib.csv yok, kalibrasyon sekli atlandi")
        return
    d = pd.read_csv(p, low_memory=False)
    s = d[(d["type"] == "scalar") & d["module"].astype(str).str.endswith("calibStats")].copy()
    s["value"] = pd.to_numeric(s["value"])
    s["cfg"] = s["run"].str.split("-").str[0]
    fig, ax = plt.subplots(figsize=(3.5, 2.4))
    for cfg, lbl, col in (("Calib_d8", "8 araç/km/yön", "#2c7fb8"), ("Calib_d25", "25 araç/km/yön", "#d95f0e")):
        g = s[s["cfg"] == cfg]
        if g.empty:
            continue
        pb = g[g["name"].str.startswith("pairs_")].copy()
        rb = g[g["name"].str.startswith("rx_")].copy()
        pb["b"] = pb["name"].str[6:].astype(int)
        rb["b"] = rb["name"].str[3:].astype(int)
        P = pb.groupby("b")["value"].sum()
        R = rb.groupby("b")["value"].sum().reindex(P.index, fill_value=0)
        ax.plot(P.index * 10 + 5, R / P, label=lbl, lw=1, color=col)
    ax.axvline(719, ls=":", c="k", lw=0.8)
    ax.text(725, 0.9, "en uzak alım\n719 m", fontsize=7)
    ax.axvline(750, ls="--", c="gray", lw=0.8)
    ax.text(760, 0.6, "$R_{max}$ = 750 m", fontsize=7)
    ax.set_xlim(0, 1000)
    ax.set_ylim(0, 1.02)
    ax.set_xlabel("Verici-alıcı mesafesi (m)")
    ax.set_ylabel("Alım oranı")
    ax.grid(alpha=0.3)
    ax.legend(loc="lower left")
    save(fig, "fig_kalibrasyon")


def bars_by_density(df, metric, ylabel, name, ylim=None):
    dens = sorted(df["dens"].unique())
    fig, ax = plt.subplots(figsize=(3.5, 2.4))
    w = 0.26
    for i, pol in enumerate(POLS):
        ms, hs = zip(*[mci(df[(df["dens"] == d) & (df["pol"] == pol)][metric]) for d in dens])
        ax.bar(np.arange(len(dens)) + (i - 1) * w, ms, w, yerr=hs, capsize=2, color=PCOL[pol], label=PLBL[pol])
    ax.set_xticks(range(len(dens)))
    ax.set_xticklabels([DENS_LBL(d) for d in dens])
    ax.set_ylabel(ylabel)
    if ylim:
        ax.set_ylim(*ylim)
    ax.grid(axis="y", alpha=0.3)
    ax.legend()
    save(fig, name)


def lines_by_density(df, xkey, metric, xlabel, ylabel, name, xticks=None):
    dens = sorted(df["dens"].unique())
    fig, axes = plt.subplots(1, len(dens), figsize=(7.2, 2.3), sharey=True, squeeze=False)
    for ax, d in zip(axes[0], dens):
        sub = df[df["dens"] == d]
        xs = sorted(sub[xkey].unique())
        for k, pol in enumerate(POLS):
            ms, hs = zip(*[mci(sub[(sub[xkey] == x) & (sub["pol"] == pol)][metric]) for x in xs])
            off = (k - 1) * 0.04 * (max(xs) - min(xs) if len(xs) > 1 else 1)
            ax.errorbar(np.array(xs, float) + off, ms, yerr=hs, marker="o", ms=3, capsize=2, color=PCOL[pol], label=PLBL[pol], lw=1)
        ax.set_title(DENS_LBL(d))
        ax.set_xlabel(xlabel)
        ax.set_xticks(xticks if xticks else xs)
        ax.grid(alpha=0.3)
    axes[0][0].set_ylabel(ylabel)
    axes[0][-1].legend()
    save(fig, name)


def main():
    print("== Sekiller")
    calib_figure()
    tables = []

    e2 = get("E2_noattack")
    if e2 is not None:
        bars_by_density(e2, "pdr", "Teslim oranı", "fig_e2_teslim", ylim=(0.9, 1.005))
        bars_by_density(e2, "cutRate", "Kesilen mesaj oranı", "fig_e2_kesilen")
        for m in ("pdr", "cutRate", "fwdPerMsg", "latencyMs"):
            tables.append(paired(e2, ["dens"], m, "A", "C").assign(deney="E2"))

    e3 = get("E3_low")
    if e3 is not None:
        mid = e3[e3["ax"] == 2525]
        lines_by_density(mid, "att", "cutRate", "Saldırganın RHL değeri", "Kesilen mesaj oranı", "fig_e3_kesilen_rhl")
        lines_by_density(mid, "att", "pdr", "Saldırganın RHL değeri", "Teslim oranı", "fig_e3_teslim_rhl")
        r3 = e3[e3["att"] == 3]
        lines_by_density(r3, "ax", "cutRate", "Saldırgan konumu x (m)", "Kesilen mesaj oranı", "fig_e3_kesilen_konum")
        for m in ("cutRate", "pdr"):
            tables.append(paired(e3, ["dens", "att", "ax"], m, "A", "C").assign(deney="E3_low"))
            tables.append(paired(e3, ["dens", "att", "ax"], m, "B", "C").assign(deney="E3_low"))

    e3t = get("E3_timing")
    if e3t is not None:
        lines_by_density(e3t[e3t["att"] == 3], "dly", "cutRate", "Saldırgan gecikmesi (ms)", "Kesilen mesaj oranı", "fig_e3_kesilen_gecikme")
        lines_by_density(e3t[e3t["att"] == 3], "dly", "victims", "Saldırgan gecikmesi (ms)", "Kurban kaydı (koşu başına)", "fig_e3_kurban_gecikme")
        tables.append(paired(e3t, ["dens", "att", "dly"], "cutRate", "A", "C").assign(deney="E3_timing"))

    e4 = get("E4_high")
    if e4 is not None:
        dens = sorted(e4["dens"].unique())
        fig, axes = plt.subplots(1, len(dens), figsize=(7.2, 2.3), squeeze=False)
        for ax, d in zip(axes[0], dens):
            sub = e4[(e4["dens"] == d) & (e4["att"] <= 10)]
            combos = sorted(set(zip(sub["att"], sub["ax"])))
            for k, pol in enumerate(("B", "C")):
                ms, hs = zip(*[mci(sub[(sub["att"] == a) & (sub["ax"] == x) & (sub["pol"] == pol)]["falseAccept"]) for a, x in combos])
                ax.bar(np.arange(len(combos)) + (k - 0.5) * 0.38, ms, 0.38, yerr=hs, capsize=2, color=PCOL[pol], label=PLBL[pol])
            ax.set_xticks(range(len(combos)))
            ax.set_xticklabels([f"RHL={a}\nx={x}" for a, x in combos], fontsize=7)
            ax.set_title(DENS_LBL(d))
            ax.grid(axis="y", alpha=0.3)
        axes[0][0].set_ylabel("Yanlış kabul (koşu başına)")
        axes[0][-1].legend()
        save(fig, "fig_e4_yanlis_kabul")
        tables.append(paired(e4, ["dens", "att", "ax"], "falseAccept", "B", "C").assign(deney="E4_high"))
        tables.append(paired(e4, ["dens", "att", "ax"], "pdr", "B", "C").assign(deney="E4_high"))

    e5 = get("E5_sens")
    if e5 is not None:
        fig, axes = plt.subplots(1, 2, figsize=(7.2, 2.6))
        for ax, (att, metric, title) in zip(axes, ((2, "falseRejectBound", "Yanlış ret (sınır), RHL=2 saldırısı"),
                                                   (10, "falseAccept", "Yanlış kabul, RHL=10 saldırısı"))):
            sub = e5[e5["att"] == att]
            rms = sorted(sub["rm"].unique())
            eps = sorted(sub["ep"].unique())
            M = np.array([[sub[(sub["rm"] == r) & (sub["ep"] == e)][metric].mean() for e in eps] for r in rms])
            im = ax.imshow(M, cmap="Reds", aspect="auto", origin="lower")
            for i in range(len(rms)):
                for j in range(len(eps)):
                    ax.text(j, i, f"{M[i, j]:.1f}", ha="center", va="center", fontsize=7,
                            color="white" if M[i, j] > np.nanmax(M) * 0.6 else "black")
            ax.set_xticks(range(len(eps)))
            ax.set_xticklabels([f"{int(e)}" for e in eps])
            ax.set_yticks(range(len(rms)))
            ax.set_yticklabels([f"{int(r)}" for r in rms])
            ax.set_xlabel("ε (m)")
            ax.set_ylabel("$R_{max}$ (m)")
            ax.set_title(title)
            fig.colorbar(im, ax=ax, fraction=0.046)
        save(fig, "fig_e5_duyarlilik")

    print("\n== Eslestirilmis karsilastirmalar (ayni tohum; fark = ilk - ikinci; %95 GA; p: eslestirilmis t testi)")
    if tables:
        T = pd.concat([t for t in tables if len(t)], ignore_index=True)
        T.to_csv(os.path.join(OUT, "eslestirilmis.csv"), index=False)
        cols = ["deney", "kiyas", "metrik", "dens", "att", "ax", "dly", "n", "fark", "ga", "p"]
        cols = [c for c in cols if c in T.columns]
        sig = T[(T["p"] < 0.05)]
        with pd.option_context("display.width", 200, "display.max_rows", 300, "display.float_format", "{:.4g}".format):
            print("-- Anlamli farklar (p < 0,05):")
            print(sig[cols].to_string(index=False) if len(sig) else "  yok")
            print("\n-- E2 (saldirisiz) A-C:")
            print(T[T["deney"] == "E2"][cols].to_string(index=False))

    if e3 is not None:
        print("\n== Gosterim icin tohum secimi (d8, RHL=3, x=2525; ilk mesaj A'da kesilsin, C'de kesilmesin)")
        g = e3[(e3["dens"] == 8) & (e3["att"] == 3) & (e3["ax"] == 2525)]
        a = g[g["pol"] == "A"].set_index("repetition")["dist_m0"]
        c = g[g["pol"] == "C"].set_index("repetition")["dist_m0"]
        diff = (c - a).sort_values(ascending=False)
        for rep, dv in diff.head(5).items():
            print(f"  tekrar {int(rep)}: A ilk mesaj {a[rep]:.0f} m, C {c[rep]:.0f} m (fark {dv:.0f} m)")
        best = int(diff.index[0])
        with open(os.path.join(OUT, "demo_rep.txt"), "w") as f:
            f.write(str(best))
        print(f"DEMO_REP={best}")


if __name__ == "__main__":
    main()
