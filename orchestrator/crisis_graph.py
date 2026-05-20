import time
from datetime import datetime
from typing import TypedDict, List, Dict, Any, Generator

from agents.signal_ingestion_agent import ingest_signal
from agents.crisis_detection_agent import detect_crisis
from agents.geo_impact_agent import geo_analyze_impact
from agents.response_planning_agent import plan_response
from agents.citizen_alert_agent import generate_citizen_alerts

class CrisisState(TypedDict):
    raw_input: str
    signal_payload: dict
    crisis_event: dict
    geo_impact: dict
    response_plan: dict
    citizen_alert: dict
    workflow_log: List[str]
    execution_status: str
    timestamp: str

# 1. Define nodes
def node_ingest_signal(state: CrisisState) -> Dict[str, Any]:
    start_time = time.time()
    raw_input = state["raw_input"]
    
    # Run Agent
    payload = ingest_signal(raw_input)
    
    elapsed_ms = int((time.time() - start_time) * 1000)
    loc = payload.get("location", "Unknown")
    lang = payload.get("language", "Unknown")
    
    log = f"[Signal Ingestion] Normalized Roman Urdu, extracted location: {loc}, language: {lang} | Status: OK | Time: {elapsed_ms}ms"
    
    # Return updates
    return {
        "signal_payload": payload,
        "workflow_log": state["workflow_log"] + [log]
    }

def node_detect_crisis(state: CrisisState) -> Dict[str, Any]:
    start_time = time.time()
    payload = state["signal_payload"]
    
    # Run Agent
    event = detect_crisis(payload)
    
    elapsed_ms = int((time.time() - start_time) * 1000)
    ctype = event.get("crisis_type", "Unknown")
    severity = event.get("severity", "MEDIUM")
    conf = event.get("confidence_score", 0.0)
    
    log = f"[Crisis Detection] Classified type: {ctype}, severity: {severity}, confidence: {conf:.2f} | Status: OK | Time: {elapsed_ms}ms"
    
    return {
        "crisis_event": event,
        "workflow_log": state["workflow_log"] + [log]
    }

def node_analyze_geo(state: CrisisState) -> Dict[str, Any]:
    start_time = time.time()
    event = state["crisis_event"]
    
    # Run Agent
    geo_impact = geo_analyze_impact(event)
    
    elapsed_ms = int((time.time() - start_time) * 1000)
    zones = ", ".join(geo_impact.get("affected_zones", []))
    routes_count = len(geo_impact.get("evacuation_routes", []))
    
    log = f"[Geo-Impact Analysis] Affected zones: {zones}, evacuation routes: {routes_count} | Status: OK | Time: {elapsed_ms}ms"
    
    return {
        "geo_impact": geo_impact,
        "workflow_log": state["workflow_log"] + [log]
    }

def node_plan_response(state: CrisisState) -> Dict[str, Any]:
    start_time = time.time()
    event = state["crisis_event"]
    geo_impact = state["geo_impact"]
    
    # Run Agent
    plan = plan_response(event, geo_impact)
    
    elapsed_ms = int((time.time() - start_time) * 1000)
    eta = plan.get("estimated_response_time_minutes", 0)
    priority = plan.get("priority_score", 0)
    units_count = len(plan.get("resource_deployment", []))
    
    log = f"[Response Planning] ETA: {eta} mins, priority: {priority}/10, deployed units: {units_count} | Status: OK | Time: {elapsed_ms}ms"
    
    return {
        "response_plan": plan,
        "workflow_log": state["workflow_log"] + [log]
    }

def node_generate_alert(state: CrisisState) -> Dict[str, Any]:
    start_time = time.time()
    event = state["crisis_event"]
    geo_impact = state["geo_impact"]
    plan = state["response_plan"]
    
    # Run Agent
    alerts = generate_citizen_alerts(event, geo_impact, plan)
    
    elapsed_ms = int((time.time() - start_time) * 1000)
    
    log = f"[Citizen Alerting] Generated multilingual alerts, evacuation plans, and instructions | Status: OK | Time: {elapsed_ms}ms"
    
    return {
        "citizen_alert": alerts,
        "execution_status": "complete",
        "workflow_log": state["workflow_log"] + [log]
    }

# 2. Build LangGraph Graph (with robust pure Python fallback)
class SimplePythonStateGraph:
    """
    Fallback orchestrator that implements the LangGraph interface 
    and behaves identically to StateGraph.
    """
    def __init__(self, state_schema):
        self.nodes = {}
        self.entry_point = None
        self.finish_point = None
        self.edges = {}
        
    def add_node(self, name: str, func):
        self.nodes[name] = func
        
    def add_edge(self, start: str, end: str):
        self.edges[start] = end
        
    def set_entry_point(self, name: str):
        self.entry_point = name
        
    def set_finish_point(self, name: str):
        self.finish_point = name
        
    def compile(self):
        return CompiledGraph(self)

class CompiledGraph:
    def __init__(self, graph):
        self.graph = graph
        
    def invoke(self, state: dict) -> dict:
        curr_state = state.copy()
        curr_node = self.graph.entry_point
        
        while curr_node and curr_node != "__end__":
            node_func = self.graph.nodes[curr_node]
            updates = node_func(curr_state)
            curr_state.update(updates)
            
            # Move to next node
            curr_node = self.graph.edges.get(curr_node)
            if not curr_node:
                break
                
        return curr_state
        
    def stream(self, state: dict) -> Generator[Dict[str, Any], None, None]:
        curr_state = state.copy()
        curr_node = self.graph.entry_point
        
        while curr_node and curr_node != "__end__":
            node_func = self.graph.nodes[curr_node]
            updates = node_func(curr_state)
            curr_state.update(updates)
            
            # Yield node name and updates
            yield {curr_node: updates}
            
            # Move to next node
            curr_node = self.graph.edges.get(curr_node)
            if not curr_node:
                break

# Attempt to load langgraph. If it fails, use fallback.
try:
    from langgraph.graph import StateGraph, START, END
    
    # Initialize real LangGraph
    builder = StateGraph(CrisisState)
    builder.add_node("ingest_signal", node_ingest_signal)
    builder.add_node("detect_crisis", node_detect_crisis)
    builder.add_node("analyze_geo", node_analyze_geo)
    builder.add_node("plan_response", node_plan_response)
    builder.add_node("generate_alert", node_generate_alert)
    
    builder.add_edge(START, "ingest_signal")
    builder.add_edge("ingest_signal", "detect_crisis")
    builder.add_edge("detect_crisis", "analyze_geo")
    builder.add_edge("analyze_geo", "plan_response")
    builder.add_edge("plan_response", "generate_alert")
    builder.add_edge("generate_alert", END)
    
    graph_app = builder.compile()
    print("Successfully built graph using LangGraph.")
    
except Exception as e:
    print(f"LangGraph build failed/unavailable: {e}. Falling back to custom graph state engine.")
    
    # Build Fallback Graph
    builder = SimplePythonStateGraph(CrisisState)
    builder.add_node("ingest_signal", node_ingest_signal)
    builder.add_node("detect_crisis", node_detect_crisis)
    builder.add_node("analyze_geo", node_analyze_geo)
    builder.add_node("plan_response", node_plan_response)
    builder.add_node("generate_alert", node_generate_alert)
    
    builder.set_entry_point("ingest_signal")
    builder.add_edge("ingest_signal", "detect_crisis")
    builder.add_edge("detect_crisis", "analyze_geo")
    builder.add_edge("analyze_geo", "plan_response")
    builder.add_edge("plan_response", "generate_alert")
    builder.add_edge("generate_alert", "__end__")
    
    graph_app = builder.compile()

def run_crisis_pipeline(raw_text: str) -> Generator[Dict[str, Any], None, None]:
    """
    Run the entire crisis coordination engine.
    Yields intermediate states for real-time UI logging.
    """
    initial_state = CrisisState(
        raw_input=raw_text,
        signal_payload={},
        crisis_event={},
        geo_impact={},
        response_plan={},
        citizen_alert={},
        workflow_log=[],
        execution_status="running",
        timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    )
    
    # Stream updates
    for event in graph_app.stream(initial_state):
        yield event
