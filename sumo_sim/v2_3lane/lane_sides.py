import sumolib
net = sumolib.net.readNet("sumo_sim/v2_3lane/networks/intersection.net.xml")
for lane in net.getEdge("B2A1").getLanes():      # north arm, vehicles heading south
    print(lane.getID(), "x =", round(lane.getShape()[0][0], 1))