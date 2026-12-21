# Reproduction and contribution plan

See the [ranked engineering checklist and measurements](RANKED.md) for the latest cross-project work.
See [scaling and numerical validation](EXECUTION.md) for the follow-up experiments.

## 1. Establish the baseline

Use [HexEngine revision 9ce915e](https://github.com/abdelkareemkobo/hexengine/tree/9ce915e13ab374f32b5641eaa917db656f88ef1c). Record the compiler, SDK, DSP firmware, llama.cpp revision, build flags, kernel, power profile, CPU affinity and starting temperature. Check that the DSP executes work and report any fallback or initialization failure.

Start with Llama 3.2 1B Q4_0. Follow with Qwen2.5 1.5B and Qwen3 8B Q4_K_M. Identify the exact GGUF by SHA-256. If upstream input files or token IDs cannot be matched, label the run a local comparison.

- Use a 4096-token context, Q8_0 KV, CPU fraction 0.20 and sketch output head for the initial HexEngine run. Record deviations for each backend.
- Compare against llama.cpp CPU with 12 threads and a separate llama.cpp Hexagon run. Record placement, attention backend and precision.
- Measure 512-token prefill and 64-token generation separately. Record cold startup, warm up once, then alternate backend order for at least three measured rounds. Keep individual samples, median and range.
- Record peak memory, temperature and power where available. Mark missing counters as unavailable.

## 2. Check accuracy

Use identical input IDs, BOS handling and context positions. Run HexEngine's `HEX2_PF_CHECK` for internal prefill versus decode agreement. Separately compare against llama.cpp on fixed token histories. Record the first top-token mismatch and logit differences where available.

Compare sketch and full INT8 output heads, then test KV precision separately. Measure perplexity on the same corpus chunks and scoring windows. Report greedy response divergence separately from fixed-history errors. Extend context only after checking the model's DSP address-space budget.

## 3. Optimize and contribute

Profile CPU and DSP time, synchronization and memory transfers. Change one parameter at a time and rerun the paired timing and quality checks. Preserve a failing case when a regression appears.

For each upstream candidate, prepare a minimal reproducer, exact revision, expected and observed output, isolated patch and before/after measurements. Check existing upstream issues before proposing a change.

## 4. Extended unattended backlog

Use the [additional work queue](OVERNIGHT-BACKLOG.md) alongside the original overnight plan. Start with the interrupted CPU sweeps and runner checks. If HexEngine is blocked, prioritize Cascade V2. Keep model-specific code and results in the owning projects.

## 5. Cross-project research

See the [100-task project index](PROJECTS.md) for priorities, evidence and stretch goals.

## Expanded engineering checks

See [the 35–100 checklist and results](X2-35-100.md) for the expanded request, with separate numbering from PROJECTS.md.

[Seven follow-up experiments and current decisions](PRIORITIES.md)
