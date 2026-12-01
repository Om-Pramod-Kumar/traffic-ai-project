import traci
from signal_utils import NS_EDGES, EW_EDGES

INCOMING = NS_EDGES + EW_EDGES
DETECT_RANGE = 300.0     # metres before the stop line

def find_request(movements, emergency_ids):
    """Closest emergency vehicle on an incoming arm -> (vehicle id, phase name) or None.
    movements: {(from_edge, to_edge): 's'|'l'|'r'} built from the network."""
    best = None
    for edge in INCOMING:
        length = traci.lane.getLength(edge + "_0")
        for v in traci.edge.getLastStepVehicleIDs(edge):
            if v not in emergency_ids:
                continue
            dist = length - traci.vehicle.getLanePosition(v)
            if dist > DETECT_RANGE:
                continue
            route, idx = traci.vehicle.getRoute(v), traci.vehicle.getRouteIndex(v)
            nxt = route[idx + 1] if idx + 1 < len(route) else None
            d = movements.get((edge, nxt), "s")
            axis = "NS" if edge in NS_EDGES else "EW"
            phase = f"{axis}_{'R' if d == 'r' else 'S'}"
            if best is None or dist < best[2]:
                best = (v, phase, dist)
    return None if best is None else (best[0], best[1])