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

## Supervised observation on December 21

The private observer reproduced **error 107 with DEINIT set** on one Qwen2.5 A/B/A session. The listener reported the state sampled under the domain mutex after next2 returned successfully. The module had closed with zero open handles. The classifier saw exactly one reason marker and one verification failure on effective domain 100000 before listener exit. This distinguishes the DEINIT branch from the missing handle list branch in this run. It does not establish that all prior failures had the same cause or that discarding a pending reverse request is safe.

The clean observer build originally failed before opening the module with 0x80000580. Its compiled shell search path lacked the private CDSP directory embedded in the working library. The ADSP library environment variable alone did not resolve that lookup. The first PID capture also used an inline shell expression that systemd expanded. The journal was recovered by time and program name. For the corrected setup a separate launcher file recorded its PID before exec. In a fresh private working directory a symlink pointed to the existing trusted fastrpc_shell_unsigned_3. The loader resolved the observer via a process-local library path. No system files, firmware or kernel changed.

The supervised diagnostic used the [persistent host](../scripts/persistent-host.py), upstream skeleton, 64 input IDs, CPU fraction zero, INT8 output head and a 4096 context. Only PCs 0 and 1 were captured in both phases for each of three inputs. The isolated guard used cores 0–3, utilization clamp 380, a 5 GiB memory ceiling and 35 second timeout. Preflight 40.7°C, sampled peak 45.9°C, peak service memory 742,936,576 bytes, zero memory high or OOM events. Process exit was zero. All 12 vectors matched the archived run byte for byte. The journal failure stopped further hardware tests.

[Relative journal timestamps](../results/observed-close.csv) use journal reception time on the monotonic clock. These offsets describe event ordering and include logging overhead. They do not measure time spent holding the mutex. To reproduce the offline check, save the per-PID journal from the same boot with journalctl JSON output including MESSAGE and _PID as events.jsonl alongside pid, exit, out and the 12 vectors. Run [observed-close.py](../scripts/observed-close.py) with the observation and reference directories under the guard. Successful analysis means the failure was reproduced.

| Artifact | SHA-256 |
|---|---|
| Host | 46d84db496fe4c357b4ca44869806aecb4b3b3a3433ed15a6790782b80e489e9 |
| Observer | e7c249f834203c64303e391d70dbfc8edc766cac1c9100ee8fc446a5e508f526 |
| DSP skeleton | 52df89152c78fab50d0902fa7853c9057cbb71a4169df3091a3c0cc166c8a0ad |

A quiet journal alone cannot prove that the correction branch executed. The following supervised test records an explicit marker.

## Supervised correction test on December 21

One guarded session reached the corrected branch and shut down cleanly. The [marked build](../scripts/build-deinit.sh) applies the candidate patch and changes its existing stop message from RUNTIME_HIGH to ALWAYS for this test. The observer and candidate used the same host and DSP skeleton hashes shown above. The private marked libcdsprpc SHA-256 was 773176306d065cf07400b9762a0d38a07ea3e935560d0c51b18961efaf647e5d. No system library was replaced.

| Check | Observer | Marked candidate |
|---|---|---|
| Last module closed with zero handles | Yes | Yes |
| Listener saw DEINIT | Yes | Yes |
| Error 107 | Present | Absent |
| Listener, device and domain closed in order | Yes | Yes |
| Process exit | 0 | 0 |
| Vectors identical to prior reference | 12/12 | 12/12 |

The [journal offsets](../results/corrected-close.csv) put the explicit stop message 146 µs after module close, followed by listener exit at 175 µs. These are journal timestamps. The measurement does not establish shutdown speed. The same Qwen2.5 inputs, diagnostic settings and resource limits applied. The guard sampled 102 sensors, starting and peaking at 49.8°C. Service memory peaked at 736,088,064 bytes without memory high, maximum or OOM events.

For a fresh private build append the argument `marked` after the output directory in the build-deinit.sh invocation above. The following checks work offline on the saved evidence, with C and O pointing to the marked and observation case directories respectively. Each needs its own PID-filtered events.jsonl as described above. Run each under the isolated guard.

```bash
python3 scripts/observed-close.py --marked "$C" "$O"
python3 scripts/check-marked-close.py "$C" "$O"
```

Five negative checks rejected a missing, duplicate or wrong-domain marker, an injected error 107 and a one-bit vector change. One successful shutdown does not establish reliability across restarts or multiple handles. Check those cases and the reverse-call contract before proposing adoption.

## Repeated supervised shutdown tests

The [ten-session series](../results/repeated-close.csv) stopped after session two on December 21. Both processes exited zero, used identical host, marked library and skeleton hashes, and produced all 12 vectors byte-identical to the observer in each session. Neither journal contained the DEINIT stop marker. Only the earlier single candidate test positively demonstrated the corrected branch.

| Session | Shutdown | Matching vectors | Sampled peak |
|---|---|---:|---:|
| 1 | Clean, no marker | 12/12 | 47.5°C |
| 2 | DSP bad state 0x8000040d | 12/12 | 50.5°C |

The second journal reported zero handles at module close, the bad-state error at +257 µs, listener exit at +383 µs and library deinitialization at +3,178 µs. These are monotonic journal reception offsets. No memory pressure events were recorded by either service. The remaining eight sessions were skipped. No retry.

At cee3789f, the listener logs this failure at the bail path only when is_process_exiting returns false, which requires observing INIT under the domain lock. The next2 calls can report DSP_AEE_EOFFSET + AEE_EBADSTATE before acquiring the next session reference. In domain_deinit, the host invokes adsp_current_process1_exit or adsp_current_process_exit before setting DEINIT. A response during that interval is plausible. The saved journal cannot identify when the exit request began or which next2 call returned the error. The [older archive](../results/shutdown.json) also contains this error. Keep it visible. Instrument request entry, return, state transition and both listener return sites before considering a separate fix.

For offline verification under the guard, run `python3 scripts/repeat-close.py CASE OBSERVER` with the same artifacts as the first marked case plus journal, log and memory-events and memory-peak files from the isolated runner. The verifier distinguishes a clean session without a marker from a confirmed stop. The default rejected session two. The explicit offline option `--audit-badstate` exports its measurements and exits with status 2. A failed shutdown remains a stop condition.

## Last-handle exit candidate

**December 21 supervised result.** All [ten new processes](../results/last-close.csv) completed initialization, the Qwen2.5 A/B/A checks and ordered shutdown. All 120 captured vectors matched the observer byte for byte. Five sessions took the DEINIT reference check. Five returned DSP bad state while closing the final handle and the exit RPC succeeded. In these five the original 0x8000040d status remains in the journal with explicit last-close context. No error 107 or unclassified failure was logged. The DSP still returns bad state in this situation.

The [additional patch](listener-last-close.patch) applies after listener-deinit.patch on cee3789f. It tracks a successful last-handle close under the domain mutex from immediately before the exit RPC until the existing DEINIT transition. No lock spans the RPC. Only a primary next2 bad-state response following a successful callback result can defer reporting. The listener still exits and signals its event descriptor. The closing thread reports the status once it has the exit result. A failed exit is logged as an error with the deferred status. Initialization and other cleanup paths do not opt in. The flags reset on completion and initialization.

These observations support a timing explanation. A DSP fault coinciding with an otherwise successful last close could produce the same status. Successful exit does not establish why the DSP returned bad state. Keep the numeric status visible. Review this distinction and concurrent close ownership with maintainers before deployment. This test did not cover overlapping close calls or session reinitialization inside the same process.

### Evidence and reproduction

* Build as above, passing `last-close` after the private source directory to [build-deinit.sh](../scripts/build-deinit.sh). This also enables the first correction's explicit stop marker. Tested library SHA-256 was `e18fd1153386b065dcbb132fd0b163bbc7b8586c739c9b297a8ada4f1c609610`. Host and skeleton identities matched the observer. The library stayed private.
* Under the isolated guard, run `python3 scripts/listener-loop.py "$RPC/../.." --last-close`. The deterministic host fixture passed 2,200 iterations across both listener modes including 200 confirmed last closes and 200 failed exit calls. It retained errors for active-session bad state, missing sessions, failed retries and cleanup outside last close. The earlier three variants also passed their original assertions.
* For supervised testing use the same settings as the marked candidate in a fresh directory per process. Capture the per-PID journal and verify each run using repeat-close.py against the observer before proceeding. The ten sessions peaked at 52.5°C, maximum service memory 768,671,744 bytes, no service memory events. In the CSV, badstate_us measures the offset of the closing thread's confirmation message from module close. It can follow listener exit. These timestamps do not measure DSP execution.
* A separate [two-handle probe](../scripts/handles.c) linked against this same private library opened two distinct handles without loading a model. Both closes returned zero, remaining handles went from one to zero and only then did the last-close message and teardown occur. Peak 53.2°C. No inference was attempted between closes.
* The [offline audit](../scripts/verify-last-close.py) checked the private case directories, identity records, journals and vectors against the published CSV. The strict single-case checker still rejects an absent marker. Offline verification peaked at 56.3°C. Raw journals, paths and model data remain private.
