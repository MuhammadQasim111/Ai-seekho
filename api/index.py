import sys
import os
from fastapi import FastAPI, Query
from fastapi.responses import HTMLResponse
from typing import Dict, Any

# Ensure parent directory is in sys.path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from orchestrator.crisis_graph import run_crisis_pipeline

app = FastAPI(title="RaahatBot API", description="Lahore Crisis Intelligence System API")

@app.get("/api/analyze")
def analyze(query: str = Query(..., description="Emergency signal report in Roman Urdu or English")):
    """
    Runs the multi-agent crisis intelligence pipeline for the given input query
    and returns the final coordinated state.
    """
    try:
        events = list(run_crisis_pipeline(query))
        if not events:
            return {"status": "error", "message": "Pipeline yielded no steps."}
            
        # Get the update from the final node (generate_alert)
        last_event = events[-1]
        node_name = list(last_event.keys())[0]
        final_update = last_event[node_name]
        
        # Build the final merged state manually for API consumption
        merged_state = {
            "raw_input": query,
            "signal_payload": {},
            "crisis_event": {},
            "geo_impact": {},
            "response_plan": {},
            "citizen_alert": {},
            "workflow_log": final_update.get("workflow_log", []),
            "execution_status": "complete"
        }
        
        # Merge values from all steps
        for ev in events:
            for k, v in ev.items():
                if "signal_payload" in v:
                    merged_state["signal_payload"] = v["signal_payload"]
                if "crisis_event" in v:
                    merged_state["crisis_event"] = v["crisis_event"]
                if "geo_impact" in v:
                    merged_state["geo_impact"] = v["geo_impact"]
                if "response_plan" in v:
                    merged_state["response_plan"] = v["response_plan"]
                if "citizen_alert" in v:
                    merged_state["citizen_alert"] = v["citizen_alert"]
                    
        return merged_state
    except Exception as e:
        return {"status": "error", "message": str(e)}

@app.get("/", response_class=HTMLResponse)
def index():
    """Serves the Vercel HTML single page app dashboard."""
    html_content = """
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>RaahatBot — Lahore Crisis Intelligence System</title>
        
        <!-- Google Fonts -->
        <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap" rel="stylesheet">
        
        <!-- Leaflet.js CSS & JS -->
        <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css"/>
        <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
        
        <style>
            :root {
                --bg-main: #0a0e1a;
                --bg-card: #111827;
                --bg-sidebar: #0d1324;
                --border-card: #1f2937;
                --accent-green: #00ff87;
                --accent-orange: #f97316;
                --accent-red: #ef4444;
                --text-main: #f3f4f6;
                --text-muted: #9ca3af;
            }

            * {
                box-sizing: border-box;
                margin: 0;
                padding: 0;
            }

            body {
                font-family: 'Inter', sans-serif;
                background-color: var(--bg-main);
                color: var(--text-main);
                height: 100vh;
                display: flex;
                overflow: hidden;
            }

            /* Dashboard Layout */
            .sidebar {
                width: 300px;
                background-color: var(--bg-sidebar);
                border-right: 1px solid var(--border-card);
                padding: 20px;
                display: flex;
                flex-direction: column;
                overflow-y: auto;
            }

            .main-content {
                flex: 1;
                display: flex;
                flex-direction: column;
                height: 100%;
            }

            .header-bar {
                height: 60px;
                border-bottom: 1px solid var(--border-card);
                display: flex;
                align-items: center;
                justify-content: space-between;
                padding: 0 20px;
                background-color: var(--bg-sidebar);
            }

            .content-grid {
                flex: 1;
                display: grid;
                grid-template-columns: 3fr 2fr;
                overflow: hidden;
            }

            .map-container {
                position: relative;
                height: 100%;
                border-right: 1px solid var(--border-card);
            }

            #map {
                width: 100%;
                height: 100%;
                background-color: #0b0f19;
            }

            .details-panel {
                padding: 20px;
                overflow-y: auto;
                background-color: var(--bg-main);
                display: flex;
                flex-direction: column;
                gap: 20px;
            }

            /* Sidebar Controls */
            h1 {
                font-size: 22px;
                color: var(--accent-green);
                margin-bottom: 4px;
            }
            .subtitle {
                font-size: 11px;
                color: var(--text-muted);
                margin-bottom: 24px;
                text-transform: uppercase;
                letter-spacing: 0.05em;
            }

            .input-group {
                margin-bottom: 20px;
            }
            label {
                display: block;
                font-size: 11px;
                color: var(--text-muted);
                margin-bottom: 8px;
                text-transform: uppercase;
            }
            textarea {
                width: 100%;
                height: 80px;
                background-color: var(--bg-main);
                border: 1px solid var(--border-card);
                border-radius: 6px;
                padding: 10px;
                color: var(--text-main);
                font-family: inherit;
                font-size: 13px;
                resize: none;
                margin-bottom: 10px;
            }
            textarea:focus {
                outline: none;
                border-color: var(--accent-green);
            }

            .btn {
                width: 100%;
                padding: 10px;
                border-radius: 6px;
                font-weight: 600;
                font-size: 13px;
                cursor: pointer;
                border: none;
                transition: all 0.2s;
            }
            .btn-primary {
                background-color: var(--accent-green);
                color: #0a0e1a;
            }
            .btn-primary:hover {
                box-shadow: 0 0 12px rgba(0, 255, 135, 0.4);
            }
            .btn-secondary {
                background-color: transparent;
                border: 1px solid var(--border-card);
                color: var(--text-main);
                margin-top: 8px;
            }
            .btn-secondary:hover {
                background-color: rgba(255, 255, 255, 0.05);
            }

            .presets {
                margin-top: 24px;
                display: flex;
                flex-direction: column;
                gap: 8px;
            }
            .preset-btn {
                background-color: var(--bg-card);
                border: 1px solid var(--border-card);
                color: var(--text-main);
                padding: 8px 12px;
                text-align: left;
                border-radius: 6px;
                font-size: 12px;
                cursor: pointer;
                transition: all 0.2s;
                overflow: hidden;
                text-overflow: ellipsis;
                white-space: nowrap;
            }
            .preset-btn:hover {
                border-color: var(--accent-green);
                background-color: rgba(0, 255, 135, 0.05);
            }

            /* Pipeline Progress List */
            .pipeline {
                margin-top: 24px;
                display: flex;
                flex-direction: column;
                gap: 8px;
            }
            .agent-row {
                display: flex;
                align-items: center;
                justify-content: space-between;
                padding: 10px 12px;
                background-color: var(--bg-card);
                border: 1px solid var(--border-card);
                border-radius: 6px;
                border-left: 3px solid #374151;
            }
            .agent-row.running {
                border-left-color: var(--accent-orange);
                box-shadow: 0 0 10px rgba(249, 115, 22, 0.15);
            }
            .agent-row.complete {
                border-left-color: var(--accent-green);
            }
            .agent-name {
                font-size: 12px;
                font-weight: 500;
            }
            .agent-status {
                font-family: monospace;
                font-size: 9px;
                color: var(--text-muted);
            }
            .status-dot {
                width: 8px;
                height: 8px;
                border-radius: 50%;
                background-color: #4b5563;
                display: inline-block;
                margin-left: 8px;
            }
            .running .status-dot {
                background-color: var(--accent-orange);
                box-shadow: 0 0 8px var(--accent-orange);
                animation: blink 1s infinite alternate;
            }
            .complete .status-dot {
                background-color: var(--accent-green);
                box-shadow: 0 0 8px var(--accent-green);
            }

            @keyframes blink {
                from { opacity: 0.3; } to { opacity: 1; }
            }

            /* Map Overlay Status */
            .map-overlay {
                position: absolute;
                top: 15px;
                left: 15px;
                right: 15px;
                z-index: 1000;
                background: rgba(17, 24, 39, 0.95);
                border: 1px solid var(--border-card);
                border-radius: 8px;
                padding: 12px 18px;
                display: flex;
                justify-content: space-between;
                align-items: center;
                backdrop-filter: blur(8px);
            }
            .overlay-title {
                font-size: 10px;
                color: var(--text-muted);
                text-transform: uppercase;
                letter-spacing: 0.05em;
            }
            .overlay-value {
                font-size: 16px;
                font-weight: 700;
            }

            /* Metrics Cards */
            .metrics-grid {
                display: grid;
                grid-template-columns: repeat(2, 1fr);
                gap: 12px;
            }
            .metric-card {
                background-color: var(--bg-card);
                border: 1px solid var(--border-card);
                border-radius: 8px;
                padding: 15px;
            }
            .metric-title {
                font-size: 10px;
                color: var(--text-muted);
                text-transform: uppercase;
                margin-bottom: 4px;
            }
            .metric-val {
                font-size: 20px;
                font-weight: 700;
            }

            /* Tabs Control */
            .tabs-header {
                display: flex;
                border-bottom: 1px solid var(--border-card);
                margin-bottom: 15px;
            }
            .tab-btn {
                background: none;
                border: none;
                color: var(--text-muted);
                padding: 10px 16px;
                font-size: 13px;
                font-weight: 500;
                cursor: pointer;
                border-bottom: 2px solid transparent;
            }
            .tab-btn.active {
                color: var(--accent-green);
                border-bottom-color: var(--accent-green);
            }
            .tab-content {
                display: none;
            }
            .tab-content.active {
                display: block;
            }

            /* Bullet lists */
            ul {
                list-style-type: none;
            }
            li {
                margin-bottom: 8px;
                font-size: 13px;
                line-height: 1.5;
            }
            .dispatch-msg {
                background-color: rgba(249, 115, 22, 0.05);
                border: 1px solid rgba(249, 115, 22, 0.2);
                border-radius: 6px;
                padding: 10px 15px;
                color: #eab308;
                font-family: monospace;
                font-size: 12px;
                margin-bottom: 15px;
            }

            /* SMS bubble */
            .sms-bubble {
                background-color: #1e293b;
                border: 1px solid #334155;
                border-radius: 8px;
                padding: 12px;
                margin-bottom: 12px;
            }
            .sms-hdr {
                display: flex;
                justify-content: space-between;
                font-size: 10px;
                color: var(--text-muted);
                margin-bottom: 6px;
                border-bottom: 1px solid #334155;
                padding-bottom: 4px;
            }

            /* Agent Trace Log Console */
            .trace-console {
                background-color: #020617;
                border: 1px solid var(--border-card);
                border-radius: 6px;
                padding: 12px;
                font-family: monospace;
                font-size: 11px;
                max-height: 250px;
                overflow-y: auto;
                color: #38bdf8;
            }
            .trace-line {
                margin-bottom: 6px;
                border-bottom: 1px dashed rgba(255, 255, 255, 0.05);
                padding-bottom: 4px;
            }

            /* Leaflet Overrides */
            @keyframes flow { to { stroke-dashoffset: -20; } }
            .flow-path {
                stroke-dasharray: 8, 8;
                animation: flow 1.2s linear infinite;
            }
            @keyframes pulse {
                0% { transform: scale(0.6); opacity: 0.9; }
                100% { transform: scale(2.2); opacity: 0; }
            }
            .pulse-container {
                position: relative; width: 30px; height: 30px;
            }
            .pulse-dot {
                width: 12px; height: 12px; border-radius: 50%; background: var(--accent-red);
                position: absolute; top: 9px; left: 9px; box-shadow: 0 0 8px var(--accent-red);
            }
            .pulse-ring {
                border: 3px solid var(--accent-red); border-radius: 50%; height: 30px; width: 30px;
                position: absolute; left: 0; top: 0; animation: pulse 1.8s ease-out infinite; opacity: 0;
            }
            .legend {
                background: rgba(17, 24, 39, 0.9) !important;
                border: 1px solid var(--border-card) !important;
                color: var(--text-main) !important;
                padding: 8px 12px !important;
                border-radius: 6px !important;
                font-size: 10px !important;
                line-height: 16px !important;
            }
            .legend-item { display: flex; align-items: center; margin-bottom: 4px; }
            .legend-color { width: 10px; height: 10px; border-radius: 50%; margin-right: 6px; }
        </style>
    </head>
    <body>
        
        <!-- Sidebar Panel -->
        <div class="sidebar">
            <h1>RaahatBot</h1>
            <div class="subtitle">Crisis Command Center</div>
            
            <div class="input-group">
                <label for="report-input">Emergency Report</label>
                <textarea id="report-input" placeholder="Type report here (Roman Urdu or English)...">Johar Town mein pani bhar gaya near Emporium Mall, gaariyan phans gayi hain</textarea>
                <button class="btn btn-primary" id="btn-analyze" onclick="startAnalysis()">Analyze Crisis</button>
                <button class="btn btn-secondary" id="btn-reset" onclick="resetDashboard()">Reset Dashboard</button>
            </div>
            
            <div class="pipeline">
                <label>Pipeline Status</label>
                
                <div class="agent-row" id="row-ingest">
                    <span class="agent-name">Signal Ingestion Agent</span>
                    <div style="display:flex; align-items:center;">
                        <span class="agent-status" id="status-ingest">STANDBY</span>
                        <span class="status-dot"></span>
                    </div>
                </div>
                
                <div class="agent-row" id="row-detect">
                    <span class="agent-name">Crisis Detection Agent</span>
                    <div style="display:flex; align-items:center;">
                        <span class="agent-status" id="status-detect">STANDBY</span>
                        <span class="status-dot"></span>
                    </div>
                </div>
                
                <div class="agent-row" id="row-geo">
                    <span class="agent-name">Geo-Impact Agent</span>
                    <div style="display:flex; align-items:center;">
                        <span class="agent-status" id="status-geo">STANDBY</span>
                        <span class="status-dot"></span>
                    </div>
                </div>
                
                <div class="agent-row" id="row-response">
                    <span class="agent-name">Response Planning Agent</span>
                    <div style="display:flex; align-items:center;">
                        <span class="agent-status" id="status-response">STANDBY</span>
                        <span class="status-dot"></span>
                    </div>
                </div>
                
                <div class="agent-row" id="row-alert">
                    <span class="agent-name">Citizen Alert Agent</span>
                    <div style="display:flex; align-items:center;">
                        <span class="agent-status" id="status-alert">STANDBY</span>
                        <span class="status-dot"></span>
                    </div>
                </div>
            </div>
            
            <div class="presets">
                <label>Scenario Presets</label>
                <button class="preset-btn" onclick="loadPreset(0)">Flood Event (Johar Town)</button>
                <button class="preset-btn" onclick="loadPreset(1)">Fire Event (Anarkali)</button>
                <button class="preset-btn" onclick="loadPreset(2)">Transformer Blast (DHA)</button>
                <button class="preset-btn" onclick="loadPreset(3)">Traffic Jam (Gulberg)</button>
                <button class="preset-btn" onclick="loadPreset(4)">Gas Leak (Cavalry Ground)</button>
            </div>
        </div>

        <!-- Main Display Panels -->
        <div class="main-content">
            <div class="header-bar">
                <span style="font-weight:600; font-size:14px; letter-spacing:0.02em; color:var(--accent-green);">LAHORE EMERGENCY COORDINATION ENGINE</span>
                <span style="font-family:monospace; font-size:12px; color:var(--text-muted);" id="live-time"></span>
            </div>
            
            <div class="content-grid">
                <!-- Map view -->
                <div class="map-container">
                    <div class="map-overlay" id="map-overlay-card">
                        <div>
                            <div class="overlay-title">Status Center</div>
                            <div class="overlay-value" style="color:var(--text-muted);" id="lbl-status-center">MONITORING MODE — LAHORE</div>
                        </div>
                        <div style="text-align:right;">
                            <div class="overlay-title">Confidence</div>
                            <div class="overlay-value" id="lbl-confidence">0%</div>
                        </div>
                    </div>
                    <div id="map"></div>
                </div>
                
                <!-- Details Panel -->
                <div class="details-panel">
                    <div class="metrics-grid">
                        <div class="metric-card">
                            <div class="metric-title">Severity</div>
                            <div class="metric-val" id="met-severity">N/A</div>
                        </div>
                        <div class="metric-card">
                            <div class="metric-title">Impact Radius</div>
                            <div class="metric-val" id="met-radius">N/A</div>
                        </div>
                        <div class="metric-card">
                            <div class="metric-title">Response ETA</div>
                            <div class="metric-val" id="met-eta">N/A</div>
                        </div>
                        <div class="metric-card">
                            <div class="metric-title">Units Deployed</div>
                            <div class="metric-val" id="met-units">0</div>
                        </div>
                    </div>
                    
                    <div>
                        <div class="tabs-header">
                            <button class="tab-btn active" onclick="switchTab('tab-response', this)">Response Plan</button>
                            <button class="tab-btn" onclick="switchTab('tab-alerts', this)">Citizen Alerts</button>
                            <button class="tab-btn" onclick="switchTab('tab-trace', this)">Agent Trace</button>
                        </div>
                        
                        <!-- Tab 1: Response Plan -->
                        <div class="tab-content active" id="tab-response">
                            <div style="color: var(--text-muted); font-style: italic;" id="resp-empty">No active response plan. Run analysis...</div>
                            <div id="resp-content" style="display:none;">
                                <div class="dispatch-msg" id="resp-dispatch">DISPATCH: ...</div>
                                <h5 style="color:var(--accent-green); font-size:12px; margin-bottom:8px; text-transform:uppercase;">Immediate Actions</h5>
                                <ul id="resp-actions" style="margin-bottom:15px; padding-left:15px; list-style-type:decimal;"></ul>
                                <h5 style="color:var(--accent-green); font-size:12px; margin-bottom:8px; text-transform:uppercase;">Unit Assignments</h5>
                                <ul id="resp-units"></ul>
                            </div>
                        </div>
                        
                        <!-- Tab 2: Citizen Alerts -->
                        <div class="tab-content" id="tab-alerts">
                            <div style="color: var(--text-muted); font-style: italic;" id="alert-empty">No alerts active. Run analysis...</div>
                            <div id="alert-content" style="display:none;">
                                <div class="sms-bubble">
                                    <div class="sms-hdr">
                                        <span style="color:var(--accent-green); font-weight:bold;">SMS Alert (English)</span>
                                        <span id="sms-en-len">0 chars</span>
                                    </div>
                                    <div id="sms-en-text">...</div>
                                </div>
                                <div class="sms-bubble">
                                    <div class="sms-hdr">
                                        <span style="color:var(--accent-green); font-weight:bold;">SMS Alert (Roman Urdu)</span>
                                        <span id="sms-roman-len">0 chars</span>
                                    </div>
                                    <div id="sms-roman-text">...</div>
                                </div>
                                <h5 style="color:var(--accent-green); font-size:12px; margin-top:15px; margin-bottom:6px; text-transform:uppercase;">Evacuation & Safety</h5>
                                <ul id="alert-evac" style="margin-bottom:15px; padding-left:15px; list-style-type:circle;"></ul>
                                <h5 style="color:var(--accent-red); font-size:12px; margin-bottom:6px; text-transform:uppercase;">Critical Warnings</h5>
                                <ul id="alert-warnings" style="padding-left:15px; list-style-type:square;"></ul>
                            </div>
                        </div>
                        
                        <!-- Tab 3: Agent Trace -->
                        <div class="tab-content" id="tab-trace">
                            <div class="trace-console" id="trace-console">
                                <div style="color:#6b7280; font-style:italic;">No active pipeline run...</div>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        </div>

        <script>
            // Live clock
            setInterval(() => {
                document.getElementById('live-time').innerText = new Date().toLocaleString();
            }, 1000);
            document.getElementById('live-time').innerText = new Date().toLocaleString();

            // Preset reports
            const presetReports = [
                "Johar Town mein pani bhar gaya near Emporium Mall, gaariyan phans gayi hain",
                "Fire broke out at Anarkali Bazaar, thick black smoke visible from Liberty Market",
                "Transformer blast in DHA Phase 5, whole sector bijli gone and flames are spreading",
                "Main Boulevard Gulberg complete jam, koi rasta nahi mil raha subah se",
                "Gas leak reported near Cavalry Ground residential area, people are feeling dizzy"
            ];

            function loadPreset(idx) {
                document.getElementById('report-input').value = presetReports[idx];
            }

            // Initialize Map using Leaflet
            const map = L.map('map', {
                zoomControl: true,
                attributionControl: false
            }).setView([31.5204, 74.3587], 12);

            // Dark tiles CartoDB
            L.tileLayer('https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png', {
                maxZoom: 18
            }).addTo(map);

            // Mock resources positions at startup
            const startResponders = [
                { id: "AMB-01", type: "Ambulance", lat: 31.4720, lng: 74.2750, operator: "Rescue 1122", status: "AVAILABLE" },
                { id: "AMB-02", type: "Ambulance", lat: 31.5120, lng: 74.3490, operator: "Edhi Foundation", status: "AVAILABLE" },
                { id: "FIRE-01", type: "Fire Engine", lat: 31.4650, lng: 74.2700, operator: "Rescue 1122", status: "AVAILABLE" },
                { id: "FIRE-02", type: "Fire Engine", lat: 31.5080, lng: 74.3420, operator: "City Fire Service", status: "AVAILABLE" },
                { id: "POL-01", type: "Police Patrol", lat: 31.5150, lng: 74.3520, operator: "Punjab Safe Cities Authority", status: "AVAILABLE" },
                { id: "POL-03", type: "Police Patrol", lat: 31.4680, lng: 74.2790, operator: "Dolphin Force", status: "AVAILABLE" }
            ];

            let mapLayers = [];

            function clearMapLayers() {
                mapLayers.forEach(layer => map.removeLayer(layer));
                mapLayers = [];
            }

            function drawResponders(responders) {
                responders.forEach(res => {
                    let emoji = "🚑";
                    let color = "#3b82f6";
                    if (res.type === "Fire Engine") { emoji = "🚒"; color = "#f97316"; }
                    else if (res.type === "Police Patrol") { emoji = "🚓"; color = "#eab308"; }

                    let isDeployed = res.status === "DEPLOYED";

                    let markerIcon = L.divIcon({
                        html: `<div style="background-color: ${isDeployed ? '#ef4444' : color}; border: 2px solid white; border-radius: 50%; width: 28px; height: 28px; display: flex; align-items: center; justify-content: center; font-size: 15px; box-shadow: 0 0 8px rgba(0,0,0,0.6); position: relative;">
                                 ${emoji}
                                 ${isDeployed ? '<div style="position:absolute; bottom:-3px; right:-3px; background:#ef4444; width:10px; height:10px; border-radius:50%; border:1.5px solid white;"></div>' : ''}
                               </div>`,
                        className: 'custom-marker',
                        iconSize: [28, 28],
                        iconAnchor: [14, 14]
                    });

                    let m = L.marker([res.lat, res.lng], { icon: markerIcon }).addTo(map);
                    m.bindPopup(`<b>${res.id}</b> (${res.type})<br>Status: <span style="color:${isDeployed ? '#ef4444' : '#00ff87'}; font-weight:bold;">${res.status}</span>`);
                    mapLayers.push(m);
                });
            }

            // Draw initial responders
            drawResponders(startResponders);

            // Add Legend control
            const legend = L.control({ position: 'bottomleft' });
            legend.onAdd = function() {
                const div = L.DomUtil.create('div', 'legend');
                div.innerHTML = `
                    <div style="font-weight: bold; margin-bottom: 5px; color:#00ff87; border-bottom: 1px solid var(--border-card); padding-bottom: 4px;">CRISIS LEGEND</div>
                    <div class="legend-item"><span class="legend-color" style="background:#ef4444;"></span>Epicenter</div>
                    <div class="legend-item"><span class="legend-color" style="border:1px dashed #ef4444; background:rgba(239,68,68,0.15); border-radius:2px;"></span>Impact Radius</div>
                    <div class="legend-item"><span style="border-bottom: 2px dashed #00ff87; width:14px; display:inline-block; margin-right:6px;"></span>Evac Route (Flow)</div>
                    <div class="legend-item"><span style="margin-right:6px;">🚑</span>Ambulance</div>
                    <div class="legend-item"><span style="margin-right:6px;">🚒</span>Fire Truck</div>
                    <div class="legend-item"><span style="margin-right:6px;">🚓</span>Police Unit</div>
                `;
                return div;
            };
            legend.addTo(map);

            // Tabs switching
            function switchTab(tabId, btnEl) {
                document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
                document.querySelectorAll('.tab-content').forEach(c => c.classList.remove('active'));
                
                btnEl.classList.add('active');
                document.getElementById(tabId).classList.add('active');
            }

            // Reset dashboard state
            function resetDashboard() {
                clearMapLayers();
                drawResponders(startResponders);
                map.setView([31.5204, 74.3587], 12);

                document.getElementById('lbl-status-center').innerText = "MONITORING MODE — LAHORE";
                document.getElementById('lbl-status-center').style.color = "var(--text-muted)";
                document.getElementById('lbl-confidence').innerText = "0%";
                
                document.getElementById('met-severity').innerText = "N/A";
                document.getElementById('met-severity').className = "metric-val";
                document.getElementById('met-radius').innerText = "N/A";
                document.getElementById('met-eta').innerText = "N/A";
                document.getElementById('met-units').innerText = "0";

                document.getElementById('resp-empty').style.display = "block";
                document.getElementById('resp-content').style.display = "none";
                document.getElementById('alert-empty').style.display = "block";
                document.getElementById('alert-content').style.display = "none";

                document.getElementById('trace-console').innerHTML = `<div style="color:#6b7280; font-style:italic;">No active pipeline run...</div>`;

                document.querySelectorAll('.agent-row').forEach(row => {
                    row.className = "agent-row";
                    row.querySelector('.agent-status').innerText = "STANDBY";
                });
            }

            // Simulate Pipeline Execution UI Animations
            async function startAnalysis() {
                const report = document.getElementById('report-input').value.trim();
                if (!report) return;

                resetDashboard();

                const rows = {
                    ingest: document.getElementById('row-ingest'),
                    detect: document.getElementById('row-detect'),
                    geo: document.getElementById('row-geo'),
                    response: document.getElementById('row-response'),
                    alert: document.getElementById('row-alert')
                };

                const statuses = {
                    ingest: document.getElementById('status-ingest'),
                    detect: document.getElementById('status-detect'),
                    geo: document.getElementById('status-geo'),
                    response: document.getElementById('status-response'),
                    alert: document.getElementById('status-alert')
                };

                // Step 1: Signal Ingestion Agent
                rows.ingest.className = "agent-row running";
                statuses.ingest.innerText = "RUNNING";
                addConsoleLine("[Signal Ingestion] normalising Roman Urdu, mapping keyword tokens...", "orange");

                // Hit API
                const response = await fetch(`/api/analyze?query=${encodeURIComponent(report)}`);
                const data = await response.json();

                if (data.status === "error") {
                    addConsoleLine("[Pipeline Error] " + data.message, "red");
                    statuses.ingest.innerText = "FAILED";
                    rows.ingest.className = "agent-row";
                    return;
                }

                await sleep(600);
                statuses.ingest.innerText = "COMPLETE";
                rows.ingest.className = "agent-row complete";
                addConsoleLine(data.workflow_log[0] || "[Signal Ingestion] Normalized Roman Urdu signal, computed local vector embeddings. Status: OK", "green");

                // Step 2: Crisis Detection Agent
                rows.detect.className = "agent-row running";
                statuses.detect.innerText = "RUNNING";
                addConsoleLine("[Crisis Detection] validating landmarks, running risk classification...", "orange");
                await sleep(700);

                statuses.detect.innerText = "COMPLETE";
                rows.detect.className = "agent-row complete";
                addConsoleLine(data.workflow_log[1] || "[Crisis Detection] Categorised crisis event details. Status: OK", "green");

                // Update intermediate UI details
                const cEvent = data.crisis_event;
                document.getElementById('lbl-status-center').innerText = `${cEvent.severity} ${cEvent.crisis_type.replace('_',' ').toUpperCase()} DETECTED`;
                const badgeColor = cEvent.severity === "CRITICAL" ? "#ef4444" : cEvent.severity === "HIGH" ? "#f97316" : cEvent.severity === "MEDIUM" ? "#eab308" : "#22c55e";
                document.getElementById('lbl-status-center').style.color = badgeColor;
                document.getElementById('lbl-confidence').innerText = `${Math.round(cEvent.confidence_score * 100)}%`;
                
                document.getElementById('met-severity').innerText = cEvent.severity;
                document.getElementById('met-severity').className = `metric-val severity-${cEvent.severity.toLowerCase()}`;
                document.getElementById('met-radius').innerText = `${cEvent.affected_radius_km} km`;

                // Step 3: Geo-Impact Agent
                rows.geo.className = "agent-row running";
                statuses.geo.innerText = "RUNNING";
                addConsoleLine("[Geo-Impact Analysis] calculating risk zones and evacuation corridors...", "orange");
                await sleep(800);

                statuses.geo.innerText = "COMPLETE";
                rows.geo.className = "agent-row complete";
                addConsoleLine(data.workflow_log[2] || "[Geo-Impact Analysis] Determined affected areas, hospitals, and evacuation routes. Status: OK", "green");

                // Update Map
                clearMapLayers();
                const geo = data.geo_impact;
                map.setView([geo.map_center_lat, geo.map_center_lng], 13);
                
                // Add Pulse
                const pulseIcon = L.divIcon({
                    html: '<div class="pulse-container"><div class="pulse-dot"></div><div class="pulse-ring"></div></div>',
                    className: 'custom-pulse-marker',
                    iconSize: [30, 30],
                    iconAnchor: [15, 15]
                });
                let epicenter = L.marker([geo.map_center_lat, geo.map_center_lng], { icon: pulseIcon }).addTo(map);
                epicenter.bindPopup(`<b>Epicenter:</b> ${cEvent.location}`);
                mapLayers.push(epicenter);

                // Add Radius
                let radCircle = L.circle([geo.map_center_lat, geo.map_center_lng], {
                    color: '#ef4444',
                    fillColor: '#ef4444',
                    fillOpacity: 0.12,
                    weight: 1.5,
                    dashArray: '4, 4'
                }).addTo(map);
                mapLayers.push(radCircle);

                // Draw evacuation routes
                geo.evacuation_routes.forEach(route => {
                    let polyline = L.polyline(route.coords, {
                        color: '#00ff87',
                        weight: 4,
                        opacity: 0.8,
                        className: 'flow-path'
                    }).addTo(map);
                    polyline.bindPopup(`<b>Evacuation corridor:</b> ${route.name}`);
                    mapLayers.push(polyline);
                });

                // Step 4: Response Planning Agent
                rows.response.className = "agent-row running";
                statuses.response.innerText = "RUNNING";
                addConsoleLine("[Response Planning] evaluating ambulance/fire dispatch queues...", "orange");
                await sleep(700);

                statuses.response.innerText = "COMPLETE";
                rows.response.className = "agent-row complete";
                addConsoleLine(data.workflow_log[3] || "[Response Planning] Drafted immediate actions and dispatched responder units. Status: OK", "green");

                // Render Response plan tabs
                const plan = data.response_plan;
                document.getElementById('met-eta').innerText = `${plan.estimated_response_time_minutes} mins`;
                document.getElementById('met-units').innerText = plan.resource_deployment.length;

                document.getElementById('resp-empty').style.display = "none";
                document.getElementById('resp-content').style.display = "block";
                document.getElementById('resp-dispatch').innerText = plan.coordination_message;
                
                const actList = document.getElementById('resp-actions');
                actList.innerHTML = "";
                plan.immediate_actions.forEach(act => {
                    let li = document.createElement('li');
                    li.innerText = act;
                    actList.appendChild(li);
                });

                const depList = document.getElementById('resp-units');
                depList.innerHTML = "";
                plan.resource_deployment.forEach(dep => {
                    let li = document.createElement('li');
                    li.innerHTML = `🚨 <b>${dep.unit_id}</b> (${dep.type}) &rarr; <b>${dep.destination}</b> (${dep.role})`;
                    depList.appendChild(li);
                });

                // Update Map with updated deployed responders
                drawResponders(geo.responder_locations.map(res => {
                    if (plan.deployed_units.includes(res.id)) {
                        res.status = "DEPLOYED";
                    }
                    return res;
                }));

                // Step 5: Citizen Alert Agent
                rows.alert.className = "agent-row running";
                statuses.alert.innerText = "RUNNING";
                addConsoleLine("[Citizen Alerting] generating multilingual warnings, writing safety lists...", "orange");
                await sleep(800);

                statuses.alert.innerText = "COMPLETE";
                rows.alert.className = "agent-row complete";
                addConsoleLine(data.workflow_log[4] || "[Citizen Alerting] Published citizen warnings. Status: OK", "green");

                // Render Alerts tab
                const alerts = data.citizen_alert;
                document.getElementById('alert-empty').style.display = "none";
                document.getElementById('alert-content').style.display = "block";
                document.getElementById('sms-en-text').innerText = alerts.sms_alert_english;
                document.getElementById('sms-en-len').innerText = `${alerts.sms_alert_english.length} chars`;
                document.getElementById('sms-roman-text').innerText = alerts.sms_alert_urdu_roman;
                document.getElementById('sms-roman-len').innerText = `${alerts.sms_alert_urdu_roman.length} chars`;

                const evacList = document.getElementById('alert-evac');
                evacList.innerHTML = "";
                alerts.evacuation_instructions.forEach(step => {
                    let li = document.createElement('li');
                    li.innerText = step;
                    evacList.appendChild(li);
                });

                const warnList = document.getElementById('alert-warnings');
                warnList.innerHTML = "";
                alerts.do_not_do_list.forEach(warn => {
                    let li = document.createElement('li');
                    li.innerText = warn;
                    warnList.appendChild(li);
                });
            }

            function addConsoleLine(text, type) {
                const con = document.getElementById('trace-console');
                if (con.querySelector('div.trace-line') && con.innerHTML.includes('No active pipeline')) {
                    con.innerHTML = "";
                }
                
                let color = "#38bdf8";
                if (type === "orange") color = "#fb923c";
                if (type === "green") color = "#4ade80";
                if (type === "red") color = "#f87171";

                con.innerHTML += `<div class="trace-line" style="color:${color}">&gt; ${text}</div>`;
                con.scrollTop = con.scrollHeight;
            }

            function sleep(ms) {
                return new Promise(resolve => setTimeout(resolve, ms));
            }
        </script>
    </body>
    </html>
    """
    return html_content
