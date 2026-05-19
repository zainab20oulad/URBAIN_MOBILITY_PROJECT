import os
import logging

logger = logging.getLogger(__name__)

def _build_mongo_uri(db: str) -> str:
    user = os.getenv("MONGO_USERNAME", "admin")
    pwd  = os.getenv("MONGO_PASSWORD", "admin123")
    port = os.getenv("MONGO_PORT", "27017")
    
    # Try distributed first, fall back to single node
    try:
        import socket
        socket.setdefaulttimeout(2)
        socket.socket(socket.AF_INET, socket.SOCK_STREAM).connect(("mongodb-primary", 27017))
        return (
            f"mongodb://{user}:{pwd}@"
            f"mongodb-primary:{port},mongodb-secondary1:{port},mongodb-secondary2:{port}"
            f"/{db}?ssl=false&authSource=admin&replicaSet=rs0"
        )
    except Exception:
        return f"mongodb://{user}:{pwd}@mongodb:{port}/{db}?ssl=false&authSource=admin"


def make_mongo_writer(collection: str):
    db_name = os.getenv("MONGO_DB_NAME", "urban_mobility")

    def write_batch(batch_df, batch_id: int):
        count = batch_df.count()
        if count == 0:
            logger.info(f"[{collection}] Batch {batch_id}: empty, skipping.")
            return

        db  = os.getenv("MONGO_DB_NAME", "urban_mobility")
        uri = _build_mongo_uri(db)
        mode = "distributed" if "replicaSet" in uri else "local/pseudo"

        logger.info(f"[{collection}] Batch {batch_id}: writing {count} rows [{mode}] uri={uri[:50]}")
        (
            batch_df.write
            .format("mongodb")
            .option("uri",        uri)
            .option("database",   db_name)
            .option("collection", collection)
            .mode("append")
            .save()
        )
        logger.info(f"[{collection}] Batch {batch_id}: done.")

    return write_batch