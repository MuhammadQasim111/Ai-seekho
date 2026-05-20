import streamlit as st
import os

def inject_custom_css():
    """Reads ui/styles.css and injects it into Streamlit via unsafe_allow_html."""
    css_path = os.path.join(os.path.dirname(__file__), "styles.css")
    if os.path.exists(css_path):
        with open(css_path, "r", encoding="utf-8") as f:
            css_content = f.read()
        st.markdown(f"<style>{css_content}</style>", unsafe_allow_html=True)
    else:
        st.warning("Custom CSS file not found.")

def render_metric_card(title: str, value: str, color_class: str = ""):
    """Renders a premium command center metric card."""
    st.markdown(f"""
        <div class="metric-card">
            <div class="metric-title">{title}</div>
            <div class="metric-value {color_class}">{value}</div>
        </div>
    """, unsafe_allow_html=True)

def render_agent_status(statuses: dict):
    """
    Renders the Agent Status tracker on the left sidebar.
    Key status values: 'idle', 'running', 'complete', 'failed'.
    """
    st.markdown("<h4 style='color:#00ff87; margin-bottom:12px; font-size:15px;'>Crisis Agent Pipeline</h4>", unsafe_allow_html=True)
    
    agent_display_names = {
        "Signal Ingestion": "Signal Ingestion Agent",
        "Crisis Detection": "Crisis Detection Agent",
        "Geo-Impact": "Geo-Impact Agent",
        "Response Planning": "Response Planning Agent",
        "Citizen Alert": "Citizen Alert Agent"
    }
    
    for agent_key, display_name in agent_display_names.items():
        status = statuses.get(agent_key, "idle")
        
        # Determine css class for active row and dot styling
        row_class = "active" if status == "running" else "complete" if status == "complete" else ""
        dot_class = f"dot-{status}"
        
        # Status text mapping
        status_text = status.upper()
        if status == "idle":
            status_text = "STANDBY"
            
        st.markdown(f"""
            <div class="agent-status-row {row_class}">
                <div class="agent-name">{display_name}</div>
                <div style="display:flex; align-items:center;">
                    <span style="font-size:10px; color:#9ca3af; margin-right:8px; font-family:monospace;">{status_text}</span>
                    <span class="status-dot {dot_class}"></span>
                </div>
            </div>
        """, unsafe_allow_html=True)

def render_sms_preview(title: str, message: str, meta: str = "160 chars max"):
    """Renders a simulated SMS alert bubble."""
    st.markdown(f"""
        <div class="sms-preview-box">
            <div style="display:flex; justify-content:between; border-bottom: 1px solid #334155; padding-bottom: 4px; margin-bottom: 6px; font-size: 11px; color: #9ca3af; justify-content: space-between;">
                <span style="color:#00ff87; font-weight:bold;">{title}</span>
                <span>{meta} ({len(message)} chars)</span>
            </div>
            <div style="font-family: system-ui; font-size: 13px; line-height: 1.4;">{message}</div>
        </div>
    """, unsafe_allow_html=True)

def render_trace_log(logs: list):
    """Renders a scrollable log for the Agent Trace tab."""
    if not logs:
        st.markdown("""
            <div class="trace-log-container">
                <div style="color: #6b7280; font-style: italic;">No active pipeline run. Enter a report and run analysis to view traces...</div>
            </div>
        """, unsafe_allow_html=True)
        return
        
    log_html = '<div class="trace-log-container">'
    for log in logs:
        # Highlight node name
        formatted_log = log
        if "[" in log and "]" in log:
            parts = log.split("]", 1)
            formatted_log = f"<span style='color:#00ff87; font-weight:bold;'>{parts[0]}]</span>{parts[1]}"
            
        # Color "Status: OK"
        formatted_log = formatted_log.replace("Status: OK", "<span style='color:#22c55e; font-weight:bold;'>Status: OK</span>")
        
        log_html += f'<div class="trace-line">> {formatted_log}</div>'
    log_html += '</div>'
    
    st.markdown(log_html, unsafe_allow_html=True)
