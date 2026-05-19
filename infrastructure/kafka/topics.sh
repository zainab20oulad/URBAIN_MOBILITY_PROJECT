# infrastructure/kafka/topics.sh
#!/bin/bash

BOOTSTRAP_SERVER=localhost:9092

TOPICS=(
    "smart-mobility-traffic:12:3"
    "smart-mobility-weather:6:3"
    "smart-mobility-bikes:8:3"
    "smart-mobility-parking:8:3"
    "smart-mobility-incidents:4:3"
)

for topic_config in "${TOPICS[@]}"; do
    topic=$(echo $topic_config | cut -d':' -f1)
    partitions=$(echo $topic_config | cut -d':' -f2)
    replication=$(echo $topic_config | cut -d':' -f3)

    echo "Creating topic: $topic (partitions: $partitions, replication: $replication)"
    kafka-topics.sh --create \
        --topic "$topic" \
        --bootstrap-server "$BOOTSTRAP_SERVER" \
        --partitions "$partitions" \
        --replication-factor "$replication"
done

echo "Listing all topics:"
kafka-topics.sh --list --bootstrap-server "$BOOTSTRAP_SERVER"