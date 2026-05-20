import json
import subprocess
import sys
from dataclasses import dataclass, asdict
from typing import List, Optional
from tools.roman_urdu_handler import process_roman_urdu
from tools.groq_client import call_llm

def check_embedding_library_safe() -> bool:
    """Check in a separate process if sentence_transformers can be imported safely without crashing the interpreter."""
    try:
        res = subprocess.run(
            [sys.executable, "-c", "import sentence_transformers"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=3
        )
        return res.returncode == 0
    except BaseException:
        return False

# Initialize embedding function based on safety check
if check_embedding_library_safe():
    try:
        from sentence_transformers import SentenceTransformer
        _model = None
        def compute_embedding(text: str) -> List[float]:
            global _model
            if _model is None:
                _model = SentenceTransformer('all-MiniLM-L6-v2')
            return _model.encode(text).tolist()
    except BaseException as e:
        print(f"Warning: sentence-transformers import failed ({e}). Using mock embeddings.")
        def compute_embedding(text: str) -> List[float]:
            import random
            random.seed(hash(text))
            return [random.uniform(-1.0, 1.0) for _ in range(384)]
else:
    print("Warning: sentence-transformers is unsafe or unavailable. Using mock embeddings.")
    def compute_embedding(text: str) -> List[float]:
        import random
        random.seed(hash(text))
        return [random.uniform(-1.0, 1.0) for _ in range(384)]

@dataclass
class SignalPayload:
    location: str
    keywords: List[str]
    language: str
    translation: str
    embedding: List[float]

    def to_dict(self):
        return asdict(self)

def ingest_signal(raw_text: str) -> dict:
    """
    Ingest Raw Signal (Roman Urdu/English/Mixed), normalizes, geocodes landmarks,
    extracts keywords, translates to English, computes embeddings, and returns SignalPayload.
    """
    # 1. Normalize and translate Roman Urdu if present
    normalized_res = process_roman_urdu(raw_text)
    translation = normalized_res["translation"]
    
    # 2. Get embeddings (local)
    embedding = compute_embedding(raw_text)
    
    # 3. Call Groq for structured extraction
    system_prompt = (
        "You are a crisis signal parser for Lahore, Pakistan. "
        "Your task is to analyze the text and extract specific crisis information. "
        "Identify the location (specific area, road, or landmark in Lahore), "
        "emergency keywords, language, and translation. "
        "Return a JSON object with the following fields:\n"
        "- location (string, e.g., 'Johar Town', 'Liberty Market', etc.)\n"
        "- crisis_keywords (array of strings, e.g., ['flood', 'traffic', 'stuck'])\n"
        "- language_detected (string: 'roman_urdu' | 'english' | 'mixed')\n"
        "- raw_translation (string, English translation of the raw message)\n\n"
        "Return ONLY valid JSON. No explanations, no backticks, no notes."
    )
    
    user_msg = f"Raw text: {raw_text}\nTranslated context: {translation}"
    
    extracted_data = {}
    try:
        llm_res = call_llm(system_prompt, user_msg)
        extracted_data = json.loads(llm_res)
    except Exception as e:
        print(f"LLM Parsing failed in Signal Ingestion Agent: {e}")
        # Fallback to local rule-based extraction
        extracted_data = {
            "location": normalized_res.get("location", "Lahore"),
            "crisis_keywords": normalized_res.get("keywords", ["crisis"]),
            "language_detected": "roman_urdu" if normalized_res["confidence"] > 0.5 else "english",
            "raw_translation": translation
        }
        
    # Standardize output
    payload = SignalPayload(
        location=extracted_data.get("location", "Lahore"),
        keywords=extracted_data.get("crisis_keywords", []),
        language=extracted_data.get("language_detected", "unknown"),
        translation=extracted_data.get("raw_translation", translation),
        embedding=embedding
    )
    
    return payload.to_dict()
