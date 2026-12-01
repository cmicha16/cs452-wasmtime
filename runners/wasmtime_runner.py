import argparse
import csv
import os
import shlex
import statistics
import subprocess
import sys
import time

FIELDS = [
    "runtime", "mode", "run_id", "trial", "workload", "workload_n",
    "startup_ms", "latency_ms", "cold_total_ms", "peak_memory_mib",
    "checksum", "success", "exit_code", "notes",
]


def build_command(args):
    if args.command:
        return shlex.split(args.command)
    cmd = ["wasmtime", "run"]
    if args.cache == "off":
        cmd += ["-C", "cache=n"]
    cmd.append(args.wasm)
    return cmd


def launch(cmd):
    return subprocess.Popen(
        cmd,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        text=True,
        bufsize=1,
    )


def send_request(proc, line):
    # Writes one request line and returns the first reply line.
    proc.stdin.write(line + "\n")
    proc.stdin.flush()
    return proc.stdout.readline().strip()


def stop(proc):
    try:
        proc.stdin.write("QUIT\n")
        proc.stdin.flush()
    except (BrokenPipeError, ValueError):
        pass
    try:
        proc.stdin.close()
    except (BrokenPipeError, ValueError):
        pass
    try:
        return proc.wait(timeout=10)
    except subprocess.TimeoutExpired:
        proc.kill()
        return proc.wait()


def parse_result(reply):
    if reply.startswith("RESULT "):
        return reply.split(" ", 1)[1], True
    return reply, False


def cold_trial(cmd, request):
    t0 = time.perf_counter_ns()
    proc = launch(cmd)
    ready = proc.stdout.readline().strip()
    t_ready = time.perf_counter_ns()
    reply = ""
    if ready == "READY":
        reply = send_request(proc, request)
    t_done = time.perf_counter_ns()
    exit_code = stop(proc)
    checksum, ok = parse_result(reply)
    ok = ok and ready == "READY" and exit_code == 0
    return {
        "startup_ms": (t_ready - t0) / 1e6,
        "cold_total_ms": (t_done - t0) / 1e6,
        "checksum": checksum,
        "success": ok,
        "exit_code": exit_code,
    }


def warm_session(cmd, request, warmup, requests):
    proc = launch(cmd)
    ready = proc.stdout.readline().strip()
    rows = []
    if ready != "READY":
        stop(proc)
        return rows
    for _ in range(warmup):
        send_request(proc, request)
    for _ in range(requests):
        t0 = time.perf_counter_ns()
        reply = send_request(proc, request)
        t1 = time.perf_counter_ns()
        checksum, ok = parse_result(reply)
        rows.append({
            "latency_ms": (t1 - t0) / 1e6,
            "checksum": checksum,
            "success": ok,
        })
    exit_code = stop(proc)
    for r in rows:
        r["exit_code"] = exit_code
    return rows


def main():
    p = argparse.ArgumentParser(description="Wasmtime benchmark runner")
    p.add_argument("--workload", required=True, choices=["primes", "matmul", "memory"])
    p.add_argument("--n", type=int, required=True)
    p.add_argument("--wasm", default="benchmark/target/wasm32-wasip1/release/benchmark.wasm")
    p.add_argument("--cache", choices=["on", "off"], default="off")
    p.add_argument("--cold-trials", type=int, default=10)
    p.add_argument("--warmup", type=int, default=5)
    p.add_argument("--warm-requests", type=int, default=20)
    p.add_argument("--out", default="results/wasmtime.csv")
    p.add_argument("--runtime", default="wasmtime")
    p.add_argument("--command", help="override the launch command (for testing)")
    args = p.parse_args()

    cmd = build_command(args)
    request = f"RUN {args.workload} {args.n}"
    run_id = time.strftime("%Y%m%d-%H%M%S")
    notes = f"cache={args.cache}" if args.runtime == "wasmtime" else "cache=n/a"

    rows = []
    for trial in range(1, args.cold_trials + 1):
        r = cold_trial(cmd, request)
        rows.append({"mode": "cold", "trial": trial, "latency_ms": "", **r})
    for trial, r in enumerate(warm_session(cmd, request, args.warmup, args.warm_requests), 1):
        rows.append({"mode": "warm", "trial": trial, "startup_ms": "", "cold_total_ms": "", **r})

    out_dir = os.path.dirname(args.out)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
    new_file = not os.path.exists(args.out)
    with open(args.out, "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if new_file:
            w.writeheader()
        for r in rows:
            w.writerow({
                "runtime": args.runtime,
                "run_id": run_id,
                "workload": args.workload,
                "workload_n": args.n,
                "peak_memory_mib": "",
                "notes": notes,
                **r,
            })

    cold = [r["cold_total_ms"] for r in rows if r["mode"] == "cold" and r["success"]]
    warm = [r["latency_ms"] for r in rows if r["mode"] == "warm" and r["success"]]
    failed = sum(1 for r in rows if not r["success"])
    print(f"{request} cache={args.cache}")
    if cold:
        print(f"  cold_total_ms median={statistics.median(cold):.2f} n={len(cold)}")
    if warm:
        print(f"  warm latency_ms median={statistics.median(warm):.3f} n={len(warm)}")
    print(f"  failed={failed}  rows appended to {args.out}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
