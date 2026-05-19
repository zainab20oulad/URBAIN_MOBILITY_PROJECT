# infrastructure/kafka/topics.py
TRAFFIC_TOPIC = "smart-mobility-traffic"
WEATHER_TOPIC = "smart-mobility-weather"
BIKE_TOPIC = "smart-mobility-bikes"
PARKING_TOPIC = "smart-mobility-parking"
INCIDENT_TOPIC = "smart-mobility-incidents"

TOPICS_CONFIG = {
    TRAFFIC_TOPIC: {
        "partitions": 12,
        "retention_hours": 72,
        "replication_factor": 3,
        "cleanup_policy": "delete",
        "description": "Real-time traffic flow and congestion data"
    },
    WEATHER_TOPIC: {
        "partitions": 6,
        "retention_hours": 168,
        "replication_factor": 3,
        "cleanup_policy": "compact,delete",
        "description": "Weather conditions affecting traffic patterns"
    },
    BIKE_TOPIC: {
        "partitions": 8,
        "retention_hours": 72,
        "replication_factor": 3,
        "cleanup_policy": "delete",
        "description": "Bike station availability and usage"
    },
    PARKING_TOPIC: {
        "partitions": 8,
        "retention_hours": 72,
        "replication_factor": 3,
        "cleanup_policy": "delete",
        "description": "Parking occupancy and availability"
    },
    INCIDENT_TOPIC: {
        "partitions": 4,
        "retention_hours": 720,
        "replication_factor": 3,
        "cleanup_policy": "compact",
        "description": "Traffic incidents and accidents"
    }
}