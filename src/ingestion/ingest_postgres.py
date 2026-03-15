from utils_postgres import run_postgres_ingest

if __name__ == "__main__":
    run_postgres_ingest(
        system_name="PostgreSQL",
        host="localhost",
        port="5432",
        dbname="foursquaredb",
        user="postgres",
        password="password"
    )
