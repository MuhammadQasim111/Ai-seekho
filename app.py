import streamlit as st
import time
import json
import os
from datetime import datetime

# Set page config at the very beginning
st.set_page_config(
    page_title="RaahatBot — Lahore Urban Crisis Intelligence System",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Imports from project modules
from ui.components import inject_custom_css, render_agent_status, render_metric_card, render_sms_preview, render_trace_log
from ui.map_renderer import render_crisis_map
from orchestrator.crisis_graph import run_crisis_pipeline
from tools.event_simulator import EventSimulator

# Load Custom CSS styling
inject_custom_css()

# Initialize simulator and session state
if "simulator" not in st.session_state:
    st.session_state.simulator = EventSimulator()

if "agent_statuses" not in st.session_state:
    st.session_state.agent_statuses = {
        "Signal Ingestion": "idle",
        "Crisis Detection": "idle",
        "Geo-Impact": "idle",
        "Response Planning": "idle",
        "Citizen Alert": "idle"
    }

if "workflow_logs" not in st.session_state:
    st.session_state.workflow_logs = []

if "current_state" not in st.session_state:
    st.session_state.current_state = {
        "signal_payload": {},
        "crisis_event": {},
        "geo_impact": {},
        "response_plan": {},
        "citizen_alert": {}
    }

if "raw_input_text" not in st.session_state:
    st.session_state.raw_input_text = ""

if "trigger_analysis" not in st.session_state:
    st.session_state.trigger_analysis = False

# Layout Structure: Sidebar for Title & Controls, then Main columns
# Sidebar / Left Panel (30% equivalent width via sidebar)
with st.sidebar:
    st.markdown("<h1 style='color:#00ff87; margin-bottom: 0px;'>RaahatBot</h1>", unsafe_allow_html=True)
    st.markdown("<div style='color:#9ca3af; font-size:13px; margin-bottom: 20px;'>Lahore Crisis Intelligence System</div>", unsafe_allow_html=True)
    
    # Input Area
    input_placeholder = st.empty()
    raw_input = input_placeholder.text_input(
        "Enter emergency report (Roman Urdu or English)",
        value=st.session_state.raw_input_text,
        key="raw_input_text_box"
    )
    
    # Track text change
    if raw_input != st.session_state.raw_input_text:
        st.session_state.raw_input_text = raw_input

    col_btn1, col_btn2 = st.columns([1, 1])
    with col_btn1:
        analyze_clicked = st.button("Analyze Crisis", use_container_width=True, type="primary")
    with col_btn2:
        reset_clicked = st.button("Reset System", use_container_width=True)

    st.markdown("<hr style='border-color:#1f2937; margin: 15px 0;'>", unsafe_allow_html=True)
    
    # Preset scenarios for demo
    st.markdown("<div style='font-size:12px; color:#9ca3af; margin-bottom: 8px; font-weight:bold;'>Preset Demo Scenarios:</div>", unsafe_allow_html=True)
    
    presets = [
        ("Flood Event (Johar Town)", "Johar Town mein pani bhar gaya near Emporium Mall, gaariyan phans gayi hain"),
        ("Fire Event (Anarkali)", "Fire broke out at Anarkali Bazaar, thick black smoke visible from Liberty Market"),
        ("Transformer Blast (DHA)", "Transformer blast in DHA Phase 5, whole sector bijli gone and flames are spreading"),
        ("Traffic Jam (Gulberg)", "Main Boulevard Gulberg complete jam, koi rasta nahi mil raha subah se"),
        ("Gas Leak (Cavalry Ground)", "Gas leak reported near Cavalry Ground residential area, people are feeling dizzy")
    ]
    
    for label, text in presets:
        if st.button(label, use_container_width=True):
            st.session_state.raw_input_text = text
            st.session_state.trigger_analysis = True
            st.rerun()

    st.markdown("<hr style='border-color:#1f2937; margin: 15px 0;'>", unsafe_allow_html=True)
    
    # Agent Status Indicator Panel
    status_container = st.empty()
    with status_container.container():
        render_agent_status(st.session_state.agent_statuses)

# Reset action
if reset_clicked:
    # Reset resources in file to AVAILABLE
    resources_path = os.path.join(os.path.dirname(__file__), "data", "emergency_resources.json")
    try:
        if os.path.exists(resources_path):
            with open(resources_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            for res in data.get("resources", []):
                res["status"] = "AVAILABLE"
            with open(resources_path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
    except Exception as e:
        print(f"Error resetting resources: {e}")
        
    st.session_state.agent_statuses = {
        "Signal Ingestion": "idle",
        "Crisis Detection": "idle",
        "Geo-Impact": "idle",
        "Response Planning": "idle",
        "Citizen Alert": "idle"
    }
    st.session_state.workflow_logs = []
    st.session_state.current_state = {
        "signal_payload": {},
        "crisis_event": {},
        "geo_impact": {},
        "response_plan": {},
        "citizen_alert": {}
    }
    st.session_state.raw_input_text = ""
    st.session_state.trigger_analysis = False
    st.rerun()

# 2. Main Page Layout (Two Columns: Center Map and Right Metrics)
col_center, col_right = st.columns([65, 35])

# Define Placeholders for Center and Right panels
with col_center:
    map_badge_placeholder = st.empty()
    map_placeholder = st.empty()

with col_right:
    metrics_placeholder = st.empty()
    tabs_placeholder = st.empty()

# Define rendering function for main dashboard content
def render_dashboard(state_data):
    crisis = state_data.get("crisis_event", {})
    geo = state_data.get("geo_impact", {})
    plan = state_data.get("response_plan", {})
    alerts = state_data.get("citizen_alert", {})
    
    # Render Center Panel: Map and Severity Badge
    severity = crisis.get("severity", "LOW")
    verified = crisis.get("verified", True)
    
    # Badge overlay on Map
    if severity and crisis.get("crisis_type"):
        badge_color = "#ef4444" if severity == "CRITICAL" else "#f97316" if severity == "HIGH" else "#eab308" if severity == "MEDIUM" else "#22c55e"
        badge_label = f"{severity} CRISIS DETECTED" if verified else "UNVERIFIED REPORT"
        map_badge_placeholder.markdown(f"""
            <div style="background-color: #111827; border-left: 5px solid {badge_color}; padding: 10px 15px; border-radius: 4px; margin-bottom: 12px; display: flex; justify-content: space-between; align-items: center; border: 1px solid #1f2937;">
                <div>
                    <span style="font-size: 10px; color:#9ca3af; text-transform: uppercase;">Status Center</span>
                    <h4 style="margin: 0; color: {badge_color}; font-weight: bold; font-size:16px;">{badge_label}</h4>
                </div>
                <div style="text-align: right;">
                    <span style="font-size: 10px; color:#9ca3af; text-transform: uppercase;">Confidence Score</span>
                    <h4 style="margin: 0; color: #fff; font-weight: bold; font-size:16px;">{int(crisis.get("confidence_score", 0.0) * 100)}%</h4>
                </div>
            </div>
        """, unsafe_allow_html=True)
    else:
        map_badge_placeholder.markdown("""
            <div style="background-color: #111827; border-left: 5px solid #6b7280; padding: 10px 15px; border-radius: 4px; margin-bottom: 12px; border: 1px solid #1f2937;">
                <span style="font-size: 10px; color:#9ca3af; text-transform: uppercase;">Status Center</span>
                <h4 style="margin: 0; color: #9ca3af; font-weight: bold; font-size:16px;">MONITORING MODE — LAHORE</h4>
            </div>
        """, unsafe_allow_html=True)

    # Render Leaflet Map
    map_html = render_crisis_map(geo, crisis)
    with map_placeholder:
        st.components.v1.html(map_html, height=500, scrolling=False)
        
    # Render Right Panel: Metrics Card and Tabs
    with metrics_placeholder.container():
        # Layout 4 metric cards
        m_col1, m_col2 = st.columns(2)
        with m_col1:
            sev_class = f"severity-{severity.lower()}" if severity else ""
            render_metric_card("Crisis Severity", severity if severity else "N/A", sev_class)
            
            radius_val = f"{crisis.get('affected_radius_km', 0.0)} km" if crisis else "N/A"
            render_metric_card("Impact Radius", radius_val)
        with m_col2:
            eta_val = f"{plan.get('estimated_response_time_minutes', 0)} mins" if plan else "N/A"
            render_metric_card("Response ETA", eta_val)
            
            units_val = str(len(plan.get("resource_deployment", []))) if plan else "0"
            render_metric_card("Units Deployed", units_val)

    with tabs_placeholder.container():
        tab1, tab2, tab3 = st.tabs(["Response Plan", "Citizen Alerts", "Agent Trace"])
        
        with tab1:
            if plan and plan.get("immediate_actions"):
                st.markdown("<h5 style='color:#00ff87; font-size:14px; margin-bottom: 8px;'>Radio Dispatch Dispatch</h5>", unsafe_allow_html=True)
                st.info(plan.get("coordination_message", "No dispatch broadcast."))
                
                st.markdown("<h5 style='color:#00ff87; font-size:14px; margin-top: 15px; margin-bottom: 8px;'>Immediate Action Items</h5>", unsafe_allow_html=True)
                for i, act in enumerate(plan.get("immediate_actions", [])):
                    st.markdown(f"**{i+1}.** {act}")
                    
                st.markdown("<h5 style='color:#00ff87; font-size:14px; margin-top: 15px; margin-bottom: 8px;'>Unit Deployments</h5>", unsafe_allow_html=True)
                for dep in plan.get("resource_deployment", []):
                    st.markdown(f"🚨 **{dep.get('unit_id')}** ({dep.get('type')}) → **{dep.get('destination')}** ({dep.get('role')})")
            else:
                st.markdown("<div style='color: #6b7280; font-style: italic;'>No active response plan. Run analysis to coordinate response...</div>", unsafe_allow_html=True)
                
        with tab2:
            if alerts and alerts.get("sms_alert_english"):
                render_sms_preview("SMS Alert (English)", alerts.get("sms_alert_english", ""))
                render_sms_preview("SMS Alert (Roman Urdu)", alerts.get("sms_alert_urdu_roman", ""))
                
                st.markdown("<h5 style='color:#00ff87; font-size:14px; margin-top: 12px;'>Social Media Broadcast</h5>", unsafe_allow_html=True)
                st.code(alerts.get("social_media_post", ""), language="text")
                
                st.markdown("<h5 style='color:#00ff87; font-size:14px; margin-top: 12px;'>Safety & Evacuation Guidelines</h5>", unsafe_allow_html=True)
                for step in alerts.get("evacuation_instructions", []):
                    st.markdown(f"✅ {step}")
                for warn in alerts.get("do_not_do_list", []):
                    st.markdown(f"❌ {warn}")
            else:
                st.markdown("<div style='color: #6b7280; font-style: italic;'>No alerts active. Run analysis to generate public alerts...</div>", unsafe_allow_html=True)
                
        with tab3:
            render_trace_log(st.session_state.workflow_logs)

# Initial render
render_dashboard(st.session_state.current_state)

# Trigger Analysis Action
if (analyze_clicked or st.session_state.trigger_analysis) and st.session_state.raw_input_text.strip():
    st.session_state.trigger_analysis = False
    
    # Start Pipeline running
    st.session_state.agent_statuses = {
        "Signal Ingestion": "idle",
        "Crisis Detection": "idle",
        "Geo-Impact": "idle",
        "Response Planning": "idle",
        "Citizen Alert": "idle"
    }
    st.session_state.workflow_logs = []
    
    # 1. Start Signal Ingestion
    st.session_state.agent_statuses["Signal Ingestion"] = "running"
    with status_container.container():
        render_agent_status(st.session_state.agent_statuses)
    time.sleep(0.3)
    
    # Run the generator
    pipeline = run_crisis_pipeline(st.session_state.raw_input_text)
    
    try:
        # Ingestion step
        ingest_event = next(pipeline)
        st.session_state.current_state.update(ingest_event["ingest_signal"])
        st.session_state.workflow_logs = st.session_state.current_state["workflow_log"]
        st.session_state.agent_statuses["Signal Ingestion"] = "complete"
        
        # 2. Start Detection
        st.session_state.agent_statuses["Crisis Detection"] = "running"
        with status_container.container():
            render_agent_status(st.session_state.agent_statuses)
        time.sleep(0.3)
        
        # Run detection
        detect_event = next(pipeline)
        st.session_state.current_state.update(detect_event["detect_crisis"])
        st.session_state.workflow_logs = st.session_state.current_state["workflow_log"]
        st.session_state.agent_statuses["Crisis Detection"] = "complete"
        
        # Show intermediate dashboard with updated severity/location details
        render_dashboard(st.session_state.current_state)
        
        # 3. Start Geo Impact Analysis
        st.session_state.agent_statuses["Geo-Impact"] = "running"
        with status_container.container():
            render_agent_status(st.session_state.agent_statuses)
        time.sleep(0.3)
        
        # Run geo-analysis
        geo_event = next(pipeline)
        st.session_state.current_state.update(geo_event["analyze_geo"])
        st.session_state.workflow_logs = st.session_state.current_state["workflow_log"]
        st.session_state.agent_statuses["Geo-Impact"] = "complete"
        
        # Update dashboard with map overlays
        render_dashboard(st.session_state.current_state)
        
        # 4. Start Response Planning
        st.session_state.agent_statuses["Response Planning"] = "running"
        with status_container.container():
            render_agent_status(st.session_state.agent_statuses)
        time.sleep(0.3)
        
        # Run response planning
        plan_event = next(pipeline)
        st.session_state.current_state.update(plan_event["plan_response"])
        st.session_state.workflow_logs = st.session_state.current_state["workflow_log"]
        st.session_state.agent_statuses["Response Planning"] = "complete"
        
        # Update dashboard with response deployment details
        render_dashboard(st.session_state.current_state)
        
        # 5. Start Alert Generation
        st.session_state.agent_statuses["Citizen Alert"] = "running"
        with status_container.container():
            render_agent_status(st.session_state.agent_statuses)
        time.sleep(0.3)
        
        # Run alerts
        alert_event = next(pipeline)
        st.session_state.current_state.update(alert_event["generate_alert"])
        st.session_state.workflow_logs = st.session_state.current_state["workflow_log"]
        st.session_state.agent_statuses["Citizen Alert"] = "complete"
        
        # Render final fully populated dashboard
        render_dashboard(st.session_state.current_state)
        
    except StopIteration:
        pass
    except Exception as e:
        st.error(f"Error executing crisis coordination engine: {e}")
        st.session_state.agent_statuses = {k: ("failed" if v == "running" else v) for k, v in st.session_state.agent_statuses.items()}
    finally:
        with status_container.container():
            render_agent_status(st.session_state.agent_statuses)
