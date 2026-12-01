# Docker and Wasmtime: security comparison

This is a theoretical comparison. It is not evaluated experimentally.

## Isolation model

| Aspect | Docker container | Wasmtime (WebAssembly) |
|---|---|---|
| Isolation boundary | Operating system level: namespaces, cgroups and the default seccomp profile | Language level: the module runs in a sandbox with its own linear memory |
| Kernel | Shared with the host | Shared with the host (the runtime is an ordinary process) |
| Access to the host | System calls made by the process, filtered by seccomp and capabilities | Only through imported WASI functions |
| Default permissions | A full Linux userland inside the container, with network access unless restricted | No file, network or environment access unless it is granted explicitly |
| Resource limits | CPU and memory limits through cgroups | Limits are configured in the runtime (for example memory and execution limits) |

## Attack surface

- Docker: a container process can issue system calls to the host kernel, so a kernel vulnerability can allow an escape. The Docker daemon also runs with elevated privileges, and container images carry a full userland with its own packages.
- Wasmtime: the guest cannot make system calls directly. The attack surface is the runtime itself (compiler, WASI implementation) and the host process that embeds it. A runtime bug can still break the sandbox, so the runtime process is often combined with OS-level isolation.

## Trade-offs

- Docker gives a complete and mature environment for existing software, with broad tooling, but a weaker boundary because the kernel is shared and containers are larger.
- Wasmtime gives a smaller, capability-based boundary and lighter instances, but is limited to what WASI exposes and to code that can be compiled to WebAssembly.

## Relevance to this project

- The benchmark only reads stdin and writes stdout. It does not use files or the network, so the security features above are not exercised by the measurements.
- The performance differences in the results (startup latency, memory) partly reflect these models: Docker creates a container with its own namespaces and filesystem, while Wasmtime starts a process and loads or compiles a module.
- File I/O workloads were left out because WASI requires explicit grants for file access, which is a security difference rather than a performance one.
