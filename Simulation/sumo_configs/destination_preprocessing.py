from xml.etree import ElementTree as ET
from sumolib import net

netfile = "sumo_configs/osm.net.xml.gz"
destfile = "sumo_configs/destinations.add.xml"

# Get network bounds
n = net.readNet(netfile)
min_x, min_y, max_x, max_y = n.getBoundary()

tree = ET.parse(destfile)
root = tree.getroot()

valid_pois = []
for poi in root.findall('poi'):
    x, y = float(poi.get('x')), float(poi.get('y'))
    if min_x <= x <= max_x and min_y <= y <= max_y:
        valid_pois.append(poi)
    else:
        print(f"Removing out-of-map POI: {poi.get('id')} ({x}, {y})")
        root.remove(poi)

tree.write(destfile)
print("Cleaned destinations.add.xml ✅")
