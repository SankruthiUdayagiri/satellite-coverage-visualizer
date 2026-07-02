import os
import sqlite3

def init_database():
    # Define database path
    db_dir = os.path.dirname(os.path.abspath(__file__))
    db_path = os.path.join(db_dir, 'satellites.db')
    
    print(f"Initializing database at: {db_path}")
    
    # Connect to SQLite
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Create Table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS satellites (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT UNIQUE NOT NULL,
        orbit TEXT NOT NULL,
        orbit_altitude TEXT NOT NULL,
        launch_year INTEGER NOT NULL,
        launcher TEXT NOT NULL,
        mass TEXT NOT NULL,
        frequency_band TEXT NOT NULL,
        status TEXT NOT NULL,
        coverage_region TEXT NOT NULL,
        center_lat REAL NOT NULL,
        center_lon REAL NOT NULL,
        coverage_radius REAL NOT NULL,
        max_speed TEXT NOT NULL,
        description TEXT NOT NULL
    )
    ''')
    
    # Seed Data
    satellites = [
        (
            "SES-17",
            "GEO",
            "35,786 km",
            2021,
            "Ariane 5",
            "6,411 kg",
            "Ka-band",
            "Online",
            "India & South Asia",
            20.5937,
            78.9629,
            3000.0,
            "250 Mbps",
            "SES-17 is a very high-throughput geostationary satellite (GEO) operating in the Ka-band. It features a digital transparent processor (DTP) allowing dynamic allocation of power and bandwidth to meet changing user demands. It provides seamless coverage for aviation, maritime, and enterprise clients."
        ),
        (
            "SES-15",
            "GEO",
            "35,786 km",
            2017,
            "Soyuz",
            "2,302 kg",
            "Ku-band / Ka-band",
            "Online",
            "North America & Caribbean",
            37.0902,
            -95.7129,
            4000.0,
            "180 Mbps",
            "SES-15 is a hybrid satellite offering both wide-beam coverage and high-throughput spot beams (HTS). It serves major aeronautical flight paths across North America, as well as maritime, government, and VSAT users in the Caribbean and Central America."
        ),
        (
            "O3b mPOWER 1",
            "MEO",
            "8,062 km",
            2022,
            "Falcon 9",
            "1,700 kg",
            "Ka-band",
            "Online",
            "Equatorial Africa",
            1.6508,
            31.8824,
            3500.0,
            "1.2 Gbps",
            "O3b mPOWER is SES's next-generation Medium Earth Orbit (MEO) satellite system. Delivering fiber-like low latency and terabit-scale throughput, it utilizes highly steerable beams to deliver high-performance connectivity to telecom carriers, enterprises, and governments."
        ),
        (
            "SES-12",
            "GEO",
            "35,786 km",
            2018,
            "Falcon 9",
            "5,300 kg",
            "Ku-band / Ka-band",
            "Online",
            "Asia-Pacific",
            15.8700,
            100.9925,
            3500.0,
            "200 Mbps",
            "SES-12 is one of the largest geostationary satellites SES has launched. It is a hybrid satellite designed to serve the rapidly growing aeronautical, maritime, and cellular backhaul markets in the Asia-Pacific region, with coverage extending from India to Japan."
        ),
        (
            "SES-14",
            "GEO",
            "35,786 km",
            2018,
            "Ariane 5",
            "4,423 kg",
            "C-band / Ku-band",
            "Online",
            "Latin America & Atlantic",
            -14.2350,
            -51.9253,
            4000.0,
            "150 Mbps",
            "SES-14 is a high-throughput geostationary satellite covering Latin America, the Caribbean, and the North Atlantic. It provides high-speed Ku-band spot-beam capacity for mobile networks and maritime operations, and wide-beam C-band capacity for video distribution."
        ),
        (
            "SES-6",
            "GEO",
            "35,786 km",
            2013,
            "Proton",
            "6,100 kg",
            "C-band / Ku-band",
            "Online",
            "Europe & North Africa",
            46.2276,
            2.2137,
            3000.0,
            "100 Mbps",
            "SES-6 is a large geostationary satellite stationed over the Atlantic Ocean, providing extensive C-band coverage for video broadcasting in Latin America, and Ku-band coverage for broadband, maritime, and aeronautical services in Europe and North Africa."
        ),
        (
            "O3b mPOWER 2",
            "MEO",
            "8,062 km",
            2023,
            "Falcon 9",
            "1,700 kg",
            "Ka-band",
            "Online",
            "Oceania & Southeast Asia",
            -8.7832,
            125.2637,
            3500.0,
            "1.2 Gbps",
            "O3b mPOWER 2 is part of SES's high-performance MEO constellation. Positioned closer to the Earth than GEO satellites, it provides exceptionally low round-trip latency (~120ms) and dynamic beam steering, ideal for offshore drilling rigs, cruise ships, and remote island nations in Oceania."
        )
    ]
    
    # Insert or Replace
    cursor.executemany('''
    INSERT OR REPLACE INTO satellites (
        name, orbit, orbit_altitude, launch_year, launcher, mass, frequency_band, status, coverage_region, center_lat, center_lon, coverage_radius, max_speed, description
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', satellites)
    
    conn.commit()
    conn.close()
    print("Database seeding completed successfully.")

if __name__ == '__main__':
    init_database()
