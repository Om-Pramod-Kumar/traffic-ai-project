import os
import xml.etree.ElementTree as ET
import sumolib

FREE_LEFT = True            # left turns always allowed (yield to conflicts)
NS_EDGES = ["B2A1", "B4A1"]
EW_EDGES = ["B1A1", "B3A1"]

def _net_path(cfg_path):
    val = ET.parse(cfg_path).getroot().find("input/net-file").get("value")
    return os.path.normpath(os.path.join(os.path.dirname(cfg_path), val))

def build_phases(cfg_path, tls_id="A1"):
    net = sumolib.net.readNet(_net_path(cfg_path))
    links = []   # (signal index, approach edge, lane id, direction)
    for edge in net.getNode(tls_id).getIncoming():
        for lane in edge.getLanes():
            for c in lane.getOutgoing():
                i = c.getTLLinkIndex()
                if i >= 0:
                    links.append((i, edge.getID(), lane.getID(), c.getDirection().lower()))
    n = max(l[0] for l in links) + 1

    def base():
        s = ["r"] * n
        if FREE_LEFT:
            for i, _, _, d in links:
                if d == "l":
                    s[i] = "g"
        return s

    def make(edges, moves):
        green, yellow, lanes = base(), base(), set()
        for i, edge_id, lane_id, d in links:
            if edge_id in edges and d in moves and not (FREE_LEFT and d == "l"):
                green[i] = "G" if d in ("s", "l") else "g"
                yellow[i] = "y"
                lanes.add(lane_id)
        return {"green": "".join(green), "yellow": "".join(yellow), "lanes": sorted(lanes)}

    phases = {
        "NS_S": make(NS_EDGES, {"s", "l"}), "NS_R": make(NS_EDGES, {"r"}),
        "EW_S": make(EW_EDGES, {"s", "l"}), "EW_R": make(EW_EDGES, {"r"}),
    }
    return phases, "".join(base())

def build_movements(cfg_path, tls_id="A1"):
    net = sumolib.net.readNet(_net_path(cfg_path))
    m = {}
    for edge in net.getNode(tls_id).getIncoming():
        for lane in edge.getLanes():
            for c in lane.getOutgoing():
                m[(edge.getID(), c.getTo().getID())] = c.getDirection().lower()
    return m