# Conclusions and limitations

All numbers come from `results/final.csv` (cold: 30 trials, warm: 50 requests per condition) and
`results/memory.csv` (10 trials per runtime and workload). Everything ran on the same machine
(see `docs/environment.md`). Latencies are medians; P95 values are in the analysis output.
Workload sizes: primes 1000000, matmul 128, memory 16 MiB.

## Results

**Cold start.** In every workload a new Wasmtime instance returned its first result much sooner
than a new Docker container.

| Workload | Wasmtime cache off | Wasmtime cache on | Docker |
|---|---|---|---|
| primes | 66.8 ms | 19.6 ms | 786.5 ms |
| matmul | 65.1 ms | 21.5 ms | 775.4 ms |
| memory | 123.4 ms | 77.7 ms | 825.3 ms |

Docker is about 12x slower than Wasmtime without the compilation cache and about 36-40x slower
with it for the CPU-bound workloads (primes, matmul). For `memory` the gap is smaller (6.7x and
10.6x) because the 16 MiB of work is a larger share of the total time. Startup alone (launch to
READY) is about 60 ms for Wasmtime without cache, 14-15 ms with cache and 760-780 ms for Docker.
The cache effect is consistent with module compilation being a large part of the uncached
Wasmtime startup, but we did not profile this.

**Warm latency.** Once an instance is running, the two runtimes are close and neither wins
everywhere.

| Workload | Wasmtime (cache off) | Docker |
|---|---|---|
| primes | 3.24 ms | 3.92 ms |
| matmul | 5.63 ms | 3.85 ms |
| memory | 40.1 ms | 36.4 ms |

Wasmtime is faster for primes, Docker is faster for matmul and memory. We did not investigate
why. The main advantage of Wasmtime in this project is the cold start, not steady-state speed.

**Peak memory.**

| Workload | Wasmtime | Docker |
|---|---|---|
| primes | 19.1 MiB | 5.2 MiB |
| matmul | 18.6 MiB | 5.2 MiB |
| memory | 34.1 MiB | 17.7 MiB |

The numbers do not measure the same thing (see limitations), so they must not be read as
"Docker uses less memory". They show that the Wasmtime process has a fixed footprint of
roughly 14-16 MiB above the Docker figure in this setup.

**Security (theoretical, see `docs/security_comparison.md`).** A container shares the host
kernel and is isolated by namespaces, cgroups and seccomp, so its attack surface includes the
kernel syscall interface. A Wasmtime module runs in a sandbox with linear memory and gets only
the capabilities granted through WASI, so its attack surface is mainly the runtime and the WASI
implementation. We did not test any of this experimentally.

## Limitations

- **Memory metrics are not equivalent.** Wasmtime is measured as the peak resident set size
  (VmHWM) of the wasmtime process. Docker is measured as the cgroup v2 `memory.peak` of the
  container. The two include different things.
- **Docker timings include the Docker client path.** Container creation and stdin/stdout
  forwarding through `docker run` are part of the Docker cold and warm numbers.
- **One machine, one environment.** Everything ran on a laptop under WSL2, so virtualization
  overhead and CPU frequency changes add noise. Results may differ on a native Linux server.
- **Noise and outliers.** Docker cold primes has a mean of 919 ms against a median of 787 ms
  (maximum 2420 ms). Wasmtime with cache has some slow runs in `memory` (std 51 ms cold). The
  first Wasmtime trial without cache took 249 ms against a median of 67 ms. We report medians
  and P95 for this reason.
- **One size per workload and no concurrency.** Each workload was measured at one size, one
  request at a time. We did not test many parallel instances.
- **Resource limits were not benchmarked.** We did not set CPU or memory limits on either
  runtime, so resource isolation is covered only by the qualitative comparison above.
- **Scope of the workloads.** Workloads use integer arithmetic only and no file or network I/O.
  File I/O was excluded because WASI requires explicit grants, which would change the setup.
