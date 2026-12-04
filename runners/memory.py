import argparse
import csv
import os
import subprocess
import sys
import time

FIELDS = ["runtime", "workload", "workload_n", "trial", "peak_memory_mib", "method", "notes"]


def launch(cmd):
    return subprocess.Popen(
        cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL, text=True, bufsize=1,
    )


def request(proc, line):
    proc.stdin.write(line + "\n")
    proc.stdin.flush()
    return proc.stdout.readline().strip()


def finish(proc):
    try:
        proc.stdin.write("QUIT\n")
        proc.stdin.flush()
        proc.stdin.close()
    except (BrokenPipeError, ValueError):
        pass
    try:
        proc.wait(timeout=10)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait()


def vm_hwm_mib(pid):
    # Peak resident set size of a live process, in MiB.
    with open(f"/proc/{pid}/status") as f:
        for line in f:
            if line.startswith("VmHWM:"):
                return int(line.split()[1]) / 1024
    return None


def measure_wasmtime(wasm, req):
    proc = launch(["wasmtime", "run", wasm])
    if proc.stdout.readline().strip() != "READY":
        finish(proc)
        return None, "no READY"
    reply = request(proc, req)
    peak = vm_hwm_mib(proc.pid) if reply.startswith("RESULT") else None
    finish(proc)
    return peak, "" if peak is not None else f"bad reply: {reply}"


def measure_docker(image, req, name):
    proc = launch(["docker", "run", "--rm", "-i", "--name", name, image])
    if proc.stdout.readline().strip() != "READY":
        finish(proc)
        return None, "no READY"
    reply = request(proc, req)
    peak, note = None, ""
    if reply.startswith("RESULT"):
        cid = subprocess.run(
            ["docker", "inspect", "-f", "{{.Id}}", name],
            capture_output=True, text=True,
        ).stdout.strip()
        path = f"/sys/fs/cgroup/system.slice/docker-{cid}.scope/memory.peak"
        try:
            with open(path) as f:
                peak = int(f.read().strip()) / (1024 * 1024)
        except OSError as e:
            note = f"cgroup read failed: {e}"
    else:
        note = f"bad reply: {reply}"
    finish(proc)
    return peak, note


def main():
    p = argparse.ArgumentParser(description="Peak memory measurement pass")
    p.add_argument("--workload", required=True, choices=["primes", "matmul", "memory"])
    p.add_argument("--n", type=int, required=True)
    p.add_argument("--runtime", required=True, choices=["wasmtime", "docker"])
    p.add_argument("--trials", type=int, default=5)
    p.add_argument("--wasm", default="benchmark/target/wasm32-wasip1/release/benchmark.wasm")
    p.add_argument("--image", default="cs452-benchmark:docker")
    p.add_argument("--out", default="results/memory.csv")
    args = p.parse_args()

    req = f"RUN {args.workload} {args.n}"
    if args.runtime == "wasmtime":
        method = "VmHWM of the wasmtime process (peak RSS)"
    else:
        method = "cgroup v2 memory.peak of the container"

    rows = []
    failed = 0
    for trial in range(1, args.trials + 1):
        if args.runtime == "wasmtime":
            peak, note = measure_wasmtime(args.wasm, req)
        else:
            name = f"cs452mem-{os.getpid()}-{trial}-{int(time.time())}"
            peak, note = measure_docker(args.image, req, name)
        if peak is None:
            failed += 1
        rows.append({
            "runtime": args.runtime, "workload": args.workload,
            "workload_n": args.n, "trial": trial,
            "peak_memory_mib": "" if peak is None else f"{peak:.2f}",
            "method": method, "notes": note,
        })

    out_dir = os.path.dirname(args.out)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
    new_file = not os.path.exists(args.out)
    with open(args.out, "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if new_file:
            w.writeheader()
        w.writerows(rows)

    vals = sorted(float(r["peak_memory_mib"]) for r in rows if r["peak_memory_mib"])
    print(f"{args.runtime} {req}")
    if vals:
        print(f"  peak_memory_mib median={vals[len(vals) // 2]:.2f} min={vals[0]:.2f} max={vals[-1]:.2f} n={len(vals)}")
    print(f"  failed={failed}  rows appended to {args.out}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())