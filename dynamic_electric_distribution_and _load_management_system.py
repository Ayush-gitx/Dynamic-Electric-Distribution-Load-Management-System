from collections import deque

# ==============================================================================
# GRID DATA (Substations, Consumer Zones, and Weighted Transmission Lines)
# ==============================================================================
substations = {
    "Sub_A": 220,
    "Sub_B": 180,
}

# C: Critical = 3, Residential = 2, Commercial = 1 | W: consecutive unmet cycles

zones = [
    {"id": "Z1", "type": "Hospital",              "C": 3, "demand": 80,  "sub": "Sub_A", "W": 0},
    {"id": "Z2", "type": "Residential",           "C": 2, "demand": 120, "sub": "Sub_A", "W": 0},
    {"id": "Z3", "type": "Commercial",            "C": 1, "demand": 100, "sub": "Sub_B", "W": 0},
    {"id": "Z4", "type": "Water treatment plant", "C": 3, "demand": 60,  "sub": "Sub_B", "W": 0},
    {"id": "Z5", "type": "Residential",           "C": 2, "demand": 90,  "sub": "Sub_B", "W": 0},
]

# [node1, node2, max_capacity_kW, is_active]
edges = [
    ["Sub_A", "Z1", 100, True],
    ["Sub_A", "Z2", 120, True],
    ["Sub_A", "Sub_B", 90, True],  # Tie-line between substations
    ["Sub_B", "Z3", 100, True],
    ["Sub_B", "Z4", 80, True],
    ["Sub_B", "Z5", 90, True],
    ["Z2", "Z5", 60, True],        # Backup cross-zone feeder
]

# ==============================================================================
# PART 1: LOAD MANAGEMENT SYSTEM
# (Demand tracking, priority calculation P = 5C + 2U + W, and starvation aging)
# ==============================================================================
def prioritize_loads(zone_list):
    """Resets cycle demand, computes priority P = 5C + 2U + W, and sorts zones."""
    max_demand = max(z["demand"] for z in zone_list)

    for z in zone_list:
        z["allocated"] = 0
        z["unmet"] = z["demand"]
        U = (z["unmet"] / max_demand) * 10 if max_demand > 0 else 0
        z["P"] = round(5 * z["C"] + 2 * U + z["W"], 2)

    return sorted(zone_list, key=lambda z: z["P"], reverse=True)


def update_load_metrics(zone_list):
    """Updates consecutive unmet cycle counter (W) to prevent starvation next cycle."""
    for z in zone_list:
        z["W"] = z["W"] + 1 if z["unmet"] > 0 else 0


# ==============================================================================
# PART 2: DYNAMIC ELECTRICITY DISTRIBUTION
# (Graph pathfinding, bottleneck capacity allocation, and failure rerouting)
# ==============================================================================
def find_path(start, target, rem_edge_cap, need_capacity=True):
    """BFS to find the shortest valid transmission path in the weighted graph."""
    queue = deque([(start, [start])])
    visited = {start}

    while queue:
        curr, path = queue.popleft()
        if curr == target:
            return path

        for i, (u, v, _, active) in enumerate(edges):
            if not active:
                continue
            if need_capacity and rem_edge_cap[i] <= 0:
                continue

            nxt = v if u == curr else (u if v == curr else None)
            if nxt and nxt not in visited:
                visited.add(nxt)
                queue.append((nxt, path + [nxt]))
    return None


def route_power(zone, sub_name, rem_sub, rem_edge_cap, paths_used):
    """Allocates power from a substation without exceeding substation or line capacity."""
    if rem_sub[sub_name] <= 0 or zone["unmet"] <= 0:
        return

    path = find_path(sub_name, zone["id"], rem_edge_cap, need_capacity=True)
    if not path:
        return

    # Identify the bottleneck (lowest remaining capacity) along the path
    min_edge = float("inf")
    path_edges = []
    for k in range(len(path) - 1):
        u, v = path[k], path[k + 1]
        for i, (eu, ev, _, active) in enumerate(edges):
            if active and {eu, ev} == {u, v} and rem_edge_cap[i] > 0:
                min_edge = min(min_edge, rem_edge_cap[i])
                path_edges.append(i)
                break

    power = min(zone["unmet"], rem_sub[sub_name], min_edge)
    if power <= 0:
        return

    # Deduct allocated power from substation, transmission lines, and zone demand
    rem_sub[sub_name] -= power
    for i in path_edges:
        rem_edge_cap[i] -= power
    zone["allocated"] += power
    zone["unmet"] -= power
    paths_used.append(f"{' -> '.join(path)} ({power} kW)")


def distribute_electricity(prioritized_zones):
    """Distributes power across the grid with primary + backup substation routing."""
    rem_sub = dict(substations)
    rem_edge_cap = [e[2] for e in edges]
    results = []

    for z in prioritized_zones:
        paths_used = []

        # 1. Supply from primary/usual substation first
        route_power(z, z["sub"], rem_sub, rem_edge_cap, paths_used)

        # 2. Reroute from alternative substations if unmet demand remains
        if z["unmet"] > 0:
            for alt_sub in substations:
                if alt_sub != z["sub"]:
                    route_power(z, alt_sub, rem_sub, rem_edge_cap, paths_used)

        # Determine connection & fulfillment status
        reachable = any(
            find_path(s, z["id"], rem_edge_cap, need_capacity=False) is not None
            for s in substations
        )
        status = (
            "DISCONNECTED"
            if (z["allocated"] == 0 and not reachable)
            else ("FULL" if z["unmet"] == 0 else "PARTIAL")
        )
        results.append((z, status, paths_used))

    return results, rem_sub


# ==============================================================================
# SIMULATION CONTROLLER (Connects Load Management + Dynamic Distribution)
# ==============================================================================
def run_cycle(cycle_num):
    # Step 1: Load Management decides who gets power first
    ordered_zones = prioritize_loads(zones)

    # Step 2: Dynamic Distribution routes power through the grid
    allocation_report, rem_sub = distribute_electricity(ordered_zones)

    # Step 3: Load Management updates starvation counters (W) for next cycle
    update_load_metrics(zones)

    # Print Cycle Summary
    print(f"\n=== CYCLE {cycle_num} ===")
    for z, status, paths in allocation_report:
        route_text = ", ".join(paths) if paths else "None"
        print(
            f"{z['id']} ({z['type']}): P={z['P']} | Demand={z['demand']} kW | "
            f"Alloc={z['allocated']} kW | Unmet={z['unmet']} kW | {status} | Path: {route_text}"
        )
    print("Remaining Substation Capacity:", rem_sub)


# --- Execute Simulation ---
run_cycle(1)

print("\n>>> EVENT: Line Sub_B <-> Z4 failed | Z2 demand spiked to 150 kW <<<")
edges[4][3] = False       # Grid failure (affects Dynamic Distribution)
zones[1]["demand"] = 150  # Load spike   (affects Load Management)

run_cycle(2)

