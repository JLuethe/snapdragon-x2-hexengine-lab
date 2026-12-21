# FastRPC listener acquisition during teardown

The last persistent session logged error 107 from the session acquisition at listener_android.c line 190 after closing the skeleton. Process exit was zero. Source revision cee3789f sets DEINIT under the domain mutex and then joins the listener before resetting the domain. A successful next2 can reach acquisition in that interval. Missing handle lists can return the same error, so the journal alone cannot prove which condition occurred.

The [narrow candidate](listener-deinit.patch) returns the same acquisition error and separately reports a DEINIT observation under the existing lock. Only the listener turns that combination into a stop. It takes no reference, dispatches no callback and emits a runtime diagnostic. Ordinary callers retain the existing contract. No new persistent state, initialisation or cleanup is needed. Unlike the [earlier trial](listener-stop.patch), it leaves the DSP bad-state path intact. Apply the two alternatives separately.

## Host-only reproduction

From the lab root, set H to this checkout, RPC to the existing FastRPC src/.libs directory, and N to a fresh private directory. These commands create an isolated archive and never install or load its library.

```bash
bash scripts/isolated-run.sh "$N/build" 3 1 150 taskset -c 0,1 env RPC="$RPC" bash scripts/build-deinit.sh "$N/source"
bash scripts/isolated-run.sh "$N/check" 2 1 40 taskset -c 0,1 python3 scripts/test-deinit.py "$N/source" "$RPC/../.."
```

The clean CDSP library linked at 39.9°C peak. The [CPU fixture](../scripts/test-deinit.py) compiled the acquisition, release, wake decision and reference macros from both versions. It mocks next2 and logging, substitutes a two-domain table and uses a simplified bail path. Per version, 2,000 iterations force shutdown first, 2,000 force acquisition first and 2,000 allow either order. Two existing references survived each race. Separate tests checked invalid lookup, another domain, interrupted calls, failed retries and DSP bad state with both listener handle modes.

[Recorded counts](../results/deinit.csv) at 42.0°C peak show 2,762 errors in 2,762 baseline shutdown-first cases and zero in 2,689 candidate shutdown-first cases. Scheduling changes the totals. These counts describe the constructed fixture only. They do not estimate real-world frequency or prove every reverse request may be discarded during close.

Before upstream submission verify the shutdown contract, capture a supervised session with domain-state logging, verify restart and legitimate error reporting through the real logger, and test multiple handles. No DSP run was attempted with this candidate. AI-assisted draft.

## Full listener loop and exit notification

[listener-loop.py](../scripts/listener-loop.py) extracts the complete listener function, reference routines and process-exit check from the same pinned archive. It compiles twice against the original headers, applying the narrow patch for the second build. It uses real nonblocking Linux event descriptors and intercepts syslog and FARF calls before delivery. The domain lookup, state transitions, next2 replies and zero-argument callback are simulated. No DSP or FastRPC library is loaded.

Run from the lab root with a fresh private destination under N.

```bash
bash scripts/isolated-run.sh "$N/loop" 2 1 30 taskset -c 0 uclampset -m 0 -M 380 python3 scripts/listener-loop.py "$RPC/../.."
```

[Observed counts](../results/listener-loop.csv) at 40.9°C peak cover 100 repetitions per handle mode for each of six cases. Both versions delivered exactly one 0xff event per invocation across 1,200 invocations and invalidated the listener handle. Two pre-existing references survived every exit and were released afterwards. A successful callback held a third reference until the next iteration.

- When teardown preceded acquisition or began inside a callback, the baseline logged 400 verification errors with code 107. The candidate reached its explicit stop branch 400 times with zero such errors.
- Both preserved 200 missing-session errors with code 107, 200 active-session DSP bad-state errors and 200 failed-retry errors. Both dispatched 400 callbacks, including 200 that initiated teardown.
- The earlier concurrent test covers acquisition ordering. This deterministic test covers the rest of the loop through cleanup. Neither demonstrates real transport shutdown, delivery to the journal, domain reinitialization or the DSP's expectations for an outstanding reverse call.

## Observation build for supervised diagnosis

The first device check needs to distinguish DEINIT from a missing handle list while preserving the failure. The optional [observation patch](listener-observe.patch) applies **after** the narrow patch and replaces its successful stop branch. Only on acquisition failure, after releasing the mutex, it logs the domain and the reason returned by the locked check. The original verification error still terminates the listener. The extra logging may change timing after the failed check.

Build privately from the lab root using the variables above. This only compiles the library.

```bash
bash scripts/isolated-run.sh "$N/observe-build" 3 1 150 taskset -c 0,1 uclampset -m 0 -M 380 env RPC="$RPC" bash scripts/build-deinit.sh "$N/observe-src" observe
```

The observer compiled at a sampled peak of 37.0°C. The host loop at 42.8°C identified all 400 injected teardown and 200 missing-session cases while retaining every baseline error, callback and event count. The same test checks that the marker precedes the verification failure.

For a future supervised single-domain run, verify the loaded library first. Supply the expected effective domain from the run configuration to `classify(text, expected_domain)` in [shutdown.py](../scripts/shutdown.py) with the complete process journal. The observer requires a single matching marker followed by the listener's 107 between the last skeleton close and listener exit. Treat both `listener_107_deinit` and `listener_107_missing` as failures. Neither authorizes a retry. Missing markers in old logs cannot establish the cause. No installation or hardware run was performed.
