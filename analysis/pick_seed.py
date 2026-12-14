"""DemoGridScan sonuclarindan gosterim tohumu sec ve urban.ini'ye DemoGrid ekle."""
import glob, re, sys
H = sys.argv[1]
R = {}
for f in glob.glob(f"{H}/results/demoGscan/*.sca"):
    m = re.search(r"sd=(\d+),polg=(\w)", f)
    if not m:
        continue
    v = {}
    for line in open(f):
        p = line.split()
        if len(p) == 4 and p[0] == "scalar" and p[1].endswith("gnStats"):
            v[p[2]] = float(p[3])
    R[(int(m.group(1)), m.group(2))] = v
rows = []
for sd in sorted({k[0] for k in R}):
    a, c = R.get((sd, "A")), R.get((sd, "C"))
    if not a or not c:
        continue
    score = (c["pdr"] - a["pdr"], a["fwdTainted"], c["raises"])
    rows.append((score, sd))
    print(f"tohum {sd}: pdr A {a['pdr']:.3f} C {c['pdr']:.3f}; kurban iletimi A {a['fwdTainted']:.0f}; kurban A {a['victims']:.0f}; yukseltme C {c['raises']:.0f}")
rows.sort(reverse=True)
sd = rows[0][1]
print("secilen tohum:", sd)
ini = f"{H}/urban.ini"
s = open(ini).read()
if "[Config DemoGrid]" not in s:
    s += f'''
[Config DemoGrid]
extends = UGrid
description = "Gosterim: Manhattan izgarasi, 8 arac/km/yon, saldirgan RHL 3 kavsakta, ilk mesaj, tohum {sd} (taramayla secildi); r0 = A, r1 = C"
repeat = 1
sim-time-limit = 62s
seed-set = {sd}
*.manager.seed = {sd}
**.appl.policy = ${{pol="A","C"}}
*.rsu[1].appl.active = true
*.rsu[1].appl.attRhl = 3
*.rsu[0].appl.genCount = 1
**.appl.colorize = true

[Config DemoGridB]
extends = DemoGrid
description = "Gosterim: Manhattan izgarasi, ayni tohum, B (kosulsuz yukseltme)"
**.appl.policy = "B"
'''
    open(ini, "w").write(s)
