import csv
import time
from io import StringIO
from pathlib import Path

import psycopg2

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"
RESULTS_DIR = PROJECT_ROOT / "results"


def run_postgres_ingest(system_name, host, port, dbname, user, password):
    RESULTS_DIR.mkdir(exist_ok=True)

    start_total = time.time()
    conn = psycopg2.connect(host=host, port=port, database=dbname, user=user, password=password)
    cur = conn.cursor()

    print(f"Starting Ingestion for {system_name}")

    try:
        # 1. Users
        print("Ingesting Users...")
        with open(DATA_DIR / "subset_users.csv", 'r') as f:
            next(f)
            cur.copy_expert("COPY users(user_id) FROM STDIN WITH CSV", f)
        conn.commit()

        # 2. POIs
        print("Ingesting POIs...")
        with open(DATA_DIR / "subset_pois.tsv", 'r') as f:
            cur.copy_from(f, 'pois', sep='\t', columns=('venue_id', 'latitude', 'longitude', 'category', 'country'))
        conn.commit()

        # 3. Checkins
        print("Ingesting Checkins...")
        with open(DATA_DIR / "subset_checkins.tsv", 'r') as f:
            cur.copy_from(f, 'checkins', sep='\t', columns=('user_id', 'venue_id', 'utc_time', 'timezone_offset_mins'))
        conn.commit()

        # 4. Friendships
        def process_friends(filename, label):
            unique_pairs = set()
            with open(DATA_DIR / filename, 'r') as f:
                for line in f:
                    u, fr = line.strip().split('\t')
                    if u != fr:
                        unique_pairs.add((u, fr, label))
                        unique_pairs.add((fr, u, label))

            data_str = "".join([f"{p[0]}\t{p[1]}\t{p[2]}\n" for p in unique_pairs])
            cur.copy_from(StringIO(data_str), 'friendships', sep='\t', columns=('user_id', 'friend_id', 'snapshot_type'))

        print("Ingesting Friendships (Before)...")
        process_friends("subset_friendship_before.tsv", "before")
        print("Ingesting Friendships (After)...")
        process_friends("subset_friendship_after.tsv", "after")

        conn.commit()

        duration = time.time() - start_total
        print(f"{system_name} Ingestion Complete: {duration:.2f} seconds")

        # Save Metrics
        metrics_file = RESULTS_DIR / "ingestion_metrics.csv"
        file_exists = metrics_file.exists()
        with open(metrics_file, 'a', newline='') as f:
            writer = csv.writer(f)
            if not file_exists:
                writer.writerow(["system_name", "ingestion_time_s", "timestamp"])
            writer.writerow([system_name, round(duration, 4), time.strftime("%Y-%m-%d %H:%M:%S")])

    except Exception as e:
        print(f"Error during {system_name} ingestion: {e}")
        conn.rollback()
    finally:
        cur.close()
        conn.close()
