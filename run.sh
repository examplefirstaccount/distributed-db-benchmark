#!/bin/bash

# Config
RESULTS_DIR="./results"
DB_COMPOSE_DIR="./docker-compose"
INGEST_DIR="./src/ingestion"
QUERY_DIR="./src/analysis"

# Function to wait for a container to report 'healthy'
wait_for_healthy() {
    local container_name=$1
    echo -n "Waiting for $container_name to be healthy..."
    until [ "$(docker inspect --format='{{.State.Health.Status}}' $container_name 2>/dev/null)" == "healthy" ]; do
        echo -n "."
        sleep 2
    done
    echo " [READY]"
}

# Clean up old metrics
echo "Cleaning up old results..."
rm -f $RESULTS_DIR/*.csv $RESULTS_DIR/*.png $RESULTS_DIR/*.md


# 1. POSTGRESQL STANDALONE
echo -e "\n[1/4] Starting PostgreSQL Standalone..."
docker compose -f $DB_COMPOSE_DIR/postgres.yml up -d
wait_for_healthy "postgresql"

echo "Injecting Postgres Schema..."
docker exec -i postgresql psql -U postgres -d postgres < schema/postgres_setup.sql

echo "Ingesting Data into Postgres..."
python3 $INGEST_DIR/ingest_postgres.py

echo "Running Postgres Queries..."
python3 $QUERY_DIR/query_postgres.py

echo "Stopping Postgres to free up resources..."
docker compose -f $DB_COMPOSE_DIR/postgres.yml down


# 2. CITUS DATA CLUSTER
echo -e "\n[2/4] Starting Citus Cluster..."
docker compose -f $DB_COMPOSE_DIR/citus.yml up -d
wait_for_healthy "citus_master"
wait_for_healthy "citus_worker_1"
wait_for_healthy "citus_worker_2"

echo "Initializing Citus Cluster & Workers..."
docker exec -i citus_master psql -U postgres -d postgres < schema/citus_setup_db.sql
docker exec -it citus_master psql -U postgres -d foursquaredb -c "CREATE EXTENSION IF NOT EXISTS citus"
docker exec -it citus_worker_1 psql -U postgres -d foursquaredb -c "CREATE EXTENSION IF NOT EXISTS citus"
docker exec -it citus_worker_2 psql -U postgres -d foursquaredb -c "CREATE EXTENSION IF NOT EXISTS citus"

echo "Creating Distributed Tables..."
docker exec -i citus_master psql -U postgres -d foursquaredb < schema/citus_setup_tables.sql

echo "Ingesting Data into Citus..."
python3 $INGEST_DIR/ingest_citus.py

echo "Running Citus Queries..."
python3 $QUERY_DIR/query_citus.py

echo "Stopping Citus to free up resources..."
docker compose -f $DB_COMPOSE_DIR/citus.yml down


# 3. SCYLLADB CLUSTER
echo -e "\n[3/4] Starting ScyllaDB Cluster..."
docker compose -f $DB_COMPOSE_DIR/scylla.yml up -d
wait_for_healthy "scylla_node_1"
wait_for_healthy "scylla_node_2"
wait_for_healthy "scylla_node_3"

echo "Injecting ScyllaDB Keyspace & Tables..."
docker exec -i scylla_node_1 cqlsh < schema/scylla_setup.cql

echo "Ingesting Data into ScyllaDB..."
python3 $INGEST_DIR/ingest_scylla.py

echo "Running ScyllaDB Queries..."
python3 $QUERY_DIR/query_scylla.py

echo "Stopping ScyllaDB to free up resources..."
docker compose -f $DB_COMPOSE_DIR/scylla.yml down


# 4. MONGODB REPLICA SET
echo -e "\n[4/4] Starting MongoDB Replica Set..."
docker compose -f $DB_COMPOSE_DIR/mongo.yml up -d
wait_for_healthy "mongo_node_1"
wait_for_healthy "mongo_node_2"
wait_for_healthy "mongo_node_3"

echo "Initiating MongoDB Replica Set & Indexes..."
docker exec -i mongo_node_1 mongosh < schema/mongo_setup.js

echo "Ingesting Data into MongoDB..."
python3 $INGEST_DIR/ingest_mongo.py

echo "Running MongoDB Queries..."
python3 $QUERY_DIR/query_mongo.py

echo "Stopping MongoDB..."
docker compose -f $DB_COMPOSE_DIR/mongo.yml down


# 5. ANALYSIS
echo -e "\n[COMPLETE] Generating Final Comparison Plots and Table..."
python3 $QUERY_DIR/compare.py

echo -e "\nBenchmarking Process Finished. Results are in the $RESULTS_DIR folder."
