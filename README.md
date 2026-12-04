# Resource Isolation and Cold Start Latency in Serverless Runtimes

Group project for CS452 Datacenter Computing (University of Cyprus, Fall 2026).
Authors: Christos Michail, Andreas Nearchou.

We compare two ways of running a small serverless function, a **Docker container** and a
**WebAssembly module on Wasmtime**, and measure cold start latency, warm latency and peak memory.
We also compare their isolation models qualitatively (see `docs/security_comparison.md`).

## Question

How quickly does a function start in Docker and in Wasmtime, and what changes in memory use and
isolation? The same Rust program runs in both runtimes, so the results are directly comparable.

## Workloads

One program, three workloads with different resource needs. Every workload returns a deterministic
checksum, so each run can be checked for correctness.

| Workload | What it does | Stresses | Size used |
|---|---|---|---|
| `primes` | Counts primes up to N (sieve) | CPU | N = 1,000,000 |
| `matmul` | Multiplies two n x n integer matrices | CPU and memory access | n = 128 |
| `memory` | Fills and sums n MiB of memory | Memory | n = 16 MiB |

Protocol (newline-delimited, over stdin and stdout):

```
READY                      printed once when the program is ready
RUN primes 1000000         request: RUN <workload> <n>
RESULT 78498               reply: checksum of the computation
QUIT                       stops the program
```

Errors are reported as `ERROR invalid_number`, `ERROR unknown_workload` or `ERROR unknown_command`.
Details and test vectors are in `docs/workloads.md`.

## Repository layout

| Path | Content |
|---|---|
| `benchmark/` | The Rust benchmark program and its unit tests |
| `container/Dockerfile` | Multi-stage Docker build (tests, release build, minimal runtime image) |
| `runners/wasmtime_runner.py` | Runs cold and warm trials for Wasmtime or Docker and writes a CSV |
| `runners/run_all.sh` | Runs the full final benchmark for all workloads and runtimes |
| `runners/memory.py` | Peak memory measurement pass |
| `runners/analyze.py` | Statistics (mean, median, std, P95) and plots from a result CSV |
| `runners/docker_poc.py`, `runners/poc_cold_warm.py` | Early proof-of-concept scripts |
| `results/final.csv` | Final latency results (720 runs, no failures) |
| `results/memory.csv` | Peak memory results (10 trials per runtime and workload) |
| `results/plots/` | Plots generated from `results/final.csv` |
| `docs/` | Environment, workloads, Docker and Wasmtime notes, security comparison, conclusions |

## Requirements

- Linux (the results were produced on Ubuntu 22.04 under WSL2)
- Rust 1.99.1 with the `wasm32-wasip1` target (`rustup target add wasm32-wasip1`)
- Wasmtime 50.0.1
- Docker 29.1.3
- Python 3.10 or newer (the plots in `runners/analyze.py` need `matplotlib`)

The full environment is described in `docs/environment.md`.

## Build and run

Build and test the program:

```bash
cd benchmark
cargo test
cargo build --release --target wasm32-wasip1
cd ..
```

Build the Docker image:

```bash
docker build -f container/Dockerfile -t cs452-benchmark:docker .
```

Try a single request by hand:

```bash
wasmtime run -C cache=n benchmark/target/wasm32-wasip1/release/benchmark.wasm
docker run --rm -i cs452-benchmark:docker
```

Then type `RUN primes 1000000` and press Enter. The reply should be `RESULT 78498`.

## Reproduce the results

Cold and warm latency for all workloads and runtimes (30 cold trials, 5 warm-up requests and
50 warm requests per case):

```bash
bash runners/run_all.sh results/final.csv
```

Peak memory (Wasmtime: peak RSS of the wasmtime process, Docker: cgroup v2 `memory.peak`):

```bash
python3 runners/memory.py --runtime wasmtime --workload primes --n 1000000 --trials 10 --out results/memory.csv
python3 runners/memory.py --runtime docker   --workload primes --n 1000000 --trials 10 --out results/memory.csv
```

Statistics and plots:

```bash
python3 runners/analyze.py results/final.csv --plot-dir results/plots
```

## Definitions

- **Cold**: a new runtime instance for every trial. `startup` is the time from launch to `READY`,
  `cold_total` is the time from launch to the first `RESULT`.
- **Warm**: one instance, a few warm-up requests, then repeated requests. `latency` is the time of
  one request.
- Wasmtime is measured with its compilation cache off and on.

## Results (medians)

Measured on one machine (AMD Ryzen 5 5625U, WSL2). Cold values are `cold_total` in ms.

| Workload | Cold: Wasmtime, cache off | Cold: Wasmtime, cache on | Cold: Docker |
|---|---|---|---|
| primes | 66.8 | 19.6 | 786.5 |
| matmul | 65.1 | 21.5 | 775.4 |
| memory | 123.4 | 77.7 | 825.3 |

| Workload | Warm: Wasmtime (ms) | Warm: Docker (ms) | Peak memory: Wasmtime (MiB) | Peak memory: Docker (MiB) |
|---|---|---|---|---|
| primes | 3.24 | 3.92 | 19.1 | 5.2 |
| matmul | 5.63 | 3.85 | 18.6 | 5.2 |
| memory | 40.1 | 36.4 | 34.1 | 17.7 |

Cold start is much faster on Wasmtime. After the start, warm latency is similar and neither runtime
wins everywhere. The memory numbers are **not equivalent** (see limitations).

## Limitations

- The memory metrics differ: peak RSS of a process (Wasmtime) against the cgroup peak of a container (Docker).
- Docker timings include the Docker client (container creation and stdin/stdout forwarding).
- One laptop under WSL2, one size per workload, one request at a time. Rare slow runs add noise, so
  medians and P95 are reported.
- CPU and memory limits were not benchmarked. Isolation is compared qualitatively only.

See `docs/conclusions.md` for the full discussion.

## Documentation

- `docs/environment.md`: hardware and software versions
- `docs/workloads.md`: protocol, workloads, test vectors, run configuration
- `docs/docker_notes.md`, `docs/wasmtime_notes.md`: notes on each runtime
- `docs/security_comparison.md`: qualitative isolation and security comparison
- `docs/conclusions.md`: conclusions and limitations
- `docs/status_report.pdf`: midterm status report
