# Isolate the workload from the terminal

On December 20 at 21:53 Pacific, systemd-oomd killed the terminal scope containing 101 processes. The journal recorded sustained memory pressure above 60% in the parent application slice, with a final reading of 83.68%. The terminal scope held 35.7 GiB at selection time. A CPU trace was loading weights and left no exit record. The journal identifies the killed group. It does not attribute every page to the model.

Run a foreground command from its Git checkout with an unused results directory. The four arguments before the command specify the directory, RAM ceiling in GiB, peak additional disk budget in GiB and timeout in seconds.

```sh
bash scripts/isolated-run.sh local/smoke-01 2 1 45 taskset -c 0 python3 -m unittest discover -s scripts -p 'test_*.py'
```

The wrapper creates a transient systemd user service outside the terminal scope. The monitor and payload share its limits. Use absolute executable paths and pass only required nonsecret settings via env. Do not nest another systemd-run inside the service. Keep logs local. The command file records arguments verbatim. Use the same filesystem for results and scratch space.

The wrapper reserves 6 GiB of available RAM beyond the requested ceiling at launch, sets MemoryHigh one GiB below MemoryMax and disables swap for this job only. The guard samples available RAM and the 10-second memory stall average on the host and cgroup hierarchy with each thermal check. It stops below 6 GiB available or at 10% pressure. These are conservative local thresholds. Memory peak is a cgroup charge, which may exclude pages already cached by another group.

Inspect the recorded unit name with systemctl --user status if the client disconnects. Read exit, memory-events, memory-peak, log and out together. A missing exit file is inconclusive until the unit is checked. A failed run never restarts by itself. Guarded execution still requires external power and valid temperature sensors, with a start below 58°C and a 75°C stop.
