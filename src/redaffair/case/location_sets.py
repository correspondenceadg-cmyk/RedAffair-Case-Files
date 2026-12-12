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


SPOT_TYPES = ["character", "object", "area"]

DEFAULT_TAGS = [
    "blood", "cash", "weapon", "paper", "digital", "chemical",
    "cloth", "tool", "food", "drug", "personal", "vehicle",
]

DEFAULT_AREAS = ["entrance", "center", "corner", "back", "hidden_panel"]
DEFAULT_OBJECTS = ["drawer", "shelf", "container", "panel", "note"]

ROOM_SPOTS = {
    "bridge": {"areas": ["helm", "nav station", "command deck", "viewscreen"], "objects": ["captain's chair", "flight console", "log terminal", "viewscreen"]},
    "brig": {"areas": ["cell block", "booking desk", "evidence locker", "door"], "objects": ["holding cell", "restraint rack", "booking terminal", "locker"]},
    "saloon": {"areas": ["bar", "stage", "booth", "dance floor"], "objects": ["bottle", "glass", "jukebox", "stool"]},
    "casino_lounge": {"areas": ["gaming floor", "bar", "booth", "cashier cage"], "objects": ["card table", "slot machine", "chip tray", "roulette wheel"]},
    "dining_room": {"areas": ["seating", "buffet", "service door", "window"], "objects": ["table", "chair", "menu", "place setting"]},
    "cabins": {"areas": ["bed nook", "wardrobe", "washroom", "corridor"], "objects": ["bunk", "luggage", "terminal", "safe"]},
    "observation_deck": {"areas": ["viewport", "railing", "lounge", "airlock door"], "objects": ["binoculars", "bench", "potted plant", "floor panel"]},
    "control_room": {"areas": ["ops desk", "comms station", "display wall", "server nook"], "objects": ["console", "headset", "log tablet", "server rack"]},
    "mess_hall": {"areas": ["serving line", "seating", "galley door", "lockers"], "objects": ["table", "tray", "dispenser", "chair"]},
    "medbay": {"areas": ["exam bay", "pharmacy cabinet", "triage bed", "airlock"], "objects": ["scanner", "medkit", "gurney", "sample tray"]},
    "cargo_bay": {"areas": ["loading dock", "stacking zone", "crate wall", "office nook"], "objects": ["crate", "loader", "manifest pad", "cargo net"]},
    "airlock": {"areas": ["inner door", "outer door", "suit rack", "decon pad"], "objects": ["spacesuit", "control panel", "warning light", "bench"]},
    "kitchen": {"areas": ["grill", "prep counter", "walk-in", "back door"], "objects": ["cleaver", "stock bucket", "corkboard", "label"]},
    "barracks": {"areas": ["bunk row", "locker wall", "common area", "washroom"], "objects": ["bunk", "footlocker", "datapad", "gym bag"]},
    "counter": {"areas": ["register", "counter top", "stool row", "doorway"], "objects": ["cash register", "napkin dispenser", "payphone", "tip jar"]},
    "dining": {"areas": ["booth", "table", "jukebox corner", "window"], "objects": ["napkin", "menu", "coffee cup", "jukebox"]},
    "office": {"areas": ["desk", "filing corner", "doorway", "window"], "objects": ["torn paper", "poison vial", "ring_or_id", "desk drawer"]},
    "bathroom": {"areas": ["stall", "sink", "mirror", "vent"], "objects": ["loose panel", "datachip", "mirror", "grate"]},
    "freezer": {"areas": ["crate stack", "back wall", "door", "floor drain"], "objects": ["cleaver", "log sheet", "crate", "frost panel"]},
    "foyer": {"areas": ["entry", "staircase", "coat nook", "hall door"], "objects": ["coat rack", "umbrella stand", "mirror", "rug"]},
    "library": {"areas": ["reading nook", "stacks", "ladder", "fireplace"], "objects": ["book", "globe", "ledger", "candlestick"]},
    "study": {"areas": ["desk", "armchair", "bookshelf", "window"], "objects": ["letter opener", "inkwell", "desk drawer", "photograph"]},
    "parlor": {"areas": ["seating", "bar cart", "piano", "window"], "objects": ["crystal glass", "piano", "music box", "doily"]},
    "dining_hall": {"areas": ["long table", "sideboard", "serving door", "chandelier"], "objects": ["silverware", "goblet", "serving tray", "candle"]},
    "cellar": {"areas": ["wine rack", "storage", "furnace", "stairs"], "objects": ["wine bottle", "crate", "shovel", "fuse box"]},
    "cockpit": {"areas": ["pilot seat", "co-pilot seat", "console", "view port"], "objects": ["flight stick", "nav console", "headset", "flight log"]},
    "engine_room": {"areas": ["reactor", "catwalk", "maintenance bay", "control nook"], "objects": ["wrench", "coolant tank", "panel", "diagnostic pad"]},
    "crew_quarters": {"areas": ["bunk nook", "locker", "washroom", "common area"], "objects": ["bunk", "footlocker", "datapad", "photo"]},
    "galley": {"areas": ["prep counter", "dispenser", "storage", "door"], "objects": ["ration pack", "pot", "utensil", "coffee bulb"]},
    "cargo_hold": {"areas": ["crate wall", "loading door", "corner", "overhead net"], "objects": ["crate", "cargo net", "manifest pad", "drone"]},
    "docking_bay": {"areas": ["berth", "control booth", "cargo zone", "door"], "objects": ["ship", "loader", "clamp control", "manifest"]},
    "command_center": {"areas": ["ops deck", "comms", "display wall", "server nook"], "objects": ["console", "headset", "log tablet", "hologram"]},
    "habitat_ring": {"areas": ["common", "garden", "corridor", "window"], "objects": ["planter", "bench", "bulletin", "screen"]},
    "hydroponics": {"areas": ["grow beds", "water tank", "tool nook", "vent"], "objects": ["seedling", "water tank", "trowel", "sensor"]},
    "reactor_core": {"areas": ["core", "catwalk", "control nook", "shield"], "objects": ["control rod", "coolant line", "panel", "dosimeter"]},
    "medical_bay": {"areas": ["exam bay", "pharmacy", "triage bed", "airlock"], "objects": ["scanner", "medkit", "gurney", "sample tray"]},
    "landing_pad": {"areas": ["pad", "fuel station", "cargo drop", "tower"], "objects": ["fuel hose", "crate", "beacon", "tow line"]},
    "administration": {"areas": ["front desk", "records room", "office", "hall"], "objects": ["terminal", "records cabinet", "stamp", "form pad"]},
    "marketplace": {"areas": ["stall row", "plaza", "storage", "gate"], "objects": ["stall", "crate", "credit chip", "awning"]},
    "residential_block": {"areas": ["apartment", "corridor", "lobby", "roof access"], "objects": ["mailbox", "door panel", "mat", "plant"]},
    "water_reclamation": {"areas": ["tank", "filter bay", "control nook", "pipe tunnel"], "objects": ["valve", "filter", "gauge", "wrench"]},
    "power_plant": {"areas": ["turbine", "control room", "battery bank", "vent"], "objects": ["turbine", "switch panel", "battery", "cable"]},
    "security_hub": {"areas": ["desk", "armory", "monitor wall", "holding"], "objects": ["badge reader", "monitor", "weapon rack", "case file"]},
}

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

def areas_for(room):
    entry = ROOM_SPOTS.get(room)
    if entry:
        return list(entry["areas"])
    return list(DEFAULT_AREAS)

def objects_for(room):
    entry = ROOM_SPOTS.get(room)
    if entry:
        return list(entry["objects"])
    return list(DEFAULT_OBJECTS)
