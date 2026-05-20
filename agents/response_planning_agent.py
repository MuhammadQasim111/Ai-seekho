import json
import os
from dataclasses import dataclass, asdict
from typing import List, Dict
from tools.groq_client import call_llm

RESOURCES_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "emergency_resources.json")

@dataclass
class ResponsePlan:
    immediate_actions: List[str]
    resource_deployment: List[dict] # Contains {"unit_id": str, "type": str, "destination": str, "role": str}
    estimated_response_time_minutes: int
    coordination_message: str
    priority_score: int
    deployed_units: List[str]

    def to_dict(self):
        return asdict(self)

def plan_response(crisis_event: dict, geo_impact: dict) -> dict:
    """
    Coordinates emergency response planning.
    Selects available units, calls Groq LLM to formulate deployment details and actions,
    and updates emergency resources state.
    """
    crisis_type = crisis_event.get("crisis_type", "accident")
    location = crisis_event.get("location", "Lahore")
    severity = crisis_event.get("severity", "MEDIUM")
    
    affected_zones = geo_impact.get("affected_zones", ["Central Lahore Zone"])
    available_responders = geo_impact.get("responder_locations", [])
    
    # Filter only available responders to display to LLM
    available_units_for_llm = [
        {
            "id": res["id"],
            "type": res["type"],
            "operator": res["operator"],
            "distance_km": res.get("distance_km", 99.9),
            "status": res["status"]
        } for res in available_responders if res["status"] == "AVAILABLE"
    ]
    
    # If no local units are available, get the complete list from emergency_resources.json
    if not available_units_for_llm:
        try:
            with open(RESOURCES_PATH, "r", encoding="utf-8") as f:
                all_res = json.load(f).get("resources", [])
                available_units_for_llm = [
                    {"id": r["id"], "type": r["type"], "operator": r["operator"], "status": r["status"]}
                    for r in all_res if r["status"] == "AVAILABLE"
                ]
        except Exception as e:
            print(f"Error loading global resources: {e}")
            
    # 2. Call Groq LLM to formulate response plan
    system_prompt = (
        "You are an emergency response commander for Lahore, Pakistan. "
        "Create a response plan based on the crisis event, severity, location, affected zones, "
        "and available emergency units.\n\n"
        "Return a JSON object with these exact keys:\n"
        "- immediate_actions (array of 3 specific actions to be taken in the first 15 minutes)\n"
        "- resource_deployment (array of objects, each representing a deployment. "
        "Each object must have 'unit_id', 'type', 'destination' [street/area in Lahore], and 'role' [e.g., traffic control, evacuation, first aid])\n"
        "- estimated_response_time_minutes (integer, estimated response ETA)\n"
        "- coordination_message (string, radio dispatch message, formal and professional in English, e.g. 'ALL STATIONS: Report of flood at Johar Town...')\n"
        "- priority_score (integer from 1 to 10, where 10 is highest emergency priority)\n\n"
        "Choose units from the provided available list. Do not invent new unit IDs unless no units are provided. "
        "Return ONLY valid JSON. No explanations, notes, or code blocks."
    )
    
    user_msg = (
        f"Crisis: {crisis_type} at {location}\n"
        f"Severity: {severity}\n"
        f"Affected Zones: {affected_zones}\n"
        f"Available Resources: {json.dumps(available_units_for_llm)}"
    )
    
    plan_data = {}
    try:
        llm_res = call_llm(system_prompt, user_msg)
        plan_data = json.loads(llm_res)
    except Exception as e:
        print(f"LLM Response Planning failed: {e}")
        # Local fallback
        deployed_ids = [u["id"] for u in available_units_for_llm[:2]]
        plan_data = {
            "immediate_actions": [
                "Establish perimeter around incident site.",
                "Notify local emergency services (Rescue 1122).",
                "Initiate local traffic redirection."
            ],
            "resource_deployment": [
                {"unit_id": u["id"], "type": u["type"], "destination": location, "role": "Primary Response"}
                for u in available_units_for_llm[:2]
            ],
            "estimated_response_time_minutes": 15,
            "coordination_message": f"DISPATCH: Crisis {crisis_type} at {location}. Deploying units. ETA 15 mins.",
            "priority_score": 7
        }
        
    # Extract deployed unit IDs to update resource status
    deployments = plan_data.get("resource_deployment", [])
    deployed_unit_ids = [d.get("unit_id") for d in deployments if d.get("unit_id")]
    
    # 3. Simulate resource allocation by updating resources in-memory/in file
    # We will read emergency_resources.json, update statuses, and write it back
    # (Streamlit can reset this state between simulator runs)
    try:
        if os.path.exists(RESOURCES_PATH):
            with open(RESOURCES_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
            resources = data.get("resources", [])
            for res in resources:
                if res["id"] in deployed_unit_ids:
                    res["status"] = "DEPLOYED"
            with open(RESOURCES_PATH, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
    except Exception as e:
        print(f"Error writing resource updates: {e}")
        
    plan = ResponsePlan(
        immediate_actions=plan_data.get("immediate_actions", []),
        resource_deployment=deployments,
        estimated_response_time_minutes=int(plan_data.get("estimated_response_time_minutes", 10)),
        coordination_message=plan_data.get("coordination_message", ""),
        priority_score=int(plan_data.get("priority_score", 5)),
        deployed_units=deployed_unit_ids
    )
    
    return plan.to_dict()
