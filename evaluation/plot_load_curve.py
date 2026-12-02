import csv, math, collections
import matplotlib.pyplot as plt

LOAD = {"footage_light": 350, "footage_mid": 500, "footage": 700}
latest = {}
with open("evaluation/results/results.csv") as f:
    for r in csv.DictReader(f):
        if r["scenario"] in LOAD and r["mode"] in ("fixed", "adaptive") and r["avg_stopped_s"].strip():
            latest[(r["scenario"], r["mode"], r["seed"], r["params"])] = float(r["avg_stopped_s"])

by = collections.defaultdict(dict)          # (scenario, mode) -> {seed: value}
for (sc, mode, seed, _), v in latest.items():
    by[(sc, mode)][seed] = v

def mean_ci(vals):
    n = len(vals); m = sum(vals) / n
    sd = math.sqrt(sum((x - m) ** 2 for x in vals) / (n - 1)) if n > 1 else 0
    return m, 1.96 * sd / math.sqrt(n)

fig, ax = plt.subplots(figsize=(6, 4))
for mode, color in (("fixed", "tab:gray"), ("adaptive", "tab:blue")):
    xs = sorted(LOAD.values())
    pts = [mean_ci(list(by[(sc, mode)].values())) for sc, x in sorted(LOAD.items(), key=lambda kv: kv[1])]
    ax.errorbar(xs, [p[0] for p in pts], yerr=[p[1] for p in pts],
                marker="o", capsize=4, label=mode, color=color)
ax.set_xlabel("busiest-arm demand (veh/h)")
ax.set_ylabel("avg stopped time per vehicle (s)")
ax.set_title("Benefit of adaptive control vs load (mean, 95% CI)")
ax.legend()
fig.tight_layout()
fig.savefig("evaluation/results/load_curve.png", dpi=200)

print("paired reduction per seed (adaptive vs fixed):")
for sc, x in sorted(LOAD.items(), key=lambda kv: kv[1]):
    fx, ad = by[(sc, "fixed")], by[(sc, "adaptive")]
    d = [100 * (fx[s] - ad[s]) / fx[s] for s in fx if s in ad]
    m, ci = mean_ci(d)
    print(f"  {x} veh/h: {m:.1f}% +/- {ci:.1f}% (n={len(d)})")