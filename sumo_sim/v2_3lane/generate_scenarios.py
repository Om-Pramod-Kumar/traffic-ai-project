import os, csv, random

HERE = os.path.dirname(os.path.abspath(__file__))
SC_DIR = os.path.join(HERE, "scenarios")
CF_DIR = os.path.join(HERE, "configs")
for d in (SC_DIR, CF_DIR):
    os.makedirs(d, exist_ok=True)

DURATION = 600   # seconds of vehicle generation (more vehicles = less noisy stats)
# approach arm -> (straight exit, left exit, right exit)
TURNS = {"B2": ("B4", "B1", "B3"), "B4": ("B2", "B3", "B1"),
         "B1": ("B3", "B4", "B2"), "B3": ("B1", "B2", "B4")}
ARMS = list(TURNS)           # B2=North, B4=South, B1=East, B3=West

def write_scenario(name, rates, shares=(0.70, 0.15, 0.15), surge=None, ambulance=None):
    """rates: {arm: veh/h}. shares: (straight, left, right).
    surge: (arm, start_s, length_s, extra_vph). ambulance: (arm, depart_s) -> goes straight."""
    head = ['    <vType id="car" accel="2.6" decel="4.5" sigma="0.5" length="5" maxSpeed="25"/>']
    if ambulance:
        head.append('    <vType id="ambulance" vClass="emergency" speedFactor="1.3" accel="3.0" decel="5.0" '
                    'sigma="0.5" length="6" maxSpeed="30" color="1,0,0"/>')
    for arm, (st, lf, rt) in TURNS.items():
        for dest in (st, lf, rt):
            head.append(f'    <route id="{arm}_{dest}" edges="{arm}A1 A1{dest}"/>')
    for arm, (st, lf, rt) in TURNS.items():
        head.append(f'    <routeDistribution id="from_{arm}">')
        for dest, p in zip((st, lf, rt), shares):
            head.append(f'        <route refId="{arm}_{dest}" probability="{p}"/>')
        head.append('    </routeDistribution>')

    timed = []   # SUMO needs flows/vehicles sorted by begin/depart time
    for arm, vph in rates.items():
        timed.append((0, f'    <flow id="flow_{arm}" type="car" route="from_{arm}" '
                         f'begin="0" end="{DURATION}" vehsPerHour="{vph}"/>'))
    if surge:
        arm, start, length, extra = surge
        timed.append((start, f'    <flow id="surge_{arm}" type="car" route="from_{arm}" '
                             f'begin="{start}" end="{start + length}" vehsPerHour="{extra}"/>'))
    if ambulance:
        for k, (arm, depart) in enumerate(ambulance, 1):
            timed.append((depart, f'    <vehicle id="ambulance_{k}" type="ambulance" '
                                  f'route="{arm}_{TURNS[arm][0]}" depart="{depart}" departSpeed="max"/>'))
    timed.sort(key=lambda t: t[0])

    xml = "<routes>\n" + "\n".join(head) + "\n" + "\n".join(x for _, x in timed) + "\n</routes>\n"
    with open(os.path.join(SC_DIR, f"scenario_{name}.rou.xml"), "w") as f:
        f.write(xml)
    with open(os.path.join(CF_DIR, f"scenario_{name}.sumocfg"), "w") as f:
        f.write('<configuration>\n    <input>\n'
                '        <net-file value="../networks/intersection.net.xml"/>\n'
                f'        <route-files value="../scenarios/scenario_{name}.rou.xml"/>\n'
                f'    </input>\n    <time>\n        <begin value="0"/>\n'
                f'        <end value="{DURATION}"/>\n    </time>\n</configuration>\n')

manifest = []
def log(name, rates, shares, surge, amb):
    manifest.append([name] + [rates[a] for a in ARMS] + list(shares) + [surge, amb])

# ---- named scenarios (controlled experiments) ----
named = {
    "light":           {a: 150 for a in ARMS},
    "heavy":           {a: 600 for a in ARMS},
    "imbalanced":      {"B2": 600, "B4": 600, "B1": 150, "B3": 150},
    "ambulance":       {a: 300 for a in ARMS},
    "ambulance_heavy": {a: 600 for a in ARMS},
    "footage_light": {'B2': 255, 'B4': 303, 'B1': 350, 'B3': 287},
    "footage_mid": {'B2': 365, 'B4': 432, 'B1': 500, 'B3': 409},
    "footage": {'B2': 511, 'B4': 605, 'B1': 700, 'B3': 573},
    "ambulance_footage": {'B2': 511, 'B4': 605, 'B1': 700, 'B3': 573},
}
for name, rates in named.items():
    amb = [("B3", 60), ("B2", 200), ("B1", 330), ("B4", 460)] if name.startswith("ambulance") else None
    write_scenario(name, rates, ambulance=amb)
    log(name, rates, (0.70, 0.15, 0.15), None, amb)

# ---- random scenarios (generalisation tests), reproducible from the seed ----
N_RANDOM = 20
for seed in range(1, N_RANDOM + 1):
    rng = random.Random(seed)
    rates = {a: rng.randrange(100, 701, 50) for a in ARMS}
    left, right = round(rng.uniform(0.05, 0.25), 2), round(rng.uniform(0.05, 0.25), 2)
    shares = (round(1 - left - right, 2), left, right)
    surge = None
    if rng.random() < 0.5:
        arm = rng.choice(ARMS)
        surge = (arm, rng.randrange(60, 361, 30), rng.randrange(60, 121, 30), rates[arm])
    name = f"rand_{seed:02d}"
    write_scenario(name, rates, shares, surge)
    log(name, rates, shares, surge, None)

with open(os.path.join(HERE, "scenario_manifest.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["name"] + [f"rate_{a}" for a in ARMS] + ["p_straight", "p_left", "p_right", "surge", "ambulance"])
    w.writerows(manifest)
print("wrote", len(manifest), "scenarios")