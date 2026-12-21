# Qwen2.5 1.5B fixed-history accuracy

Eight synthetic documents each supplied 128 prompt tokens for arithmetic, JSON, Arabic, Chinese, SQL, dialogue, Markdown and poetry. For the Q4_K_M model we compared the CPU and two device prefill paths over the full vocabulary at every position. The hybrid runs used one or two initial single-token GEMV steps and HMX for the remaining prompt with the original batch boundaries. Each full GEMV reference repeated byte for byte. The leading hybrid rows matched the corresponding GEMV rows byte for byte.

| Path | Mean KL from CPU | Same top token as CPU out of 1,024 |
|---|---:|---:|
| HMX | 0.041658 | 983 |
| First token GEMV | 0.011441 | 991 |
| First two tokens GEMV | 0.006768 | 989 |
| All GEMV | 0.007193 | 992 |

Two initial GEMV steps reduce mean KL by 83.8% relative to HMX. They also lose two top-token matches relative to a single initial step. The largest HMX error occurs at row zero for seven documents. Arithmetic peaks at row one, where KL goes from 5.118 with HMX to 5.124 with a single initial GEMV and 0.045 with two. The latter corrects the winner there but introduces a new mismatch at row five. On poetry even full GEMV misses 11 CPU winners. A prefix change alone cannot restore parity.

Excluding the first two rows from the baseline analysis gives mean KL of 0.006715 for HMX and 0.006947 for GEMV. This retrospective exclusion differs from recomputing the prefix. Synthetic, sometimes repetitive inputs and fixed histories limit conclusions about generation. Measure independent continuations and speed before adopting any default.

## Reproduction

Use the existing local fixtures and validated control for each host build. Run scripts/windows.sh with q25 and each case from [diverse.py](../scripts/diverse.py). Run scripts/first-gemv.sh with build, control and each case for the one-token variant. Repeat with TWO_GEMV=1 for the two-token variant. Each script uses a fresh directory and refuses to overwrite existing runs. The [two-token patch](../patches/two-gemv.patch) applies to the dual capture host. Use scripts/diverse-report.py and scripts/prefix-report.py to recreate the [baseline](diverse.json) and [prefix](prefix.json) summaries.

Peak recorded inference temperature was 63.2 °C. One post-run comparison was blocked before launch at 58.7 °C. The saved Markdown outputs were verified after cooling to 42.2 °C without rerunning the DSP.
