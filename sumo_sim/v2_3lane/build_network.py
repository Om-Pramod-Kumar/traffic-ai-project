import os, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
NET_DIR = os.path.join(HERE, "networks")
os.makedirs(NET_DIR, exist_ok=True)

LANES, SPEED = 3, 13.89

LEFT_LANE, STRAIGHT_LANE, RIGHT_LANE = 0, 1, 2

ARM = 300
NODES = {"A1": (ARM, ARM, "traffic_light"),
         "B1": (2 * ARM, ARM, "priority"), "B2": (ARM, 2 * ARM, "priority"),
         "B3": (0, ARM, "priority"),       "B4": (ARM, 0, "priority")}
# approach arm -> (straight exit, left exit, right exit), from the driver's point of view
TURNS = {"B2": ("B4", "B1", "B3"), "B4": ("B2", "B3", "B1"),
         "B1": ("B3", "B4", "B2"), "B3": ("B1", "B2", "B4")}

nod = os.path.join(NET_DIR, "intersection.nod.xml")
edg = os.path.join(NET_DIR, "intersection.edg.xml")
con = os.path.join(NET_DIR, "intersection.con.xml")
net = os.path.join(NET_DIR, "intersection.net.xml")

with open(nod, "w") as f:
    f.write("<nodes>\n")
    for nid, (x, y, t) in NODES.items():
        f.write(f'    <node id="{nid}" x="{x}" y="{y}" type="{t}"/>\n')
    f.write("</nodes>\n")

with open(edg, "w") as f:
    f.write("<edges>\n")
    for arm in TURNS:
        f.write(f'    <edge id="{arm}A1" from="{arm}" to="A1" numLanes="{LANES}" speed="{SPEED}"/>\n')
        f.write(f'    <edge id="A1{arm}" from="A1" to="{arm}" numLanes="{LANES}" speed="{SPEED}"/>\n')
    f.write("</edges>\n")

with open(con, "w") as f:
    f.write("<connections>\n")
    for arm, (st, lf, rt) in TURNS.items():
        for dest, lane in ((st, STRAIGHT_LANE), (lf, LEFT_LANE), (rt, RIGHT_LANE)):
            f.write(f'    <connection from="{arm}A1" to="A1{dest}" fromLane="{lane}" toLane="{lane}"/>\n')
    f.write("</connections>\n")

subprocess.run(["netconvert", "--node-files", nod, "--edge-files", edg,
                "--connection-files", con, "--lefthand", "--no-turnarounds",
                "--output-file", net], check=True)
print("built", net)