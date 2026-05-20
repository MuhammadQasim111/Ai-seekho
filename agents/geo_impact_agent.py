import json
import os
import math
from dataclasses import dataclass, asdict
from typing import List, Dict, Tuple
from tools.maps_tool import geocode_location, get_affected_roads, get_evacuation_routes, get_haversine_distance
from tools.groq_client import call_llm

ZONES_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "lahore_zones.json")
RESOURCES_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "emergency_resources.json")

@dataclass
class GeoImpact:
    affected_zones: List[str]
    evacuation_routes: List[dict] # Contains {"name": str, "coords": [[lat, lng], ...]}
    responder_locations: List[dict]
    map_center_lat: float
    map_center_lng: float
    impact_polygon_coords: List[List[float]]
    impact_analysis: dict # Store the JSON details from LLM analysis

    def to_dict(self):
        return asdict(self)

def generate_circle_polygon(lat: float, lng: float, radius_km: float, num_points: int = 16) -> List[List[float]]:
    """
    Generate coordinates for a circle representing the affected area.
    1 degree of latitude is ~111 km.
    1 degree of longitude is ~111 * cos(lat) km.
    """
    coords = []
    lat_r = math.radians(lat)
    # Conver radius from km to degrees
    lat_degree = radius_km / 111.0
    lng_degree = radius_km / (111.0 * math.cos(lat_r))
    
    for i in range(num_points):
        angle = 2 * math.pi * i / num_points
        dx = lat_degree * math.cos(angle)
        dy = lng_degree * math.sin(angle)
        coords.append([lat + dx, lng + dy])
        
    # Close polygon
    coords.append(coords[0])
    return coords

def geo_analyze_impact(crisis_event: dict) -> dict:
    """
    Performs geographic impact analysis:
    - Geocodes location to lat/lng.
    - Determines affected administrative zones.
    - Calls Groq LLM to analyze geographic risks, evacuation routes, and traffic.
    - Identifies nearby emergency responders from emergency_resources.json.
    - Generates polygon and route coordinates for Leaflet map renderer.
    """
    location = crisis_event.get("location", "Lahore")
    crisis_type = crisis_event.get("crisis_type", "accident")
    radius_km = crisis_event.get("affected_radius_km", 1.0)
    
    # 1. Geocode location using tools/maps_tool.py
    lat, lng, primary_zone = geocode_location(location)
    
    # 2. Identify affected administrative zones from lahore_zones.json
    affected_zones_list = [primary_zone]
    try:
        with open(ZONES_PATH, "r", encoding="utf-8") as f:
            all_zones = json.load(f).get("zones", [])
            for zone in all_zones:
                if zone["name"] != primary_zone:
                    dist = get_haversine_distance(lat, lng, zone["lat"], zone["lng"])
                    # If other zone centers are within radius + zone_radius_km, consider them affected
                    if dist <= (radius_km + zone["radius_km"]):
                        affected_zones_list.append(zone["name"])
    except Exception as e:
        print(f"Error checking affected zones: {e}")
        
    affected_zones_list = list(set(affected_zones_list))
    
    # 3. Call Groq LLM for geographic impact risk details
    system_prompt = (
        "You are a geographic impact analyst for Lahore, Pakistan. "
        "Given the crisis, location, and affected radius in km, analyze the impact. "
        "Provide specific, realistic Lahore-based names for affected areas, evacuation routes, "
        "and traffic routes.\n\n"
        "Return a JSON object with these exact keys:\n"
        "- critically_affected_areas (array of objects, each with 'name' and 'risk_level' [HIGH/CRITICAL])\n"
        "- evacuation_corridors (array of strings, e.g., ['Gulberg Main Boulevard to Mall Road', ...])\n"
        "- alternate_routes (array of strings, e.g., ['Use Jail Road instead of Canal Road', ...])\n"
        "- hospitals_in_range (array of strings, specific hospitals in Lahore)\n"
        "- fire_stations_in_range (array of strings, specific stations in Lahore)\n\n"
        "Return ONLY valid JSON. Do not include any explanations or formatting markdown."
    )
    
    user_msg = (
        f"Crisis: {crisis_type}\n"
        f"Location: {location} (Geocoded to: {lat}, {lng} in {primary_zone})\n"
        f"Affected Radius: {radius_km} km\n"
        f"Primary Zones: {affected_zones_list}"
    )
    
    llm_analysis = {}
    try:
        llm_res = call_llm(system_prompt, user_msg)
        llm_analysis = json.loads(llm_res)
    except Exception as e:
        print(f"LLM Parsing failed in Geo Impact Agent: {e}")
        # Local fallback details
        llm_analysis = {
            "critically_affected_areas": [{"name": location, "risk_level": "CRITICAL"}],
            "evacuation_corridors": [f"{location} North Corridor", f"{location} South Corridor"],
            "alternate_routes": ["Use alternative link roads to bypass the incident site."],
            "hospitals_in_range": ["Mayo Hospital", "Jinnah Hospital"],
            "fire_stations_in_range": ["Rescue 1122 Local Station"]
        }
        
    # 4. Load emergency resources and filter those in range or zone
    responder_units = []
    try:
        with open(RESOURCES_PATH, "r", encoding="utf-8") as f:
            resources = json.load(f).get("resources", [])
            for res in resources:
                dist = get_haversine_distance(lat, lng, res["lat"], res["lng"])
                # Responders in the same zone or within 5km are considered available for response
                if res["zone"] in affected_zones_list or dist <= 5.0:
                    res_copy = res.copy()
                    res_copy["distance_km"] = round(dist, 2)
                    responder_units.append(res_copy)
    except Exception as e:
        print(f"Error loading resources in geo agent: {e}")
        
    # 5. Generate evacuation polylines and polygon coordinates
    raw_evac_coords = get_evacuation_routes(lat, lng)
    evacuation_corridors_text = llm_analysis.get("evacuation_corridors", ["Evacuation Route A", "Evacuation Route B"])
    
    evacuation_routes_list = []
    for i, coords in enumerate(raw_evac_coords):
        name = evacuation_corridors_text[i] if i < len(evacuation_corridors_text) else f"Evacuation Route {i+1}"
        evacuation_routes_list.append({
            "name": name,
            "coords": coords
        })
        
    impact_polygon = generate_circle_polygon(lat, lng, radius_km)
    
    geo_impact = GeoImpact(
        affected_zones=affected_zones_list,
        evacuation_routes=evacuation_routes_list,
        responder_locations=responder_units,
        map_center_lat=lat,
        map_center_lng=lng,
        impact_polygon_coords=impact_polygon,
        impact_analysis=llm_analysis
    )
    
    return geo_impact.to_dict()
