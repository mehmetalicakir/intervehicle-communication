"""Deney sonuclari: kosu bazli olcumleri toplar, %95 guven araliklariyla ozetler ve grafik cizer.

Kullanim: python3 analyze.py <sonuc_klasoru> <cikti_klasoru> <config> [<config> ...]
"""
import os
import sys
import numpy as np
import pandas as pd
from scipy import stats
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

CUT_DIST = 4500.0  # m; normal yayilim ~4,7 km (kaynak 250 m, yol sonu 5000 m)

METRICS = [
    ("pdr", "Teslim orani"),
    ("cutRate", "Kesilen mesaj orani (yayilim < 4,5 km)"),
    ("propDist", "Yayilim mesafesi (m)"),
    ("maxHops", "En buyuk atlama sayisi"),
    ("latencyMs", "Ortalama gecikme (ms)"),
    ("fwdPerMsg", "Mesaj basina yeniden yayin"),
    ("cancelPerMsg", "Mesaj basina iptal (daha ileri iletici)"),
    ("cbr", "Kanal mesguliyet orani (gozlemci)"),
    ("falseAccept", "Yanlis kabul (kosu basina)"),
    ("falseRejectBound", "Yanlis ret: sinir (kosu basina)"),
    ("falseRejectNoPos", "Yanlis ret: konum yok (kosu basina)"),
    ("raises", "RHL yukseltme (kosu basina)"),
    ("victims", "Kurban kaydi (kosu basina)"),
    ("timelyRatio", "Zamaninda mesru kopya alan kurban orani"),
]


def load(csv, simtime=112.0):
    d = pd.read_csv(csv, low_memory=False)
    itv = d[d["type"] == "itervar"].pivot_table(index="run", columns="attrname", values="attrvalue", aggfunc="first")
    ra = d[d["type"] == "runattr"].pivot_table(index="run", columns="attrname", values="attrvalue", aggfunc="first")
    if "repetition" not in itv.columns and "repetition" in ra.columns:
        itv = itv.join(ra[["repetition"]])
    sc = d[d["type"] == "scalar"].copy()
    sc["value"] = pd.to_numeric(sc["value"], errors="coerce")
    gs = sc[sc["module"].astype(str).str.endswith("gnStats")].pivot_table(index="run", columns="name", values="value", aggfunc="first")
    busy = sc[sc["module"].astype(str).str.contains(r"rsu\[2\]\.nic\.mac1609_4", regex=True)
              & sc["name"].astype(str).str.contains("busy", case=False)]
    df = itv.join(gs)
    if len(busy):
        b = busy.groupby("run")["value"].first()
        df["cbr"] = b / simtime
        df.attrs["busyName"] = busy["name"].iloc[0]
    dcols = [c for c in df.columns if str(c).startswith("dist_m")]
    if dcols:
        dm = df[dcols].apply(pd.to_numeric, errors="coerce")
        df["cutRate"] = (dm < CUT_DIST).sum(axis=1) / dm.notna().sum(axis=1)
    if "victims" in df and "victimsTimely" in df:
        df["timelyRatio"] = np.where(df["victims"] > 0, df["victimsTimely"] / df["victims"].replace(0, np.nan), np.nan)
    for c in df.columns:
        if c == "pol":
            continue
        conv = pd.to_numeric(df[c].astype(str).str.replace("ms", "").str.replace("m", ""), errors="coerce")
        if conv.notna().all():
            df[c] = conv
    if "pol" in df:
        df["pol"] = df["pol"].astype(str).str.strip('"')
    return df


def ci(x):
    x = pd.to_numeric(pd.Series(x), errors="coerce").dropna()
    n = len(x)
    if n == 0:
        return np.nan, np.nan, 0
    m = x.mean()
    hw = stats.t.ppf(0.975, n - 1) * x.std(ddof=1) / np.sqrt(n) if n > 1 else np.nan
    return m, hw, n


def summarize(df, keys):
    rows = []
    for k, g in df.groupby(keys, sort=True):
        k = k if isinstance(k, tuple) else (k,)
        row = dict(zip(keys, k))
        row["n"] = len(g)
        for m, _ in METRICS:
            if m in g:
                mean, hw, _ = ci(g[m])
                row[m] = mean
                row[m + "_ci"] = hw
        rows.append(row)
    return pd.DataFrame(rows)


def plot(summ, keys, cfg, outdir, metric, label):
    """Yogunluk basina bir alt grafik; seriler politika (yoksa son anahtar), x ekseni kalan anahtarlar."""
    if metric not in summ or summ[metric].notna().sum() == 0:
        return
    panels = list(dict.fromkeys(summ["dens"])) if "dens" in keys else [None]
    inner = [k for k in keys if k != "dens"]
    series = "pol" if "pol" in inner and summ["pol"].nunique() > 1 else (inner[-1] if inner else None)
    others = [k for k in inner if k != series]
    fig, axes = plt.subplots(1, len(panels), figsize=(max(5, 4.2 * len(panels)), 3.8), squeeze=False, sharey=True)
    lo, hi = np.inf, -np.inf
    for ax, pv in zip(axes[0], panels):
        sub = summ if pv is None else summ[summ["dens"] == pv]
        sub = sub.copy()
        sub["_x"] = sub[others].astype(str).agg(", ".join, axis=1) if others else "tum"
        xs = list(dict.fromkeys(sub["_x"]))
        svals = list(dict.fromkeys(sub[series])) if series else [None]
        w = 0.8 / max(len(svals), 1)
        for i, sv in enumerate(svals):
            ss = sub if sv is None else sub[sub[series] == sv]
            ss = ss.set_index("_x").reindex(xs)
            y, e = ss[metric].values.astype(float), ss[metric + "_ci"].values.astype(float)
            ax.bar(np.arange(len(xs)) + i * w, y, w, yerr=np.nan_to_num(e), capsize=2,
                   label=(f"{series}={sv}" if series else None))
            lo = min(lo, np.nanmin(y - np.nan_to_num(e)))
            hi = max(hi, np.nanmax(y + np.nan_to_num(e)))
        ax.set_xticks(np.arange(len(xs)) + w * (len(svals) - 1) / 2)
        ax.set_xticklabels(xs, rotation=45, ha="right", fontsize=7)
        ax.set_xlabel(", ".join(others) if others else "")
        if pv is not None:
            ax.set_title(f"yogunluk {pv} arac/km/yon", fontsize=9)
        ax.grid(axis="y", alpha=0.3)
    if metric == "pdr" and np.isfinite(lo):
        axes[0][0].set_ylim(max(0, lo - 0.02), min(1.01, hi + 0.01))
    axes[0][0].set_ylabel(label)
    if series:
        axes[0][-1].legend(fontsize=7)
    fig.suptitle(f"{cfg}: {label} (ortalama, %95 GA)", fontsize=10)
    fig.tight_layout()
    fig.savefig(os.path.join(outdir, f"{cfg}_{metric}.png"), dpi=140)
    plt.close(fig)


def main():
    resdir, outdir = sys.argv[1], sys.argv[2]
    os.makedirs(outdir, exist_ok=True)
    for cfg in sys.argv[3:]:
        csv = os.path.join(resdir, f"{cfg}.csv")
        if not os.path.exists(csv):
            print(f"{cfg}: {csv} yok")
            continue
        df = load(csv)
        keys = [k for k in ("dens", "att", "ax", "dly", "rm", "ep", "pol") if k in df.columns and df[k].nunique() >= 1]
        keys = [k for k in keys if k != "repetition"]
        summ = summarize(df, keys)
        summ.to_csv(os.path.join(outdir, f"{cfg}_summary.csv"), index=False)
        print(f"\n=========== {cfg}: {len(df)} kosu; gruplar: {', '.join(keys)}"
              + (f"; CBR olcusu: {df.attrs['busyName']}" if "busyName" in df.attrs else "; CBR olcusu bulunamadi"))
        show = ["pdr", "cutRate", "propDist", "maxHops", "latencyMs", "fwdPerMsg", "cbr", "falseAccept", "falseRejectBound", "falseRejectNoPos", "victims", "timelyRatio"]
        cols = keys + ["n"]
        fmt = summ[cols].copy()
        for m in show:
            if m in summ:
                fmt[m] = [f"{a:.3g}±{b:.2g}" if pd.notna(a) else "-" for a, b in zip(summ[m], summ[m + "_ci"])]
        with pd.option_context("display.width", 250, "display.max_columns", 50, "display.max_rows", 500):
            print(fmt.to_string(index=False))
        for m, label in METRICS:
            plot(summ, keys, cfg, outdir, m, label)
    print(f"\nOzetler ve grafikler: {outdir}")


if __name__ == "__main__":
    main()
