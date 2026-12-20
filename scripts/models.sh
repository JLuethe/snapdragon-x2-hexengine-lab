#!/usr/bin/env bash
set -euo pipefail
mkdir -p local/models
cd local/models
fetch_model() {
    local url=https://huggingface.co/Qwen/$1/resolve/$2/$3
    if [[ ! -e $3 ]]; then
        curl --fail --silent --show-error --location --continue-at - --output "$3.part" "$url"
        echo "$4  $3.part" | sha256sum --check
        mv --no-clobber "$3.part" "$3"
    fi
    echo "$4  $3" | sha256sum --check
}
fetch_model Qwen2.5-1.5B-Instruct-GGUF 91cad51170dc346986eccefdc2dd33a9da36ead9 qwen2.5-1.5b-instruct-q4_k_m.gguf 6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e
fetch_model Qwen3-8B-GGUF 7c41481f57cb95916b40956ab2f0b139b296d974 Qwen3-8B-Q4_K_M.gguf d98cdcbd03e17ce47681435b5150e34c1417f50b5c0019dd560e4882c5745785
