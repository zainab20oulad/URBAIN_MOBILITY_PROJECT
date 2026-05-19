"""
Schema Definitions
Spark schemas for all 5 Kafka topics.
Field names match EXACTLY what each generator returns.
"""

from pyspark.sql.types import (
    StructType, StringType, IntegerType,
    FloatType, BooleanType, DoubleType
)


# ── Traffic Schema ──────────────────────────────────────────────────────────
# Source: TrafficGenerator.generate_zone_traffic()
TRAFFIC_SCHEMA = (
    StructType()
    .add("event_id",          StringType(),  nullable=True)
    .add("event_type",        StringType(),  nullable=True)
    .add("producer_name",     StringType(),  nullable=True)
    .add("zone_id",           IntegerType(), nullable=False)
    .add("timestamp",         StringType(),  nullable=False)
    .add("vehicle_class",     StringType(),  nullable=True)
    .add("weather_condition", StringType(),  nullable=True)
    .add("incident_active",   BooleanType(), nullable=True)
    .add("traffic_volume",    IntegerType(), nullable=False)
    .add("avg_speed_kmh",     FloatType(),   nullable=False)
    .add("jam_factor",        FloatType(),   nullable=False)
    .add("capacity",          IntegerType(), nullable=False)
)


# ── Bike Schema ─────────────────────────────────────────────────────────────
# Source: BikeStationGenerator.generate_station_update()
BIKE_SCHEMA = (
    StructType()
    .add("event_id",          StringType(),  nullable=True)
    .add("event_type",        StringType(),  nullable=True)
    .add("producer_name",     StringType(),  nullable=True)
    .add("station_id",        IntegerType(), nullable=False)
    .add("timestamp",         StringType(),  nullable=False)
    .add("weather_condition", StringType(),  nullable=True)
    .add("capacity",          IntegerType(), nullable=False)
    .add("available_bikes",   IntegerType(), nullable=False)
    .add("available_docks",   IntegerType(), nullable=False)
    .add("inflow_per_hour",   IntegerType(), nullable=True)
    .add("outflow_per_hour",  IntegerType(), nullable=True)
    .add("station_zone",      IntegerType(), nullable=True)
    .add("lat",               DoubleType(),  nullable=True)
    .add("lon",               DoubleType(),  nullable=True)
)


# ── Parking Schema ──────────────────────────────────────────────────────────
# Source: ParkingZoneGenerator.generate_zone_occupancy()
PARKING_SCHEMA = (
    StructType()
    .add("event_id",        StringType(),  nullable=True)
    .add("event_type",      StringType(),  nullable=True)
    .add("producer_name",   StringType(),  nullable=True)
    .add("zone_id",         IntegerType(), nullable=False)
    .add("timestamp",       StringType(),  nullable=False)
    .add("zone_type",       StringType(),  nullable=True)
    .add("capacity",        IntegerType(), nullable=False)
    .add("occupied_spaces", IntegerType(), nullable=False)
    .add("occupancy_rate",  FloatType(),   nullable=False)
    .add("lat",             DoubleType(),  nullable=True)
    .add("lon",             DoubleType(),  nullable=True)
)


# ── Weather Schema ──────────────────────────────────────────────────────────
# Source: WeatherGenerator.generate_city_weather()
WEATHER_SCHEMA = (
    StructType()
    .add("event_id",            StringType(),  nullable=True)
    .add("event_type",          StringType(),  nullable=True)
    .add("producer_name",       StringType(),  nullable=True)
    .add("city",                StringType(),  nullable=False)
    .add("timestamp",           StringType(),  nullable=False)
    .add("temperature_celsius", FloatType(),   nullable=False)
    .add("humidity_percent",    IntegerType(), nullable=False)
    .add("wind_speed_kmh",      FloatType(),   nullable=False)
    .add("condition",           StringType(),  nullable=False)
    .add("precip_mm_per_hour",  FloatType(),   nullable=True)
    .add("visibility_km",       FloatType(),   nullable=True)
)


# ── Incident Schema ─────────────────────────────────────────────────────────
# Source: IncidentGenerator.generate_incident()
INCIDENT_SCHEMA = (
    StructType()
    .add("event_id",               StringType(),  nullable=True)
    .add("event_type",             StringType(),  nullable=True)
    .add("producer_name",          StringType(),  nullable=True)
    .add("incident_id",            IntegerType(), nullable=False)
    .add("zone_id",                IntegerType(), nullable=False)
    .add("road_id",                StringType(),  nullable=True)
    .add("incident_type",          StringType(),  nullable=False)
    .add("severity",               StringType(),  nullable=True)
    .add("impact_factor",          FloatType(),   nullable=True)
    .add("start_time",             StringType(),  nullable=True)
    .add("expected_duration_mins", IntegerType(), nullable=True)
    .add("timestamp",              StringType(),  nullable=False)
)