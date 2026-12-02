# Workloads

All workloads run behind the same stdin/stdout protocol. A request is `RUN <workload> <n>`.
The legacy form `RUN N` is kept and is equivalent to `RUN primes N`.
Replies are `RESULT <checksum>`, `ERROR invalid_number`, `ERROR unknown_workload` or `ERROR unknown_command`.

| Workload | Resource stressed | Parameter n | Reference |
|---|---|---|---|
| primes | CPU, integer arithmetic | upper bound of the sieve | ServerlessBench (Alu, CPU-intensive) |
| matmul | CPU and memory access | matrix side length | serverless-faas-workbench (matmul) |
| memory | memory allocation and access | size in MiB | ServerlessBench (Array Sum) |

Each workload returns a deterministic checksum so that outputs can be compared across runtimes.

## Test vectors

| Request | Expected reply |
|---|---|
| RUN primes 1000 | RESULT 168 |
| RUN primes 10000 | RESULT 1229 |
| RUN matmul 4 | RESULT 302 |
| RUN matmul 64 | RESULT 1247680 |
| RUN memory 1 | RESULT 131064401 |
| RUN memory 2 | RESULT 262139206 |

## Verification

The native build, the wasm32-wasip1 build run with Wasmtime, and the Docker image return identical replies for the vectors above.

## Notes

- Matmul and memory use integer arithmetic so checksums are exact and identical across targets.
- File I/O is not included. WASI gives no file access unless it is granted explicitly, which is discussed in the security comparison.
- Heavier workloads from the reference suites (image and video processing, model training and serving) were not used because they need external libraries or data that are impractical in a Wasm build.
- The value of n for each workload is chosen by calibration before the final runs and is the same for Docker and Wasmtime.

## Calibrated sizes

The same n is used for Docker and Wasmtime. Sizes were chosen from a calibration run under Wasmtime (warm latency, median of 5 requests).

| Workload | Candidates tried (n: warm ms) | Chosen n |
|---|---|---|
| primes | 10000: 0.48, 100000: 0.47, 1000000: 2.95 | 1000000 |
| matmul | 64: 0.90, 128: 5.6, 256: 45.9 | 128 |
| memory (MiB) | 2: 5.1, 16: 38.7, 64: 165 | 16 |

- primes: smaller sizes are too small to separate from noise.
- matmul: 256 starts to dominate the cold total, 64 is too small.
- memory: 16 MiB gives a clear memory load without pressure on the 7.4 GiB available to WSL2.

## Final run configuration

- 30 cold trials and 50 warm requests (after 5 warm-up requests) per workload and condition.
- Wasmtime is run with the compile cache off and on. Docker is run once per workload.
- All runs use the same host (see environment.md). Results are in results/final.csv.
