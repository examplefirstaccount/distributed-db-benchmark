from utils_postgres import run_postgres_ingest

if __name__ == "__main__":
    run_postgres_ingest(
        system_name="Citus",
        host="localhost",
        port="5433",
        dbname="foursquaredb",
        user="postgres",
        password="password"
    )
