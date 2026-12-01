import argparse, csv, os, re, subprocess, sys
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CFG = "sumo_sim/v2_3lane/configs/scenario_{}.sumocfg"
PAT = re.compile(r"= ([\d.]+) s, teleports=(\d+), collisions=(\d+), cycle=(\d+)s, amb=([\d.]+|-)")

def expand(spec):
    out = []
    for s in spec.split(","):
        if s == "named":
            out += ["light", "imbalanced", "heavy", "ambulance"]
        elif s.startswith("rand:"):
            a, b = s[5:].split("-")
            out += [f"rand_{i:02d}" for i in range(int(a), int(b) + 1)]
        else:
            out.append(s)
    return out

def job(j):
    scen, mode, seed, extra = j
    base, _, plus = mode.partition("+")
    script = "baseline_controller.py" if base == "fixed" else "adaptive_controller.py"
    flags = ["--preempt"] if plus == "p" else []
    cmd = [sys.executable, os.path.join("control", script), CFG.format(scen),
           "--nogui", f"--seed={seed}"] + flags + extra
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    m = PAT.search(r.stdout)
    if not m:
        print("FAILED:", " ".join(cmd), "\n", r.stderr[-300:])
        return [scen, mode, seed, " ".join(extra), "", "", "", "", "-"]
    return [scen, mode, seed, " ".join(extra)] + list(m.groups())

if __name__ == "__main__":
    ap = argparse.ArgumentParser(allow_abbrev=False)
    ap.add_argument("--scenarios", default="named")
    ap.add_argument("--seeds", default="1-3")
    ap.add_argument("--modes", default="fixed,adaptive")   # fixed, adaptive, fixed+p, adaptive+p
    ap.add_argument("--workers", type=int, default=4)
    args, extra = ap.parse_known_args()
    a, b = (map(int, args.seeds.split("-")) if "-" in args.seeds
            else (int(args.seeds), int(args.seeds)))
    modes = args.modes.split(",")
    jobs = [(sc, m, s, extra) for sc in expand(args.scenarios)
            for s in range(a, b + 1) for m in modes]
    with ThreadPoolExecutor(args.workers) as ex:
        rows = list(ex.map(job, jobs))

    out_dir = os.path.join(ROOT, "evaluation", "results")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "results.csv")
    new = not os.path.exists(path)
    with open(path, "a", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["scenario", "mode", "seed", "params", "avg_stopped_s",
                        "teleports", "collisions", "cycle_s", "amb_trip_s"])
        w.writerows(rows)

    mean = lambda v: sum(v) / len(v)
    stop, amb = defaultdict(list), defaultdict(list)
    bad = 0
    for scen, mode, seed, params, st, tp, co, cy, ab in rows:
        if st != "":
            stop[(scen, mode)].append(float(st))
            bad += int(tp) + int(co)
            if ab != "-":
                amb[(scen, mode)].append(float(ab))

    def table(title, d):
        print(f"\n{title}")
        print(f"{'scenario':<12}" + "".join(f"{m:>12}" for m in modes))
        for sc in sorted({k[0] for k in d}):
            print(f"{sc:<12}" + "".join(
                f"{mean(d[(sc, m)]):>12.2f}" if d.get((sc, m)) else f"{'-':>12}" for m in modes))

    table("avg stopped time per vehicle (s)", stop)
    if amb:
        table("ambulance trip time (s)", amb)
    print(f"\nteleports+collisions total: {bad}; params: {' '.join(extra) or 'default'}")