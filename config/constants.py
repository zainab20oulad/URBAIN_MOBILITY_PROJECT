# config/constants.py
# Time intervals in seconds
TRAFFIC_INTERVAL = 10
BIKE_INTERVAL = 30
WEATHER_INTERVAL = 300
PARKING_INTERVAL = 60
INCIDENT_INTERVAL = 300

# Simulation parameters
CITY_ZONE_COUNT = 5
STATION_COUNT = 50
PARKING_ZONE_COUNT = 20
INCIDENT_FREQUENCY = 0.05  # 5% chance of incident per interval

# Capacity ranges
TRAFFIC_CAPACITY = 1000  # vehicles per hour
BIKE_STAND_CAPACITY = 20  # bikes per station
PARKING_SPACE_CAPACITY = 50  # spaces per zone

# Weather conditions
WEATHER_CONDITIONS = ["clear", "cloudy", "rainy", "foggy", "stormy"]
WEATHER_IMPACT = {
    "clear": 0.0,
    "cloudy": 0.1,
    "rainy": 0.3,
    "foggy": 0.4,
    "stormy": 0.6
}