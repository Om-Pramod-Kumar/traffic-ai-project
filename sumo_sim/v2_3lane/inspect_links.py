import sumolib
net = sumolib.net.readNet("sumo_sim/v2_3lane/networks/intersection.net.xml")
rows = []
for e in net.getNode("A1").getIncoming():
    for lane in e.getLanes():
        for c in lane.getOutgoing():
            rows.append((c.getTLLinkIndex(), lane.getID(), c.getToLane().getID(), c.getDirection()))
for r in sorted(rows):
    print(*r)