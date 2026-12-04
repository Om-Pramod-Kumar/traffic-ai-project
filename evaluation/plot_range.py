import matplotlib.pyplot as plt

rng   = [300, 200, 150, 100, 50]
fixed = [45.46, 46.38, 46.78, 46.90, 50.78]
adapt = [44.28, 47.60, 49.68, 51.10, 54.20]

fig, ax = plt.subplots(figsize=(6, 4))
ax.plot(rng, fixed, "o-", label="fixed + preemption")
ax.plot(rng, adapt, "o-", label="adaptive + preemption")
ax.axhline(100.40, ls="--", color="tab:gray", label="fixed, no preemption")
ax.axhline(65.84, ls="--", color="tab:blue", alpha=0.6, label="adaptive, no preemption")
ax.axhline(33, ls=":", color="green", label="free-flow trip (~33 s)")
ax.invert_xaxis()
ax.set_xlabel("detection range (m before the stop line)")
ax.set_ylabel("ambulance trip time (s)")
ax.set_title("Cost of late ambulance detection")
ax.legend(fontsize=8)
fig.tight_layout()
fig.savefig("evaluation/results/range_curve.png", dpi=200)