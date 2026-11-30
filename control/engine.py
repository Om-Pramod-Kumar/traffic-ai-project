import sys
import traci
from signal_utils import build_phases

TLS_ID = "A1"
INCOMING = ["B2A1", "B4A1", "B1A1", "B3A1"]
ORDER = ["NS_S", "NS_R", "EW_S", "EW_R"]
YELLOW_TIME, ALL_RED_TIME = 3, 2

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

def run(mode, default_cfg="sumo_sim/v2_3lane/configs/scenario_heavy.sumocfg"):
    cfg = next((a for a in sys.argv[1:] if a.endswith(".sumocfg")), default_cfg)
    binary = "sumo" if "--nogui" in sys.argv else "sumo-gui"
    phases, all_red = build_phases(cfg, TLS_ID)
    cycles = [0]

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

    def schedule():
        i = 0
        while True:
            name = ORDER[i]
            if name == "NS_S":
                cycles[0] += 1
            yield phases[name]["green"], green_time(name)
            yield phases[name]["yellow"], YELLOW_TIME
            yield all_red, ALL_RED_TIME
            i = next_phase(i)

    cmd = [binary, "-c", cfg, "--no-step-log"]
    if SEED is not None:
        cmd += ["--seed", str(SEED)]
    traci.start(cmd)
    sched = schedule()
    state, duration = next(sched)
    traci.trafficlight.setRedYellowGreenState(TLS_ID, state)
    elapsed = 0
    stopped = departed = teleports = collisions = 0

    while traci.simulation.getMinExpectedNumber() > 0:
        traci.simulationStep()
        elapsed += 1
        stopped += sum(traci.edge.getLastStepHaltingNumber(e) for e in INCOMING)
        departed += traci.simulation.getDepartedNumber()
        teleports += traci.simulation.getStartingTeleportNumber()
        collisions += traci.simulation.getCollidingVehiclesNumber()
        if elapsed >= duration:
            state, duration = next(sched)
            traci.trafficlight.setRedYellowGreenState(TLS_ID, state)
            elapsed = 0

    t_end = traci.simulation.getTime()
    traci.close()
    print(f"{mode.upper()} {cfg}: avg stopped time per vehicle = "
          f"{stopped / max(departed, 1):.2f} s, teleports={teleports}, "
          f"collisions={collisions}, cycle={t_end / max(cycles[0], 1):.0f}s", flush=True)