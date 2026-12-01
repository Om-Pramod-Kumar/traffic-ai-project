import os, sys
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "emergency"))
import traci
from signal_utils import build_phases, build_movements
from preemption import find_request

TLS_ID = "A1"
INCOMING = ["B2A1", "B4A1", "B1A1", "B3A1"]
ORDER = ["NS_S", "NS_R", "EW_S", "EW_R"]
YELLOW_TIME, ALL_RED_TIME = 3, 2
PREEMPT_MIN_GREEN = 5    # current green must have run this long before we cut it
PREEMPT_HOLD = 5         # first green length for the ambulance (extended while it approaches)
PREEMPT_TAIL = 3         # keep green this long after it passes the stop line
PREEMPT_CAP = 40         # never hold one green longer than this for an ambulance

def arg(name, default, cast):
    for a in sys.argv[1:]:
        if a.startswith(f"--{name}="):
            return cast(a.split("=", 1)[1])
    return default

FIXED = {"S": arg("fs", 25, int), "R": arg("fr", 10, int)}
MIN_G = {"S": arg("mins", 10, int), "R": arg("minr", 5, int)}
MAX_G = {"S": arg("maxs", 45, int), "R": arg("maxr", 20, int)}
SEC_PER_VEH = arg("spv", 2.0, float)
SEED = arg("seed", None, int)
PREEMPT = "--preempt" in sys.argv

def run(mode, default_cfg="sumo_sim/v2_3lane/configs/scenario_heavy.sumocfg"):
    cfg = next((a for a in sys.argv[1:] if a.endswith(".sumocfg")), default_cfg)
    binary = "sumo" if "--nogui" in sys.argv else "sumo-gui"
    phases, all_red = build_phases(cfg, TLS_ID)
    movements = build_movements(cfg, TLS_ID) if PREEMPT else {}

    def demand(name):
        return max((traci.lane.getLastStepHaltingNumber(l)
                    for l in phases[name]["lanes"]), default=0)

    def green_time(name):
        kind = name[-1]
        if mode == "fixed":
            return FIXED[kind]
        d = MIN_G[kind] + SEC_PER_VEH * demand(name)
        return int(min(MAX_G[kind], max(MIN_G[kind], d)))

    def next_phase(i):
        for step in range(1, len(ORDER) + 1):
            j = (i + step) % len(ORDER)
            if mode == "adaptive" and ORDER[j].endswith("R") and demand(ORDER[j]) == 0:
                continue
            return j
        return (i + 1) % len(ORDER)

    def show(state):
        traci.trafficlight.setRedYellowGreenState(TLS_ID, state)

    cmd = [binary, "-c", cfg, "--no-step-log"]
    if SEED is not None:
        cmd += ["--seed", str(SEED)]
    traci.start(cmd)

    i, stage, preempted, cycles = 0, "G", False, 1
    show(phases[ORDER[i]]["green"])
    elapsed, duration = 0, green_time(ORDER[i])
    stopped = departed = teleports = collisions = 0
    emergency_ids, amb_start, amb_trips = set(), {}, []

    while traci.simulation.getMinExpectedNumber() > 0:
        traci.simulationStep()
        elapsed += 1
        t = traci.simulation.getTime()
        stopped += sum(traci.edge.getLastStepHaltingNumber(e) for e in INCOMING)
        departed += traci.simulation.getDepartedNumber()
        teleports += traci.simulation.getStartingTeleportNumber()
        collisions += traci.simulation.getCollidingVehiclesNumber()
        for v in traci.simulation.getDepartedIDList():
            if traci.vehicle.getVehicleClass(v) == "emergency":
                emergency_ids.add(v)
                amb_start[v] = t
        for v in traci.simulation.getArrivedIDList():
            if v in amb_start:
                amb_trips.append(t - amb_start.pop(v))

        req = find_request(movements, emergency_ids) if PREEMPT else None

        if stage == "G":
            end_now = False
            if req and req[1] == ORDER[i]:
                if elapsed >= duration and elapsed < PREEMPT_CAP:
                    duration = elapsed + 1                    # hold green for the ambulance
            elif req and elapsed >= PREEMPT_MIN_GREEN:
                end_now = True                                # switch for the ambulance
            elif preempted and not req:
                duration = min(duration, elapsed + PREEMPT_TAIL)   # it has passed: wrap up
            if end_now or elapsed >= duration:
                stage, elapsed, duration = "Y", 0, YELLOW_TIME
                show(phases[ORDER[i]]["yellow"])
        elif stage == "Y":
            if elapsed >= duration:
                stage, elapsed, duration = "R", 0, ALL_RED_TIME
                show(all_red)
        else:
            if elapsed >= duration:
                if req:
                    i, preempted, duration = ORDER.index(req[1]), True, PREEMPT_HOLD
                else:
                    i = next_phase(i)
                    preempted, duration = False, green_time(ORDER[i])
                cycles += ORDER[i] == "NS_S"
                stage, elapsed = "G", 0
                show(phases[ORDER[i]]["green"])

    t_end = traci.simulation.getTime()
    traci.close()
    amb = f"{sum(amb_trips) / len(amb_trips):.1f}" if amb_trips else "-"
    label = mode.upper() + ("+PREEMPT" if PREEMPT else "")
    print(f"{label} {cfg}: avg stopped time per vehicle = {stopped / max(departed, 1):.2f} s, "
          f"teleports={teleports}, collisions={collisions}, "
          f"cycle={t_end / max(cycles, 1):.0f}s, amb={amb}", flush=True)