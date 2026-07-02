# Satellite Coverage Visualizer

An interactive web application to visualize satellite coverage across the globe, calculate real-time connection metrics for any location, and monitor simulated network health. Built as a tool for network planners and engineers to quickly answer customer coverage inquiries.

## Features

1. **Interactive World Map**: A beautiful Leaflet.js dark map displaying active SES satellite markers and their coverage regions.
2. **Dynamic Link Analysis**: Click anywhere on the map or search a location (e.g., "Hyderabad") to retrieve the serving satellite, signal strength, estimated latency, and bandwidth.
3. **Advanced Optimal Recommendation**: If multiple satellites serve a location, the application automatically determines the best match based on latency, signal strength, and throughput, while showing other satellites under "Alternative Coverage".
4. **Live Telemetry Dashboard**: Simulated dashboard updates telemetry data (status, utilized bandwidth, solar array temperature, battery power, and active terminals) every 5 seconds.
5. **Technical Specifications Page**: Detailed spec sheet showing launchers, mass, frequency bands, orbits, and mission profiles alongside high-fidelity renders.

---

## Folder Structure

```
SatelliteCoverage/
│
├── app.py                  # Main Flask application
├── requirements.txt        # Python dependencies
├── test_app.py             # Automated unit tests
│
├── database/
│   ├── init_db.py          # SQLite database initializer and seeder
│   └── satellites.db       # Seeding database
│
├── templates/
│   ├── index.html          # Dashboard page template
│   └── satellite.html      # Details spec page template
│
└── static/
    ├── style.css           # Space Operations themed CSS styles
    ├── script.js           # Leaflet map logic & telemetry polling loop
    └── images/
        └── satellite.png   # Generated satellite illustration render
```

---

## Getting Started

### Prerequisites

- Python 3.8+
- pip

### Installation & Run

1. Navigate to the project folder:
   ```bash
   cd SatelliteCoverage
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Seed the database:
   ```bash
   python database/init_db.py
   ```

4. Start the server:
   ```bash
   python app.py
   ```

5. Open your browser and navigate to `http://127.0.0.1:5000`.

### Running Tests

Execute the automated test suite to verify routing and calculation logic:
```bash
python test_app.py
```

---

## Product Thinking & Future Enhancements

These concepts represent potential expansions for transition into production-grade network planning tools:

- **Live Weather Integration**: Integrate real-time weather APIs to simulate rain fade or atmospheric attenuation on Ka-band signal propagation.
- **Real Satellite Ephemerides**: Connect to public NORAD Space-Track TLE APIs to trace real-time satellite orbital positions instead of stationary centers.
- **AI-based Beam Capacity Forecasting**: Implement machine learning models to forecast peak traffic hours and recommend proactive beam shaping.
- **Multi-satellite Handover Simulation**: Model path trajectories for mobile platforms (ships, planes) and display predictive handovers between beams.
- **Outage Alerting**: Send webhooks or SMS notifications when telemetry parameters trigger fault warnings.
