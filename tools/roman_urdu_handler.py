import re
import json
from .groq_client import call_llm

LAHORE_LANDMARKS = [
    "johar town", "gulberg", "dha", "emporium", "emporium mall", "liberty", 
    "anarkali", "anarkali bazaar", "cavalry ground", "model town", "shahdara", 
    "ravi road", "mall road", "ferozepur road", "samanabad", "shalimar", 
    "wapda town", "ichhra", "mughalpura", "baghbanpura", "township", "green town", 
    "sabzazar", "allama iqbal town", "garhi shahu", "badami bagh", "shimla pahari", 
    "barkat market", "gaddafi stadium", "mm alam road", "cavalry", "model town underpass",
    "liberty market", "yateem khana", "chauburji", "charing cross", "shalamar gardens"
]

TRANSLITERATION_DICT = {
    "pani": "water/flood",
    "aag": "fire",
    "bhar gaya": "overflowed/flooded",
    "band ho gaya": "blocked/closed",
    "hadsa": "accident",
    "garam": "hot/heatwave",
    "bijli": "electricity/transformer",
    "gas": "gas leak",
    "rasta": "road/route",
    "jam": "traffic jam",
    "phansa": "stuck/trapped",
    "phans": "stuck/trapped",
    "phansi": "stuck/trapped",
    "madad": "help needed",
    "ambulance chahiye": "ambulance required",
    "dhamaka": "explosion/blast",
    "dhuan": "smoke",
    "gari": "car",
    "gaariyan": "cars/vehicles",
    "gaarian": "cars/vehicles",
    "tabahi": "destruction",
    "zakhmi": "injured",
    "marr": "died/collapsed",
    "bhagam bhag": "stampede/chaos",
    "current": "electric shock/current",
    "taar": "wire/cable",
    "gira": "fell/collapsed",
    "gir": "fall/collapse",
    "gire": "fell/collapsed",
    "road": "road",
    "chhat": "roof",
    "shola": "flame",
    "sholay": "flames",
    "khauf": "fear/panic",
    "tufan": "storm",
    "andar": "inside",
    "bahir": "outside",
    "deewar": "wall",
    "hospital": "hospital",
    "police": "police",
    "shor": "noise/chaos",
    "tuta": "broken",
    "toot": "break",
    "bhang": "ruptured",
    "mukammal": "complete",
    "band": "closed",
    "kharab": "broken/bad",
    "tabah": "destroyed",
    "khraab": "broken/bad",
    "jhagrah": "fight/riot",
    "masla": "problem",
    "pareshani": "worry/emergency",
    "moshkil": "difficulty/emergency"
}

def normalize_text(text: str) -> str:
    """Normalize text by converting to lowercase and removing special chars."""
    text = text.lower()
    text = re.sub(r'[^\w\s]', ' ', text)
    return ' '.join(text.split())

def calculate_rule_confidence(text: str) -> float:
    """
    Calculate confidence score based on the fraction of content words matched
    by transliteration dictionary or known landmarks.
    """
    normalized = normalize_text(text)
    words = normalized.split()
    if not words:
        return 1.0
        
    matched_count = 0
    # Check for multi-word phrases first
    temp_text = normalized
    
    # 1. Check landmarks (can be multi-word)
    for landmark in LAHORE_LANDMARKS:
        if landmark in temp_text:
            matched_count += len(landmark.split())
            temp_text = temp_text.replace(landmark, "")
            
    # 2. Check transliteration phrases
    for urdu_phrase in TRANSLITERATION_DICT.keys():
        if urdu_phrase in temp_text:
            matched_count += len(urdu_phrase.split())
            temp_text = temp_text.replace(urdu_phrase, "")
            
    # Count how many total words were matched
    words_left = temp_text.split()
    total_words = len(words)
    unmatched_words = len(words_left)
    matched_words = total_words - unmatched_words
    
    confidence = matched_words / total_words if total_words > 0 else 0.0
    return confidence

def translate_via_groq(text: str) -> str:
    """Fallback LLM call to translate Roman Urdu to English."""
    system_prompt = (
        "You are an expert translator specializing in Roman Urdu to English. "
        "Translate this Roman Urdu emergency message to English. "
        "Keep location names unchanged (e.g. Johar Town, Gulberg, DHA, Emporium Mall). "
        "Return a JSON object with a single key 'translation'. "
        "Do not include any explanation or extra text outside the JSON."
    )
    user_msg = f"Message to translate: '{text}'"
    try:
        res = call_llm(system_prompt, user_msg)
        parsed = json.loads(res)
        return parsed.get("translation", text)
    except Exception as e:
        print(f"Error in Roman Urdu translation fallback: {e}")
        # Return a simple word-by-word fallback if LLM fails
        return rule_based_translate(text)

def rule_based_translate(text: str) -> str:
    """Simple dictionary translation fallback."""
    normalized = normalize_text(text)
    words = normalized.split()
    translated_words = []
    
    # Check for multi-word phrases
    i = 0
    while i < len(words):
        # Try two words first
        if i < len(words) - 1:
            two_words = f"{words[i]} {words[i+1]}"
            if two_words in TRANSLITERATION_DICT:
                translated_words.append(TRANSLITERATION_DICT[two_words])
                i += 2
                continue
        
        # Try one word
        word = words[i]
        if word in TRANSLITERATION_DICT:
            translated_words.append(TRANSLITERATION_DICT[word])
        else:
            # Preserve landmarks or english words
            translated_words.append(word)
        i += 1
        
    return " ".join(translated_words)

def process_roman_urdu(text: str) -> dict:
    """
    Normalizes Roman Urdu, determines rule confidence, and uses Groq translation if needed.
    Returns:
        dict: {
            "original": text,
            "confidence": float,
            "translation": str,
            "keywords": list of strings matching TRANSLITERATION_DICT
        }
    """
    confidence = calculate_rule_confidence(text)
    
    # Extract keywords
    normalized = normalize_text(text)
    matched_keywords = []
    for k, v in TRANSLITERATION_DICT.items():
        if k in normalized:
            # Append the English translation concept as keyword
            matched_keywords.append(v.split('/')[0])
            
    # Evade empty keyword lists
    matched_keywords = list(set(matched_keywords))
    
    # If confidence is high, we can use rule-based translation,
    # otherwise (or for high-stakes accuracy) we fall back to Groq
    if confidence >= 0.7:
        translation = rule_based_translate(text)
    else:
        translation = translate_via_groq(text)
        
    return {
        "original": text,
        "confidence": confidence,
        "translation": translation,
        "keywords": matched_keywords
    }
