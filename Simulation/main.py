import math
import random
import time
import json
from typing import Dict, List, Tuple, Optional, Set

try:
    import traci
    from sumolib import net
    SUMO_AVAILABLE = True
except Exception:
    SUMO_AVAILABLE = False

SIM_STEP = 1
SIM_DURATION = None  

AVAILABLE_5G_ROADS: List[str] = []
INFRA_5G_ROAD_IDS: List[str] = []  

COMM_RANGE = 600.0
RANDOM_SEED = 0

NUM_VEHICLES = 3
FOLLOW_AGENT_ID = "vehB"

STATUS_PRINT_INTERVAL = 50
BATTERY_DRAIN_PER_STATUS = 0.1

LOG_FILE = "sumo_v2v_v2i_log.json"

SUMO_BINARY = "sumo-gui"
SUMO_CFG = r"c:\\Users\\mejdc\\Desktop\\ARCAS\\sumo_configs\\sumo_config.sumocfg"
SUMO_NET = r"c:\\Users\\mejdc\\Desktop\\ARCAS\\sumo_configs\\osm.net.xml.gz"
SUMO_GUI_SETTINGS = r"c:\\Users\\mejdc\\Desktop\\ARCAS\\sumo_configs\\abcabc.xml"

WAREHOUSE_EDGE_ID = "35282667"

GENERATE_RANDOM_PACKAGES = True
PACKAGES_START_FILE = "packages_tasks.json"

NUM_TASKS = 10
TASK_DEADLINE_DELAY_RANGE = (1800, 2200)  

WAREHOUSE_BOX_HALF = 12.0
TASK_CIRCLE_RADIUS = 8.0
TASK_CIRCLE_SIDES = 18
TASK_CIRCLE_COLOR = (255, 140, 0, 220)
FOLLOW_ROUTE_COLOR = (0, 0, 255, 255)
OTHER_ROUTE_LAYER = 40
FOLLOW_ROUTE_LAYER = 99
ROUTE_MARKER_SQUARE_SIZE = 3.0

INFRA_STATIONS: List[Dict] = []

def choose_most_central_road(netobj):
    """
    Pick the SUMO road (edge) whose midpoint is closest to the map's geometric center.
    Ignores internal edges (e.g., ":123_0").
    """
    xmin, ymin, xmax, ymax = netobj.getBoundary()
    cx = (xmin + xmax) / 2.0
    cy = (ymin + ymax) / 2.0

    best_edge = None
    best_dist = float("inf")

    for edge in netobj.getEdges():
        if edge.isSpecial():  

            continue

        shape = edge.getShape()
        if not shape:
            continue

        (x1, y1) = shape[0]
        (x2, y2) = shape[-1]
        mx = (x1 + x2) / 2.0
        my = (y1 + y2) / 2.0

        dist = math.sqrt((mx - cx)**2 + (my - cy)**2)

        if dist < best_dist:
            best_dist = dist
            best_edge = edge

    if best_edge is None:
        raise RuntimeError("No suitable central road found.")

    print(f"[AUTO-ROAD] Most central road selected: {best_edge.getID()} (distance={best_dist:.1f})")
    return best_edge.getID()

def generate_5g_along_road(
    netobj,
    road_id: str,
    spacing: float = 80.0,
    range_m: float = 300.0,
    sid_start: int = 1
) -> int:
    """
    Scatter MANY 5G posts along the full geometry of a specified SUMO road.
    Appends to INFRA_STATIONS and returns next available station id number.
    """
    global INFRA_STATIONS
    try:
        edge = netobj.getEdge(road_id)
    except Exception:
        return sid_start

    shape = edge.getShape()
    if not shape or len(shape) < 2:
        print(f"[5G-ROAD] Road '{road_id}' has no valid geometry.")
        return sid_start

    print(f"[5G-ROAD] Scattering posts along road: {road_id}")

    distances = [0.0]
    for i in range(1, len(shape)):
        x1, y1 = shape[i - 1]
        x2, y2 = shape[i]
        d = math.sqrt((x2 - x1) ** 2 + (y2 - y1) ** 2)
        distances.append(distances[-1] + d)

    total_len = distances[-1]
    if total_len < 1:
        print("[5G-ROAD] Road is too short.")
        return sid_start

    sid = sid_start
    pos = 0.0
    while pos <= total_len:
        for i in range(1, len(shape)):
            if distances[i] >= pos:
                denom = (distances[i] - distances[i - 1])
                t = 0.0 if denom == 0 else (pos - distances[i - 1]) / denom
                x1, y1 = shape[i - 1]
                x2, y2 = shape[i]
                x = x1 + t * (x2 - x1)
                y = y1 + t * (y2 - y1)

                INFRA_STATIONS.append({
                    "id": f"5G_{sid}",
                    "x": float(x),
                    "y": float(y),
                    "range": float(range_m),
                    "road": road_id,
                })
                sid += 1
                break
        pos += spacing

    print(f"[5G-ROAD] Created {sid - sid_start} posts along '{road_id}'.")
    return sid

def generate_5g_for_multiple_roads(
    netobj,
    road_ids: List[str],
    spacing: float = 80.0,
    range_m: float = 300.0
):
    """
    Clears INFRA_STATIONS and populates 5G posts along each road in road_ids.
    """
    global INFRA_STATIONS
    INFRA_STATIONS = []
    sid = 1
    for rid in road_ids:
        sid = generate_5g_along_road(netobj, rid, spacing=spacing, range_m=range_m, sid_start=sid)
    print(f"[5G-MULTI] Total 5G posts created: {len(INFRA_STATIONS)} across {len(road_ids)} roads.")

INFRA_STATION_POLYGONS: Dict[str, str] = {}  

INFRA_STATION_POIS: Dict[str, str] = {}      

STALL_SPEED_THRESHOLD = 0.2
STALL_TICKS_THRESHOLD = 20
WAREHOUSE_PARK_POS = 5.0

SUMO_NET_OBJ = None
TRACI_RUNNING: bool = False
SUMO_EDGE_IDS: List[str] = []
EDGE_ADJ: Dict[str, List[str]] = {}
VALID_DELIVERY_EDGES: List[str] = []

ACTIVE_ROUTE_EDGES: Dict[str, List[str]] = {}
ACTIVE_ROUTE_TASK_ID: Dict[str, Optional[str]] = {}
SUMO_AGENT_VEH_MAP: Dict[str, str] = {}
VEHICLE_LAST_MOVE_TICK: Dict[str, int] = {}
VEHICLE_LABEL_CREATED: Set[str] = set()

ACTIVE_ROUTE_POLY: Dict[str, str] = {}
ACTIVE_EDGE_POLYGONS: Dict[str, List[str]] = {}
WAREHOUSE_POLY_ID = "warehouse_outline_poly"
WAREHOUSE_POI_ID = "WAREHOUSE"
TASK_TARGET_SIG: Dict[str, Tuple[str, ...]] = {}
TASK_TARGET_IDS: Dict[str, List[str]] = {}

VEHICLE_COLORS: List[Tuple[int, int, int, int]] = [
    (0, 0, 255, 255),       

    (255, 0, 0, 255),       

    (0, 255, 0, 255),       

    (180, 0, 255, 255),     

    (255, 200, 0, 255),     

    (0, 230, 230, 255),     

]

LOG_EVENTS: List[Dict] = []

TASK_DEADLINES: Dict[str, int] = {}
TASK_ASSIGN_TIME: Dict[str, int] = {}
TASK_DONE_TIME: Dict[str, int] = {}
TASK_HISTORY: Dict[str, List[Dict]] = {}

AGENTS: Dict[str, "VehicleAgent"] = {}

VEHICLE_RESPAWN_COOLDOWN: Dict[str, int] = {}

def ensure_str(v, default=""):
    try:
        s = str(v)
        return s if s else default
    except Exception:
        return default

def ensure_float(v, default=0.0):
    try:
        return float(v)
    except Exception:
        return float(default)

def log_event(t, etype: str, payload: Dict):
    ev = {"type": etype, "time": float(t), "data": payload}
    LOG_EVENTS.append(ev)

def path_length(edges: List[str]) -> float:
    L = 0.0
    if not (edges and SUMO_NET_OBJ):
        return L
    for e in edges:
        try:
            L += float(SUMO_NET_OBJ.getEdge(e).getLength())
        except Exception:
            pass
    return L

def find_route_edges_between(netobj, from_edge_id: str, to_edge_id: str) -> Optional[List[str]]:
    try:
        src = netobj.getEdge(from_edge_id)
        dst = netobj.getEdge(to_edge_id)
        p, _ = netobj.getShortestPath(src, dst)
        if p:
            return [e.getID() for e in p]
        return None
    except Exception:
        return None

def sanitize_edge_id(edge_id: Optional[str]) -> Optional[str]:
    global WAREHOUSE_EDGE_ID, SUMO_EDGE_IDS
    if edge_id is None:
        edge_id = ""
    edge_id = ensure_str(edge_id, "")
    if not SUMO_EDGE_IDS:
        return edge_id if edge_id else None
    if edge_id in SUMO_EDGE_IDS:
        return edge_id
    if WAREHOUSE_EDGE_ID in SUMO_EDGE_IDS:
        return WAREHOUSE_EDGE_ID
    return random.choice(SUMO_EDGE_IDS)

def circle_points(cx: float, cy: float, r: float, sides: int) -> List[Tuple[float, float]]:
    pts = []
    for k in range(sides):
        a = 2 * math.pi * k / sides
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts

def layer_for_agent(agent_id: str) -> int:
    return FOLLOW_ROUTE_LAYER if agent_id == FOLLOW_AGENT_ID else OTHER_ROUTE_LAYER

def color_for_agent(agent_id: str) -> Tuple[int, int, int, int]:
    ids = ["vehA", "vehB", "vehC", "vehD", "vehE", "vehF"]
    try:
        idx = ids.index(agent_id)
    except ValueError:
        idx = 0
    return VEHICLE_COLORS[idx % len(VEHICLE_COLORS)]

def ensure_warehouse_highlight():
    """Draw outline square + POI label once; update position to keep on top."""
    if not (SUMO_AVAILABLE and TRACI_RUNNING and SUMO_NET_OBJ):
        return
    try:
        shp = SUMO_NET_OBJ.getEdge(WAREHOUSE_EDGE_ID).getShape()
        if not shp:
            return
        x, y = shp[0]
    except Exception:
        return

    try:
        rect = [
            (x - WAREHOUSE_BOX_HALF, y - WAREHOUSE_BOX_HALF),
            (x + WAREHOUSE_BOX_HALF, y - WAREHOUSE_BOX_HALF),
            (x + WAREHOUSE_BOX_HALF, y + WAREHOUSE_BOX_HALF),
            (x - WAREHOUSE_BOX_HALF, y + WAREHOUSE_BOX_HALF),
        ]
        try:
            traci.polygon.remove(WAREHOUSE_POLY_ID)
        except Exception:
            pass
        traci.polygon.add(
            polygonID=WAREHOUSE_POLY_ID,
            shape=rect,
            color=(0, 0, 255, 200),
            fill=False,
            layer=80
        )
    except Exception:
        pass

    try:
        if WAREHOUSE_POI_ID not in traci.poi.getIDList():
            traci.poi.add(
                poiID=WAREHOUSE_POI_ID,
                x=x,
                y=y,
                color=(255, 255, 255, 255),
                layer=81,
                imgFile="WAREHOUSE"
            )
            try:
                traci.poi.setParameter(WAREHOUSE_POI_ID, "name", "WAREHOUSE")
            except Exception:
                pass
        else:
            traci.poi.setPosition(WAREHOUSE_POI_ID, x, y)
    except Exception:
        pass

def ensure_infrastructure_stations():
    """Draw 5G base stations with communication range circles, color-coded by road."""
    global INFRA_STATION_POLYGONS, INFRA_STATION_POIS
    if not (SUMO_AVAILABLE and TRACI_RUNNING):
        return

    road_color_map: Dict[str, Tuple[int, int, int, int]] = {}
    palette = [
        (0, 255, 255, 80),
        (255, 0, 255, 80),
        (255, 255, 0, 80),
        (0, 255, 0, 80),
        (255, 128, 0, 80),
        (128, 0, 255, 80),
    ]

    def color_for_road(road_id: str) -> Tuple[int, int, int, int]:
        if road_id not in road_color_map:
            idx = len(road_color_map) % len(palette)
            road_color_map[road_id] = palette[idx]
        return road_color_map[road_id]

    for station in INFRA_STATIONS:
        sid = station["id"]
        x, y = station["x"], station["y"]
        radius = station["range"]
        road_id = station.get("road", "unknown")

        circle_poly = circle_points(x, y, radius, 32)
        poly_id = f"infra_circle_{sid}"

        try:
            if poly_id in INFRA_STATION_POLYGONS:
                try:
                    traci.polygon.remove(INFRA_STATION_POLYGONS[poly_id])
                except Exception:
                    pass
            traci.polygon.add(
                polygonID=poly_id,
                shape=circle_poly,
                color=color_for_road(road_id),
                fill=True,
                layer=75
            )
            INFRA_STATION_POLYGONS[poly_id] = poly_id
        except Exception as e:
            return

        poi_id = f"infra_poi_{sid}"
        try:
            if poi_id not in traci.poi.getIDList():
                traci.poi.add(
                    poiID=poi_id,
                    x=x,
                    y=y,
                    color=(0, 255, 255, 255),
                    layer=76,
                    imgFile="5G"
                )
                try:
                    traci.poi.setParameter(poi_id, "name", f"{sid} ({road_id})")
                except Exception:
                    pass
                INFRA_STATION_POIS[sid] = poi_id
            else:
                traci.poi.setPosition(poi_id, x, y)
        except Exception as e:
            return

def get_vehicle_position(agent_id: str) -> Optional[Tuple[float, float]]:
    if not (SUMO_AVAILABLE and TRACI_RUNNING):
        return None
    veh_id = SUMO_AGENT_VEH_MAP.get(agent_id)
    if not veh_id:
        return None
    try:
        x, y = traci.vehicle.getPosition(veh_id)
        return (x, y)
    except Exception:
        return None

def find_nearest_5g_station(agent_id: str) -> Optional[Dict]:
    pos = get_vehicle_position(agent_id)
    if pos is None:
        return None
    vx, vy = pos
    closest_station = None
    closest_dist = float("inf")
    for station in INFRA_STATIONS:
        sx, sy = station["x"], station["y"]
        r = station["range"]
        dist = math.sqrt((vx - sx) ** 2 + (vy - sy) ** 2)
        if dist <= r and dist < closest_dist:
            closest_dist = dist
            closest_station = station
    return closest_station

def draw_polyline(agent_id: str, task_id: str, edges: List[str], color: Tuple[int, int, int, int], layer: int):
    if not (SUMO_AVAILABLE and TRACI_RUNNING and SUMO_NET_OBJ):
        return

    route_shape = []
    for e in edges:
        try:
            edge_obj = SUMO_NET_OBJ.getEdge(e)
            if edge_obj:
                route_shape.extend(edge_obj.getShape())
        except Exception:
            pass
    if not route_shape:
        return

    old_poly = ACTIVE_ROUTE_POLY.pop(agent_id, None)
    if old_poly:
        try:
            traci.polygon.remove(old_poly)
        except Exception:
            pass

    pid = f"route_poly_{agent_id}_{task_id}"
    try:
        traci.polygon.add(
            polygonID=pid,
            shape=route_shape,
            color=color,
            fill=False,
            layer=layer
        )
        ACTIVE_ROUTE_POLY[agent_id] = pid
    except Exception as e:
        return

def draw_route_edge_markers(agent_id: str, task_id: str, edges: List[str]):
    if not (SUMO_AVAILABLE and TRACI_RUNNING and SUMO_NET_OBJ):
        return

    for pid in ACTIVE_EDGE_POLYGONS.get(agent_id, []):
        try:
            traci.polygon.remove(pid)
        except Exception:
            pass
    ACTIVE_EDGE_POLYGONS[agent_id] = []

    s = ROUTE_MARKER_SQUARE_SIZE
    for idx, e in enumerate(edges):
        try:
            edge_obj = SUMO_NET_OBJ.getEdge(e)
            if not edge_obj:
                continue
            shp = edge_obj.getShape()
            if not shp:
                continue
            x, y = shp[0]
            marker = [
                (x - s, y - s),
                (x + s, y - s),
                (x + s, y + s),
                (x - s, y + s),
            ]
            pid = f"edge_marker_{agent_id}_{task_id}_{idx}"
            marker_color = color_for_agent(agent_id)
            traci.polygon.add(
                polygonID=pid,
                shape=marker,
                color=marker_color,
                fill=True,
                layer=layer_for_agent(agent_id) + 1
            )
            ACTIVE_EDGE_POLYGONS[agent_id].append(pid)
        except Exception as e:
            continue

def clear_route_visualization(agent_id: str):
    old_poly = ACTIVE_ROUTE_POLY.pop(agent_id, None)
    if old_poly:
        try:
            traci.polygon.remove(old_poly)
        except Exception:
            pass
    for marker_id in ACTIVE_EDGE_POLYGONS.get(agent_id, []):
        try:
            traci.polygon.remove(marker_id)
        except Exception:
            pass
    ACTIVE_EDGE_POLYGONS[agent_id] = []

def update_task_target_circles(agents: Dict[str, "VehicleAgent"]):
    if not (SUMO_AVAILABLE and TRACI_RUNNING and SUMO_NET_OBJ):
        return
    for aid, ag in agents.items():
        dels = tuple(sorted(de for (_, de) in ag.assigned_tasks))
        if TASK_TARGET_SIG.get(aid) == dels:
            continue

        for pid in TASK_TARGET_IDS.get(aid, []):
            try:
                traci.polygon.remove(pid)
            except Exception:
                pass
        TASK_TARGET_IDS[aid] = []
        TASK_TARGET_SIG[aid] = dels

        for idx, de in enumerate(dels):
            try:
                shp = SUMO_NET_OBJ.getEdge(de).getShape()
                if not shp:
                    continue
                if len(shp) >= 2:
                    (x1, y1), (x2, y2) = shp[0], shp[-1]
                    x = 0.5 * (x1 + x2)
                    y = 0.5 * (y1 + y2)
                else:
                    x, y = shp[0]
                poly = circle_points(x, y, TASK_CIRCLE_RADIUS, TASK_CIRCLE_SIDES)
                pid = f"task_circle_{aid}_{idx}"
                traci.polygon.add(
                    polygonID=pid,
                    shape=poly,
                    color=TASK_CIRCLE_COLOR,
                    fill=True,
                    layer=85
                )
                TASK_TARGET_IDS[aid].append(pid)
            except Exception:
                continue

def list_all_drivable_roads(netobj):
    """
    Returns a clean list of all normal (non-internal) drivable SUMO edges.
    """
    roads = []
    for e in netobj.getEdges():
        if not e.isSpecial() and not e.getID().startswith(":"):
            roads.append(e.getID())
    return roads

def update_vehicle_labels():
    if not (SUMO_AVAILABLE and TRACI_RUNNING):
        return
    for aid, vid in SUMO_AGENT_VEH_MAP.items():
        try:
            x, y = traci.vehicle.getPosition(vid)
        except Exception:
            continue
        poi_id = f"veh_label_{aid}"
        if poi_id in VEHICLE_LABEL_CREATED:
            try:
                traci.poi.setPosition(poi_id, x, y)
            except Exception:
                VEHICLE_LABEL_CREATED.discard(poi_id)
        else:
            try:
                traci.poi.add(
                    poiID=poi_id,
                    x=x,
                    y=y,
                    color=(255, 255, 255, 255),
                    layer=90,
                    imgFile="VEH"
                )
                try:
                    traci.poi.setParameter(poi_id, "name", aid)
                except Exception:
                    pass
                VEHICLE_LABEL_CREATED.add(poi_id)
            except Exception:
                pass

def build_edge_adjacency(netobj) -> Dict[str, List[str]]:
    adj: Dict[str, List[str]] = {}
    for e in netobj.getEdges():
        eid = e.getID()
        neigh = []
        try:
            to_node = e.getToNode()
            if to_node:
                for nxt in to_node.getOutgoing():
                    neigh.append(nxt.getID())
        except Exception:
            pass
        adj[eid] = neigh
    return adj

def build_valid_delivery_edges(netobj) -> List[str]:
    val = []
    for eid in SUMO_EDGE_IDS:
        if eid == WAREHOUSE_EDGE_ID:
            continue
        p1 = find_route_edges_between(netobj, WAREHOUSE_EDGE_ID, eid)
        p2 = find_route_edges_between(netobj, eid, WAREHOUSE_EDGE_ID)
        if p1 and p2:
            val.append(eid)
    return val

def start_sumo(step_length="1", delay="50"):
    global SUMO_NET_OBJ, TRACI_RUNNING, SUMO_EDGE_IDS, EDGE_ADJ, VALID_DELIVERY_EDGES, WAREHOUSE_EDGE_ID
    global AVAILABLE_5G_ROADS, INFRA_5G_ROAD_IDS

    if not SUMO_AVAILABLE:
        print("[START] SUMO not available.")
        return None

    cmd = [
        SUMO_BINARY,
        "-c",
        SUMO_CFG,
        "--gui-settings-file",
        SUMO_GUI_SETTINGS,
        "--step-length",
        str(step_length),
        "--delay",
        str(delay),
        "--no-warnings",
    ]
    traci.start(cmd)
    TRACI_RUNNING = True
    SUMO_NET_OBJ = net.readNet(SUMO_NET)

    SUMO_EDGE_IDS[:] = [e.getID() for e in SUMO_NET_OBJ.getEdges()]
    print(f"[START] SUMO loaded, edges={len(SUMO_EDGE_IDS)}")

    AVAILABLE_5G_ROADS = list_all_drivable_roads(SUMO_NET_OBJ)
    if len(AVAILABLE_5G_ROADS) >= 5:
        INFRA_5G_ROAD_IDS = random.sample(AVAILABLE_5G_ROADS, 10)
    else:
        INFRA_5G_ROAD_IDS = AVAILABLE_5G_ROADS[:]

    print(f"[5G-ROADS] Selected {len(INFRA_5G_ROAD_IDS)} roads for 5G posts:")
    for rid in INFRA_5G_ROAD_IDS:
        print(f"   - {rid}")

    generate_5g_for_multiple_roads(
        SUMO_NET_OBJ,
        road_ids=random.sample(AVAILABLE_5G_ROADS[30:], 20),
        spacing=80.0,
        range_m=60.0  

    )

    if WAREHOUSE_EDGE_ID not in SUMO_EDGE_IDS and SUMO_EDGE_IDS:
        wx, wy = 200.0, 0.0
        closest_edge = None
        closest_dist = float("inf")
        for e in SUMO_NET_OBJ.getEdges():
            shp = e.getShape()
            if not shp:
                continue
            ex, ey = shp[0]
            d = (ex - wx) ** 2 + (ey - wy) ** 2
            if d < closest_dist:
                closest_dist = d
                closest_edge = e.getID()
        if closest_edge is not None:
            WAREHOUSE_EDGE_ID = closest_edge
        print(f"[INIT] Auto-selected warehouse edge: {WAREHOUSE_EDGE_ID}")

    EDGE_ADJ_dict = build_edge_adjacency(SUMO_NET_OBJ)
    globals()["EDGE_ADJ"] = EDGE_ADJ_dict

    VALID_DELIVERY_EDGES[:] = build_valid_delivery_edges(SUMO_NET_OBJ)
    ensure_warehouse_highlight()
    ensure_infrastructure_stations()
    return SUMO_NET_OBJ

def clear_stops(veh):
    try:
        n = traci.vehicle.getStopNumber(veh)
        for _ in range(n):
            traci.vehicle.removeStop(veh, 0)
    except Exception:
        pass

def park_vehicle_at_warehouse(agent_id: str):
    """Park vehicle at warehouse using XY coordinates (avoids lane ID issues)."""
    if not (SUMO_AVAILABLE and TRACI_RUNNING and SUMO_NET_OBJ):
        return
    veh = SUMO_AGENT_VEH_MAP.get(agent_id)
    if not veh:
        return
    try:
        edge = SUMO_NET_OBJ.getEdge(WAREHOUSE_EDGE_ID)
        shp = edge.getShape()
        if not shp:
            return
        x, y = shp[0]

        traci.vehicle.setRoute(veh, [WAREHOUSE_EDGE_ID])
        traci.vehicle.moveToXY(veh, WAREHOUSE_EDGE_ID, 0, x, y, angle=0.0, keepRoute=1)
        traci.vehicle.setSpeed(veh, 0.0)
        clear_stops(veh)
    except Exception as e:
        return

def unpark_if_stopped(agent_id: str):
    if not (SUMO_AVAILABLE and TRACI_RUNNING):
        return
    veh = SUMO_AGENT_VEH_MAP.get(agent_id)
    if not veh:
        return
    try:
        clear_stops(veh)
        traci.vehicle.resume(veh)
        traci.vehicle.setSpeed(veh, -1)  

    except Exception as e:
        return

def initialize_sumo_vehicles_for_agents(agents: Dict[str, "VehicleAgent"]):
    if not (SUMO_AVAILABLE and TRACI_RUNNING):
        return
    if not SUMO_EDGE_IDS:
        return

    init_route_id = "init_wh"
    try:
        traci.route.add(routeID=init_route_id, edges=[WAREHOUSE_EDGE_ID])
    except Exception:
        pass

    ids = list(agents.keys())[:NUM_VEHICLES]
    for i, aid in enumerate(ids):
        veh = f"veh_{aid}"
        try:
            depart_time = traci.simulation.getTime() + 0.1 * (i + 1)
            traci.vehicle.add(
                vehID=veh,
                routeID=init_route_id,
                typeID="car",
                depart=depart_time,
                departSpeed=0.0,
            )
            try:
                traci.vehicle.setColor(veh, color_for_agent(aid))
            except Exception:
                pass
            SUMO_AGENT_VEH_MAP[aid] = veh
            VEHICLE_RESPAWN_COOLDOWN[aid] = 0
        except Exception as e:
            return

    for aid in ids:
        park_vehicle_at_warehouse(aid)

def apply_route_to_sumo_vehicle(agent_id: str, edges: List[str]):
    if not (SUMO_AVAILABLE and TRACI_RUNNING):
        return
    if not edges:
        return
    veh_id = SUMO_AGENT_VEH_MAP.get(agent_id)
    if not veh_id:
        return

    try:
        traci.vehicle.setRoute(veh_id, edges)
        traci.vehicle.setSpeed(veh_id, -1)
    except Exception as e:
        try:
            first = edges[0]
            shp = SUMO_NET_OBJ.getEdge(first).getShape()
            if shp:
                x, y = shp[0]
                traci.vehicle.moveToXY(veh_id, first, 0, x, y, angle=0.0, keepRoute=1)
                traci.vehicle.setRoute(veh_id, edges)
                traci.vehicle.setSpeed(veh_id, -1)
        except Exception as ee:
            return

class CommunicationSimulator:
    """Vehicles only send status (road conditions + availability), over V2I or V2V."""

    def __init__(self, agents: Dict[str, "VehicleAgent"], warehouse: "Warehouse"):
        self.agents = agents
        self.warehouse = warehouse

    def send_status_update(self, sender_id: str, payload: Dict, sim_time: int):
        station = find_nearest_5g_station(sender_id)
        if station:
            link_type = "V2I (5G infrastructure)"
        else:
            link_type = "V2V (LoRa)"

        event_data = {
            "sender": sender_id,
            "link_type": link_type,
            "payload": payload,
        }
        log_event(sim_time, "status_message", event_data)
        print(f"[STATUS MSG t={sim_time}] {sender_id} via {link_type} -> {payload}")

class VehicleAgent:
    def __init__(self, vid: str, xy: Tuple[float, float], capacity: float = 10.0, battery: float = 100.0):
        self.id = vid
        self.pos = {"x": float(xy[0]), "y": float(xy[1])}
        self.capacity = float(capacity)
        self.battery = float(battery)
        self.load = 0.0

        self.assigned_tasks: List[Tuple[str, str]] = []
        self.completed_tasks: int = 0

    def position(self) -> Dict[str, float]:
        return dict(self.pos)

    def process(self, now: int, comm: "CommunicationSimulator"):

        if now % STATUS_PRINT_INTERVAL != 0:
            return

        veh_id = SUMO_AGENT_VEH_MAP.get(self.id)
        speed = 0.0
        if SUMO_AVAILABLE and TRACI_RUNNING and veh_id:
            try:
                speed = traci.vehicle.getSpeed(veh_id)
            except Exception:
                pass

        available = (len(self.assigned_tasks) == 0)

        self.battery = max(0.0, self.battery - BATTERY_DRAIN_PER_STATUS)
        payload = {
            "ID": self.id,
            "speed": round(speed, 1),
            "available": available,
        }
        comm.send_status_update(self.id, payload, now)

    def print_status(self, now: int):
        if not (SUMO_AVAILABLE and TRACI_RUNNING):
            return
        veh_id = SUMO_AGENT_VEH_MAP.get(self.id)
        if not veh_id:
            return

class Warehouse:
    def __init__(self, position: Dict[str, float], packages_by_tick: Dict[int, List[Dict]]):
        self.pos = {"x": float(position["x"]), "y": float(position["y"])}
        self.packages = dict(packages_by_tick)

    def position(self) -> Dict[str, float]:
        return dict(self.pos)

    def tick_and_assign(self, now: int):
        """
        Vehicles only get tasks when they are available (no tasks).
        No bidding: tasks are assigned when they appear to any free vehicle.
        """
        if now not in self.packages:
            return

        pkgs = self.packages[now]
        for pkg in pkgs:
            tid = ensure_str(pkg.get("task_id"), f"TASK_{now}")
            weight = ensure_float(pkg.get("weight", 0.0), 0.0)
            delivery = pkg.get("delivery")

            if isinstance(delivery, str):
                delivery_edge = delivery
            else:
                delivery_edge = random.choice(VALID_DELIVERY_EDGES) if VALID_DELIVERY_EDGES else delivery
            delivery_edge = sanitize_edge_id(delivery_edge)

            due_by_raw = pkg.get("due_by", None)
            due_by = None
            if due_by_raw is not None:
                try:
                    due_by = int(due_by_raw)
                except Exception:
                    due_by = None
            if due_by is not None:
                TASK_DEADLINES[tid] = due_by

            free_agents = [ag for ag in AGENTS.values() if len(ag.assigned_tasks) == 0]
            if not free_agents:
                continue

            chosen = free_agents[0]
            chosen.assigned_tasks.append((tid, delivery_edge))
            TASK_ASSIGN_TIME[tid] = now

            print(f"[TASK ASSIGN t={now}] {tid} -> {chosen.id}")

            simulate_route_existing_vehicle(chosen.id, tid, WAREHOUSE_EDGE_ID, delivery_edge)

def build_simple_route(agent_id: str, from_edge: str, delivery_edge: str) -> List[str]:
    if SUMO_NET_OBJ is None:
        return []
    from_edge = sanitize_edge_id(from_edge) or WAREHOUSE_EDGE_ID
    delivery_edge = sanitize_edge_id(delivery_edge) or WAREHOUSE_EDGE_ID

    route1 = find_route_edges_between(SUMO_NET_OBJ, from_edge, delivery_edge) or []
    route2 = find_route_edges_between(SUMO_NET_OBJ, delivery_edge, WAREHOUSE_EDGE_ID) or []

    full = []
    for e in route1 + route2:
        if not full or full[-1] != e:
            full.append(e)
    return full

def simulate_route_existing_vehicle(agent_id: str, task_id: str, pickup_edge: str, delivery_edge: str):
    if SUMO_NET_OBJ is None:
        return
    veh = SUMO_AGENT_VEH_MAP.get(agent_id)
    if not veh:
        return
    try:
        cur = traci.vehicle.getRoadID(veh)
    except Exception:
        cur = WAREHOUSE_EDGE_ID

    full = build_simple_route(agent_id, cur or WAREHOUSE_EDGE_ID, delivery_edge)
    if not full:
        return

    ACTIVE_ROUTE_EDGES[agent_id] = full
    ACTIVE_ROUTE_TASK_ID[agent_id] = task_id

    try:
        apply_route_to_sumo_vehicle(agent_id, full)
        unpark_if_stopped(agent_id)
    except Exception as e:
        return

    col = color_for_agent(agent_id)
    draw_polyline(agent_id, task_id, full, col, layer_for_agent(agent_id))
    draw_route_edge_markers(agent_id, task_id, full)

    print(f"[ROUTE] {agent_id} starting route for task {task_id} with {len(full)} edges")

def trim_passed_edges_from_route(agent_id: str, ag: "VehicleAgent", now: int):
    if agent_id not in ACTIVE_ROUTE_EDGES:
        return
    veh = SUMO_AGENT_VEH_MAP.get(agent_id)
    if not (SUMO_AVAILABLE and TRACI_RUNNING and veh):
        return
    try:
        current_edge = traci.vehicle.getRoadID(veh)
        current_route = ACTIVE_ROUTE_EDGES[agent_id]
        current_task_id = ACTIVE_ROUTE_TASK_ID.get(agent_id)
    except Exception:
        return

    if not current_task_id:
        return

    if current_edge == WAREHOUSE_EDGE_ID:
        try:
            route_idx = traci.vehicle.getRouteIndex(veh)
        except Exception:
            route_idx = len(current_route) - 1
        if route_idx >= len(current_route) - 2:

            print(f"[ROUTE COMPLETE t={now}] {agent_id} finished task {current_task_id} and returned to warehouse")
            new_assigned = []
            for tid, edge in ag.assigned_tasks:
                if tid == current_task_id:
                    ag.completed_tasks += 1
                    TASK_DONE_TIME[tid] = now
                    rec = {
                        "task_id": tid,
                        "agent_id": agent_id,
                        "assigned_at": TASK_ASSIGN_TIME.get(tid),
                        "completed_at": now,
                        "due_by": TASK_DEADLINES.get(tid),
                        "on_time": (now <= TASK_DEADLINES.get(tid, float("inf"))),
                    }
                    TASK_HISTORY.setdefault(agent_id, []).append(rec)
                    print(f"[TASK DONE t={now}] {agent_id} completed {tid}, on_time={rec['on_time']}")
                else:
                    new_assigned.append((tid, edge))
            ag.assigned_tasks = new_assigned
            ACTIVE_ROUTE_EDGES[agent_id] = []
            ACTIVE_ROUTE_TASK_ID[agent_id] = None
            clear_route_visualization(agent_id)

            park_vehicle_at_warehouse(agent_id)

def monitor_and_recover(agent_id: str, now: int):
    if not (SUMO_AVAILABLE and TRACI_RUNNING):
        return
    veh = SUMO_AGENT_VEH_MAP.get(agent_id)
    if not veh:
        return
    try:
        sp = traci.vehicle.getSpeed(veh)
    except Exception:
        return

    if ACTIVE_ROUTE_EDGES.get(agent_id):
        last = VEHICLE_LAST_MOVE_TICK.get(agent_id, now)
        if sp > STALL_SPEED_THRESHOLD:
            VEHICLE_LAST_MOVE_TICK[agent_id] = now
        else:
            if (now - last) >= STALL_TICKS_THRESHOLD:
                r = ACTIVE_ROUTE_EDGES.get(agent_id, [])
                if r:
                    apply_route_to_sumo_vehicle(agent_id, r)
                else:
                    park_vehicle_at_warehouse(agent_id)
                VEHICLE_LAST_MOVE_TICK[agent_id] = now

def ensure_vehicle_exists(agent_id: str, now: int):
    if not (SUMO_AVAILABLE and TRACI_RUNNING):
        return
    veh_id = SUMO_AGENT_VEH_MAP.get(agent_id)
    vehicle_exists = False
    try:
        current_vehicles = set(traci.vehicle.getIDList())
        if veh_id and veh_id in current_vehicles:
            try:
                _ = traci.vehicle.getSpeed(veh_id)
                _ = traci.vehicle.getRoadID(veh_id)
                vehicle_exists = True
            except Exception:
                vehicle_exists = False
    except Exception:
        return

    if vehicle_exists:
        return

    last_respawn = VEHICLE_RESPAWN_COOLDOWN.get(agent_id, 0)
    if now - last_respawn < 200:
        return

    print(f"[RESPAWN t={now}] Respawning {agent_id}")
    VEHICLE_RESPAWN_COOLDOWN[agent_id] = now

    try:
        new_veh_id = f"veh_{agent_id}_{now}"
        spawn_route_id = f"spawn_route_{agent_id}_{now}"
        try:
            traci.route.add(spawn_route_id, [WAREHOUSE_EDGE_ID])
        except Exception:
            pass
        traci.vehicle.add(
            vehID=new_veh_id,
            routeID=spawn_route_id,
            typeID="car",
            depart="now",
            departPos="0",
            departSpeed="0",
        )
        traci.vehicle.setColor(new_veh_id, color_for_agent(agent_id))
        SUMO_AGENT_VEH_MAP[agent_id] = new_veh_id
        time.sleep(0.05)
        park_vehicle_at_warehouse(agent_id)

        ag = AGENTS.get(agent_id)
        if ag and ag.assigned_tasks:
            current_task_id = ACTIVE_ROUTE_TASK_ID.get(agent_id)
            if current_task_id:
                delivery_edge = None
                for tid, edge in ag.assigned_tasks:
                    if tid == current_task_id:
                        delivery_edge = edge
                        break
                if delivery_edge:
                    time.sleep(0.1)
                    simulate_route_existing_vehicle(agent_id, current_task_id, WAREHOUSE_EDGE_ID, delivery_edge)
            else:
                next_tid, next_edge = ag.assigned_tasks[0]
                time.sleep(0.1)
                simulate_route_existing_vehicle(agent_id, next_tid, WAREHOUSE_EDGE_ID, next_edge)
    except Exception as e:
        return

def generate_random_packages_as_edges(netobj, start_filename=PACKAGES_START_FILE, seed=0):
    random.seed(seed)
    edges = VALID_DELIVERY_EDGES if VALID_DELIVERY_EDGES else [e.getID() for e in netobj.getEdges()]

    start = {"0": []}
    for i in range(NUM_TASKS):
        de = random.choice(edges) if edges else None
        delay = random.randint(TASK_DEADLINE_DELAY_RANGE[0], TASK_DEADLINE_DELAY_RANGE[1])
        due_by = 0 + delay
        start["0"].append({
            "task_id": f"TASK-{i+1}",
            "delivery": de,
            "weight": round(random.uniform(0.5, 6.0), 2),
            "due_by": due_by,
        })

    with open(start_filename, "w") as f:
        json.dump(start, f, indent=2)
    print(f"[PACKAGES] Generated {NUM_TASKS} tasks into {start_filename}")

def load_packages_file(path: str) -> Dict[int, List[Dict]]:
    try:
        with open(path, "r") as f:
            raw = json.load(f)
    except Exception:
        return {}
    out: Dict[int, List[Dict]] = {}
    for k, v in raw.items():
        try:
            t = int(k)
        except Exception:
            continue
        if not isinstance(v, list):
            continue
        lst = []
        for pkg in v:
            if not isinstance(pkg, dict):
                continue
            tid = ensure_str(pkg.get("task_id"), f"TASK_{t}")
            wt = ensure_float(pkg.get("weight", 0.0), 0.0)
            de = pkg.get("delivery")
            due_by = pkg.get("due_by", None)
            lst.append({"task_id": tid, "weight": wt, "delivery": de, "due_by": due_by})
        if lst:
            out[t] = lst
    return out

def build_agents_from_specs(specs: Dict) -> Dict[str, VehicleAgent]:
    agents: Dict[str, VehicleAgent] = {}
    for vid, s in specs.items():
        x = ensure_float(s.get("x", 0.0), 0.0)
        y = ensure_float(s.get("y", 0.0), 0.0)
        capacity = ensure_float(s.get("capacity", 10.0), 10.0)
        battery = ensure_float(s.get("battery", 100.0), 100.0)
        agents[vid] = VehicleAgent(vid, (x, y), capacity, battery)
    return agents

def main():
    global AGENTS

    ROVER_SPECS = {
        "vehA": {"x": 131.0, "y": 65.5, "capacity": 10.0, "battery": 80.0},
        "vehB": {"x": 431.0, "y": 65.5, "capacity": 12.0, "battery": 90.0},
        "vehC": {"x": 731.0, "y": 65.5, "capacity": 8.0, "battery": 70.0},
    }

    if RANDOM_SEED is not None:
        random.seed(RANDOM_SEED)

    netobj = start_sumo(step_length=str(SIM_STEP), delay="50")

    if GENERATE_RANDOM_PACKAGES and netobj is not None:
        generate_random_packages_as_edges(netobj, PACKAGES_START_FILE, seed=RANDOM_SEED or 0)

    packages = load_packages_file(PACKAGES_START_FILE)
    warehouse = Warehouse(position={"x": 400.0, "y": 50.0}, packages_by_tick=packages)

    all_agents = build_agents_from_specs(ROVER_SPECS)
    sel_ids = list(all_agents.keys())[:NUM_VEHICLES]
    agents = {aid: all_agents[aid] for aid in sel_ids}
    AGENTS = agents

    comm = CommunicationSimulator(agents, warehouse)

    if SUMO_AVAILABLE and TRACI_RUNNING:
        initialize_sumo_vehicles_for_agents(agents)

    now = 0
    try:
        while True:
            if SUMO_AVAILABLE and TRACI_RUNNING:
                try:
                    traci.simulationStep()
                except Exception as e:
                    log_event(now, "error", {"source": "simulationStep", "error": str(e)})
                    break
                ensure_warehouse_highlight()
                ensure_infrastructure_stations()
                update_vehicle_labels()

                for aid in agents:
                    ensure_vehicle_exists(aid, now)

            warehouse.tick_and_assign(now)

            for a in agents.values():
                a.process(now, comm)

            if SUMO_AVAILABLE and TRACI_RUNNING:
                for aid, ag in agents.items():
                    veh = SUMO_AGENT_VEH_MAP.get(aid)
                    if not veh:
                        continue
                    trim_passed_edges_from_route(aid, ag, now)
                    monitor_and_recover(aid, now)
                update_task_target_circles(agents)

            if now % STATUS_PRINT_INTERVAL == 0:
                for a in agents.values():
                    a.print_status(now)

            now += SIM_STEP
            if SIM_DURATION is not None and now > SIM_DURATION:
                break
            time.sleep(0.05)

    finally:
        try:
            with open(LOG_FILE, "w") as f:
                json.dump(LOG_EVENTS, f, indent=2)
            print(f"[LOG] Saved %d events to %s" % (len(LOG_EVENTS), LOG_FILE))
        except Exception as e:
            print(f"[LOG] Save failed: {e}")

        if SUMO_AVAILABLE and TRACI_RUNNING:
            try:
                traci.close()
            except Exception:
                pass

if __name__ == "__main__":
    main()