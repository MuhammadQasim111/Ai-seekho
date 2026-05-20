import json
from dataclasses import dataclass, asdict
from typing import List
from tools.groq_client import call_llm

@dataclass
class CitizenAlert:
    sms_alert_english: str
    sms_alert_urdu_roman: str
    social_media_post: str
    evacuation_instructions: List[str]
    do_not_do_list: List[str]

    def to_dict(self):
        return asdict(self)

def generate_citizen_alerts(crisis_event: dict, geo_impact: dict, response_plan: dict) -> dict:
    """
    Generates public safety alerts, social media announcements, evacuation instructions,
    and warnings for citizens in both English and Roman Urdu.
    """
    crisis_type = crisis_event.get("crisis_type", "accident")
    location = crisis_event.get("location", "Lahore")
    severity = crisis_event.get("severity", "MEDIUM")
    
    evacuation_corridors = [route.get("name", "") for route in geo_impact.get("evacuation_routes", [])]
    alternate_routes = geo_impact.get("impact_analysis", {}).get("alternate_routes", [])
    
    # 1. Call Groq LLM to generate citizen alert details
    system_prompt = (
        "You are a public safety communicator for Lahore, Pakistan. "
        "Create emergency alerts and evacuation messages for the citizens of Lahore regarding this crisis.\n\n"
        "Return a JSON object with these exact keys:\n"
        "- sms_alert_english (string, max 160 chars, highly urgent, e.g. 'EMERGENCY: Flood near Johar Town. Avoid main boulevards. Evacuate to safe zones.')\n"
        "- sms_alert_urdu_roman (string, max 160 chars, Roman Urdu/Urdu written in English script, urgent tone, e.g. 'AHTIYAT: Johar Town me pani bhar gaya hai. Emporium Road se bachein.')\n"
        "- social_media_post (string, max 280 chars, informative, include hashtags #LahoreTraffic #Rescue1122)\n"
        "- evacuation_instructions (array of 3 short step-by-step instructions for safety)\n"
        "- do_not_do_list (array of 3 warning behaviors citizens must avoid in this specific crisis)\n\n"
        "Return ONLY valid JSON. Do not include markdown codeblocks or comments."
    )
    
    user_msg = (
        f"Crisis: {crisis_type} at {location}\n"
        f"Severity: {severity}\n"
        f"Suggested Evacuation Corridors: {evacuation_corridors}\n"
        f"Alternate Traffic Routes: {alternate_routes}"
    )
    
    alert_data = {}
    try:
        llm_res = call_llm(system_prompt, user_msg)
        alert_data = json.loads(llm_res)
    except Exception as e:
        print(f"LLM Citizen Alert generation failed: {e}")
        # Local fallback
        alert_data = {
            "sms_alert_english": f"ALERT: {crisis_type.replace('_', ' ').upper()} reported at {location}. Stay safe and follow rescue workers' instructions.",
            "sms_alert_urdu_roman": f"KHABARDAR: {location} par {crisis_type.replace('_', ' ')} ka khatra hai. Rescue teams ki hidayat par amal karein.",
            "social_media_post": f"Emergency Alert: A {crisis_type.replace('_', ' ')} has been reported at {location}, Lahore. Emergency response has been dispatched. Please avoid the area. #LahoreCrisis #Rescue1122",
            "evacuation_instructions": [
                "Stay calm and follow local law enforcement directions.",
                "Move away from the immediate incident area toward designated evacuation corridors.",
                "Keep emergency phone lines clear for rescue services."
            ],
            "do_not_do_list": [
                "Do not drive through deep water or smoke.",
                "Do not crowd the incident site to take photos or videos.",
                "Do not spread unverified rumors on social media."
            ]
        }
        
    alerts = CitizenAlert(
        sms_alert_english=alert_data.get("sms_alert_english", ""),
        sms_alert_urdu_roman=alert_data.get("sms_alert_urdu_roman", ""),
        social_media_post=alert_data.get("social_media_post", ""),
        evacuation_instructions=alert_data.get("evacuation_instructions", []),
        do_not_do_list=alert_data.get("do_not_do_list", [])
    )
    
    return alerts.to_dict()
