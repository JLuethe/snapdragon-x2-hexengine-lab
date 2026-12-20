# Snapdragon X2 HexEngine Lab

Can we reproduce [Kobo's HexEngine](https://github.com/abdelkareemkobo/hexengine) results on a second ASUS Zenbook A16 while preserving model quality?

This independent lab studies how the Hexagon v81 NPU and Oryon CPU work together on Snapdragon X2 Elite Extreme under native Linux. We aim to reproduce published measurements, isolate numerical differences, optimize bottlenecks and contribute verified fixes upstream.

**Status — baseline pending.** No independent performance or accuracy results have been recorded yet.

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
