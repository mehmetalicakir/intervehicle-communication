"""Model dogrulama testlerinin denetleyicisi: GNTRACE satirlarini beklenen davranisla karsilastirir."""
import glob
import os
import re
import sys

PAT = re.compile(r"^GNTRACE (.*)$")
TOL = 3.0  # ms; MAC erisimi ve yayin suresi icin pay


def parse(path):
    ev = []
    for line in open(path, errors="replace"):
        m = PAT.match(line.strip())
        if not m:
            continue
        d = dict(kv.split("=", 1) for kv in m.group(1).split() if "=" in kv)
        d["t"] = float(d["t"])
        ev.append(d)
    return ev


def E(ev, n, name, **kw):
    return [e for e in ev if e.get("n") == n and e.get("ev") == name
            and all(e.get(k) == str(v) for k, v in kw.items())]


def fwd(ev, n):
    return [int(e["rhl"]) for e in E(ev, n, "fwd")]


class Report:
    def __init__(self):
        self.ok = 0
        self.fail = 0

    def check(self, test, cond, msg):
        if cond:
            self.ok += 1
            print(f"  GECTI  [{test}] {msg}")
        else:
            self.fail += 1
            print(f"  KALDI  [{test}] {msg}")


R = Report()
logdir = sys.argv[1]
logs = {os.path.basename(p)[:-4]: parse(p) for p in sorted(glob.glob(os.path.join(logdir, "*.log")))}


def get(name):
    ev = logs.get(name, [])
    if not ev:
        R.check(name, False, "iz satiri yok (kosu basarisiz olabilir)")
    return ev


def policy(ev):
    e = E(ev, "rsu[0]", "init")
    return e[0].get("policy") if e else "?"


def tgen(ev):
    g = E(ev, "rsu[0]", "gen")
    return g[0]["t"] if g else float("nan")


FROM = lambda n: {"from": n}

# ---------------- V1
ev = get("V1_line_r0")
if ev:
    T = "V1"
    g = tgen(ev)
    R.check(T, len(E(ev, "rsu[1]", "cancel")) == 1 and not fwd(ev, "rsu[1]"),
            "200 m'deki dugum daha ileri ileticiyi (500 m) duyunca iptal eder (F.3.5 s.27-32)")
    R.check(T, len(E(ev, "rsu[0]", "cancel")) == 1, "kaynak ilk iletimi duyunca kendi kopyasini iptal eder (D1 = 0)")
    for k in range(2, 11):
        R.check(T, fwd(ev, f"rsu[{k}]") == [11 - k], f"rsu[{k}] ({(k-1)*500} m) bir kez RHL={11-k} ile iletir; bulunan {fwd(ev, f'rsu[{k}]')}")
    R.check(T, bool(E(ev, "rsu[11]", "deliver")) and bool(E(ev, "rsu[11]", "drop_rhl0"))
            and not E(ev, "rsu[11]", "buffer") and not fwd(ev, "rsu[11]"),
            "5000 m: RHL=1 ile gelen kopya teslim edilir, adim 9'da atilir, tampona girmez")
    b = E(ev, "rsu[2]", "buffer")
    R.check(T, bool(b) and abs(float(b[0]["to"]) - 50.5) < 0.01, f"TO_CBF(F_DIST=500 m) = 50,5 ms (F.1, F.2); bulunan {b[0]['to'] if b else '-'}")
    t2 = E(ev, "rsu[2]", "fwd")
    t3 = E(ev, "rsu[3]", "fwd")
    if t2 and t3:
        R.check(T, abs(t2[0]["t"] - g - 50.5) < TOL, f"500 m dugumu uretimden {t2[0]['t']-g:.1f} ms sonra iletir (beklenen ~50,5)")
        R.check(T, abs(t3[0]["t"] - t2[0]["t"] - 50.5) < TOL, f"1000 m dugumu {t3[0]['t']-t2[0]['t']:.1f} ms sonra iletir (beklenen ~50,5)")
    R.check(T, bool(E(ev, "rsu[2]", "dup")), "ileten dugum sonraki kopyayi DPL'de bulup atar (F.3.5 s.41-43)")

# ---------------- V2
ev = get("V2_rhl1_r0")
if ev:
    T = "V2 RHL=1"
    R.check(T, bool(E(ev, "rsu[3]", "deliver", **FROM("rsu[2]"))) and bool(E(ev, "rsu[3]", "drop_rhl0", **FROM("rsu[2]"))),
            "v, saldirganin RHL=1 kopyasini teslim eder ve adim 9'da atar")
    R.check(T, not E(ev, "rsu[3]", "buffer", **FROM("rsu[2]")), "RHL=1 kopyasi tampona girmez")
    b = E(ev, "rsu[3]", "buffer", **FROM("rsu[1]"))
    R.check(T, bool(b) and b[0]["rhl"] == "8", "mesru kopya DPL'de olmadigi icin YENI paket olarak RHL=8 ile tamponlanir")
    R.check(T, fwd(ev, "rsu[3]") == [8] and fwd(ev, "rsu[4]") == [7], f"yayilim surer: v RHL=8, w RHL=7; bulunan {fwd(ev,'rsu[3]')}, {fwd(ev,'rsu[4]')}")

# ---------------- V3
for r in range(3):
    ev = get(f"V3_rhl2_r{r}")
    if not ev:
        continue
    pol = policy(ev)
    T = f"V3 RHL=2 pol={pol}"
    b = E(ev, "rsu[3]", "buffer", **FROM("rsu[2]"))
    R.check(T, bool(b) and b[0]["rhl"] == "1" and abs(float(b[0]["to"]) - 100) < 0.01,
            "v saldirgan kopyasini RHL=1, TO=TO_CBF_MAX ile tamponlar (saldirgan LocT'de yok -> F_DIST=0)")
    R.check(T, bool(E(ev, "rsu[3]", "e4", **FROM("rsu[1]"))), "mesru kopya 'daha geride ileticiden' dalina girer (s.33-38)")
    if pol == "A":
        R.check(T, bool(E(ev, "rsu[3]", "A_ignore")) and fwd(ev, "rsu[3]") == [1], "A: RHL guncellenmez, v RHL=1 ile iletir")
        R.check(T, bool(E(ev, "rsu[4]", "drop_rhl0")) and not fwd(ev, "rsu[4]"), "A: w paketi atar, yayilim durur")
    elif pol == "B":
        R.check(T, bool(E(ev, "rsu[3]", "B_raise", rhlP=8)) and fwd(ev, "rsu[3]") == [8], "B: RHL 8'e yukseltilir")
        R.check(T, fwd(ev, "rsu[4]") == [7], "B: w RHL=7 ile iletir")
    elif pol == "C":
        R.check(T, bool(E(ev, "rsu[3]", "C_raise", rhlP=8, hmin=1)) and fwd(ev, "rsu[3]") == [8], "C: h_min=1, sinir 8, RHL 8'e yukseltilir")
        R.check(T, fwd(ev, "rsu[4]") == [7], "C: w RHL=7 ile iletir")
    else:
        R.check(T, False, "politika okunamadi")

ev = get("V3R_bound_r0")
if ev:
    T = "V3R C R_max=200"
    R.check(T, bool(E(ev, "rsu[3]", "C_reject_bound", hmin=2)), "h_min=2, sinir 7 < 8: mesru yukseltme reddedilir (yanlis ret)")
    R.check(T, fwd(ev, "rsu[3]") == [1] and not fwd(ev, "rsu[4]"), "v RHL=1 ile iletir, w iletmez")

ev = get("V4_overMhl_r0")
if ev:
    T = "V4 RHL>MHL"
    R.check(T, bool(E(ev, "rsu[3]", "drop_mhl", **FROM("rsu[2]"))), "RHL=11 > MHL=10 kopyasi atilir (10.3.5 adim 1a)")
    R.check(T, not E(ev, "rsu[3]", "deliver", **FROM("rsu[2]")), "atilan kopya teslim edilmez")
    R.check(T, fwd(ev, "rsu[3]") == [8], "mesru kopya ile RHL=8 iletim")

for r in range(3):
    ev = get(f"V5_lateHigh_r{r}")
    if not ev:
        continue
    pol = policy(ev)
    T = f"V5 gec RHL=10 pol={pol}"
    b = E(ev, "rsu[3]", "buffer", **FROM("rsu[1]"))
    R.check(T, bool(b) and b[0]["rhl"] == "8", "v once mesru kopyayi RHL=8 ile tamponlar")
    if pol == "A":
        R.check(T, bool(E(ev, "rsu[3]", "A_ignore", taint=1)) and fwd(ev, "rsu[3]") == [8] and fwd(ev, "rsu[4]") == [7], "A: sisirilmis RHL yok sayilir")
    elif pol == "B":
        R.check(T, bool(E(ev, "rsu[3]", "B_raise", rhlP=9, taint=1)) and fwd(ev, "rsu[3]") == [9] and fwd(ev, "rsu[4]") == [8],
                "B: saldirgan degeri kabul edilir (yanlis kabul), RHL 9")
    elif pol == "C":
        R.check(T, bool(E(ev, "rsu[3]", "C_reject_nopos", taint=1)) and fwd(ev, "rsu[3]") == [8] and fwd(ev, "rsu[4]") == [7],
                "C: gonderen LocT'de yok (SE_POS_VALID yanlis), reddedilir")

ev = get("V7_e4_r0")
if ev:
    T = "V7 E.4"
    g = tgen(ev)
    b = E(ev, "rsu[3]", "buffer", **FROM("rsu[2]"))
    R.check(T, bool(b) and abs(float(b[0]["to"]) - 100) < 0.01, "v ilk kopyayi bilinmeyen gondericiden alir, TO=100 ms")
    e = E(ev, "rsu[3]", "e4", **FROM("rsu[1]"))
    R.check(T, bool(e) and abs(float(e[0]["upd"]) - 50.5) < 0.01 and float(e[0]["rem"]) > 50.5,
            f"E.4: kalan sure > TO_CBF_RP oldugundan zamanlayici 50,5 ms'ye kisalir; bulunan rem={e[0]['rem'] if e else '-'} upd={e[0]['upd'] if e else '-'}")
    f = E(ev, "rsu[3]", "fwd")
    R.check(T, bool(f) and abs(f[0]["t"] - g - 91.1) < TOL, f"v uretimden ~91 ms sonra iletir (E.4 olmasa ~100); bulunan {f[0]['t']-g if f else float('nan'):.1f}")

print(f"\nTOPLAM: {R.ok} gecti, {R.fail} kaldi")
sys.exit(1 if R.fail else 0)
