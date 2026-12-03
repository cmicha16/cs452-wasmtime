import argparse
import csv
import statistics
import sys
from contextlib import nullcontext

parser = argparse.ArgumentParser(description="Summarize benchmark CSV")
parser.add_argument("csv_path", help="CSV file, or - for standard input")
parser.add_argument("--plot-dir", help="Directory for PNG plots")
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

if args.plot_dir:
    from pathlib import Path
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plot_dir = Path(args.plot_dir)
    plot_dir.mkdir(parents=True, exist_ok=True)

    labels = {
        ("docker", "cache=n/a"): "Docker",
        ("wasmtime", "cache=off"): "Wasmtime cache off",
        ("wasmtime", "cache=on"): "Wasmtime cache on",
    }

    for workload in sorted({key[1] for key in groups}):
        for mode in ("cold", "warm"):
            selected = [
                (key, values)
                for key, values in groups.items()
                if key[1] == workload and key[3] == mode
            ]
            selected.sort(key=lambda item: list(labels).index(
                (item[0][0], item[0][4])
            ))

            names = [labels[(key[0], key[4])] for key, _ in selected]
            medians = [statistics.median(values) for _, values in selected]
            p95s = [
                statistics.quantiles(values, n=100, method="inclusive")[94]
                for _, values in selected
            ]

            fig, ax = plt.subplots(figsize=(8, 4))
            bars = ax.bar(names, medians)
            ax.errorbar(
                range(len(medians)),
                medians,
                yerr=[[0] * len(medians),
                      [p95 - median for p95, median in zip(p95s, medians)]],
                fmt="none",
                color="black",
                capsize=4,
            )
            ax.set_ylim(0, max(p95s) * 1.25)
            ax.set_ylabel("Time (ms)")
            ax.set_title(f"{workload}: {mode} — median with P95 whisker")
            fig.tight_layout()

            path = plot_dir / f"{workload}_{mode}.png"
            fig.savefig(path, dpi=180)
            plt.close(fig)
            print(f"Saved {path}")