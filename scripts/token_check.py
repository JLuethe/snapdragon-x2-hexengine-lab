"""Token-ID fixtures for pinned GGUFs. Re-run and compare the resulting JSON."""
from itertools import zip_longest
import json
from pathlib import Path
import sys

sys.path.insert(0, "local/upstream/tools")
from gguf_to_tokenizer import EdgeTokenizer


def first(a,b):
    return next((i for i,pair in enumerate(zip_longest(a,b)) if pair[0]!=pair[1]),None)


def test(model):
    tok = EdgeTokenizer(model, cache=Path("local/token-check"))
    cases = {}
    for text in ("  leading", "\tcolumn", "line\n\n\n", "🌲", "e\u0301", "é"):
        ids = tok.encode(text,add_bos=False)
        with_bos = tok.encode(text,add_bos=True)
        assert tok.decode(ids,skip_special_tokens=False)==text
        if tok.bos_id is not None:
            assert with_bos==[tok.bos_id]+ids
        chat=tok.apply_chat_template([dict(role='user',content=text)])
        rendered=tok.encode(chat,add_bos=False)
        automatic=tok.encode(chat,add_bos=True)
        assert tok.bos_id is None or automatic[:2]!=[tok.bos_id]*2
        cases[text]=dict(raw=ids, with_bos=with_bos,
                         first_different_byte=first(text.encode(),chat.encode()),
                         first_different_id=first(ids,rendered),
                         chat_tokens=len(rendered),chat_has_bos=rendered[0]==tok.bos_id)
    return cases


print(json.dumps({p.name:test(p) for p in sorted(Path("local/models").glob("*.gguf"))},
                 indent=2,ensure_ascii=False))
