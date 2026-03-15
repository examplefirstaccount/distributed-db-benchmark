import csv
import time
from pathlib import Path
import psycopg2

PROJECT_ROOT = Path(__file__).resolve().parents[2]
RESULTS_DIR = PROJECT_ROOT / "results"
METRICS_FILE = RESULTS_DIR / "query_metrics.csv"


def save_metric(system_name, q_id, avg_time):
    RESULTS_DIR.mkdir(exist_ok=True)
    file_exists = METRICS_FILE.exists()
    with open(METRICS_FILE, 'a', newline='') as f:
        writer = csv.writer(f)
        if not file_exists:
            writer.writerow(["system_name", "query_id", "avg_time_s", "timestamp"])
        writer.writerow([system_name, q_id, round(avg_time, 4), time.strftime("%Y-%m-%d %H:%M:%S")])


def run_postgresql_benchmarks(system_name, host, port, dbname, user, password, queries):
    conn = psycopg2.connect(host=host, port=port, database=dbname, user=user, password=password)

    print(f"Benchmarking {system_name}")

    for q_id, q_sql in queries.items():
        times = []
        results = None

        for _ in range(3):
            cur = conn.cursor()
            start = time.time()
            cur.execute(q_sql)
            results = cur.fetchall()
            times.append(time.time() - start)
            cur.close()

        avg_time = sum(times) / 3

        print(f"\n{q_id} Average Time: {avg_time:.4f} seconds")
        print("Sample Output:")
        for row in results[:5]:
            print("  ", row)

        save_metric(system_name, q_id, avg_time)

    conn.close()
