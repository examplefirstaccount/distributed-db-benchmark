import csv
import time
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from pymongo import MongoClient

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"
RESULTS_DIR = PROJECT_ROOT / "results"

DB_NAME = "foursquaredb"
BATCH_SIZE = 10000


def find_primary():
    ports = [27017, 27018, 27019]
    for port in ports:
        try:
            url = f"mongodb://localhost:{port}/?directConnection=true"
            client = MongoClient(url, serverSelectionTimeoutMS=2000)
            is_master = client.admin.command('isMaster')
            if is_master.get('ismaster'):
                print(f"Found Primary on port {port}")
                return url
        except:
            continue
    return None


def save_metric(duration):
    RESULTS_DIR.mkdir(exist_ok=True)
    metrics_file = RESULTS_DIR / "ingestion_metrics.csv"
    file_exists = metrics_file.exists()
    with open(metrics_file, 'a', newline='') as f:
        writer = csv.writer(f)
        if not file_exists:
            writer.writerow(["system_name", "ingestion_time_s", "timestamp"])
        writer.writerow(["MongoDB", round(duration, 4), time.strftime("%Y-%m-%d %H:%M:%S")])


def load_friendships_undirected(filepath):
    """Reads a friendship file and returns a dict mapping user_id to a list of friend_ids."""
    adj_list = defaultdict(set)
    with open(filepath, 'r') as f:
        reader = csv.reader(f, delimiter='\t')
        for row in reader:
            if len(row) >= 2:
                u, v = row[0].strip(), row[1].strip()
                if u != v:
                    adj_list[u].add(v)
                    adj_list[v].add(u)
    return adj_list


def ingest():
    primary_url = find_primary()
    if not primary_url:
        print("Error: Could not find a Primary node in the Replica Set.")
        return

    print(f"Connecting to MongoDB...")
    client = MongoClient(primary_url, w=1, journal=False)
    db = client[DB_NAME]

    db.users.drop()
    db.pois.drop()
    db.checkins.drop()

    overall_start = time.time()

    # 1. Process Friendships
    print("Processing Friendship files...")
    friends_before_map = load_friendships_undirected(DATA_DIR / "subset_friendship_before.tsv")
    friends_after_map = load_friendships_undirected(DATA_DIR / "subset_friendship_after.tsv")

    # 2. Ingest Users
    print("Ingesting Users...")
    users_batch = []

    with open(DATA_DIR / "subset_users.csv", 'r') as f:
        reader = csv.reader(f)
        next(reader)  # Skip header
        for row in reader:
            uid = row[0].strip()
            users_batch.append({
                "_id": uid,
                "friends_before": list(friends_before_map.get(uid, [])),
                "friends_after": list(friends_after_map.get(uid, []))
            })

            if len(users_batch) >= BATCH_SIZE:
                db.users.insert_many(users_batch, ordered=False)
                users_batch = []
        if users_batch:
            db.users.insert_many(users_batch, ordered=False)

    # 3. Ingest POIs
    print("Ingesting POIs and caching for Denormalization...")
    pois_batch = []
    poi_cache = {} # venue_id -> {country, coords}

    with open(DATA_DIR / "subset_pois.tsv", 'r') as f:
        reader = csv.reader(f, delimiter='\t')
        for row in reader:
            if len(row) >= 5:
                try:
                    lat, lon = float(row[1].strip()), float(row[2].strip())
                    venue_id = row[0].strip()
                    country = row[4].strip()

                    poi_cache[venue_id] = {"country": country, "coords": [lon, lat]}

                    pois_batch.append({
                        "_id": venue_id,
                        "location": {"type": "Point", "coordinates": [lon, lat]},
                        "category": row[3].strip(),
                        "country": country
                    })
                except ValueError:
                    continue

                if len(pois_batch) >= BATCH_SIZE:
                    db.pois.insert_many(pois_batch, ordered=False)
                    pois_batch = []
        if pois_batch:
            db.pois.insert_many(pois_batch, ordered=False)

    # 4. Ingest Checkins
    print("Ingesting Checkins...")
    checkins_batch = []
    date_format = "%a %b %d %H:%M:%S +0000 %Y"

    with open(DATA_DIR / "subset_checkins.tsv", 'r') as f:
        reader = csv.reader(f, delimiter='\t')
        for row in reader:
            if len(row) >= 3:
                venue_id = row[1].strip()
                try:
                    utc_time = datetime.strptime(row[2].strip(), date_format)
                except:
                    utc_time = row[2].strip()

                # Enrich data from POI cache
                poi_info = poi_cache.get(venue_id, {"country": "Unknown", "coords": [0, 0]})

                checkins_batch.append({
                    "user_id": row[0].strip(),
                    "venue_id": venue_id,
                    "utc_time": utc_time,
                    "country": poi_info["country"],
                    "poi_coords": poi_info["coords"]
                })

                if len(checkins_batch) >= BATCH_SIZE:
                    db.checkins.insert_many(checkins_batch, ordered=False)
                    checkins_batch = []

        if checkins_batch:
            db.checkins.insert_many(checkins_batch, ordered=False)

    print("Building Indexes...")
    db.checkins.create_index("country")
    db.checkins.create_index("venue_id")
    db.checkins.create_index("user_id")
    db.pois.create_index([("location", "2dsphere")])
    db.pois.create_index([("category", "text")])
    db.users.create_index("friends_before")
    db.users.create_index("friends_after")

    duration = time.time() - overall_start
    print(f"MongoDB Ingestion Complete: {duration:.2f} seconds")

    save_metric(duration)
    client.close()


if __name__ == "__main__":
    ingest()
