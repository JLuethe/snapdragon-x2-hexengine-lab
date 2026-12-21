# FastRPC listener timing on X2

The experiment confirms a race between the listener and the domain teardown state change in the instrumented runtime. It explains both observed log messages. The traces do not establish that every occurrence of either code is harmless.

[Instrumentation](../scripts/trace-rpc.py) copies the configured cee3789f FastRPC source and build locally. It checks that the two instrumented sources are pristine. The in-memory trace starts at the remote exit request. A timestamp immediately after assigning DEINIT is taken inside the state mutex. The listener records next2 return, reference acquisition and its exiting check. The controller prints records after listener teardown. Times use CLOCK_MONOTONIC. The test runs one CDSP domain per process with no live changes to installed libraries. Instrumentation can affect event frequencies.

The [trace archive](free.json) stores relative nanoseconds for each session, grouped by fixture and prefill mode. Three examples illustrate why a single log message is insufficient.

* **math-hmx** returned DSP bad state at +76.146 µs. The listener saw the domain still active at +94.219 µs. Remote exit returned at +110.105 µs and DEINIT followed at +110.157 µs. The journal contains 0x8000040d.
* **json-hmx** reached DEINIT at +131.980 µs. A successful listener response arrived at +137.189 µs and the reference request encountered DEINIT at +137.345 µs. The journal contains 107.
* **arabic-hmx** received bad state before DEINIT. The exiting check happened after DEINIT, so the journal contains neither error.

The session reference hook sees other teardown callers as well. Count a listener failure only when the journal reports it and the trace places a rejected reference inside the listener's acquisition interval. The listener resets its error variable during event notification. Its final event value does not indicate whether a previous call failed.

Keep logging enabled for live sessions. An upstream fix could distinguish intentional shutdown under the domain mutex before requesting remote exit. It should preserve diagnostics for unexpected disconnects and avoid disabling the exit RPC itself. Test concurrent handles and session reuse before changing behavior.
