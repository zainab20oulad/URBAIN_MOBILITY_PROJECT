#!/usr/bin/env python3
"""Test MongoDB connection from Spark"""

from pymongo import MongoClient

try:
    client = MongoClient("mongodb://root:admin123@mongodb:27017/urban_mobility?authSource=admin")
    db = client.urban_mobility
    
    # Try to insert a test document
    result = db.traffic_data_test.insert_one({"test": "connection", "status": "ok"})
    print(f"✓ MongoDB Write Success! Inserted ID: {result.inserted_id}")
    
    # Try to read it back
    doc = db.traffic_data_test.find_one({"_id": result.inserted_id})
    print(f"✓ MongoDB Read Success! Document: {doc}")
    
    # Count documents
    count = db.traffic_data_test.count_documents({})
    print(f"✓ Total documents in traffic_data_test: {count}")
    
except Exception as e:
    print(f"✗ Error: {type(e).__name__}: {e}")
    import traceback
    traceback.print_exc()
