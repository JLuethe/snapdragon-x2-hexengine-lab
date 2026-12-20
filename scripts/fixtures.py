"""Create deterministic token fixtures with the pinned HexEngine tokenizer."""
import argparse
import sys
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("checkout", type=Path)
parser.add_argument("model", type=Path)
parser.add_argument("directory", type=Path)
args = parser.parse_args()
sys.path.insert(0, str(args.checkout.resolve() / "tools"))
from gguf_to_tokenizer import EdgeTokenizer

out = args.directory
out.mkdir(parents=True,exist_ok=True)
tok = EdgeTokenizer(args.model.resolve(), cache=out/'tokenizer')
text = ''.join(f"Record {i}. The train carried {i%17+3} passengers from Seattle to Portland. "
               f"It left at {i%24:02d}:{i%60:02d} and made {i%4} stops.\n" for i in range(96))
ids = tok.encode(text)
for n in (2,64,512,2048):
    if len(ids)<n:
        raise ValueError('short document')
    (out/f'{n}.ids').write_text(' '.join(map(str,ids[:n]))+'\n')
