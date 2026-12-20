"""Record model and runtime provenance without publishing local paths."""

import argparse
import hashlib
import json
import platform
import subprocess
from datetime import datetime, timezone
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", type=Path)
    parser.add_argument("checkout", type=Path)
    args = parser.parse_args()

    def git(*command):
        return subprocess.check_output(
            ["git", "-C", str(args.checkout), *command], text=True
        ).strip()

    try:
        revision = git("rev-parse", "--verify", "HEAD")
        dirty = bool(git("status", "--porcelain"))
        digest = hashlib.sha256()
        with args.model.open("rb") as model:
            if model.read(4) != b"GGUF":
                parser.error("missing GGUF header")
            model.seek(0)
            for block in iter(lambda: model.read(1024 * 1024), b""):
                digest.update(block)
    except (OSError, subprocess.CalledProcessError) as error:
        parser.error(str(error))

    print(json.dumps({
        "captured_utc": datetime.now(timezone.utc).isoformat(),
        "architecture": platform.machine(),
        "kernel": platform.release(),
        "hexengine_revision": revision,
        "hexengine_dirty": dirty,
        "gguf_sha256": digest.hexdigest(),
    }, indent=2))


if __name__ == "__main__":
    main()
