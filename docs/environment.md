# Experiment environment

All final measurements for both runtimes are run on this single machine.

| Item | Value |
|---|---|
| CPU | AMD Ryzen 5 5625U with Radeon Graphics (12 logical CPUs) |
| Memory visible to WSL2 | 7.4 GiB |
| Host OS | Microsoft Windows [Version 10.0.26300.9711] |
| Guest OS | Ubuntu 22.04 on WSL2, kernel 6.18.58.1-microsoft-standard-WSL2 |
| Docker | 29.1.3, build 29.1.3-0ubuntu3~22.04.2 |
| Wasmtime | 50.0.1 |
| Rust | 1.99.1 |
| Python | 3.10.12 |

## Conditions

- Docker and Wasmtime both run inside the same WSL2 Ubuntu instance.
- Other heavy applications are closed during the final runs.
- Wasmtime cache is set explicitly per run (`cache=off` or `cache=on`) and recorded in the `notes` column of the results CSV.

## Limitations

- WSL2 runs inside a virtual machine, so absolute timings include virtualization overhead. The comparison between runtimes is valid because both run in the same environment.
- A laptop-class CPU can change frequency during a run, which adds variance. Trials are repeated and medians are reported.
- Results are not directly comparable with other hardware.
