"""Kentsel senaryolar icin trafik, yerlesim ve ini uretimi (asama 9).

Kullanim: python3 urban_prep.py <highway_dizini>
- Her harita (grid, lux) ve yogunluk (2, 4, 8 arac/km/yon) icin sabit arac sayili trafik uretir:
  t=0'da N arac rastgele konumda + kalan sure boyunca yerine gelen akis; akis hizi SUMO kosulariyla
  55-112 s araligindaki ortalama arac sayisi hedefin %5'ine girene kadar ayarlanir.
- Kaynak, saldirgan (kavsak ve blok ortasi) ve gozlemci konumlarini secer, OMNeT++ koordinatina cevirir.
- urban.ini ve urban_geo.json yazar, yerlesim resimlerini cizer.
"""
import json
import math
import os
import re
import subprocess
import sys

import sumolib

H = os.path.abspath(sys.argv[1])
SUMO_HOME = os.environ["SUMO_HOME"]
RT = os.path.join(SUMO_HOME, "tools", "randomTrips.py")
MARGIN = 25.0
DENS = (2, 4, 8)
os.chdir(H)

MAPS = {
    "grid": dict(src=(250.0, 250.0), center=(1000.0, 1000.0)),
    "lux": dict(src=None, center=None),
}


def conv_boundary(netf):
    s = open(netf).read(300000)
    return tuple(map(float, re.search(r'convBoundary="([^"]+)"', s).group(1).split(",")))


def passenger_edges(net):
    return [e for e in net.getEdges() if e.getFunction() != "internal" and e.allows("passenger")]


def gen_routes(netf, out, b, e, p, seed, prefix, attrs):
    tmp = out + ".trips.xml"
    cmd = [sys.executable, RT, "-n", netf, "-b", str(b), "-e", str(e), "-p", f"{p:.6f}", "--seed", str(seed),
           "--prefix", prefix, "--min-distance", "800", "--trip-attributes", attrs, "-o", tmp, "-r", out]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stdout[-800:], r.stderr[-800:])
        raise SystemExit(f"randomTrips hatasi: {out}")
    os.remove(tmp)
    for f in (out.replace(".rou.xml", ".rou.alt.xml"),):
        if os.path.exists(f):
            os.remove(f)


def mean_running(netf, routes, polyf):
    summ = "_summary.xml"
    cmd = ["sumo", "-n", netf, "-r", ",".join(routes), "--begin", "0", "--end", "112", "--step-length", "0.1",
           "--summary-output", summ, "--no-step-log", "true", "--no-warnings", "true", "--seed", "1"]
    subprocess.run(cmd, check=True, capture_output=True)
    run, wait = [], []
    for m in re.finditer(r'<step time="([\d.]+)"[^>]*running="(\d+)"[^>]*waiting="(\d+)"', open(summ).read()):
        t = float(m.group(1))
        if 55 <= t <= 112:
            run.append(int(m.group(2)))
            wait.append(int(m.group(3)))
    os.remove(summ)
    return sum(run) / len(run), max(wait)


def calibrate(name, netf, polyf, n_target, d):
    base = f"{name}_d{d}"
    init_f, arr_f = f"{base}.init.rou.xml", f"{base}.arr.rou.xml"
    gen_routes(netf, init_f, 0, 1, 1.0 / n_target, 100 + d, f"i{d}_",
               'departPos="random_free" departSpeed="max" departLane="best"')
    rate = n_target / 150.0
    best = None
    for it in range(6):
        gen_routes(netf, arr_f, 1, 112, 1.0 / rate, 200 + d, f"a{d}_", 'departSpeed="max" departLane="best"')
        m, w = mean_running(netf, [init_f, arr_f], polyf)
        err = (m - n_target) / n_target
        print(f"    {base}: yineleme {it} akis={rate:.3f} arac/s ortalama={m:.0f} hedef={n_target} "
              f"sapma={100*err:+.1f}% bekleyen_en_cok={w}")
        best = (m, w, rate)
        if abs(err) < 0.05:
            break
        rate = max(0.05, rate + (n_target - m) / 60.0)
    cfg = f"""<configuration>
    <input>
        <net-file value="{name}.net.xml"/>
        <route-files value="{init_f},{arr_f}"/>
        <additional-files value="{name}.poly.xml"/>
    </input>
    <time>
        <begin value="0"/>
        <end value="1000"/>
        <step-length value="0.1"/>
    </time>
    <report>
        <no-step-log value="true"/>
        <no-warnings value="true"/>
    </report>
</configuration>
"""
    open(f"{base}.sumo.cfg", "w").write(cfg)
    open(f"{base}.launchd.xml", "w").write(f"""<launch>
    <copy file="{name}.net.xml"/>
    <copy file="{name}.poly.xml"/>
    <copy file="{init_f}"/>
    <copy file="{arr_f}"/>
    <copy file="{base}.sumo.cfg" type="config"/>
</launch>
""")
    return dict(target=n_target, mean=round(best[0], 1), maxWaiting=best[1], arrivalRate=round(best[2], 3))


def nearest_node(net, pt):
    cands = [n for n in net.getNodes() if n.getType() != "dead_end" and len(n.getIncoming()) >= 2]
    return min(cands, key=lambda n: math.dist(n.getCoord()[:2], pt))


def mid_block(net, pt):
    best = None
    for e in passenger_edges(net):
        if e.getLength() < 150:
            continue
        sh = e.getShape()
        # kenar seklinin uzunluk boyunca ortasi
        segs = [(sh[i], sh[i + 1], math.dist(sh[i], sh[i + 1])) for i in range(len(sh) - 1)]
        half = sum(s[2] for s in segs) / 2
        mpt = sh[-1]
        for a, b, ln in segs:
            if half <= ln:
                f = half / ln if ln > 0 else 0
                mpt = (a[0] + f * (b[0] - a[0]), a[1] + f * (b[1] - a[1]))
                break
            half -= ln
        dd = math.dist(mpt, pt)
        if best is None or dd < best[0]:
            best = (dd, mpt, e.getID())
    return best[1], best[2]


geo = {}
ini = ["# Kentsel deneyler (asama 9). urban_prep.py tarafindan uretildi; elle degistirme.",
       "include experiments.ini", "",
       "[Config UBase]", "extends = EBase",
       'description = "Kentsel taban: bina golgelemesi acik"',
       '*.obstacles.obstacles = xmldoc("config_urban.xml", "//AnalogueModel[@type=\'SimpleObstacleShadowing\']/obstacles")',
       '*.**.nic.phy80211p.analogueModels = xmldoc("config_urban.xml")',
       '*.**.nic.phy80211p.decider = xmldoc("config_urban.xml")', ""]

for name, spec in MAPS.items():
    netf, polyf = f"{name}.net.xml", f"{name}.poly.xml"
    net = sumolib.net.readNet(netf)
    x0, y0, x1, y1 = conv_boundary(netf)
    W, Hh = x1 - x0, y1 - y0
    L = sum(e.getLength() for e in passenger_edges(net)) / 1000
    o = lambda p: (round(p[0] - x0 + MARGIN, 1), round(y1 - p[1] + MARGIN, 1))
    src_pt = spec["src"] or (x0 + 400, y0 + 400)
    ctr_pt = spec["center"] or ((x0 + x1) / 2, (y0 + y1) / 2)
    S = nearest_node(net, src_pt).getCoord()[:2]
    AK = nearest_node(net, ctr_pt).getCoord()[:2]
    AB, abEdge = mid_block(net, AK)
    far = math.dist(S, AK) + 300.0
    print(f"\n== {name}: genislik={W:.0f} m yukseklik={Hh:.0f} m yonlu_cadde_km={L:.1f}")
    print(f"   kaynak SUMO={S} OMNeT={o(S)}")
    print(f"   saldirgan kavsak SUMO={AK} OMNeT={o(AK)}  kaynaga uzaklik={math.dist(S, AK):.0f} m")
    print(f"   saldirgan blok ortasi SUMO=({AB[0]:.1f},{AB[1]:.1f}) kenar={abEdge} OMNeT={o(AB)}")
    print(f"   uzak bolge esigi={far:.0f} m")
    traffic = {}
    for d in DENS:
        n = round(d * L)
        print(f"   trafik {d} arac/km/yon -> {n} arac")
        traffic[d] = calibrate(name, netf, polyf, n, d)
    geo[name] = dict(convBoundary=[x0, y0, x1, y1], streetKm=round(L, 1), src=o(S), attK=o(AK), attB=o(AB),
                     srcSumo=S, attKSumo=AK, attBSumo=AB, farDist=round(far, 1), traffic=traffic)
    cx, cy = W / 2 + MARGIN, Hh / 2 + MARGIN
    C = name.capitalize()
    ini += [f"[Config U{C}]", "extends = UBase", f'description = "Kentsel: {name}"',
            f"*.playgroundSizeX = {W + 2 * MARGIN + 50:.0f}m", f"*.playgroundSizeY = {Hh + 2 * MARGIN + 50:.0f}m",
            f"**.appl.areaCenterX = {cx:.1f}m", f"**.appl.areaCenterY = {cy:.1f}m",
            f"**.appl.areaA = {W / 2 + 50:.0f}m", f"**.appl.areaB = {Hh / 2 + 50:.0f}m",
            f"*.gnStats.farDist = {far:.0f}m",
            f"*.rsu[0].mobility.x = {o(S)[0]}", f"*.rsu[0].mobility.y = {o(S)[1]}",
            f"*.rsu[1].mobility.x = {o(AK)[0]}", f"*.rsu[1].mobility.y = {o(AK)[1]}",
            f"*.rsu[2].mobility.x = {o(AK)[0] + 5}", f"*.rsu[2].mobility.y = {o(AK)[1] + 5}",
            f'*.manager.launchConfig = xmldoc("{name}_d8.launchd.xml")', "*.densityTag = 8", "",
            f"[Config U{C}_test]", f"extends = U{C}", 'description = "Sure olcumu: 8 arac/km/yon, A, saldirgan RHL 3 kavsakta"',
            "repeat = 1", '**.appl.policy = "A"', "*.rsu[1].appl.active = true", "*.rsu[1].appl.attRhl = 3", ""]

open("urban.ini", "w").write("\n".join(ini) + "\n")
json.dump(geo, open("urban_geo.json", "w"), indent=1)
print("\nyazildi: urban.ini, urban_geo.json")

# yerlesim resimleri
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Circle
for name, g in geo.items():
    net = sumolib.net.readNet(f"{name}.net.xml")
    fig, ax = plt.subplots(figsize=(7, 7))
    for m in re.finditer(r'shape="([^"]*)"', open(f"{name}.poly.xml").read()):
        pts = [tuple(map(float, p.split(","))) for p in m.group(1).split()]
        if len(pts) >= 3:
            ax.add_patch(Polygon(pts, closed=True, fc="#cfc8c0", ec="none"))
    for e in net.getEdges():
        if e.getFunction() == "internal":
            continue
        xs, ys = zip(*e.getShape())
        ax.plot(xs, ys, color="#24364B", lw=0.7)
    ax.add_patch(Circle(g["srcSumo"], g["farDist"], fill=False, ls="--", ec="#2CA02C", lw=1.2))
    ax.scatter(*g["srcSumo"], s=120, marker="*", color="#24364B", zorder=5, label="kaynak (kaza)")
    ax.scatter(*g["attKSumo"], s=90, marker="X", color="#D62728", zorder=5, label="saldirgan: kavsak")
    ax.scatter(*g["attBSumo"], s=70, marker="D", color="#C2189C", zorder=5, label="saldirgan: blok ortasi")
    ax.plot([], [], ls="--", color="#2CA02C", label="uzak bolge siniri")
    ax.legend(loc="upper right", fontsize=8)
    ax.set_aspect("equal")
    ax.set_title(f"{name}: yerlesim")
    fig.savefig(f"yerlesim_{name}.png", dpi=120, bbox_inches="tight")
    print("yazildi", f"yerlesim_{name}.png")
