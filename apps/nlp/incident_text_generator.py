"""
incident_text_generator.py
Converts structured incident dicts into natural-language description strings.
These strings are used as input to the NLP severity classifier.
"""

import random
from typing import Dict, Any

# ── Templates per incident type ─────────────────────────────────────────────
_TEMPLATES = {
    "collision": [
        "{severity_adj} collision reported on road {road_id} in zone {zone_id}. "
        "Vehicles involved are blocking {lanes} lane(s). "
        "Expected clearance in {duration} minutes.",

        "Traffic incident: multi-vehicle collision on road {road_id} (zone {zone_id}). "
        "Severity assessed as {severity}. Road partially obstructed for {duration} minutes.",

        "Accident on road {road_id}, zone {zone_id}. "
        "{severity_adj} impact on traffic flow. Estimated duration: {duration} min.",
    ],
    "breakdown": [
        "Vehicle breakdown on road {road_id} in zone {zone_id}. "
        "{severity_adj} obstruction. Recovery expected within {duration} minutes.",

        "Broken-down vehicle causing {severity} disruption on road {road_id} (zone {zone_id}). "
        "Traffic assistance dispatched. Duration: ~{duration} min.",

        "Road {road_id}, zone {zone_id}: stationary vehicle. "
        "Impact level: {severity}. Estimated clearance: {duration} minutes.",
    ],
    "obstacle": [
        "Obstacle detected on road {road_id}, zone {zone_id}. "
        "{severity_adj} hazard reported. Estimated removal: {duration} minutes.",

        "Road obstruction on road {road_id} (zone {zone_id}). "
        "Severity: {severity}. Lanes affected. Duration approximately {duration} min.",

        "Fallen debris / obstacle on road {road_id}, zone {zone_id}. "
        "{severity_adj} traffic impact. Clearance in {duration} minutes.",
    ],
    "roadworks": [
        "Planned roadworks on road {road_id}, zone {zone_id}. "
        "{severity_adj} lane restrictions in effect for {duration} minutes.",

        "Construction work on road {road_id} (zone {zone_id}). "
        "Traffic impact: {severity}. Expected completion: {duration} min.",

        "Road {road_id}, zone {zone_id}: roadworks causing {severity} delays. "
        "One lane closed. Duration: {duration} minutes.",
    ],
}

_SEVERITY_ADJ = {
    "minor":    ["minor", "slight", "low-impact", "small"],
    "moderate": ["moderate", "significant", "notable", "medium"],
    "severe":   ["severe", "serious", "major", "critical"],
}

_SEVERITY_LANES = {
    "minor":    1,
    "moderate": 2,
    "severe":   3,
}


def generate_description(incident: Dict[str, Any]) -> str:
    """
    Given a structured incident dict, return a natural-language description string.

    Required keys: incident_type, severity, zone_id, road_id, expected_duration_mins
    """
    inc_type  = incident.get("incident_type", "collision")
    severity  = incident.get("severity", "minor")
    zone_id   = incident.get("zone_id", "?")
    road_id   = incident.get("road_id", "?-?")
    duration  = incident.get("expected_duration_mins", 30)

    templates = _TEMPLATES.get(inc_type, _TEMPLATES["collision"])
    template  = random.choice(templates)

    description = template.format(
        severity_adj = random.choice(_SEVERITY_ADJ.get(severity, ["unknown"])),
        severity     = severity,
        zone_id      = zone_id,
        road_id      = road_id,
        duration     = duration,
        lanes        = _SEVERITY_LANES.get(severity, 1),
    )
    return description


# ── Quick smoke test ─────────────────────────────────────────────────────────
if __name__ == "__main__":
    sample = {
        "incident_id": 42,
        "zone_id": 3,
        "road_id": "3-7",
        "incident_type": "collision",
        "severity": "severe",
        "impact_factor": 0.8,
        "expected_duration_mins": 95,
    }
    for _ in range(5):
        print(generate_description(sample))
        print()