from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]
RESULTS_DIR = PROJECT_ROOT / "results"
INGESTION_FILE = RESULTS_DIR / "ingestion_metrics.csv"
QUERY_FILE = RESULTS_DIR / "query_metrics.csv"
SUMMARY_FILE = RESULTS_DIR / "summary_table.md"

COLORS = {'PostgreSQL': '#4e79a7', 'Citus': '#f28e2b', 'ScyllaDB': '#59a14f', 'MongoDB': '#e15759'}
DB_ORDER = ['PostgreSQL', 'Citus', 'ScyllaDB', 'MongoDB']


def load_data():
    if not INGESTION_FILE.exists() or not QUERY_FILE.exists():
        print(f"Error: Metrics files not found in {RESULTS_DIR}")
        return None, None

    ingest_df = pd.read_csv(INGESTION_FILE)
    query_df = pd.read_csv(QUERY_FILE)

    return ingest_df, query_df


def plot_ingestion(df):
    print("Generating Ingestion Plot...")
    plt.figure(figsize=(10, 6))

    df = df.set_index('system_name').reindex(DB_ORDER)
    bars = plt.bar(df.index, df['ingestion_time_s'], color=[COLORS[db] for db in DB_ORDER], edgecolor='black')

    plt.title('Total Data Ingestion Time (Lower is Better)', fontsize=14, pad=15)
    plt.ylabel('Time (Seconds)', fontsize=12)
    plt.grid(axis='y', linestyle='--', alpha=0.3)

    for bar in bars:
        height = bar.get_height()
        plt.text(bar.get_x() + bar.get_width()/2., height + 1, f'{height:.2f}s', ha='center', va='bottom', fontweight='bold')

    plt.tight_layout()
    plt.savefig(RESULTS_DIR / "comparison_ingestion.png")
    plt.close()


def plot_queries(df, query_ids, title, filename):
    print(f"Generating Query Plot: {title}...")

    subset = df[df['query_id'].isin(query_ids)]
    pivot = subset.pivot(index='query_id', columns='system_name', values='avg_time_s')
    pivot = pivot.reindex(columns=DB_ORDER)

    x = np.arange(len(query_ids))
    width = 0.2
    fig, ax = plt.subplots(figsize=(12, 7))

    for i, db in enumerate(DB_ORDER):
        offset = width * (i - 1.5)
        rects = ax.bar(x + offset, pivot[db], width, label=db, color=COLORS[db], edgecolor='black', alpha=0.9)

        for rect in rects:
            height = rect.get_height()
            ax.annotate(f'{height:.3f}',
                        xy=(rect.get_x() + rect.get_width() / 2, height),
                        xytext=(0, 3), textcoords="offset points",
                        ha='center', va='bottom', fontsize=8, fontweight='bold')

    ax.set_ylabel('Execution Time (Seconds)')
    ax.set_title(title, fontsize=14, pad=15)
    ax.set_xticks(x)
    ax.set_xticklabels(query_ids)
    ax.legend()
    ax.grid(axis='y', linestyle='--', alpha=0.3)

    plt.tight_layout()
    plt.savefig(RESULTS_DIR / filename)
    plt.close()


def generate_report_table(ingest_df, query_df):
    print(f"Generating Markdown Summary Table: {SUMMARY_FILE.name}...")

    q_pivot = query_df.pivot(index='system_name', columns='query_id', values='avg_time_s').reindex(DB_ORDER)
    i_map = ingest_df.set_index('system_name')['ingestion_time_s'].to_dict()

    with open(SUMMARY_FILE, "w") as f:
        f.write("| Database | Ingestion (s) | Q1 (s) | Q2 (s) | Q3 (s) | Q4 (s) |\n")
        f.write("| :--- | :--- | :--- | :--- | :--- | :--- |\n")

        for db in DB_ORDER:
            row = [
                db,
                f"{i_map.get(db, 0):.2f}",
                f"{q_pivot.loc[db, 'Q1']:.4f}",
                f"{q_pivot.loc[db, 'Q2']:.4f}",
                f"{q_pivot.loc[db, 'Q3']:.4f}",
                f"{q_pivot.loc[db, 'Q4']:.4f}"
            ]
            f.write(f"| {' | '.join(row)} |\n")


def main():
    ingest_df, query_df = load_data()
    if ingest_df is None:
        return

    RESULTS_DIR.mkdir(exist_ok=True)

    # 1. Ingestion Comparison
    plot_ingestion(ingest_df)

    # 2. Heavy Queries Plot (Q1 & Q3)
    plot_queries(query_df, ['Q1', 'Q3'], 'Heavy Aggregation Performance (Q1 & Q3)', 'comparison_heavy.png')

    # 3. Fast Queries Plot (Q2 & Q4)
    plot_queries(query_df, ['Q2', 'Q4'], 'Index-based Lookup Performance (Q2 & Q4)', 'comparison_fast.png')

    # 4. Generate Table for Report
    generate_report_table(ingest_df, query_df)

    print(f"\nAnalysis complete. Plots and table saved to: {RESULTS_DIR}")


if __name__ == "__main__":
    main()
