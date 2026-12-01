import argparse
import csv
import statistics
import sys
from contextlib import nullcontext

parser = argparse.ArgumentParser(description="Summarize benchmark CSV")
parser.add_argument("csv_path", help="CSV file, or - for standard input")
args = parser.parse_args()

source = (
    nullcontext(sys.stdin)
    if args.csv_path == "-"
    else open(args.csv_path, newline="", encoding="utf-8-sig")
)

groups = {}
with source as stream:
    reader = csv.DictReader(stream)
    for row in reader:
        if row["success"].lower() != "true":
            continue

        mode = row["mode"]
        metric = "cold_total_ms" if mode == "cold" else "latency_ms"
        value = row[metric]
        if not value:
            continue

        key = (
            row["runtime"],
            row["workload"],
            row["workload_n"],
            mode,
            row["notes"],
        )
        groups.setdefault(key, []).append(float(value))

print("runtime,workload,n,mode,condition,count,mean_ms,median_ms,std_ms,p95_ms")
for key, values in sorted(groups.items()):
    runtime, workload, n, mode, condition = key
    p95 = statistics.quantiles(values, n=100, method="inclusive")[94]
    std = statistics.stdev(values) if len(values) > 1 else 0.0
    print(
        f"{runtime},{workload},{n},{mode},{condition},{len(values)},"
        f"{statistics.mean(values):.3f},{statistics.median(values):.3f},"
        f"{std:.3f},{p95:.3f}"
    )