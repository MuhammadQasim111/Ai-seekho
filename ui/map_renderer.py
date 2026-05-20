import json

def render_crisis_map(geo_impact: dict = None, crisis_event: dict = None) -> str:
    """
    Generates a premium Leaflet.js HTML map themed in dark command-center style.
    Features:
    - Centers on Lahore (or geocoded crisis center).
    - Pulsing red circle at crisis epicenter.
    - Shaded red impact polygon (affected radius).
    - Glowing, animated green evacuation corridors.
    - Custom styled emoji markers for dispatched/available emergency units.
    - Beautiful dark legend and UI styling.
    - CartoDB DarkMatter tiles (100% free, no API key).
    """
    # 1. Determine center and zoom
    if geo_impact and "map_center_lat" in geo_impact:
        center_lat = geo_impact["map_center_lat"]
        center_lng = geo_impact["map_center_lng"]
        zoom = 13
        has_active_crisis = "true"
    else:
        # Default to Lahore Center (Gulberg Zone)
        center_lat = 31.5204
        center_lng = 74.3587
        zoom = 12
        has_active_crisis = "false"
        
    # 2. Extract radius
    radius_km = 1.0
    if crisis_event and "affected_radius_km" in crisis_event:
        radius_km = crisis_event["affected_radius_km"]
    radius_meters = radius_km * 1000
    
    # 3. Serialize data to JSON for JS injection
    evacuation_routes_json = json.dumps(geo_impact.get("evacuation_routes", [])) if geo_impact else "[]"
    responders_json = json.dumps(geo_impact.get("responder_locations", [])) if geo_impact else "[]"
    
    # Custom markers styling
    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>RaahatBot Command Center Map</title>
        <meta charset="utf-8" />
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        
        <!-- Leaflet CSS & JS -->
        <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" integrity="sha256-p4NxAoJBhIIN+hmNHrzRCf9tD/miZyoHS5obTRR9BMY=" crossorigin=""/>
        <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js" integrity="sha256-20nQCchB9co0qIjJZRGuk2/Z9VM+kNiyxNV1lvTlZBo=" crossorigin=""></script>
        
        <style>
            html, body, #map {{
                width: 100%;
                height: 100%;
                margin: 0;
                padding: 0;
                background-color: #0a0e1a;
                font-family: 'Inter', system-ui, -apple-system, sans-serif;
            }}
            
            /* Evacuation Route Flowing Animation */
            @keyframes flow {{
                to {{
                    stroke-dashoffset: -20;
                }}
            }}
            .flow-path {{
                stroke-dasharray: 8, 8;
                animation: flow 1.2s linear infinite;
            }}
            
            /* Pulsing Epicenter CSS Animation */
            @keyframes pulse {{
                0% {{
                    transform: scale(0.6);
                    opacity: 0.9;
                }}
                100% {{
                    transform: scale(2.2);
                    opacity: 0.0;
                }}
            }}
            .pulse-container {{
                position: relative;
                width: 30px;
                height: 30px;
            }}
            .pulse-dot {{
                width: 12px;
                height: 12px;
                border-radius: 50%;
                background: #ef4444;
                position: absolute;
                top: 9px;
                left: 9px;
                box-shadow: 0 0 8px #ef4444;
            }}
            .pulse-ring {{
                border: 3px solid #ef4444;
                border-radius: 50%;
                height: 30px;
                width: 30px;
                position: absolute;
                left: 0;
                top: 0;
                animation: pulse 1.8s ease-out infinite;
                opacity: 0;
            }}
            
            /* Custom styled popup */
            .leaflet-popup-content-wrapper {{
                background: #111827 !important;
                color: #f3f4f6 !important;
                border: 1px solid #374151 !important;
                border-radius: 8px !important;
                box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.5) !important;
            }}
            .leaflet-popup-tip {{
                background: #111827 !important;
                border: 1px solid #374151 !important;
            }}
            
            /* Legend styling */
            .legend {{
                background: rgba(17, 24, 39, 0.9) !important;
                border: 1px solid #374151 !important;
                color: #f3f4f6 !important;
                padding: 10px 15px !important;
                border-radius: 8px !important;
                font-size: 11px !important;
                line-height: 18px !important;
                box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.2) !important;
                backdrop-filter: blur(4px);
            }}
            .legend-item {{
                display: flex;
                align-items: center;
                margin-bottom: 5px;
            }}
            .legend-color {{
                width: 12px;
                height: 12px;
                border-radius: 50%;
                margin-right: 8px;
                display: inline-block;
            }}
        </style>
    </head>
    <body>
        <div id="map"></div>
        <script>
            // Initialize map center on Lahore
            const map = L.map('map', {{
                zoomControl: true,
                attributionControl: false
            }}).setView([{center_lat}, {center_lng}], {zoom});

            // Use CartoDB Dark Matter tiles (sleek dark aesthetic)
            L.tileLayer('https://{{s}}.basemaps.cartocdn.com/dark_all/{{z}}/{{x}}/{{y}}{{r}}.png', {{
                maxZoom: 20
            }}).addTo(map);

            const hasCrisis = {has_active_crisis};
            
            if (hasCrisis) {{
                // 1. Add Pulsing Epicenter
                const pulseIcon = L.divIcon({{
                    html: '<div class="pulse-container"><div class="pulse-dot"></div><div class="pulse-ring"></div></div>',
                    className: 'custom-pulse-marker',
                    iconSize: [30, 30],
                    iconAnchor: [15, 15]
                }});
                
                L.marker([{center_lat}, {center_lng}], {{ icon: pulseIcon }})
                    .addTo(map)
                    .bindPopup("<b>Crisis Epicenter</b><br>{crisis_event.get('location', 'Lahore')}<br>Severity: <span style='color:#ef4444; font-weight:bold;'>{crisis_event.get('severity', 'MEDIUM')}</span>")
                    .openPopup();
                
                // 2. Add Shaded Impact Radius Circle
                L.circle([{center_lat}, {center_lng}], {{
                    color: '#ef4444',
                    fillColor: '#ef4444',
                    fillOpacity: 0.15,
                    weight: 1.5,
                    dashArray: '5, 5'
                }}).addTo(map);
                
                // 3. Add Flowing Evacuation Corridors
                const routes = {evacuation_routes_json};
                routes.forEach(route => {{
                    const polyline = L.polyline(route.coords, {{
                        color: '#00ff87', // Neon green
                        weight: 4,
                        opacity: 0.8,
                        className: 'flow-path'
                    }}).addTo(map);
                    polyline.bindPopup("<b>Evacuation Corridor:</b> " + route.name);
                }});
            }}
            
            // 4. Add Responder Unit Markers
            const responders = {responders_json};
            responders.forEach(res => {{
                // Emoji selection based on type
                let emoji = "🚑";
                let color = "#3b82f6"; // Blue for ambulance
                
                if (res.type === "Fire Engine") {{
                    emoji = "🚒";
                    color = "#f97316"; // Orange for fire
                }} else if (res.type === "Police Patrol") {{
                    emoji = "🚓";
                    color = "#eab308"; // Yellow for police
                }}
                
                const markerIcon = L.divIcon({{
                    html: `<div style="background-color: ${{(res.status === 'DEPLOYED' ? '#ef4444' : color)}}; border: 2px solid white; border-radius: 50%; width: 28px; height: 28px; display: flex; align-items: center; justify-content: center; font-size: 15px; box-shadow: 0 0 8px rgba(0,0,0,0.6); position: relative;">
                             ${{emoji}}
                             ${{res.status === 'DEPLOYED' ? '<div style="position:absolute; bottom:-3px; right:-3px; background:#ef4444; width:10px; height:10px; border-radius:50%; border:1.5px solid white;"></div>' : ''}}
                           </div>`,
                    className: 'custom-responder-marker',
                    iconSize: [28, 28],
                    iconAnchor: [14, 14]
                }});
                
                L.marker([res.lat, res.lng], {{ icon: markerIcon }})
                    .addTo(map)
                    .bindPopup(`<b>Unit ID:</b> ${{res.id}}<br>
                               <b>Type:</b> ${{res.type}}<br>
                               <b>Operator:</b> ${{res.operator}}<br>
                               <b>Status:</b> <span style="color:${{res.status === 'DEPLOYED' ? '#ef4444' : '#00ff87'}}; font-weight:bold;">${{res.status}}</span>
                               ${{res.distance_km !== undefined ? `<br><b>Distance to Crisis:</b> ${{res.distance_km}} km` : ''}}`);
            }});

            // 5. Add Legend Control
            const legend = L.control({{ position: 'bottomleft' }});
            legend.onAdd = function(map) {{
                const div = L.DomUtil.create('div', 'legend');
                div.innerHTML = `
                    <div style="font-weight: bold; margin-bottom: 6px; border-bottom: 1px solid #374151; padding-bottom: 4px; color: #00ff87;">CRISIS COMMAND MAP</div>
                    <div class="legend-item">
                        <span class="legend-color" style="background: #ef4444; box-shadow: 0 0 5px #ef4444;"></span>
                        <span>Crisis Epicenter</span>
                    </div>
                    <div class="legend-item">
                        <span class="legend-color" style="border: 1px dashed #ef4444; background: rgba(239, 68, 68, 0.15); border-radius: 2px;"></span>
                        <span>Impact Radius ({radius_km} km)</span>
                    </div>
                    <div class="legend-item">
                        <span style="border-bottom: 2px dashed #00ff87; width: 14px; display: inline-block; margin-right: 8px;"></span>
                        <span>Evacuation Route (Flowing)</span>
                    </div>
                    <div class="legend-item">
                        <span style="font-size: 14px; margin-right: 8px;">🚑</span>
                        <span>Ambulance Unit</span>
                    </div>
                    <div class="legend-item">
                        <span style="font-size: 14px; margin-right: 8px;">🚒</span>
                        <span>Fire Unit</span>
                    </div>
                    <div class="legend-item">
                        <span style="font-size: 14px; margin-right: 8px;">🚓</span>
                        <span>Police Patrol</span>
                    </div>
                    <div style="font-size: 9px; margin-top: 5px; color: #9ca3af; border-top: 1px solid #374151; padding-top: 4px;">
                        Status: ${{hasCrisis ? '<span style="color:#ef4444;">CRISIS ACTIVE</span>' : '<span style="color:#00ff87;">MONITORING MODE</span>'}}
                    </div>
                `;
                return div;
            }};
            legend.addTo(map);
        </script>
    </body>
    </html>
    """
    return html_content
