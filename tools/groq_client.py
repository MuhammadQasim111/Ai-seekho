from openai import OpenAI
import os
from dotenv import load_dotenv

# Load env variables from root directory
load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))
# Also load generic env
load_dotenv()

client = OpenAI(
    base_url="https://api.groq.com/openai/v1",
    api_key=os.getenv("GROQ_API_KEY")
)

def call_llm(system_prompt: str, user_message: str, 
             temperature: float = 0.3) -> str:
    """
    Call Groq LLM using OpenAI SDK with fallback options if the requested model is unavailable.
    """
    models_to_try = [
        "llama-4-scout-17b-16e-instruct",
        "llama-3.3-70b-versatile",
        "llama-3.1-70b-versatile",
        "llama3-70b-8192",
        "llama-3.1-8b-instant",
    ]
    
    last_error = None
    for model in models_to_try:
        try:
            response = client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_message}
                ],
                temperature=temperature,
                max_tokens=1000,
                response_format={"type": "json_object"}  
            )
            return response.choices[0].message.content
        except Exception as e:
            last_error = e
            # Try next model
            print(f"Model {model} failed: {e}. Trying next model in list...")
            continue
            
    # If all models fail, raise the last exception
    raise last_error
