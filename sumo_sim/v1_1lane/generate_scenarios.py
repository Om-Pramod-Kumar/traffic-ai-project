OUT = "sumo_sim/scenarios"

# approach -> [(route id, edges, share of that approach's traffic)]
ROUTES = {
    "N": [("n_s", "B2A1 A1B4", 0.70), ("n_w", "B2A1 A1B3", 0.15), ("n_e", "B2A1 A1B1", 0.15)],
    "S": [("s_n", "B4A1 A1B2", 0.70), ("s_e", "B4A1 A1B1", 0.15), ("s_w", "B4A1 A1B3", 0.15)],
    "E": [("e_w", "B1A1 A1B3", 0.70), ("e_n", "B1A1 A1B2", 0.15), ("e_s", "B1A1 A1B4", 0.15)],
    "W": [("w_e", "B3A1 A1B1", 0.70), ("w_s", "B3A1 A1B4", 0.15), ("w_n", "B3A1 A1B2", 0.15)],
}

# vehicles per hour entering from each approach
SCENARIOS = {
    "light":      {"N": 150, "S": 150, "E": 150, "W": 150},
    "heavy":      {"N": 600, "S": 600, "E": 600, "W": 600},
    "imbalanced": {"N": 600, "S": 600, "E": 150, "W": 150},
    "ambulance":  {"N": 300, "S": 300, "E": 300, "W": 300},
}

def write(name, rates, ambulance=False):
    L = ["<routes>",
         '    <vType id="car" accel="2.6" decel="4.5" sigma="0.5" length="5" maxSpeed="25"/>']
    if ambulance:
        L.append('    <vType id="ambulance" vClass="emergency" accel="3.0" decel="5.0" '
                 'sigma="0.5" length="6" maxSpeed="30" color="1,0,0"/>')
    for app, rs in ROUTES.items():
        for rid, edges, _ in rs:
            L.append(f'    <route id="{rid}" edges="{edges}"/>')
    for app, rs in ROUTES.items():
        L.append(f'    <routeDistribution id="from_{app}">')
        for rid, _, share in rs:
            L.append(f'        <route refId="{rid}" probability="{share}"/>')
        L.append('    </routeDistribution>')
    for app, vph in rates.items():
        L.append(f'    <flow id="flow_{app}" type="car" route="from_{app}" '
                 f'begin="0" end="300" vehsPerHour="{vph}"/>')
    if ambulance:
        L.append('    <vehicle id="ambulance_1" type="ambulance" route="w_e" depart="60"/>')
    L.append("</routes>")
    with open(f"{OUT}/scenario_{name}.rou.xml", "w") as f:
        f.write("\n".join(L) + "\n")

for name, rates in SCENARIOS.items():
    write(name, rates, ambulance=(name == "ambulance"))
    print("wrote", name)