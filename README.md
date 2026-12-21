# Snapdragon X2 HexEngine Lab

**[X2 engineering report](X2-RUN.md)** · [120-task tracker](X2-120.md)

**[Overnight results](MORNING.md)** · [Evidence by task](RUN-INDEX.md) · [Checklist](OVERNIGHT-BACKLOG.md) · [Paired streaming](results/paired.md)

Can we reproduce [Kobo's HexEngine](https://github.com/abdelkareemkobo/hexengine) results on a second ASUS Zenbook A16 while preserving model quality?

This independent lab studies how the Hexagon v81 NPU and Oryon CPU work together on Snapdragon X2 Elite Extreme under native Linux. We aim to reproduce published measurements, isolate numerical differences, optimize bottlenecks and contribute verified fixes upstream.

**[First local measurements](results/llama1b.md)** — Llama 3.2 1B reached 5,155.5 prompt tokens/s. The full INT8 projection agreed with the CPU winner at 62 of 64 positions. [Progress](PROGRESS.md)

## First experiment

Start with Llama 3.2 1B Q4_0 on the 48 GB A16. Compare HexEngine v0.2 with llama.cpp CPU and Hexagon using the same GGUF and prompt tokens. Measure prompt processing and generation separately.

- [Reproduction and accuracy protocol](PLAN.md)
- [Pinned HexEngine source and build instructions](https://github.com/abdelkareemkobo/hexengine/tree/9ce915e13ab374f32b5641eaa917db656f88ef1c)

To record the inputs for a run, use an existing model and a local HexEngine checkout. The script reads metadata and hashes the model without running inference.

```sh
mkdir -p local
python3 scripts/manifest.py /path/to/model.gguf /path/to/hexengine > local/manifest.json
```

Keep models, SDKs, private prompts and raw machine logs under the ignored `local/` directory. Publish only reviewed measurements and reproduction instructions.

## Related work

The [OpenCL lab](https://github.com/JLuethe/snapdragon-x2-opencl-lab) owns Adreno GPU experiments and cross-backend comparisons. The [GGUF precision lab](https://github.com/JLuethe/gguf-precision-lab) studies quantization. Model-specific launchers and deployment decisions stay in their own repositories.

This lab's original work is [MIT licensed](LICENSE). HexEngine, model weights and vendor tools retain their respective licenses.

## Local build on the A16

Use a separate clone of the pinned HexEngine revision under `local/upstream`. Set HEXAGON_SDK_ROOT to the SDK directory, QEMU_LD_PREFIX to the corresponding x86-64 sysroot on ARM, and FASTRPC_DIR to the prefix containing include/fastrpc and lib/libcdsprpc.so. Set HEXSDK_INC to the SDK incs/stddef directory. The local build uses Make, CMake and Clang.

```sh
python3 scripts/guard.py --seconds 300 --growth-gib 2 -- bash scripts/build.sh local/upstream
python3 scripts/guard.py --seconds 30 --growth-gib 1 -- local/upstream/host/test_sampler
```

The A16 guard checks power, temperature and free space. It supervises a single foreground process group. Detached workers and a hung kernel can escape these controls. For optional Qwen downloads, scripts/models.sh pins two public Qwen revisions and checks the GGUF digests. Reserve 7 GiB beyond the disk floor for this step. Compiled images require additional space.

[Qwen results](results/qwen.md) · [Build reproducibility](results/build.md) · [Numerical controls](results/numerics.json)

For the diagnostic run, create a second checkout at the pinned commit in local/fixed. Apply both files in patches/ to that checkout, build it as above and compile scripts/reference.cpp against the matching llama.cpp CPU-only headers and libraries. Set RPC to the tested FastRPC library directory and ADSP_LIBRARY_PATH to the DSP output. Use a local Python environment at local/py with NumPy, tokenizers and Jinja2. Run `bash scripts/measure.sh MODEL local/new-run CPU_REFERENCE_BINARY`. It stops if a stage fails and requires a fresh run directory. Only the first small smoke and 64-position accuracy tests are included. Review them before timing larger inputs.

The guard's metadata-only mode is reserved for short read-only checks and small reports while a build runs. It pins a separate low-priority process to one core for at most 30 seconds. Benchmarks and builds must use the default exclusive mode.

[Expanded engineering report and checkpoints for tasks 35–100](X2-35-100.md)

[Current results for the seven follow-up experiments](PRIORITIES.md)
