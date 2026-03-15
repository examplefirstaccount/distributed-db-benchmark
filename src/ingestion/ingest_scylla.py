import csv
import re
import time
import multiprocessing
from threading import Semaphore
from pathlib import Path
from cassandra.cluster import Cluster

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"
RESULTS_DIR = PROJECT_ROOT / "results"

SCYLLA_IPS = ['localhost']
KEYSPACE = 'foursquaredb'

# We have 3 nodes with 1 CPU each = 3 total shards.
# We use 3 workers to match the shard count, with 200 concurrent requests each.
NUM_WORKERS = 3
CONCURRENCY_PER_WORKER = 200


def tokenize(text):
    """Lowercase and split by non-alphanumeric chars for Q4 search."""
    return set(re.findall(r'\w+', text.lower()))


def save_metric(duration):
    RESULTS_DIR.mkdir(exist_ok=True)
    metrics_file = RESULTS_DIR / "ingestion_metrics.csv"
    file_exists = metrics_file.exists()
    with open(metrics_file, 'a', newline='') as f:
        writer = csv.writer(f)
        if not file_exists:
            writer.writerow(["system_name", "ingestion_time_s", "timestamp"])
        writer.writerow(["ScyllaDB", round(duration, 4), time.strftime("%Y-%m-%d %H:%M:%S")])


def poi_worker(worker_id, start_row, end_row):
    """Parallel worker for POI ingestion with heavy tokenization."""
    cluster = Cluster(SCYLLA_IPS)
    session = cluster.connect(KEYSPACE)
    sem = Semaphore(CONCURRENCY_PER_WORKER)

    def cb(_): sem.release()
    def eb(e): sem.release()

    ins_poi = session.prepare("""
        INSERT INTO pois (venue_id, latitude, longitude, country, category_raw, category_tokens)
        VALUES (?, ?, ?, ?, ?, ?)
    """)

    with open(DATA_DIR / 'subset_pois.tsv', 'r') as f:
        reader = csv.reader(f, delimiter='\t')
        for i, row in enumerate(reader):
            if i < start_row: continue
            if i >= end_row: break

            v_id, lat, lon, cat_raw, country = row[0], row[1], row[2], row[3], row[4]
            tokens = tokenize(cat_raw)

            sem.acquire()
            fut = session.execute_async(ins_poi, (v_id, lat, lon, country, cat_raw, tokens))
            fut.add_callback(cb)
            fut.add_errback(eb)
    cluster.shutdown()


def checkin_worker(worker_id, start_row, end_row, venue_to_country):
    """Parallel worker for Check-ins and Counters."""
    cluster = Cluster(SCYLLA_IPS)
    session = cluster.connect(KEYSPACE)
    sem = Semaphore(CONCURRENCY_PER_WORKER)

    def cb(_): sem.release()
    def eb(e): sem.release()

    ins_chk = session.prepare("INSERT INTO checkins_by_user (user_id, utc_time, venue_id) VALUES (?, ?, ?)")
    upd_venue = session.prepare("UPDATE checkin_counts_by_venue SET total_checkins = total_checkins + 1 WHERE venue_id = ?")
    upd_country = session.prepare("UPDATE checkins_by_country SET total_checkins = total_checkins + 1 WHERE country = ?")

    with open(DATA_DIR / 'subset_checkins.tsv', 'r') as f:
        reader = csv.reader(f, delimiter='\t')
        for i, row in enumerate(reader):
            if i < start_row: continue
            if i >= end_row: break

            u_id, v_id, utc = row[0], row[1], row[2]
            country = venue_to_country.get(v_id)

            ops = [(ins_chk, (u_id, utc, v_id)), (upd_venue, (v_id,))]
            if country:
                ops.append((upd_country, (country,)))

            for stmt, args in ops:
                sem.acquire()
                fut = session.execute_async(stmt, args)
                fut.add_callback(cb)
                fut.add_errback(eb)

    cluster.shutdown()


def parallel_run(target_func, file_name, extra_args=()):
    """Unified wrapper to run any function in parallel chunks."""
    total_lines = sum(1 for _ in open(DATA_DIR / file_name))
    chunk_size = total_lines // NUM_WORKERS

    processes = []
    for i in range(NUM_WORKERS):
        start = i * chunk_size
        end = (i + 1) * chunk_size if i != NUM_WORKERS - 1 else total_lines
        p = multiprocessing.Process(target=target_func, args=(i, start, end, *extra_args))
        p.start()
        processes.append(p)

    for p in processes:
        p.join()


def ingest():
    print("Connecting to ScyllaDB Cluster...")
    overall_start = time.time()
    cluster = Cluster(SCYLLA_IPS)
    session = cluster.connect(KEYSPACE)

    # 1. Process POIs in Parallel
    print("Parallel POI Ingestion...")
    start_time = time.time()
    parallel_run(poi_worker, 'subset_pois.tsv')
    print(f"Parallel POI Ingestion Complete: {time.time() - start_time:.2f}s")

    # 2. Build Venue-Country Map
    print("Building Venue-Country Map...")
    venue_to_country = {}
    with open(DATA_DIR / 'subset_pois.tsv', 'r') as f:
        for row in csv.reader(f, delimiter='\t'):
            venue_to_country[row[0]] = row[4]

    # 3. Process Friendships
    print("Calculating and Ingesting Stable Friendships...")
    start_time = time.time()
    before_friends = set()
    with open(DATA_DIR / 'subset_friendship_before.tsv', 'r') as f:
        for row in csv.reader(f, delimiter='\t'):
            if row[0] != row[1]:
                before_friends.add(tuple(sorted([row[0], row[1]])))

    ins_stable = session.prepare("INSERT INTO stable_friends_by_user (user_id, friend_id) VALUES (?, ?)")
    with open(DATA_DIR / 'subset_friendship_after.tsv', 'r') as f:
        for row in csv.reader(f, delimiter='\t'):
            pair = tuple(sorted([row[0], row[1]]))
            if pair in before_friends:
                u1, u2 = pair
                session.execute(ins_stable, (u1, u2))
                session.execute(ins_stable, (u2, u1))
                before_friends.remove(pair)
    print(f"Stable Friendships Ingestion Complete: {time.time() - start_time:.2f}s")

    # 4. Process Checkins in Parallel
    print(f"Parallel Check-in Ingestion...")
    start_time = time.time()
    parallel_run(checkin_worker, 'subset_checkins.tsv', extra_args=(venue_to_country,))
    print(f"Parallel Check-in Ingestion Complete: {time.time() - start_time:.2f}s")

    total_duration = time.time() - overall_start
    print(f"\nScyllaDB Total Ingestion Time: {total_duration:.2f}s")
    save_metric(total_duration)
    cluster.shutdown()


if __name__ == "__main__":
    ingest()
