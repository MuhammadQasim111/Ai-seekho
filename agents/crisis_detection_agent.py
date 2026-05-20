import json
import os
from dataclasses import dataclass, asdict
from tools.groq_client import call_llm

ZONES_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "lahore_zones.json")

@dataclass
class CrisisEvent:
    crisis_type: str
    severity: str
    confidence_score: float
    affected_radius_km: float
    reasoning: str
    location: str
    verified: bool

    def to_dict(self):
        return asdict(self)

def load_zones() -> list:
    try:
        with open(ZONES_PATH, "r", encoding="utf-8") as f:
            return json.load(f).get("zones", [])
    except Exception as e:
        print(f"Error loading zones in detection agent: {e}")
        return []

def detect_crisis(signal_payload: dict) -> dict:
    """
    Classifies the crisis type, severity, confidence, and radius.
    Validates the location using lahore_zones.json.
    Applies rule-based overrides.
    """
    location = signal_payload.get("location", "Lahore")
    translation = signal_payload.get("translation", "")
    keywords = signal_payload.get("keywords", [])
    
    # 1. Load zones and validate location
    zones = load_zones()
    location_exists = False
    loc_lower = location.lower()
    
    for zone in zones:
        if zone["name"].lower() in loc_lower or loc_lower in zone["name"].lower():
            location_exists = True
            break
        for landmark in zone["landmarks"]:
            if landmark in loc_lower or loc_lower in landmark:
                location_exists = True
                break
                
    # 2. Call Groq LLM to classify crisis details
    system_prompt = (
        "You are an urban crisis classifier for Lahore, Pakistan. "
        "Based on the parsed emergency signal and translation, you must classify the event. "
        "Determine the crisis type, severity, confidence score, and affected radius in kilometers. "
        "Allowed crisis types: [flood, fire, traffic_collapse, transformer_explosion, gas_leak, heatwave, infrastructure_failure, accident]\n"
        "Allowed severity levels: [LOW, MEDIUM, HIGH, CRITICAL]\n"
        "Confidence score must be a float between 0.0 and 1.0.\n"
        "Affected radius must be an estimated float in km (e.g. 0.5, 1.5, 3.0).\n"
        "Reasoning must be exactly a 2-sentence explanation of your classification.\n\n"
        "Return a JSON object with these exact keys:\n"
        "- crisis_type\n"
        "- severity\n"
        "- confidence_score\n"
        "- affected_radius_km\n"
        "- reasoning\n\n"
        "Return ONLY valid JSON. Do not include any formatting or other text."
    )
    
    user_msg = f"Location: {location}\nKeywords: {keywords}\nTranslated Emergency Text: {translation}"
    
    detected_data = {}
    try:
        llm_res = call_llm(system_prompt, user_msg)
        detected_data = json.loads(llm_res)
    except Exception as e:
        print(f"Error in Groq classification: {e}")
        # Local keyword-based fallback if LLM fails
        detected_data = {
            "crisis_type": "accident" if "accident" in keywords or "hadsa" in translation else "flood" if "flood" in keywords else "traffic_collapse",
            "severity": "HIGH",
            "confidence_score": 0.5,
            "affected_radius_km": 1.5,
            "reasoning": "Fallback classification triggered. Local keyword match identified potential incident."
        }
        
    # Get values from LLM response
    crisis_type = detected_data.get("crisis_type", "accident")
    severity = detected_data.get("severity", "MEDIUM")
    confidence = float(detected_data.get("confidence_score", 0.5))
    radius = float(detected_data.get("affected_radius_km", 1.0))
    reasoning = detected_data.get("reasoning", "Classification completed successfully.")
    
    # 3. Apply rule-based overrides
    # If location could not be validated in lahore_zones, reduce confidence score slightly
    if not location_exists:
        confidence = max(0.1, confidence - 0.2)
        reasoning += " Note: Location could not be verified against the official Lahore landmarks database."
        
    # Rule-based override: if confidence < 0.6, flag as UNVERIFIED and downgrade severity
    verified = True
    if confidence < 0.6:
        verified = False
        severity = "LOW"  # Flag as low/unverified until dispatched
        reasoning += " [UNVERIFIED SIGNAL: Low confidence alert details, flagged for emergency verification patrol.]"

    crisis_event = CrisisEvent(
        crisis_type=crisis_type,
        severity=severity,
        confidence_score=confidence,
        affected_radius_km=radius,
        reasoning=reasoning,
        location=location,
        verified=verified
    )
    
    return crisis_event.to_dict()
