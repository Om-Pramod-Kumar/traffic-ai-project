import sumolib
net = sumolib.net.readNet('sumo_sim/networks/intersection.net.xml')
tls = net.getTLS('A1')
links = tls.getLinks()
for idx in sorted(links.keys()):
    for fromLane, toLane, linkIdx in links[idx]:
        print(idx, fromLane.getEdge().getID(), '->', toLane.getEdge().getID())