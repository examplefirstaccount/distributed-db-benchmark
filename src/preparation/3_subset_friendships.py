import polars as pl
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"
USER_SUBSET_FILE = DATA_DIR / "subset_users.csv"

FILES = [
    ("Before", "friendship_before_old.txt", "subset_friendship_before.tsv"),
    ("After", "friendship_after_new.txt", "subset_friendship_after.tsv")
]


def main():
    print("Slicing Friendships based on user subset...")

    if not USER_SUBSET_FILE.exists():
        print(f"Error: {USER_SUBSET_FILE} not found.")
        return

    user_ids = pl.read_csv(USER_SUBSET_FILE)["userid"].unique()
    schema = ["user_id", "friend_id"]

    for label, in_name, out_name in FILES:
        in_path = DATA_DIR / in_name
        out_path = DATA_DIR / out_name

        print(f"Processing {label} friendships...")

        q = (
            pl.scan_csv(in_path, has_header=False, separator="\t", new_columns=schema)
            .filter(
                (pl.col("user_id").is_in(user_ids)) &
                (pl.col("friend_id").is_in(user_ids))
            )
        )

        df = q.collect()
        df.write_csv(out_path, separator="\t", include_header=False)
        print(f"Saved {len(df)} {label} records to {out_path}")


if __name__ == "__main__":
    main()
