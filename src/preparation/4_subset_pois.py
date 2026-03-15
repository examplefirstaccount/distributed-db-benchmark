import polars as pl
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"
CHECKIN_SUBSET_FILE = DATA_DIR / "subset_checkins.tsv"
INPUT_FILE = DATA_DIR / "POIs.txt"
OUTPUT_FILE = DATA_DIR / "subset_pois.tsv"


def main():
    print("Slicing POIs based on checkin subset...")

    if not CHECKIN_SUBSET_FILE.exists():
        print(f"Error: {CHECKIN_SUBSET_FILE} not found.")
        return

    checkins_schema = ["user_id", "venue_id", "utc_time", "offset"]
    venue_ids = (
        pl.read_csv(CHECKIN_SUBSET_FILE, has_header=False, separator="\t", new_columns=checkins_schema)
        .select("venue_id")
        .unique()["venue_id"]
    )

    poi_schema = ["venue_id", "latitude", "longitude", "category", "country"]

    q = (
        pl.scan_csv(INPUT_FILE, has_header=False, separator="\t", new_columns=poi_schema, infer_schema_length=0)
        .filter(pl.col("venue_id").is_in(venue_ids))
    )

    df = q.collect()
    df.write_csv(OUTPUT_FILE, separator="\t", include_header=False)

    print(f"Saved {len(df)} POIs to {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
