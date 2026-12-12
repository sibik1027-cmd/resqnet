"""
sms_parser.py — Offline / Low-Connectivity SMS Fallback Parser.
Allows citizens or volunteers without mobile data to send compact structured SMS alerts.
Format example:
    ZONE-A FLOOD 10.8508 78.6933 Water rising near north bridge
"""

import re
import uuid

# Default fallback coordinates if a citizen sends an SMS without GPS coordinates
ZONE_FALLBACK_COORDS = {
    "Zone A": (10.8506, 78.6931),
    "Zone B": (10.8281, 78.6812),
    "Zone C": (10.8386, 78.7121),
    "Zone D": (10.8121, 78.7051),
}


def parse_offline_sms(sms_text: str) -> dict:
    """
    Parses a compact SMS string into a structured observation dictionary.
    Works with or without explicit lat/lon coordinates.
    """
    cleaned = sms_text.strip()
    if not cleaned:
        raise ValueError("SMS message cannot be empty.")

    # Detect zone (e.g., ZONE-A, Zone B)
    zone_match = re.search(r"ZONE[- ]?([A-D])", cleaned, re.IGNORECASE)
    zone = f"Zone {zone_match.group(1).upper()}" if zone_match else "Zone A"

    # Detect optional GPS coordinates
    coord_match = re.search(r"(-?\d{1,2}\.\d{3,6})\s+(-?\d{1,3}\.\d{3,6})", cleaned)
    if coord_match:
        lat = float(coord_match.group(1))
        lon = float(coord_match.group(2))
    else:
        lat, lon = ZONE_FALLBACK_COORDS.get(zone, (10.8506, 78.6931))

    obs_id = f"SMS-{str(uuid.uuid4())[:5].upper()}"
    return {
        "obs_id": obs_id,
        "disaster_id": "FL-2026-01",
        "zone": zone,
        "latitude": lat,
        "longitude": lon,
        "source": "offline_sms",
        "description": f"SMS Gateway: {cleaned}",
        "confidence": 0.75,
        "verification_status": "Pending",
    }
