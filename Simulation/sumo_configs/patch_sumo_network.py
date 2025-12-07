#!/usr/bin/env python3
"""
patch_sumo_network_v2.py

Detects disconnected components in a SUMO .net.xml network and
adds new connecting edges (with lanes) between them so the network
becomes (weakly) connected.

Does NOT depend on sumolib.

Usage:
    python patch_sumo_network_v2.py input.net.xml output_patched.net.xml
"""

import sys
import math
import argparse
import xml.etree.ElementTree as ET
from typing import Dict, List, Set, Tuple


# -------------------------
# Utility
# -------------------------

def euclidean(a: Tuple[float, float], b: Tuple[float, float]) -> float:
    dx = a[0] - b[0]
    dy = a[1] - b[1]
    return math.hypot(dx, dy)


# -------------------------
# Parsing helpers
# -------------------------

def read_node_coords(root: ET.Element) -> Dict[str, Tuple[float, float]]:
    """
    Extract node / junction coordinates from the net XML.

    SUMO .net.xml usually uses <junction id="..." x="..." y="..."/>.
    Some older / other formats might use <node>.
    We support both.
    """
    coords: Dict[str, Tuple[float, float]] = {}

    # Junction-based networks (typical for SUMO)
    for j in root.findall("junction"):
        nid = j.get("id")
        if nid is None:
            continue
        try:
            x = float(j.get("x", "0"))
            y = float(j.get("y", "0"))
        except Exception:
            continue
        coords[nid] = (x, y)

    # Also support <node> if present
    for j in root.findall("node"):
        nid = j.get("id")
        if nid is None:
            continue
        if nid in coords:
            continue
        try:
            x = float(j.get("x", "0"))
            y = float(j.get("y", "0"))
        except Exception:
            continue
        coords[nid] = (x, y)

    return coords


def read_edges(root: ET.Element) -> List[Tuple[str, str, str]]:
    """
    Return list of edges as (edge_id, from_node, to_node).
    We ignore internal edges where function="internal".
    """
    edges: List[Tuple[str, str, str]] = []
    for e in root.findall("edge"):
        if e.get("function", "") == "internal":
            continue
        eid = e.get("id")
        frm = e.get("from")
        to = e.get("to")
        if eid is None or frm is None or to is None:
            continue
        edges.append((eid, frm, to))
    return edges


def build_components(nodes: Set[str], edges: List[Tuple[str, str, str]]) -> List[Set[str]]:
    """
    Build undirected connected components over nodes based on edges.
    Each component is a set of node IDs.
    """
    adjacency: Dict[str, Set[str]] = {nid: set() for nid in nodes}

    for _, frm, to in edges:
        if frm not in adjacency:
            adjacency[frm] = set()
        if to not in adjacency:
            adjacency[to] = set()
        adjacency[frm].add(to)
        adjacency[to].add(frm)

    visited: Set[str] = set()
    components: List[Set[str]] = []

    for nid in adjacency.keys():
        if nid in visited:
            continue
        stack = [nid]
        comp = set()
        while stack:
            cur = stack.pop()
            if cur in visited:
                continue
            visited.add(cur)
            comp.add(cur)
            for nbr in adjacency[cur]:
                if nbr not in visited:
                    stack.append(nbr)
        components.append(comp)

    return components


def collect_existing_edge_ids(root: ET.Element) -> Set[str]:
    """Collect all existing edge IDs from the net XML."""
    ids: Set[str] = set()
    for edge_elem in root.findall("edge"):
        eid = edge_elem.get("id")
        if eid is not None:
            ids.add(eid)
    return ids


def make_unique_edge_id(base: str, existing: Set[str]) -> str:
    """Generate a unique edge ID with the given base prefix."""
    idx = 0
    candidate = f"{base}_{idx}"
    while candidate in existing:
        idx += 1
        candidate = f"{base}_{idx}"
    existing.add(candidate)
    return candidate


# -------------------------
# Patching logic
# -------------------------

def compute_patch_pairs(
    components: List[Set[str]],
    coords: Dict[str, Tuple[float, float]],
) -> List[Tuple[str, str]]:
    """
    Given components (list of sets of node IDs), compute a set of patch connections:
    Always connect everything into a single component by greedily linking
    each subsequent component to the first one via the closest pair of nodes.

    Returns:
        List of (from_node_id, to_node_id) pairs.
        For each pair we will create TWO edges: from->to and to->from.
    """
    if len(components) <= 1:
        return []

    main_comp = set(components[0])
    other_comps = components[1:]

    patches: List[Tuple[str, str]] = []

    for comp in other_comps:
        best_pair = None
        best_dist = float("inf")

        for u in main_comp:
            if u not in coords:
                continue
            for v in comp:
                if v not in coords:
                    continue
                d = euclidean(coords[u], coords[v])
                if d < best_dist:
                    best_dist = d
                    best_pair = (u, v)

        if best_pair is None:
            continue

        u, v = best_pair
        patches.append((u, v))
        main_comp |= comp

    return patches


def add_lane_to_edge(
    edge_elem: ET.Element,
    lane_id: str,
    from_coord: Tuple[float, float],
    to_coord: Tuple[float, float],
    speed: float = 13.89,  # ~50 km/h
):
    """
    Add a simple lane child to an <edge> element.
    Shape is a straight line from from_coord to to_coord.
    """
    length = euclidean(from_coord, to_coord)
    shape_str = f"{from_coord[0]},{from_coord[1]} {to_coord[0]},{to_coord[1]}"
    lane_elem = ET.SubElement(edge_elem, "lane", {
        "id": lane_id,
        "index": "0",
        "speed": str(speed),
        "length": str(length),
        "shape": shape_str,
    })
    return lane_elem


def add_patch_edges_to_xml(
    root: ET.Element,
    patches: List[Tuple[str, str]],
    coords: Dict[str, Tuple[float, float]],
):
    """
    Given a list of node pairs (u, v), append two directed edges (u->v, v->u)
    with simple straight-line lanes to the net XML.
    """

    existing_ids = collect_existing_edge_ids(root)

    for (u, v) in patches:
        if u not in coords or v not in coords:
            continue
        cu = coords[u]
        cv = coords[v]

        # forward edge
        eid_fwd = make_unique_edge_id(f"patch_{u}_{v}_fwd", existing_ids)
        edge_fwd = ET.Element("edge", {
            "id": eid_fwd,
            "from": u,
            "to": v,
            "priority": "1",
            "numLanes": "1",
            "speed": "13.89",
        })
        add_lane_to_edge(edge_fwd, lane_id=f"{eid_fwd}_0", from_coord=cu, to_coord=cv)
        root.append(edge_fwd)

        # backward edge
        eid_bwd = make_unique_edge_id(f"patch_{v}_{u}_bwd", existing_ids)
        edge_bwd = ET.Element("edge", {
            "id": eid_bwd,
            "from": v,
            "to": u,
            "priority": "1",
            "numLanes": "1",
            "speed": "13.89",
        })
        add_lane_to_edge(edge_bwd, lane_id=f"{eid_bwd}_0", from_coord=cv, to_coord=cu)
        root.append(edge_bwd)


# -------------------------
# Main
# -------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Fill discontinuities in a SUMO .net.xml by adding connecting edges."
    )
    parser.add_argument("input_net", help="Input SUMO network file (.net.xml)")
    parser.add_argument("output_net", help="Output patched SUMO network file (.net.xml)")
    args = parser.parse_args()

    input_net_path = args.input_net
    output_net_path = args.output_net

    print(f"Loading network from {input_net_path} ...")
    tree = ET.parse(input_net_path)
    root = tree.getroot()

    print("Reading nodes and edges...")
    coords = read_node_coords(root)
    edges = read_edges(root)

    nodes: Set[str] = set(coords.keys())
    if not nodes:
        print("ERROR: No junction/node coordinates found in the net file.")
        sys.exit(1)

    print(f"  Nodes with coords: {len(nodes)}")
    print(f"  Edges (non-internal): {len(edges)}")

    print("Detecting connected components...")
    components = build_components(nodes, edges)
    print(f"  Found {len(components)} connected component(s).")

    if len(components) <= 1:
        print("Network is already fully connected. Copying input to output.")
        # Just save as-is
        tree.write(output_net_path, encoding="utf-8", xml_declaration=True)
        print(f"Written {output_net_path}")
        return

    print("Computing patch connections between components...")
    patches = compute_patch_pairs(components, coords)
    print(f"  Planned {len(patches)} patch connection(s) "
          f"(will become {len(patches)*2} directed edges).")

    if not patches:
        print("No patch edges computed (something went wrong). Aborting.")
        return

    print("Adding patch edges and lanes to XML...")
    add_patch_edges_to_xml(root, patches, coords)

    # Pretty-print (Python 3.9+)
    try:
        ET.indent(tree, space="  ", level=0)
    except AttributeError:
        # Older Python: no indent, but file will still be valid.
        pass

    tree.write(output_net_path, encoding="utf-8", xml_declaration=True)
    print(f"Done. Patched network written to: {output_net_path}")


if __name__ == "__main__":
    main()
