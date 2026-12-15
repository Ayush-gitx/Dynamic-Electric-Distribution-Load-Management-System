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



