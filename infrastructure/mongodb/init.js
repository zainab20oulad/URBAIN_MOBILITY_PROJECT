db = db.getSiblingDB('urban_mobility');

db.createCollection('traffic_data');
db.createCollection('bike_data');
db.createCollection('parking_data');
db.createCollection('weather_data');
db.createCollection('incident_data');

print('5 collections created in urban_mobility database.');