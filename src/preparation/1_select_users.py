import argparse
import polars as pl
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"
INPUT_FILE = DATA_DIR / "users.txt"
OUTPUT_FILE = DATA_DIR / "subset_users.csv"


def main():
    parser = argparse.ArgumentParser(description="Generate a subset of users based on Seed and Percentage.")
    parser.add_argument("--seed", type=int, default=0, help="Seed for random sampling")
    parser.add_argument("--percent", type=float, default=1.0, help="Percentage of users to sample (0-100)")
    args = parser.parse_args()

    print(f"Slicing Users (Seed: {args.seed}, Percent: {args.percent}%)")

    df = pl.read_csv(INPUT_FILE, has_header=True)

    fraction = args.percent / 100.0

    subset = df.sample(fraction=fraction, seed=args.seed)

    subset.write_csv(OUTPUT_FILE)

    print(f"Saved {len(subset)} users to {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
