"""Saldiri mekanizmasi tanisi: mesaj basina kurban iletimleri ve bunlarin yol actigi iptaller."""
import re, sys, glob, collections
PAT = re.compile(r"^GNTRACE (.*)$")
for log in sys.argv[1:]:
    ev = []
    for line in open(log, errors="replace"):
        m = PAT.match(line.strip())
        if m:
            d = dict(kv.split("=", 1) for kv in m.group(1).split() if "=" in kv)
            d["t"] = float(d["t"]); ev.append(d)
    sca = log.replace("logs/diag/", "results/diag/")
    dist = {}
    for f in glob.glob("results/diag/*.sca"):
        pass
    fwd = collections.defaultdict(list); canc = collections.defaultdict(list)
    for e in ev:
        if e["ev"] == "fwd": fwd[e["sn"]].append(e)
        elif e["ev"] == "cancel": canc[e["sn"]].append(e)
    print(f"\n=== {log}: {len(ev)} iz satiri")
    print(" sn  ileten  kurban_iletimi(RHL)        iptal  kurban_kaynakli_iptal")
    for sn in sorted(fwd, key=int):
        tf = {e["n"]: int(e["rhl"]) for e in fwd[sn] if e.get("taint") == "1"}
        byt = [c for c in canc[sn] if c.get("from") in tf]
        hist = collections.Counter(tf.values())
        print(f" {sn:>2}  {len(fwd[sn]):>6}  {dict(sorted(hist.items()))!s:<26} {len(canc[sn]):>5}  {len(byt):>5}"
              + (f"  (iptal ettirenlerin RHL'si: {sorted(set(tf[c['from']] for c in byt))})" if byt else ""))
