import sys
import os

# Adjust path to find modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tools.roman_urdu_handler import process_roman_urdu
from tools.groq_client import call_llm
from orchestrator.crisis_graph import run_crisis_pipeline

def test_roman_urdu_handler():
    print("Testing Roman Urdu Handler...")
    text = "Johar Town mein pani bhar gaya near Emporium Mall, gaariyan phans gayi hain"
    res = process_roman_urdu(text)
    print(f"Original: {res['original']}")
    print(f"Confidence: {res['confidence']}")
    print(f"Translation: {res['translation']}")
    print(f"Keywords: {res['keywords']}")
    assert len(res["keywords"]) > 0
    print("Roman Urdu Handler test passed!\n")

def test_groq_connection():
    print("Testing Groq LLM Client Connection...")
    sys_prompt = "You are a helpful assistant. Return ONLY a JSON object with one key 'status' equal to 'OK'."
    user_msg = "Hello! Verify connection."
    try:
        res = call_llm(sys_prompt, user_msg)
        print(f"Response: {res}")
        assert "status" in res
        print("Groq connection test passed!\n")
    except Exception as e:
        print(f"Groq connection test failed: {e}")
        print("Ensure GROQ_API_KEY is correct in .env\n")

def test_full_pipeline():
    print("Testing Full Multi-Agent Graph Pipeline...")
    raw_input = "Johar Town mein pani bhar gaya near Emporium Mall, gaariyan phans gayi hain"
    
    events = list(run_crisis_pipeline(raw_input))
    print(f"Pipeline executed {len(events)} steps.")
    
    # Get the final state (last item returned)
    last_event = events[-1]
    node_name = list(last_event.keys())[0]
    final_state = last_event[node_name]
    
    print("\nWorkflow Logs:")
    for log in final_state.get("workflow_log", []):
        print(f"- {log}")
        
    print("\nCrisis Event:")
    print(final_state.get("crisis_event"))
    
    print("\nResponse Plan Immediate Actions:")
    print(final_state.get("response_plan", {}).get("immediate_actions"))
    
    assert final_state.get("execution_status") == "complete"
    print("Full pipeline test completed successfully!\n")

if __name__ == "__main__":
    print("=== STARTING AGENT TESTS ===\n")
    test_roman_urdu_handler()
    # Skip Groq connection and full pipeline tests if key is missing or invalid
    if os.getenv("GROQ_API_KEY") and "gsk_" in os.getenv("GROQ_API_KEY"):
        test_groq_connection()
        test_full_pipeline()
    else:
        print("Skipping LLM tests because GROQ_API_KEY is not set or placeholder.")
    print("=== ALL TESTS FINISHED ===")
