import argparse, csv, collections

ARM_OF = {"north": "B2", "south": "B4", "east": "B1", "west": "B3"}

ap = argparse.ArgumentParser()
ap.add_argument("--target-max", type=float, default=700,
                help="busiest arm is scaled to this many veh/h")
args = ap.parse_args()

raw, mix = {}, {}
for name in ARM_OF:
    total, dur, seen = 0, 0.0, set()
    cls = collections.Counter()
    with open(f"detection/counts_{name}.csv") as f:
        for r in csv.DictReader(f):
            if r["line"] != name:
                continue
            total += int(r["count"])
            cls[r["class"]] += int(r["count"])
            if r["bin_start_s"] not in seen:
                seen.add(r["bin_start_s"])
                dur += float(r["bin_len_s"])
    raw[name] = total / dur * 3600
    mix[name] = cls
    print(f"{name:5s} {total:3d} crossings in {dur:4.0f} s -> {raw[name]:6.0f} veh/h raw")

k = args.target_max / max(raw.values())
rates = {ARM_OF[n]: round(raw[n] * k) for n in raw}
print(f"\nscale factor {k:.3f}")
print("class mix (counted):", {n: dict(c) for n, c in mix.items()})
print("\npaste into the named dict in generate_scenarios.py:")
print(f'    "footage": {rates},')
print(f'    "ambulance_footage": {rates},')