# FloodGuard Maharashtra

**AI-GIS Flood Intelligence, Evacuation Routing & Public Welfare Decision-Support Platform**

FloodGuard Maharashtra is a full-stack geospatial emergency and welfare decision-support platform covering **199 villages**, **15 verified healthcare facilities**, and **13 district/tehsil administration & relief offices** across **Chandrapur**, **Gadchiroli**, and **Bhandara** districts in Maharashtra, India.

It combines interactive GIS mapping, metric-CRS flood-aware road routing, live meteorological/terrain telemetry, explainable AI tactical directives, and direct SOS dispatch in a **React + Vite** web application backed by a **Python Starlette/Uvicorn** geospatial API.

---

## Key Capabilities

### 1. Interactive Geospatial Intelligence (Leaflet + GeoPandas)
- **Maharashtra Study-Region Lock**: Focused on Chandrapur, Gadchiroli, and Bhandara (`18.6°N–21.9°N`, `78.2°E–81.2°E`) with district-level filtering and automatic bounds fitting.
- **Multi-Layer GIS Visualization**: Village boundaries (click-to-inspect), Flood Inundation Zones, River Network, Healthcare Facilities, Major Administration Offices & Relief Hubs, Road Network, and a Historical Landslide layer slot (`data/external/landslides_maharashtra.geojson`).
- **Thematic Analysis Modes**: Switch between Standard Map, Flood Exposure, Vulnerability Tiers (`Low <30`, `Moderate 30–50`, `High ≥50`), and Service Access Gaps.

### 2. Flood-Aware Emergency Routing (`EPSG:32644` + Dijkstra)
- Snaps origin villages and destinations to the road network with connectivity validation (`<= 2.0 km` snap threshold).
- Penalizes road segments intersecting mapped flood inundation polygons so Dijkstra computes safer evacuation corridors.
- Supports routing to both **Emergency Hospitals** and **Major Administration Offices / Relief Hubs**, reporting distance (`km`), travel time (`min`), route risk tier, and flood exposure (`km`).

### 3. Immediate Tactical Directives & Explainable AI
- Evaluates configurable service-radius coverage (`2–15 km`) across Healthcare, Evacuation Shelters, Schools, Hostels, Potable Water, and Road Connectivity.
- Uses **Google Gemini** (with a 100% deterministic rule-based fallback when offline) to translate calculated vulnerability and service-gap scores into grounded administrative directives without altering underlying metrics.

### 4. Live Telemetry, Terrain & Emergency SOS Dispatch
- **Live Weather & Official Alerts**: Integrates OpenWeather / Open-Meteo, IMD District CAP feeds, NDMA-SACHET CAP, and Central Water Commission (CWC) status.
- **Live Terrain & Slope**: Queries Copernicus 90m DEM via Open-Meteo Elevation API for village elevation (`m`), local slope (`°`), and terrain classification (`Low-Lying Floodplain`, `Gentle Plain`, `Moderate/Steep Slope`).
- **SOS Dispatch Modal**: Connects residents directly with their **Local Tehsil / District DDMA Administration Office (`1077`)** and **Village Branch / Sub Post Office (`1800-266-6868`)**, logging dispatch receipts and providing one-tap voice helplines (`112`, `1077`, `108`).

### 5. Dual Modes & Multilingual Support
- **Citizen Mode**: Plain-language flood risk status, nearest hospital & relief hub, live weather, interactive flood map, and safe route finder.
- **Administrator Mode**: Executive regional snapshot, KPI scorecards, tactical directives, priority communities ledger with CSV export, and live connector diagnostics.
- **Languages**: Full UI and directive support in **English**, **Marathi (मराठी)**, and **Hindi (हिंदी)**.

---

## Architecture

```text
AI_Flood_Welfare/
├── api_server.py                 # Starlette + Uvicorn REST API (/api/villages, /api/gis/*, /api/route, /api/directives, /api/sos)
├── frontend/                     # React 18 + Vite + Leaflet + Lucide web application (npm run dev)
│   ├── src/
│   │   ├── App.jsx               # Two-tier header, autocomplete village search, mode & language switcher
│   │   ├── views/
│   │   │   ├── CitizenView.jsx   # Citizen home, flood map, hospitals, weather & route flow
│   │   │   └── AdminView.jsx     # Command overview, tactical directives, GIS intelligence & operations
│   │   └── components/
│   │       ├── GisMap.jsx        # Interactive Leaflet map with cached GeoJSON layers & floating/top controls
│   │       ├── RouteSimulator.jsx# Unified flood-aware route calculator (Hospitals + Admin Offices)
│   │       ├── TacticalDirectives.jsx
│   │       └── SosModal.jsx      # Local Administration & Post Office SOS dispatch modal
├── src/                          # Core Python GIS, routing, AI & live-data engines
│   ├── flood_route_engine.py     # Metric EPSG:32644 flood-penalized Dijkstra routing
│   ├── tactical_directives_engine.py
│   ├── emergency_decision_engine.py
│   ├── facility_engine.py
│   └── live_data/                # openweather.py, imd_alerts.py, sachet_alerts.py, cwc_flood_status.py, elevation.py
├── data/                         # GIS GeoJSONs (villages, flood zones, rivers, roads, hospitals, admin offices, landslides)
└── scripts/                      # Verification & audit test suites
```

---

## Local Setup & Running

### Prerequisites
- Python 3.10+ (`.venv` recommended)
- Node.js 20+ & `npm`

### 1. Start the Python Backend API
```powershell
.\.venv\Scripts\python.exe -m uvicorn api_server:app --host 127.0.0.1 --port 8000
```

### 2. Start the React Frontend (`npm run dev`)
```powershell
cd frontend
npm install
npm run dev
```
Open **http://localhost:5173/** in your browser (Vite automatically proxies `/api/*` requests to `http://127.0.0.1:8000`).

*(Optional)* Legacy Streamlit interface:
```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

---

## Environment Variables (`.env`)
Create a `.env` file in the project root for optional live/AI keys (the app falls back gracefully if omitted):
```env
GEMINI_API_KEY=your_gemini_api_key
OPENWEATHER_API_KEY=your_openweather_api_key
```

---

## Verification & Audit Suites

Run the backend QA and routing audits from the project root:
```powershell
.\.venv\Scripts\python.exe scripts/test_route_accuracy_audit.py
.\.venv\Scripts\python.exe scripts/test_routing_engine_suite.py
.\.venv\Scripts\python.exe scripts/test_tactical_directives_audit.py
```

Build-check the React frontend:
```powershell
npm --prefix frontend run build
```

---

## Disclaimer
FloodGuard Maharashtra is a geospatial decision-support system. Always follow official instructions from NDRF, SDRF, IMD, and District Disaster Management Authorities (DDMA) during active emergencies.
