LOCATION_SETS = {
    "orbital_cruiseline": {
        "rooms": ["bridge", "brig", "saloon", "casino_lounge", "dining_room", "cabins", "observation_deck"],
        "dual_rooms": ["casino_lounge"],
        "tags": ["blood", "cash", "weapon", "paper", "digital", "chemical", "cloth", "tool", "food", "drug", "personal", "vehicle"]
    },
    "lunar_outpost": {
        "rooms": ["control_room", "mess_hall", "medbay", "cargo_bay", "airlock", "kitchen", "barracks"],
        "dual_rooms": [],
        "tags": ["blood", "cash", "weapon", "paper", "digital", "chemical", "cloth", "tool", "food", "drug", "personal", "vehicle"]
    },
    "diner": {
        "rooms": ["counter", "dining", "kitchen", "office", "bathroom", "freezer"],
        "dual_rooms": [],
        "tags": ["blood", "cash", "weapon", "paper", "digital", "chemical", "cloth", "tool", "food", "drug", "personal", "vehicle"]
    },
    "manor": {
        "rooms": ["foyer", "library", "study", "parlor", "dining_hall", "cellar"],
        "dual_rooms": [],
        "tags": ["blood", "cash", "weapon", "paper", "digital", "chemical", "cloth", "tool", "food", "drug", "personal", "vehicle"]
    },
    "spaceship": {
        "rooms": ["cockpit", "engine_room", "crew_quarters", "galley", "cargo_hold", "airlock"],
        "dual_rooms": [],
        "tags": ["blood", "cash", "weapon", "paper", "digital", "chemical", "cloth", "tool", "food", "drug", "personal", "vehicle"]
    },
    "orbital_station": {
        "rooms": ["docking_bay", "command_center", "habitat_ring", "hydroponics", "reactor_core", "medical_bay", "brig"],
        "dual_rooms": [],
        "tags": ["blood", "cash", "weapon", "paper", "digital", "chemical", "cloth", "tool", "food", "drug", "personal", "vehicle"]
    },
    "colony": {
        "rooms": ["landing_pad", "administration", "marketplace", "residential_block", "water_reclamation", "power_plant", "security_hub"],
        "dual_rooms": [],
        "tags": ["blood", "cash", "weapon", "paper", "digital", "chemical", "cloth", "tool", "food", "drug", "personal", "vehicle"]
    }
}

SPOTS = [
    "floor", "wall", "desk", "shelf", "drawer", "cabinet", "corner", "center",
    "behind_door", "under", "on_top", "hidden_panel", "container", "light_fixture", "vent",
]

DEFAULT_TAGS = [
    "blood", "cash", "weapon", "paper", "digital", "chemical",
    "cloth", "tool", "food", "drug", "personal", "vehicle",
]

def rooms_for(location_set):
    entry = LOCATION_SETS.get(location_set)
    if entry:
        return list(entry["rooms"])
    out = []
    for entry in LOCATION_SETS.values():
        for room in entry.get("rooms", []):
            if room not in out:
                out.append(room)
    return out

def tags_for(location_set):
    entry = LOCATION_SETS.get(location_set)
    if entry:
        return list(entry["tags"])
    return list(DEFAULT_TAGS)

def spots_for(location_set):
    entry = LOCATION_SETS.get(location_set)
    if entry and entry.get("spots"):
        return list(entry["spots"])
    return list(SPOTS)

