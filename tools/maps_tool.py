import json
import os
import math
import urllib.request
import urllib.parse
from typing import Dict, List, Tuple

# Load zones once for geocoding reference
ZONES_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "lahore_zones.json")

def load_zones_data() -> List[dict]:
    try:
        with open(ZONES_PATH, "r", encoding="utf-8") as f:
            return json.load(f).get("zones", [])
    except Exception as e:
        print(f"Error loading zones: {e}")
        return []

def get_haversine_distance(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Calculate distance between two coordinates in km."""
    R = 6371.0 # Earth radius in km
    dlat = math.radians(lat2 - lat1)
    dlng = math.radians(lng2 - lng1)
    a = math.sin(dlat / 2)**2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlng / 2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c

def geocode_location(location_name: str) -> Tuple[float, float, str]:
    """
    Geocodes a location in Lahore using local landmark search,
    falling back to free OpenStreetMap Nominatim, and finally defaulting to Lahore center.
    Returns: (lat, lng, zone_name)
    """
    zones = load_zones_data()
    loc_lower = location_name.lower()
    
    # 1. Local matching
    for zone in zones:
        # Check if zone name is in location or vice versa
        if zone["name"].lower() in loc_lower or loc_lower in zone["name"].lower():
            return zone["lat"], zone["lng"], zone["name"]
            
        # Check landmarks
        for landmark in zone["landmarks"]:
            if landmark in loc_lower or loc_lower in landmark:
                return zone["lat"], zone["lng"], zone["name"]
                
    # 2. Free OpenStreetMap Nominatim Geocoding API (no API key needed)
    try:
        query = f"{location_name}, Lahore, Pakistan"
        url_query = urllib.parse.quote(query)
        url = f"https://nominatim.openstreetmap.org/search?q={url_query}&format=json&limit=1"
        
        # Nominatim requires a User-Agent
        req = urllib.request.Request(
            url, 
            headers={'User-Agent': 'RaahatBot Lahore Crisis System/1.0'}
        )
        
        with urllib.request.urlopen(req, timeout=3) as response:
            data = json.loads(response.read().decode())
            if data:
                lat = float(data[0]["lat"])
                lng = float(data[0]["lon"])
                
                # Find matching zone based on distance
                closest_zone = "Unknown Zone"
                min_dist = float('inf')
                for zone in zones:
                    dist = get_haversine_distance(lat, lng, zone["lat"], zone["lng"])
                    if dist < min_dist:
                        min_dist = dist
                        closest_zone = zone["name"]
                return lat, lng, closest_zone
    except Exception as e:
        print(f"OSM Nominatim geocoding failed: {e}. Falling back to default Lahore center.")
        
    # 3. Fallback: default to Lahore center (Gulberg Zone)
    for zone in zones:
        if "Gulberg" in zone["name"]:
            return zone["lat"], zone["lng"], zone["name"]
            
    return 31.5204, 74.3587, "Central Lahore Zone"

def get_affected_roads(lat: float, lng: float, radius_km: float) -> List[str]:
    """
    Identify simulated roads affected in the radius.
    """
    # List of key Lahore roads
    lahore_roads = [
        "Main Boulevard Gulberg", "MM Alam Road", "Mall Road", "Ferozepur Road",
        "Johar Town Main Boulevard", "Canal Bank Road", "Jail Road", "Multan Road",
        "Ravi Road", "Grand Trunk Road", "DHA Phase 5 Boulevard", "Khyaban-e-Jinnah",
        "Peco Road", "Link Road Model Town", "Shalimar Link Road", "Bund Road",
        "Cavalry Ground Main Road", "Barkat Market Road", "Ghazi Road", "Maulana Shaukat Ali Road"
    ]
    
    # Deterministically select roads based on coordinates to make it feel realistic
    # Let's seed random with lat+lng sum
    val = int((lat + lng) * 1000) % len(lahore_roads)
    roads = [
        lahore_roads[val],
        lahore_roads[(val + 2) % len(lahore_roads)],
        lahore_roads[(val + 5) % len(lahore_roads)]
    ]
    return list(set(roads))

def get_evacuation_routes(lat: float, lng: float, direction_angle: float = 0.0) -> List[List[Tuple[float, float]]]:
    """
    Generate two evacuation routes starting from the incident center.
    Each route is represented by a list of lat/lng coordinates (polylines).
    """
    routes = []
    # Route 1: North-East evacuation corridor
    r1 = []
    curr_lat, curr_lng = lat, lng
    for i in range(5):
        # Step north and east
        curr_lat += 0.003 + 0.0005 * i
        curr_lng += 0.002 + 0.0005 * i
        r1.append((curr_lat, curr_lng))
    routes.append(r1)
    
    # Route 2: South-West evacuation corridor
    r2 = []
    curr_lat, curr_lng = lat, lng
    for i in range(5):
        # Step south and west
        curr_lat -= 0.002 + 0.0005 * i
        curr_lng -= 0.003 + 0.0005 * i
        r2.append((curr_lat, curr_lng))
    routes.append(r2)
    
    return routes
