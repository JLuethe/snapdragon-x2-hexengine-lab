"""Record immutable job identity and atomically publish successful samples."""
import hashlib
import json
import os
from pathlib import Path
import tempfile


def identify(model_sha256, binary, affinity, settings):
    with open(binary, 'rb') as f:
        digest = hashlib.file_digest(f,'sha256').hexdigest()
    identity = dict(model=model_sha256, binary=digest, affinity=sorted(affinity), settings=settings)
    return hashlib.sha256(json.dumps(identity,sort_keys=True,allow_nan=False).encode()).hexdigest()


def save(path, key, result):
    path = Path(path)
    with tempfile.NamedTemporaryFile(mode='w',dir=path.parent,delete=False) as f:
        tmp = Path(f.name)
        try:
            json.dump(dict(key=key,result=result),f,allow_nan=False)
            f.flush()
            os.fsync(f.fileno())
        except BaseException:
            tmp.unlink(missing_ok=True)
            raise
    os.replace(tmp,path)
    fd = os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def resume(path, key):
    if not Path(path).exists():
        return None
    record=json.loads(Path(path).read_text())
    if record['key'] != key:
        raise ValueError("checkpoint identity changed")
    return record['result']
