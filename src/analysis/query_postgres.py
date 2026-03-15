from utils_query import run_postgresql_benchmarks

QUERIES = {
    "Q1": """
        SELECT p.country, COUNT(c.id) AS total_checkins
        FROM checkins c
        JOIN pois p ON c.venue_id = p.venue_id
        GROUP BY p.country
        ORDER BY total_checkins DESC
        LIMIT 10;
    """,
    "Q2": """
        WITH stable_friends AS (
            SELECT f1.user_id, f1.friend_id
            FROM friendships f1
            JOIN friendships f2 ON f1.user_id = f2.user_id AND f1.friend_id = f2.friend_id
            WHERE f1.snapshot_type = 'before' AND f2.snapshot_type = 'after'
        )
        SELECT sf.user_id, c.venue_id AS recommended_poi, c.utc_time
        FROM stable_friends sf
        JOIN checkins c ON sf.friend_id = c.user_id
        LIMIT 10;
    """,
    "Q3": """
        SELECT p.venue_id, p.country, p.latitude, p.longitude, COUNT(c.id) AS popularity
        FROM checkins c
        JOIN pois p ON c.venue_id = p.venue_id
        GROUP BY p.venue_id, p.country, p.latitude, p.longitude
        ORDER BY popularity DESC
        LIMIT 10;
    """,
    "Q4": """
        SELECT COUNT(*) AS category_count
        FROM pois
        WHERE to_tsvector('english', category) @@ to_tsquery('Club');
    """
}

if __name__ == "__main__":
    run_postgresql_benchmarks(
        system_name="PostgreSQL",
        host="localhost",
        port="5432",
        dbname="foursquaredb",
        user="postgres",
        password="password",
        queries=QUERIES
    )
