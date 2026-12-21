"""Run one foreground lab command under sampled X2 limits. No automatic retry."""
import argparse
from collections import deque
import json
import fcntl
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import time

GIB = 1024**3
RESERVE = 20 * GIB
LIMIT = 80


def sensors():
    zones = list(Path("/sys/class/thermal").glob("thermal_zone*/type"))
    names = [z.read_text().strip() for z in zones]
    for group in ("cpu-", "gpu-", "nsphmx-", "nsphvx-"):
        if not any(name.startswith(group) for name in names):
            raise RuntimeError(f"missing {group} telemetry")
    return [z.parent / "temp" for z in zones]


class ThermalStop(RuntimeError):
    def __init__(self, peak):
        self.peak = peak
        super().__init__(f"thermal stop at {peak:.1f} C")


def check(paths, output, extra=0):
    values = [int(path.read_text()) for path in paths]
    if not values or min(values) <= 0:
        raise RuntimeError("invalid temperature")
    peak = max(values) / 1000
    if peak >= LIMIT:
        raise ThermalStop(peak)
    free = shutil.disk_usage(output).free
    if free <= RESERVE + extra:
        raise RuntimeError("insufficient space for 20 GiB reserve")
    if not any(Path(f"/sys/class/power_supply/qcom-battmgr-{kind}/online").read_text().strip() == "1"
               for kind in ("usb", "ac")):
        raise RuntimeError("external power unavailable")
    return peak, free


def run(args):
    name = ".x2-metadata.lock" if args.metadata_only else ".x2-lab.lock"
    if args.metadata_only:
        if args.seconds > 30 or args.growth_gib:
            raise ValueError("metadata checks require at most 30 seconds and no large output")
        args.command = ["taskset", "-c", "3", "nice", "-n", "15", *args.command]
    with open(Path.home() / name, "a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        history = deque(maxlen=61) if vars(args).get("memory_history") else None
        try:
            return guarded(args, history)
        finally:
            # Finish process-group cleanup before any diagnostic disk writes.
            if history:
                with (args.output / "pressure.jsonl").open("x") as f:
                    for sample in history:
                        print(json.dumps(sample, allow_nan=False), file=f)


def memory_check(root=Path("/proc"), groups=Path("/sys/fs/cgroup"), history=None):
    """Fail closed on pressure in the service, its ancestors or the host."""
    available = next((int(row.split()[1]) for row in (root / "meminfo").read_text().splitlines()
                      if row.startswith("MemAvailable:")), 0)
    if history is not None:
        sample = {"monotonic_ns": time.monotonic_ns(), "available_kib": available, "psi": {}}
        history.append(sample)
    if available < 6 * 1024**2:
        raise RuntimeError("less than 6 GiB RAM available")
    entry = (root / "self/cgroup").read_text().strip()
    if not entry.startswith("0::/") or ".." in entry.split("/") or entry.startswith("0:://"):
        raise RuntimeError("expected unified cgroup")
    group = groups / entry[4:]
    paths = [root / "pressure/memory"]
    while group != groups:
        paths.append(group / "memory.pressure")
        group = group.parent
    for index, path in enumerate(paths):
        raw = path.read_text()
        if history is not None:
            scope = "host" if not index else "service" if index == 1 else f"parent_{index-1}"
            sample["psi"][scope] = raw.strip()
        fields = (raw.splitlines() or [""])[0].split()
        if len(fields) < 2 or fields[0] != "some" or not fields[1].startswith("avg10="):
            raise RuntimeError("missing memory pressure telemetry")
        pressure = float(fields[1].split("=")[1])
        if not 0 <= pressure < 10:
            raise RuntimeError(f"memory pressure stop at {pressure}% in {path}")


def guarded(args, history=None):
    stop_c = vars(args).get("stop_c", LIMIT)
    if not 0 < stop_c <= LIMIT:
        raise ValueError("stop temperature must be positive and at most 80 C")
    paths = sensors()
    peak, free = check(paths, args.output, args.growth_gib * GIB)
    print(f"Preflight {len(paths)} sensors, {peak:.1f} C, {free/GIB:.1f} GiB free", file=sys.stderr)
    if peak >= stop_c:
        raise ThermalStop(peak)
    if peak >= 58:
        raise RuntimeError("wait for cooling below 58 C before starting")
    monitor_memory = vars(args).get("monitor_memory", False)
    if monitor_memory:
        memory_check(history=history)
    start = time.monotonic()
    deadline = start + args.seconds
    proc = subprocess.Popen(args.command, start_new_session=True)
    try:
        while True:
            tick = time.monotonic()
            try:
                current, _ = check(paths, args.output)
            except ThermalStop as error:
                peak = max(peak, error.peak)
                raise
            peak = max(peak, current)
            if current >= stop_c:
                raise ThermalStop(current)
            if monitor_memory:
                memory_check(history=history)
            if time.monotonic() >= deadline:
                raise RuntimeError("timeout")
            if proc.poll() is not None:
                return proc.returncode
            time.sleep(max(0, tick + 0.2 - time.monotonic()))
    finally:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        proc.wait(timeout=2)
        print(f"Sampled peak {peak:.1f} C, elapsed {time.monotonic()-start:.2f} s", file=sys.stderr)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--monitor-memory", action="store_true",
                        help="require 6 GiB available RAM and memory PSI avg10 below 10 percent")
    parser.add_argument("--memory-history", action="store_true",
                        help="retain up to 61 memory samples locally after cleanup")
    parser.add_argument("--metadata-only", action="store_true",
                        help="short, low-priority inspection on one core, never for benchmarks")
    parser.add_argument("--stop-c", type=int, default=LIMIT,
                        help="earlier thermal cutoff in Celsius, cannot exceed 80")
    parser.add_argument("--output", type=Path, default=Path.cwd(), help="existing output filesystem path")
    parser.add_argument("--growth-gib", type=int, required=True, help="peak extra disk use including temporary files")
    parser.add_argument("--seconds", type=int, required=True)
    parser.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    if args.memory_history and not args.monitor_memory:
        parser.error("--memory-history requires --monitor-memory")
    if args.command[:1] == ["--"]:
        args.command = args.command[1:]
    if args.seconds <= 0 or args.growth_gib < 0 or not args.command:
        parser.error("provide positive timeout, nonnegative growth and a foreground command")
    def stop(signum, frame):
        raise SystemExit(128 + signum)
    for sig in (signal.SIGTERM, signal.SIGHUP):
        signal.signal(sig, stop)
    try:
        sys.exit(run(args))
    except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired) as error:
        sys.exit(f"Stopped. {error}")
