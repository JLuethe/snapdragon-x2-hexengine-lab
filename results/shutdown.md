# FastRPC listener shutdown on X2

[Audit](shutdown.json) of 31 archived single-process HexEngine journals with a successful CDSP session open and guard completion marker. The cohort covers 14 baseline windows, five diagnostic runs and 12 paired 512-token runs. It excludes the later prefix experiments. All 31 show zero remaining handles followed by listener exit, device close, domain deinitialization and library deinitialization. These markers do not establish numerical correctness.

| Journal signature | Sessions | Interpretation |
|---|---:|---|
| 0x8000040d at listener response | 14 | DSP bad state |
| 107 acquiring the listener session | 11 | Session no longer initialized |
| No error observed | 6 | Same final teardown sequence |

In every affected journal the only recorded error falls after last-handle close and before listener exit. The [listener](https://github.com/qualcomm/fastrpc/blob/cee3789f0dad7238908acf3c6fded7d17a71ba6a/src/listener_android.c#L151-L335) bails on DSP bad state. It acquires another reference on line 190 when the response succeeds. The [error definitions](https://github.com/qualcomm/fastrpc/blob/cee3789f0dad7238908acf3c6fded7d17a71ba6a/inc/AEEStdErr.h) distinguish the DSP offset plus 13 from host code 107.

The [session reference function](https://github.com/qualcomm/fastrpc/blob/cee3789f0dad7238908acf3c6fded7d17a71ba6a/src/fastrpc_apps_user.c#L680-L701) returns 107 for DEINIT or a missing handle list. [Domain teardown](https://github.com/qualcomm/fastrpc/blob/cee3789f0dad7238908acf3c6fded7d17a71ba6a/src/fastrpc_apps_user.c#L3480-L3507) requests DSP process exit before setting DEINIT and stopping the listener. An early response can therefore report bad state before the exiting check sees the state transition. A later reference request can encounter DEINIT. This timing explanation fits the evidence. Journals alone cannot establish thread ordering inside the library.

Keep error reporting enabled. For the next instrumented library build record monotonic timestamps around remote exit, the locked state change, listener response, reference acquisition and join. Treat earlier errors, repeated failures, missing cleanup and device loss as separate incidents. No runtime or firmware change was made.

Run `python3 scripts/shutdown.py` against the saved lab tree. The parser reports ambiguous PIDs or incomplete sequences separately. Run `python3 -m unittest discover -s scripts -p test_shutdown.py` for synthetic order checks.
