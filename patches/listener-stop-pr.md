# Distinguish listener shutdown from failed FastRPC session acquisition

A CDSP process exit can wake next2 with DSP bad state before the session changes to DEINIT. A successful wake can also race reference acquisition during DEINIT. In 31 baseline journals we saw 14 bad-state exits, 11 failed acquisitions and six clean exits after last-handle close.

The [candidate](listener-stop.patch) tracks deliberate shutdown under the domain mutex. Only the listener receives the stopped indication. Ordinary session acquisition still fails during deinitialization. A stopped listener never releases an unacquired reference. Initialization clears the flag.

## Checks against cee3789f

* Build an isolated library with scripts/build-listener.sh inside guard.py. Never replace a system library.
* Run python3 scripts/listener-test.py local/listener-stop within the guard. The fixture compiles the candidate functions, controls the order of transitions and checks ordinary acquisitions, two live references, unrelated domains, invalid domains and unexpected bad state. 10,000 cycles passed. This is deterministic state coverage, without concurrent thread scheduling.
* With the local HexEngine skeleton and CDSP search paths set, bash scripts/handles.sh opened and closed one handle, then two simultaneous handles in three separate processes. Seven successful closes. All four journals reached domain deinitialization with no error lines. Peak 42.8°C. These checks load no weights and perform no inference.

Before submission, review whether an unrelated bad state during the deliberate shutdown window could be masked. Test restart and failure injection on a dedicated fixture. This candidate is local and AI-assisted.
