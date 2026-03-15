import heapq
import time
from cassandra.cluster import Cluster
from cassandra.query import SimpleStatement
from utils_query import save_metric

SCYLLA_IPS = ['localhost']
KEYSPACE = 'foursquaredb'


def run_benchmarks():
    cluster = Cluster(SCYLLA_IPS)
    session = cluster.connect(KEYSPACE)
    print("Benchmarking ScyllaDB")

    # Q1: Top 10 Countries
    def q1():
        rows = session.execute("SELECT country, total_checkins FROM checkins_by_country")
        sorted_countries = sorted(rows, key=lambda x: x.total_checkins, reverse=True)[:10]
        return [(r.country, r.total_checkins) for r in sorted_countries]

    # Q2: POIs from Stable Friends
    def q2(limit=10):
        users_rows = session.execute("SELECT user_id, friend_id FROM stable_friends_by_user")
        recommended = []
        for row in users_rows:
            query = f"SELECT venue_id, utc_time FROM checkins_by_user WHERE user_id = %s LIMIT {limit}"
            checkins = session.execute(query, (row.friend_id,))
            for c in checkins:
                recommended.append((row.user_id, c.venue_id, c.utc_time))
                if len(recommended) >= limit: return recommended
        return recommended

    # Q3: Attractive Venues
    def q3(limit=10):
        query = "SELECT venue_id, total_checkins FROM checkin_counts_by_venue"
        statement = SimpleStatement(query, fetch_size=10000)
        counts = session.execute(statement, timeout=None)
        top_venues = heapq.nlargest(limit, counts, key=lambda x: x.total_checkins)
        results = []
        for v in top_venues:
            detail = session.execute("SELECT country, latitude, longitude FROM pois WHERE venue_id = %s", (v.venue_id,)).one()
            if detail:
                results.append((v.venue_id, detail.country, detail.latitude, detail.longitude, v.total_checkins))
        return results

    # Q4: Category Count
    def q4():
        count = session.execute("SELECT COUNT(*) FROM pois WHERE category_tokens CONTAINS 'club'").one()
        return [count[0]] if count else [0]

    for q_id, func in [("Q1", q1), ("Q2", q2), ("Q3", q3), ("Q4", q4)]:
        durations = []
        res = None
        for _ in range(3):
            start = time.time()
            res = func()
            durations.append(time.time() - start)

        avg = sum(durations) / 3
        print(f"\n{q_id} Average Time: {avg:.4f} seconds")
        print("Sample Output:")
        for row in res[:5]:
            print("  ", row)

        save_metric("ScyllaDB", q_id, avg)

    cluster.shutdown()


if __name__ == "__main__":
    run_benchmarks()
