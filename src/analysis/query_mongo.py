import time
from pymongo import MongoClient
from utils_query import save_metric

MONGO_URI = "mongodb://localhost:27017/?directConnection=true"
DB_NAME = "foursquaredb"


def run_benchmarks():
    client = MongoClient(MONGO_URI)
    db = client[DB_NAME]
    print("Benchmarking MongoDB")

    # Q1 Pipeline
    q1_pipeline = [
        {"$group": {"_id": "$country", "total_checkins": {"$sum": 1}}},
        {"$sort": {"total_checkins": -1}},
        {"$limit": 10},
        {"$project": {"country": "$_id", "total_checkins": 1, "_id": 0}}
    ]

    # Q2 Pipeline
    q2_pipeline = [
        {"$project": {"stable_friends": {"$setIntersection": ["$friends_before", "$friends_after"]}}},
        {"$match": {"stable_friends.0": {"$exists": True}}},
        {"$limit": 10},
        {"$lookup": {"from": "checkins", "localField": "stable_friends", "foreignField": "user_id", "as": "f_chk"}},
        {"$unwind": "$f_chk"},
        {"$project": {"user_id": "$_id", "venue_id": "$f_chk.venue_id", "utc_time": "$f_chk.utc_time", "_id": 0}},
        {"$limit": 10}
    ]

    # Q3 Pipeline
    q3_pipeline = [
        {"$group": {"_id": "$venue_id", "popularity": {"$sum": 1}}},
        {"$sort": {"popularity": -1}},
        {"$limit": 10},
        {"$lookup": {"from": "pois", "localField": "_id", "foreignField": "_id", "as": "det"}},
        {"$unwind": "$det"},
        {"$project": {
            "venue_id": "$_id", "country": "$det.country",
            "lat": {"$arrayElemAt": ["$det.location.coordinates", 1]},
            "lon": {"$arrayElemAt": ["$det.location.coordinates", 0]},
            "popularity": 1, "_id": 0
        }}
    ]

    queries = [
        ("Q1", "checkins", q1_pipeline),
        ("Q2", "users", q2_pipeline),
        ("Q3", "checkins", q3_pipeline)
    ]

    for q_id, coll, pipe in queries:
        durations = []
        res = None
        for _ in range(3):
            start = time.time()
            res = list(db[coll].aggregate(pipe))
            durations.append(time.time() - start)

        avg = sum(durations) / 3
        print(f"\n{q_id} Average Time: {avg:.4f} seconds")
        print("Sample Output:")
        for row in res[:5]:
            print("  ", row)

        save_metric("MongoDB", q_id, avg)

    # Q4
    durations = []
    q4_filter = {"$text": {"$search": "Club"}}
    for _ in range(3):
        start = time.time()
        count = db["pois"].count_documents(q4_filter)
        durations.append(time.time() - start)

    avg_q4 = sum(durations) / 3
    print(f"\nQ4 Average Time: {avg_q4:.4f} seconds\n   Result: {count}")

    save_metric("MongoDB", "Q4", avg_q4)

    client.close()


if __name__ == "__main__":
    run_benchmarks()
