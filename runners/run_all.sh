#!/usr/bin/env bash
set -euo pipefail

OUT=${1:-results/final.csv}
COLD=${COLD:-30}
WARMUP=${WARMUP:-5}
WARM=${WARM:-50}
DOCKER_CMD="docker run --rm -i cs452-benchmark:docker"

run() {
  python3 runners/wasmtime_runner.py "$@" \
    --cold-trials "$COLD" --warmup "$WARMUP" --warm-requests "$WARM" --out "$OUT"
}

# One entry per workload: name and size n (same n for both runtimes)
for spec in "primes 1000000" "matmul 128" "memory 16"; do
  read -r w n <<< "$spec"
  run --workload "$w" --n "$n" --cache off
  run --workload "$w" --n "$n" --cache on
  run --runtime docker --command "$DOCKER_CMD" --workload "$w" --n "$n"
done
