import os
import math
import random
import sqlite3
from flask import Flask, render_template, jsonify, request

app = Flask(__name__)

# Base path configuration
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, 'database', 'satellites.db')

def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def haversine_distance(lat1, lon1, lat2, lon2):
    """
    Calculate the great-circle distance between two points on the Earth's surface
    in kilometers using the Haversine formula.
    """
    R = 6371.0  # Earth's radius in km
    
    # Convert latitude and longitude to radians
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)
    
    a = (math.sin(delta_phi / 2.0) ** 2 +
         math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2.0) ** 2)
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    
    return R * c

def parse_max_speed(speed_str):
    """
    Parses speed string like '250 Mbps' or '1.2 Gbps' into numeric Mbps.
    """
    try:
        parts = speed_str.split()
        val = float(parts[0])
        unit = parts[1].lower()
        if 'gbps' in unit:
            return val * 1000
        return val
    except Exception:
        return 100.0  # fallback

def calculate_metrics(sat, distance):
    """
    Calculate coverage, signal, latency, and available bandwidth based on distance.
    """
    radius = sat['coverage_radius']
    
    # Check if distance is in range
    in_range = distance <= radius
    
    if in_range:
        # Signal degrades from center (100%) to edge (30%)
        ratio = distance / radius
        signal_base = 100.0 - (ratio * 70.0)
        # Add small random noise
        signal = max(30, min(99, int(signal_base + random.uniform(-4, 4))))
        
        # Coverage quality
        if signal >= 80:
            coverage = "Excellent"
        elif signal >= 50:
            coverage = "Average"
        else:
            coverage = "Weak"
            
        # Latency based on Orbit Type and distance
        # GEO is ~35,786 km away (latency ~500ms-600ms)
        # MEO is ~8,000 km away (latency ~120ms-180ms)
        # LEO is ~500-1500 km away (latency ~30ms-50ms)
        orbit = sat['orbit'].upper()
        if "GEO" in orbit:
            base_latency = 520
            latency_delta = ratio * 60
        elif "MEO" in orbit:
            base_latency = 120
            latency_delta = ratio * 30
        else:  # LEO
            base_latency = 30
            latency_delta = ratio * 15
        
        latency = int(base_latency + latency_delta + random.randint(-5, 5))
        
        # Available Bandwidth: max speed scaled by signal quality
        max_speed_mbps = parse_max_speed(sat['max_speed'])
        scaled_speed = max_speed_mbps * (signal / 100.0)
        
        if scaled_speed >= 1000:
            bandwidth = f"{scaled_speed/1000.0:.1f} Gbps"
        else:
            bandwidth = f"{int(scaled_speed)} Mbps"
    else:
        # Out of range fallback
        signal = 0
        coverage = "Out of Range"
        orbit = sat['orbit'].upper()
        if "GEO" in orbit:
            latency = 650
        elif "MEO" in orbit:
            latency = 250
        else:
            latency = 90
        bandwidth = "0 Mbps"
        
    return {
        "satellite": sat['name'],
        "orbit": sat['orbit'],
        "coverage": coverage,
        "signal": f"{signal}%",
        "signal_value": signal,
        "latency": f"{latency} ms",
        "latency_value": latency,
        "bandwidth": bandwidth,
        "distance_km": int(distance),
        "in_range": in_range,
        "coverage_region": sat['coverage_region']
    }

# RENDER HTML PAGES
@app.route('/')
def home():
    return render_template('index.html')

@app.route('/satellite/<name>')
def satellite_detail(name):
    conn = get_db_connection()
    sat = conn.execute('SELECT * FROM satellites WHERE name = ?', (name,)).fetchone()
    conn.close()
    
    if sat is None:
        return "Satellite Not Found", 404
        
    return render_template('satellite.html', satellite=sat)

# API ENDPOINTS
@app.route('/api/satellites')
def list_satellites():
    conn = get_db_connection()
    rows = conn.execute('SELECT * FROM satellites').fetchall()
    conn.close()
    
    satellites = []
    for r in rows:
        satellites.append({
            "name": r['name'],
            "orbit": r['orbit'],
            "orbit_altitude": r['orbit_altitude'],
            "launch_year": r['launch_year'],
            "launcher": r['launcher'],
            "mass": r['mass'],
            "frequency_band": r['frequency_band'],
            "status": r['status'],
            "coverage_region": r['coverage_region'],
            "center_lat": r['center_lat'],
            "center_lon": r['center_lon'],
            "coverage_radius": r['coverage_radius'],
            "max_speed": r['max_speed'],
            "description": r['description']
        })
    return jsonify(satellites)

@app.route('/api/lookup')
def lookup_coverage():
    try:
        lat = float(request.args.get('lat'))
        lon = float(request.args.get('lon'))
    except (TypeError, ValueError):
        return jsonify({"error": "Invalid or missing latitude/longitude parameters"}), 400
        
    conn = get_db_connection()
    rows = conn.execute('SELECT * FROM satellites').fetchall()
    conn.close()
    
    in_range_results = []
    out_of_range_results = []
    
    for row in rows:
        distance = haversine_distance(lat, lon, row['center_lat'], row['center_lon'])
        metrics = calculate_metrics(row, distance)
        
        if metrics['in_range']:
            in_range_results.append(metrics)
        else:
            out_of_range_results.append(metrics)
            
    # Sort in-range satellites to find the "best" recommended satellite.
    # Score formula: higher signal (weight 1.5) and lower latency (weight -0.1) is better.
    # We also give a slight bonus for higher maximum bandwidth capabilities of the satellite.
    if in_range_results:
        for item in in_range_results:
            # Calculate a recommendation score
            # Higher is better
            latency_score = max(0, 1000 - item['latency_value']) * 0.2
            signal_score = item['signal_value'] * 1.5
            item['score'] = latency_score + signal_score
            
        # Sort by score descending
        in_range_results.sort(key=lambda x: x['score'], reverse=True)
        best_sat = in_range_results[0]
        alternatives = in_range_results[1:]
    else:
        # None cover the clicked location. Recommend the closest one.
        if out_of_range_results:
            out_of_range_results.sort(key=lambda x: x['distance_km'])
            best_sat = out_of_range_results[0]
            alternatives = out_of_range_results[1:4]  # Return top 3 closest
        else:
            best_sat = None
            alternatives = []
            
    return jsonify({
        "requested_coords": {"lat": lat, "lon": lon},
        "has_coverage": len(in_range_results) > 0,
        "recommended": best_sat,
        "alternatives": alternatives
    })

@app.route('/api/telemetry/<name>')
def get_telemetry(name):
    conn = get_db_connection()
    sat = conn.execute('SELECT * FROM satellites WHERE name = ?', (name,)).fetchone()
    conn.close()
    
    if sat is None:
        return jsonify({"error": "Satellite not found"}), 404
        
    # Generate realistic dynamic fluctuating values
    orbit = sat['orbit'].upper()
    
    # Base user counts based on orbit and capacity
    if "GEO" in orbit:
        base_users = 15000 if "17" in name else 8000
        user_fluctuation = random.randint(-150, 150)
    else:  # MEO (high capacity)
        base_users = 25000
        user_fluctuation = random.randint(-400, 400)
        
    connected_users = max(100, base_users + user_fluctuation)
    
    # Temperature fluctuates around 37-41 degrees Celsius
    temperature = round(38.5 + random.uniform(-1.5, 1.5), 1)
    
    # Power level fluctuates very slightly around 92-96%
    power = round(94.2 + random.uniform(-0.8, 0.8), 1)
    
    # Available bandwidth fluctuates based on user load
    max_speed_mbps = parse_max_speed(sat['max_speed'])
    # Assume 40% to 75% utilized bandwidth
    utilization_pct = 0.45 + random.uniform(-0.15, 0.15)
    utilized_speed = max_speed_mbps * utilization_pct
    
    if utilized_speed >= 1000:
        bandwidth_utilized = f"{utilized_speed/1000.0:.2f} Gbps"
    else:
        bandwidth_utilized = f"{int(utilized_speed)} Mbps"
        
    status = "Online"
    # Small 1% chance to trigger a transient minor warning for dashboard alerts
    if random.random() < 0.02:
        status = "Warning: Solar Flare Activity"
    elif random.random() < 0.01:
        status = "Warning: Orbital Adjusting"

    return jsonify({
        "satellite": name,
        "status": status,
        "bandwidth_utilized": bandwidth_utilized,
        "temperature": f"{temperature}°C",
        "power": f"{power}%",
        "connected_users": f"{connected_users:,}"
    })

if __name__ == '__main__':
    # Run server on port 5000
    app.run(debug=True, port=5000)
