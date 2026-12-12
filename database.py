"""
database.py — SQLite storage and realistic simulated dataset for ResQNet AI.
All coordinates and observations are SIMULATED and ANONYMIZED for prototype demonstration.
"""

import sqlite3
from datetime import datetime, timedelta
import pandas as pd

DB_PATH = "resqnet.db"


def get_connection():
    return sqlite3.connect(DB_PATH, check_same_thread=False)


def init_db():
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS observations (
            obs_id TEXT PRIMARY KEY,
            disaster_id TEXT NOT NULL,
            zone TEXT NOT NULL,
            latitude REAL NOT NULL,
            longitude REAL NOT NULL,
            source TEXT NOT NULL,
            description TEXT NOT NULL,
            timestamp TEXT NOT NULL,
            confidence REAL NOT NULL,
            verification_status TEXT NOT NULL DEFAULT 'Pending'
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS shelters (
            shelter_id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            latitude REAL NOT NULL,
            longitude REAL NOT NULL,
            capacity INTEGER NOT NULL,
            occupied INTEGER NOT NULL,
            status TEXT NOT NULL
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS volunteers (
            vol_id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            ward TEXT NOT NULL,
            skill TEXT NOT NULL,
            status TEXT NOT NULL
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS recovery_logs (
            log_id TEXT PRIMARY KEY,
            zone TEXT NOT NULL,
            category TEXT NOT NULL,
            detail TEXT NOT NULL,
            status TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
    """)

    conn.commit()

    # Seed data only if observations table is empty
    cur.execute("SELECT COUNT(*) FROM observations")
    if cur.fetchone()[0] == 0:
        seed_simulated_data(conn)

    conn.close()


def seed_simulated_data(conn):
    """Seeds 20 realistic simulated observations across Zones A, B, C, and isolated noise."""
    now = datetime.now()

    def ts(minutes_ago):
        return (now - timedelta(minutes=minutes_ago)).strftime("%Y-%m-%d %H:%M:%S")

    # Simulated scenario: Regional Flash Flood & Landslide (Cauvery River Basin / Trichy Sector)
    observations = [
        # --- ZONE A: High Priority (Multi-sensor + Recent + Community Corroboration) ---
        ("OBS-101", "FL-2026-01", "Zone A", 10.8505, 78.6930, "thermal_drone",
         "Drone-03: Thermal anomaly detected near flooded embankment", ts(6), 0.89, "Pending"),
        ("OBS-102", "FL-2026-01", "Zone A", 10.8512, 78.6938, "acoustic",
         "Sensor #14: Acoustic vibration spike indicating embankment slip", ts(11), 0.76, "Pending"),
        ("OBS-103", "FL-2026-01", "Zone A", 10.8498, 78.6924, "satellite",
         "SAR Radar: Surface water breach (+1.8m) detected in Ward 4", ts(18), 0.82, "Verified"),
        ("OBS-104", "FL-2026-01", "Zone A", 10.8509, 78.6929, "community",
         "Citizen Report: Water rising rapidly, North approach road blocked", ts(8), 0.78, "Pending"),
        ("OBS-105", "FL-2026-01", "Zone A", 10.8502, 78.6935, "offline_sms",
         "SMS Gateway: ZONE-A FLOOD 3 families stranded on rooftop near temple", ts(5), 0.85, "Pending"),
        ("OBS-106", "FL-2026-01", "Zone A", 10.8515, 78.6932, "responder",
         "Field Team Alpha: Confirmed waist-deep water, requesting boat support", ts(4), 0.96, "Verified"),
        ("OBS-107", "FL-2026-01", "Zone A", 10.8507, 78.6922, "community",
         "Citizen Report: Culvert overflow blocking two-wheeler access", ts(14), 0.70, "Pending"),

        # --- ZONE B: Medium Priority (Acoustic + Radar + Community, Moderate Recency) ---
        ("OBS-201", "FL-2026-01", "Zone B", 10.8280, 78.6810, "acoustic",
         "Sensor #07: Soil movement & low-frequency ground tremor on slope", ts(32), 0.74, "Pending"),
        ("OBS-202", "FL-2026-01", "Zone B", 10.8286, 78.6818, "radar",
         "Ground Radar: Slope displacement warning (moderate risk)", ts(40), 0.79, "Pending"),
        ("OBS-203", "FL-2026-01", "Zone B", 10.8275, 78.6805, "community",
         "Citizen Report: Mudslide debris partially covering east lane", ts(28), 0.68, "Pending"),
        ("OBS-204", "FL-2026-01", "Zone B", 10.8282, 78.6814, "offline_sms",
         "SMS Gateway: ZONE-B LANDSLIDE Need barricade near hill road", ts(25), 0.72, "Pending"),

        # --- ZONE C: Medium-Low Priority (Isolated Thermal Drone + Older Community) ---
        ("OBS-301", "FL-2026-01", "Zone C", 10.8385, 78.7120, "thermal_drone",
         "Drone-01: Isolated heat signature near warehouse roof (unconfirmed)", ts(75), 0.81, "Pending"),
        ("OBS-302", "FL-2026-01", "Zone C", 10.8390, 78.7126, "community",
         "Citizen Report: Street waterlogging ~1 ft, drainage slow", ts(95), 0.62, "Pending"),
        ("OBS-303", "FL-2026-01", "Zone C", 10.8382, 78.7115, "community",
         "Citizen Report: Power outage in south block", ts(110), 0.60, "Pending"),

        # --- SPAM / DUPLICATE TEST CLUSTER (Zone D: Unverified low-confidence panic) ---
        ("OBS-401", "FL-2026-01", "Zone D", 10.8120, 78.7050, "community",
         "Unverified rumor: Bridge might close soon (duplicate forward)", ts(150), 0.35, "Pending"),
        ("OBS-402", "FL-2026-01", "Zone D", 10.8123, 78.7053, "community",
         "Unverified rumor: Heard road is closed (no visual confirmation)", ts(155), 0.30, "Pending"),
        ("OBS-403", "FL-2026-01", "Zone D", 10.8118, 78.7048, "community",
         "Unverified rumor: Forwarded message about water release", ts(160), 0.32, "Rejected"),

        # --- ISOLATED NOISE POINTS (DBSCAN should flag as Noise / -1) ---
        ("OBS-501", "FL-2026-01", "Unassigned", 10.8720, 78.6610, "community",
         "Single stray report: Heavy rain near outer bypass", ts(210), 0.40, "Pending"),
        ("OBS-502", "FL-2026-01", "Unassigned", 10.7980, 78.7320, "acoustic",
         "Sensor #22: Brief noise spike (likely heavy truck vibration)", ts(185), 0.38, "Pending"),
    ]

    cur = conn.cursor()
    cur.executemany("""
        INSERT INTO observations VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, observations)

    shelters = [
        ("SH-01", "Community Center Safe Shelter (Srirangam)", 10.8580, 78.6850, 250, 110, "Open"),
        ("SH-02", "Govt. Higher Secondary School Shelter", 10.8220, 78.6960, 400, 185, "Open"),
        ("SH-03", "District Polytechnic Relief Camp", 10.8440, 78.7200, 300, 45, "Open"),
    ]
    cur.executemany("INSERT INTO shelters VALUES (?, ?, ?, ?, ?, ?, ?)", shelters)

    volunteers = [
        ("VOL-01", "Arjun K. (Simulated)", "Ward 4 - Zone A", "First Aid & Boat Ops", "Active"),
        ("VOL-02", "Meena S. (Simulated)", "Ward 7 - Zone B", "Radio / Offline SMS Relay", "Active"),
        ("VOL-03", "Karthik R. (Simulated)", "Ward 12 - Zone C", "Shelter Coordination", "Standby"),
        ("VOL-04", "Priya D. (Simulated)", "Ward 4 - Zone A", "Medical Triage Support", "Active"),
    ]
    cur.executemany("INSERT INTO volunteers VALUES (?, ?, ?, ?, ?)", volunteers)

    recovery_logs = [
        ("REC-01", "Zone A", "Road Access", "North embankment road submerged; alternate route via Bridge 2 open", "Blocked", ts(10)),
        ("REC-02", "Zone B", "Slope Safety", "Earthmover requested for east lane mudslide clearance", "In Progress", ts(25)),
        ("REC-03", "Zone A", "Relief Supplies", "150 drinking water kits & dry rations dispatched to SH-01", "Dispatched", ts(15)),
        ("REC-04", "Zone C", "Power & Drainage", "Municipal pump crew scheduled for south block drainage", "Scheduled", ts(45)),
    ]
    cur.executemany("INSERT INTO recovery_logs VALUES (?, ?, ?, ?, ?, ?)", recovery_logs)

    conn.commit()


def load_observations() -> pd.DataFrame:
    conn = get_connection()
    df = pd.read_sql_query("SELECT * FROM observations ORDER BY timestamp DESC", conn)
    conn.close()
    return df


def load_shelters() -> pd.DataFrame:
    conn = get_connection()
    df = pd.read_sql_query("SELECT * FROM shelters", conn)
    conn.close()
    return df


def load_volunteers() -> pd.DataFrame:
    conn = get_connection()
    df = pd.read_sql_query("SELECT * FROM volunteers", conn)
    conn.close()
    return df


def load_recovery_logs() -> pd.DataFrame:
    conn = get_connection()
    df = pd.read_sql_query("SELECT * FROM recovery_logs ORDER BY updated_at DESC", conn)
    conn.close()
    return df


def add_observation(obs_id, disaster_id, zone, lat, lon, source, description, confidence, status="Pending"):
    conn = get_connection()
    cur = conn.cursor()
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cur.execute("""
        INSERT INTO observations VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (obs_id, disaster_id, zone, lat, lon, source, description, now_str, confidence, status))
    conn.commit()
    conn.close()


def update_verification_status(obs_id: str, new_status: str):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("UPDATE observations SET verification_status = ? WHERE obs_id = ?", (new_status, obs_id))
    conn.commit()
    conn.close()


def bulk_update_zone_status(obs_ids: list, new_status: str):
    if not obs_ids:
        return
    conn = get_connection()
    cur = conn.cursor()
    cur.executemany(
        "UPDATE observations SET verification_status = ? WHERE obs_id = ?",
        [(new_status, oid) for oid in obs_ids]
    )
    conn.commit()
    conn.close()


def reset_demo_database():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM observations")
    cur.execute("DELETE FROM shelters")
    cur.execute("DELETE FROM volunteers")
    cur.execute("DELETE FROM recovery_logs")
    conn.commit()
    seed_simulated_data(conn)
    conn.close()
