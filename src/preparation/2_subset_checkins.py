import polars as pl
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"
INPUT_FILE = DATA_DIR / "checkins_anonymized.txt"
USER_SUBSET_FILE = DATA_DIR / "subset_users.csv"
OUTPUT_FILE = DATA_DIR / "subset_checkins.tsv"


def main():
    print("Slicing Checkins based on user subset...")

    if not USER_SUBSET_FILE.exists():
        print(f"Error: {USER_SUBSET_FILE} not found.")
        return

    user_ids = pl.read_csv(USER_SUBSET_FILE)["userid"].unique()

    checkins_schema = ["user_id", "venue_id", "utc_time", "timezone_offset_mins"]

    q = (
        pl.scan_csv(INPUT_FILE, has_header=False, separator="\t", new_columns=checkins_schema)
        .filter(pl.col("user_id").is_in(user_ids))
    )

    df = q.collect()
    df.write_csv(OUTPUT_FILE, separator="\t", include_header=False)

    print(f"Saved {len(df)} checkins to {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
