// Satellite Coverage Visualizer - Frontend Logic

let map;
let satellites = [];
let satelliteMarkers = [];
let coverageCircles = [];
let activeTelemetryInterval = null;
let activeSatelliteName = null;
let currentClickLatLng = null;

// Preset fallbacks for common search items to bypass API rate limits
const SEARCH_FALLBACKS = {
    "hyderabad": { lat: 17.3850, lon: 78.4867 },
    "india": { lat: 20.5937, lon: 78.9629 },
    "usa": { lat: 37.0902, lon: -95.7129 },
    "new york": { lat: 40.7128, lon: -74.0060 },
    "nairobi": { lat: -1.2921, lon: 36.8219 },
    "africa": { lat: 1.6508, lon: 31.8824 },
    "tokyo": { lat: 35.6762, lon: 139.6503 },
    "japan": { lat: 36.2048, lon: 138.2529 },
    "london": { lat: 51.5074, lon: -0.1278 },
    "uk": { lat: 55.3781, lon: -3.4360 },
    "sydney": { lat: -33.8688, lon: 151.2093 },
    "australia": { lat: -25.2744, lon: 133.7751 },
    "brazil": { lat: -14.2350, lon: -51.9253 },
    "rio": { lat: -22.9068, lon: -43.1729 },
    "europe": { lat: 46.2276, lon: 2.2137 }
};

document.addEventListener("DOMContentLoaded", () => {
    initMap();
    fetchSatellites();
    setupEventListeners();
});

function initMap() {
    // Center at coordinates (20, 0) with zoom level 2 (world view)
    map = L.map('map', {
        minZoom: 2,
        maxZoom: 9,
        worldCopyJump: true
    }).setView([20, 10], 2);

    // Load CartoDB Dark Matter tile layer
    L.tileLayer('https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png', {
        attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors &copy; <a href="https://carto.com/attributions">CARTO</a>',
        subdomains: 'abcd',
        maxZoom: 20
    }).addTo(map);

    // Map click handler
    map.on('click', (e) => {
        handleMapClick(e.latlng.lat, e.latlng.lng);
    });
}

function setupEventListeners() {
    const searchInput = document.getElementById("countrySearch");
    const searchBtn = document.getElementById("searchBtn");

    searchBtn.addEventListener("click", () => performSearch(searchInput.value));
    searchInput.addEventListener("keypress", (e) => {
        if (e.key === 'Enter') {
            performSearch(searchInput.value);
        }
    });
}

async function fetchSatellites() {
    try {
        const response = await fetch('/api/satellites');
        satellites = await response.json();
        renderSatelliteMarkers();
    } catch (err) {
        console.error("Error loading satellites list:", err);
    }
}

function renderSatelliteMarkers() {
    // Clear existing markers
    satelliteMarkers.forEach(m => map.removeLayer(m));
    satelliteMarkers = [];

    satellites.forEach(sat => {
        // Create custom DivIcon for high-tech satellite markers
        const customIcon = L.divIcon({
            className: 'custom-sat-marker',
            html: `
                <div style="
                    display: flex; 
                    align-items: center; 
                    justify-content: center; 
                    width: 32px; 
                    height: 32px; 
                    background: rgba(15, 23, 42, 0.85); 
                    border: 2px solid ${sat.orbit === 'MEO' ? '#8b5cf6' : '#06b6d4'};
                    color: ${sat.orbit === 'MEO' ? '#c084fc' : '#a5f3fc'}; 
                    border-radius: 50%;
                    box-shadow: 0 0 10px ${sat.orbit === 'MEO' ? 'rgba(139, 92, 246, 0.5)' : 'rgba(6, 182, 212, 0.5)'};
                    cursor: pointer;
                    transition: all 0.3s;
                " class="sat-icon-hover" title="${sat.name}">
                    <i class="fa-solid fa-satellite" style="font-size: 14px;"></i>
                </div>
            `,
            iconSize: [32, 32],
            iconAnchor: [16, 16]
        });

        const marker = L.marker([sat.center_lat, sat.center_lon], { icon: customIcon })
            .addTo(map)
            .bindTooltip(`
                <div style="font-family: 'Orbitron', sans-serif; font-size: 0.8rem; font-weight: bold; color: #fff;">
                    ${sat.name}
                </div>
                <div style="font-size: 0.7rem; color: #94a3b8;">
                    Orbit: ${sat.orbit} (${sat.coverage_region})
                </div>
            `, { direction: 'top', offset: [0, -10] });

        marker.on('click', () => {
            // Click satellite marker redirects map zoom and performs coverage analysis at center
            map.setView([sat.center_lat, sat.center_lon], 4);
            handleMapClick(sat.center_lat, sat.center_lon);
        });

        satelliteMarkers.push(marker);
        
        // Render a faint orbital guideline circle around the satellite coverage center
        const orbitOutline = L.circle([sat.center_lat, sat.center_lon], {
            radius: sat.coverage_radius * 1000,
            color: sat.orbit === 'MEO' ? '#8b5cf6' : '#06b6d4',
            weight: 1,
            dashArray: '5, 8',
            fillColor: 'transparent',
            interactive: false
        }).addTo(map);
        satelliteMarkers.push(orbitOutline);
    });
}

async function handleMapClick(lat, lng) {
    currentClickLatLng = { lat, lon: lng };
    
    // Update LAT / LON coordinates text
    document.getElementById("coordinatesDisplay").textContent = `LAT: ${lat.toFixed(4)} | LON: ${lng.toFixed(4)}`;
    
    try {
        const response = await fetch(`/api/lookup?lat=${lat}&lon=${lng}`);
        const result = await response.json();
        
        if (result.error) {
            console.error("Lookup error:", result.error);
            return;
        }

        // Draw visual indicator on the map at click location
        drawCoverageVisuals(lat, lng, result);

        // Update UI Side Panel
        displayLookupResults(result);
        
    } catch (err) {
        console.error("Error performing coordinate lookup:", err);
    }
}

function drawCoverageVisuals(lat, lng, result) {
    // Clear previous coverage highlight circles and click marker
    coverageCircles.forEach(c => map.removeLayer(c));
    coverageCircles = [];

    // Add a pulsing locator ring at click point
    const locatorIcon = L.divIcon({
        className: 'locator-pulse-ring',
        html: `
            <div style="
                width: 16px;
                height: 16px;
                background: #fff;
                border: 2px solid var(--color-primary);
                border-radius: 50%;
                box-shadow: 0 0 15px #fff;
                position: relative;
            ">
                <div style="
                    position: absolute;
                    top: -12px;
                    left: -12px;
                    width: 36px;
                    height: 36px;
                    border: 2px solid #06b6d4;
                    border-radius: 50%;
                    animation: pulse-orbit 1.5s infinite ease-out;
                    opacity: 0;
                "></div>
            </div>
        `,
        iconSize: [16, 16],
        iconAnchor: [8, 8]
    });

    const locatorMarker = L.marker([lat, lng], { icon: locatorIcon, interactive: false }).addTo(map);
    coverageCircles.push(locatorMarker);

    // If there is a recommended satellite in-range, highlight its beam circle
    if (result.recommended && result.recommended.in_range) {
        const recSat = satellites.find(s => s.name === result.recommended.satellite);
        if (recSat) {
            // Pick color based on coverage quality
            let circleColor = '#10b981'; // green
            if (result.recommended.coverage === 'Average') circleColor = '#f59e0b'; // yellow
            if (result.recommended.coverage === 'Weak') circleColor = '#ef4444'; // red

            const coverageCircle = L.circle([recSat.center_lat, recSat.center_lon], {
                radius: recSat.coverage_radius * 1000,
                color: circleColor,
                weight: 2,
                fillColor: circleColor,
                fillOpacity: 0.15,
                dashArray: '3, 5'
            }).addTo(map);
            
            coverageCircles.push(coverageCircle);
        }
    }
}

function displayLookupResults(result) {
    // Toggle layout visibility
    document.getElementById("welcomePanel").style.display = 'none';
    document.getElementById("resultsPanel").style.display = 'block';
    document.getElementById("telemetryPanel").style.display = 'block';
    
    const rec = result.recommended;
    
    if (rec) {
        // Set Recommended Details
        document.getElementById("recSatName").textContent = rec.satellite;
        document.getElementById("recSatOrbit").textContent = `${rec.orbit} Orbit (${rec.coverage_region})`;
        
        // Set Specs Route Details page Link
        document.getElementById("viewSpecsLink").href = `/satellite/${rec.satellite}`;
        
        // Metrics cards
        const covEl = document.getElementById("valCoverage");
        const sigEl = document.getElementById("valSignal");
        const latEl = document.getElementById("valLatency");
        const bndEl = document.getElementById("valBandwidth");
        
        covEl.textContent = rec.coverage;
        sigEl.textContent = rec.signal;
        latEl.textContent = rec.latency;
        bndEl.textContent = rec.bandwidth;
        
        // Reset and assign color classes
        covEl.className = "metric-value";
        sigEl.className = "metric-value";
        
        const coverageClass = rec.coverage.toLowerCase().replace(/\s+/g, "-");
        covEl.classList.add(coverageClass);
        sigEl.classList.add(coverageClass);
        
        // Start live telemetry loop
        startTelemetryLoop(rec.satellite);
    } else {
        // Fallback for no satellites at all
        document.getElementById("recSatName").textContent = "No Coverage";
        document.getElementById("recSatOrbit").textContent = "N/A";
        document.getElementById("valCoverage").textContent = "None";
        document.getElementById("valSignal").textContent = "0%";
        document.getElementById("valLatency").textContent = "--";
        document.getElementById("valBandwidth").textContent = "0 Mbps";
        stopTelemetryLoop();
    }
    
    // Set Alternatives
    const alternativesContainer = document.getElementById("alternativesPanel");
    const alternativesList = document.getElementById("alternativesList");
    alternativesList.innerHTML = "";
    
    if (result.alternatives && result.alternatives.length > 0) {
        alternativesContainer.style.display = 'block';
        
        result.alternatives.forEach(alt => {
            const item = document.createElement("div");
            item.className = "alt-item";
            
            // Format styling class based on signal level
            let sigClass = "excellent";
            if (alt.in_range) {
                if (alt.coverage === 'Average') sigClass = "average";
                if (alt.coverage === 'Weak') sigClass = "weak";
            } else {
                sigClass = "weak";
            }
            
            item.innerHTML = `
                <div class="alt-info">
                    <div class="alt-name">${alt.satellite}</div>
                    <div class="alt-meta">${alt.orbit} • ${alt.in_range ? alt.coverage_region : 'Out of Range'}</div>
                </div>
                <div class="alt-metrics">
                    <div class="alt-signal metric-value ${sigClass}">${alt.in_range ? alt.signal : 'No Coverage'}</div>
                    <div class="alt-latency">${alt.in_range ? alt.latency : '---'}</div>
                </div>
            `;
            
            // Clicking alternative satellite switches main recommended display focus to it!
            item.addEventListener("click", () => {
                // Focus on this satellite instead
                const simulatedResult = {
                    recommended: alt,
                    alternatives: [
                        result.recommended, 
                        ...result.alternatives.filter(a => a.satellite !== alt.satellite)
                    ]
                };
                // Redraw coverage beams for selected satellite
                drawCoverageVisuals(currentClickLatLng.lat, currentClickLatLng.lon, simulatedResult);
                displayLookupResults(simulatedResult);
            });
            
            alternativesList.appendChild(item);
        });
    } else {
        alternativesContainer.style.display = 'none';
    }
}

// TELEMETRY MONITOR POLLING LOOP
function startTelemetryLoop(satelliteName) {
    if (activeTelemetryInterval) {
        clearInterval(activeTelemetryInterval);
    }
    
    activeSatelliteName = satelliteName;
    
    // Immediate call on select
    updateTelemetryData(satelliteName);
    
    // Schedule 5 seconds polling interval
    activeTelemetryInterval = setInterval(() => {
        updateTelemetryData(activeSatelliteName);
    }, 5000);
}

function stopTelemetryLoop() {
    if (activeTelemetryInterval) {
        clearInterval(activeTelemetryInterval);
        activeTelemetryInterval = null;
    }
    activeSatelliteName = null;
}

async function updateTelemetryData(name) {
    if (!name) return;
    
    try {
        const response = await fetch(`/api/telemetry/${name}`);
        const data = await response.json();
        
        if (data.error) {
            console.error("Telemetry error:", data.error);
            return;
        }
        
        // Update values with a visual flash or transition
        const statusEl = document.getElementById("telStatus");
        const bandwidthEl = document.getElementById("telBandwidth");
        const tempEl = document.getElementById("telTemp");
        const powerEl = document.getElementById("telPower");
        const usersEl = document.getElementById("telUsers");
        const pulseEl = document.getElementById("telemetryPulse");
        
        statusEl.textContent = data.status;
        bandwidthEl.textContent = data.bandwidth_utilized;
        tempEl.textContent = data.temperature;
        powerEl.textContent = data.power;
        usersEl.textContent = data.connected_users;
        
        // Adjust indicator color if warning status exists
        if (data.status.toLowerCase().includes("warning")) {
            pulseEl.className = "telemetry-pulse warning";
            statusEl.style.color = "var(--color-average)";
        } else {
            pulseEl.className = "telemetry-pulse";
            statusEl.style.color = "var(--color-excellent)";
        }
        
        // Flash glow effect on update
        [statusEl, bandwidthEl, tempEl, powerEl, usersEl].forEach(el => {
            el.style.opacity = 0.5;
            setTimeout(() => { el.style.opacity = 1; }, 150);
        });
        
    } catch (err) {
        console.error("Error retrieving telemetry data:", err);
    }
}

// SEARCH BOX ACTION
async function performSearch(query) {
    if (!query || query.trim() === "") return;
    const cleanQuery = query.trim().toLowerCase();
    
    // Check preset coordinates mapping first (fast and robust fallback)
    if (SEARCH_FALLBACKS[cleanQuery]) {
        const coords = SEARCH_FALLBACKS[cleanQuery];
        map.setView([coords.lat, coords.lon], 5);
        handleMapClick(coords.lat, coords.lon);
        return;
    }
    
    // Check partial text matches in fallbacks
    for (const key in SEARCH_FALLBACKS) {
        if (cleanQuery.includes(key) || key.includes(cleanQuery)) {
            const coords = SEARCH_FALLBACKS[key];
            map.setView([coords.lat, coords.lon], 5);
            handleMapClick(coords.lat, coords.lon);
            return;
        }
    }
    
    // If not in presets, query OpenStreetMap Nominatim geocoder API
    try {
        const response = await fetch(`https://nominatim.openstreetmap.org/search?format=json&q=${encodeURIComponent(query)}&limit=1`, {
            headers: {
                "User-Agent": "SatelliteCoverageVisualizer/1.0 (ses_demo_network_tool)"
            }
        });
        
        const data = await response.json();
        
        if (data && data.length > 0) {
            const lat = parseFloat(data[0].lat);
            const lon = parseFloat(data[0].lon);
            map.setView([lat, lon], 5);
            handleMapClick(lat, lon);
        } else {
            alert(`Location "${query}" could not be resolved. Please try clicking directly on the map.`);
        }
    } catch (err) {
        console.error("Geocoding service error:", err);
        alert("Search service temporary unavailable. Please click directly on the map.");
    }
}
