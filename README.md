# Distributed Database Benchmark

A performance comparison of different database architectures (Relational, Sharded Relational, NoSQL, and Document-oriented) using global Foursquare location data.

## Tech Stack
- **PostgreSQL**: Monolithic relational baseline.
- **Citus Data**: Sharded PostgreSQL cluster (3 nodes).
- **ScyllaDB**: High-throughput NoSQL cluster (3 nodes).
- **MongoDB**: Document-oriented Replica Set (3 nodes).
- **Python**: Ingestion & Analysis (Polars, Psycopg2, PyMongo, Cassandra-Driver).
- **Docker**: Infrastructure orchestration with resource limits (3GB RAM per node).

## Dataset Information
- **Raw Data**: [Foursquare Global Check-ins](https://sites.google.com/site/yangdingqi/home/foursquare-dataset) (~90M check-ins, 11M venues).
- **Download**: [Yandex Disk Link](https://disk.yandex.com/d/IdEPW_IfBDs_KQ) (~2.13GB zipped, ~6.38GB unzipped).
- **Structure**: Includes check-ins, POI metadata, users, and two snapshots of social networks (before/after).

## Analytical Queries
The benchmark evaluates performance across four common analytical scenarios:
- **Q1**: Top 10 countries with the highest total number of check-ins.
- **Q2**: Recommend POIs shared by "stable" friends (friendships that persisted across two temporal snapshots).
- **Q3**: Top 10 most attractive venues (highest visit count) including geographical metadata.
- **Q4**: Total count of venues belonging to a custom category ('Club') using native Full-Text Search.

## Quick Start

### 1. Environment Setup
```bash
pip install -r requirements.txt
```

### 2. Data Preparation
> **Note**: This repository includes a 1% subset of the data in the `data/` folder for immediate testing.

To generate your own custom subset place the raw `.txt` files in the `data/` directory. Generate a manageable subset (e.g., 10% of users) for benchmark:
```bash
python3 src/preparation/1_select_users.py --seed 42 --percent 10.0
python3 src/preparation/2_subset_checkins.py
python3 src/preparation/3_subset_friendships.py
python3 src/preparation/4_subset_pois.py
```

### 3. Run Benchmark
The master script orchestrates the full lifecycle for each database sequentially to manage system resources:
```bash
chmod +x run.sh
./run.sh
```

## Benchmark Results (1% Subset)
> **Note**: The results below were generated using a **1% random subset** of the total user base (resulting in ~60MB subset files). These timings reflect architectural overhead and basic indexing efficiency rather than absolute performance on the full 6.4GB dataset.

### Execution Metrics
| Database | Ingestion (s) | Q1 (s) | Q2 (s) | Q3 (s) | Q4 (s) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| PostgreSQL | 30.15 | 0.7900 | 0.0036 | 1.1698 | 0.0056 |
| Citus | 41.59 | 3.7375 | 0.0915 | 5.3012 | 0.0042 |
| ScyllaDB | 129.44 | 0.0042 | 0.0054 | 2.7749 | 0.0714 |
| MongoDB | 37.44 | 0.3956 | 0.0073 | 1.1980 | 0.0471 |

### Performance Visualizations
![Ingestion Comparison](results/comparison_ingestion.png)
![Heavy Aggregation Comparison](results/comparison_heavy.png)
![Fast Lookup Comparison](results/comparison_fast.png)
