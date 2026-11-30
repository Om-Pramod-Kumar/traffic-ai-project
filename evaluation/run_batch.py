import argparse, csv, os, re, subprocess, sys
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CFG = "sumo_sim/v2_3lane/configs/scenario_{}.sumocfg"
PAT = re.compile(r"= ([\d.]+) s, teleports=(\d+), collisions=(\d+), cycle=(\d+)s")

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
    script = "baseline_controller.py" if mode == "fixed" else "adaptive_controller.py"
    cmd = [sys.executable, os.path.join("control", script), CFG.format(scen),
           "--nogui", f"--seed={seed}"] + extra
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    m = PAT.search(r.stdout)
    if not m:
        print("FAILED:", " ".join(cmd), "\n", r.stderr[-300:])
        return [scen, mode, seed, " ".join(extra), "", "", "", ""]
    return [scen, mode, seed, " ".join(extra)] + list(m.groups())

if __name__ == "__main__":
    ap = argparse.ArgumentParser(allow_abbrev=False)
    ap.add_argument("--scenarios", default="named")
    ap.add_argument("--seeds", default="1-3")
    ap.add_argument("--workers", type=int, default=4)
    args, extra = ap.parse_known_args()
    a, b = (map(int, args.seeds.split("-")) if "-" in args.seeds
            else (int(args.seeds), int(args.seeds)))
    jobs = [(sc, m, s, extra) for sc in expand(args.scenarios)
            for s in range(a, b + 1) for m in ("fixed", "adaptive")]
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
                        "teleports", "collisions", "cycle_s"])
        w.writerows(rows)

    d, cyc = defaultdict(list), defaultdict(list)
    for scen, mode, seed, params, st, tp, co, cy in rows:
        if st != "":
            d[(scen, mode)].append(float(st)); cyc[(scen, mode)].append(float(cy))
    mean = lambda v: sum(v) / len(v)
    print(f"\n{'scenario':<12}{'fixed':>8}{'adaptive':>10}{'change':>9}{'cycle F/A':>12}")
    wins = n = 0
    for sc in sorted({k[0] for k in d}):
        if (sc, "fixed") in d and (sc, "adaptive") in d:
            f_, a_ = mean(d[(sc, "fixed")]), mean(d[(sc, "adaptive")])
            n += 1; wins += a_ < f_
            print(f"{sc:<12}{f_:>8.2f}{a_:>10.2f}{(a_ - f_) / f_ * 100:>+8.0f}%"
                  f"{mean(cyc[(sc, 'fixed')]):>7.0f}/{mean(cyc[(sc, 'adaptive')]):.0f}")
    print(f"adaptive better in {wins}/{n} scenarios; params: {' '.join(extra) or 'default'}")