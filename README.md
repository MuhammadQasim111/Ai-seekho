# RaahatBot — Lahore Urban Crisis Intelligence System

## What is this?
RaahatBot is a production-grade, multi-agent AI crisis intelligence platform and operating system designed for smart-city crisis management in Lahore, Pakistan. Built as an AI-native command center, it processes raw crisis alerts written in English, Roman Urdu, or mixed text, performs semantic feature extraction and geocoding, classifies risks, routes emergency resources dynamically, and alerts citizens in multiple languages. It serves as an audit-ready, real-time coordination engine for disaster management and municipal services during urban emergencies like flooding, fires, traffic collapses, and transformer explosions.

## Architecture
The coordination pipeline is modeled as an intelligence graph where five cooperative AI agents run sequentially, communicating changes to a central graph state:

```mermaid
graph TD
    Input[Citizen Emergency Report] --> A[Signal Ingestion Agent]
    A -->|SignalPayload| B[Crisis Detection Agent]
    B -->|CrisisEvent| C[Geo-Impact Agent]
    C -->|GeoImpact| D[Response Planning Agent]
    D -->|ResponsePlan| E[Citizen Alert Agent]
    E -->|CitizenAlert| Output[Dashboard & Public SMS]
```

## Agent Pipeline
1. **Signal Ingestion Agent:** Normalizes incoming text, handles Roman Urdu transliteration, computes local text embeddings, and extracts locations and crisis concepts.
2. **Crisis Detection Agent:** Validates location landmarks, classifies crisis type and severity, and applies confidence-based sanity overrides.
3. **Geo-Impact Agent:** Geocodes location details (local matching + OSM API), identifies affected administrative zones, computes nearby roads, and coordinates evacuation corridors.
4. **Response Planning Agent:** Evaluates local emergency responder availability, issues dispatch commands, and updates responder statuses.
5. **Citizen Alert Agent:** Compiles emergency SMS notifications in English and Roman Urdu, outputs safety instructions, and writes public warnings.

## Tech Stack
- **LLM Engine:** Groq API (llama-4-scout-17b-16e-instruct / fallback models)
- **Agent Orchestrator:** LangGraph StateGraph (with fallback execution state engine)
- **Frontend / Dashboard:** Streamlit, CSS, HTML5
- **Maps API:** Leaflet.js with CartoDB DarkMatter tiles (100% free and open-source, no Google Maps API charges)
- **Geocoding:** Local Landmarks database (`data/lahore_zones.json`) + OpenStreetMap Nominatim API
- **Embeddings:** Local SentenceTransformers (`all-MiniLM-L6-v2`) / deterministic hash embeddings fallback

## How to run
1. Clone the repository into your workspace.
2. Create and activate a virtual environment:
   ```bash
   py -m venv .venv
   .venv\Scripts\activate
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Set up your environment variables in `.env`:
   ```bash
   GROQ_API_KEY=your_groq_api_key_here
   ```
5. Run the Streamlit Dashboard:
   ```bash
   streamlit run app.py
   ```

## Demo scenarios
To test the pipeline, you can use these five pre-configured scenarios or type them directly into the input bar:
1. **Flood Event:** `Johar Town mein pani bhar gaya near Emporium Mall, gaariyan phans gayi hain`
2. **Fire Event:** `Fire broke out at Anarkali Bazaar, thick black smoke visible from Liberty Market`
3. **Power Explosion:** `Transformer blast in DHA Phase 5, whole sector bijli gone and flames are spreading`
4. **Traffic Collapse:** `Main Boulevard Gulberg complete jam, koi rasta nahi mil raha subah se`
5. **Gas Leak:** `Gas leak reported near Cavalry Ground residential area, people are feeling dizzy`

## Hackathon context
Google AI Seekho — Challenge 3: Crisis Intelligence
