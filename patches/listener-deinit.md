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
