"""Validate and export the 64 MiB mapping probe or the bounded replay control."""
import csv
from pathlib import Path
import sys
from resident_report import summarize
from supervised_report import counters


def mappings(root):
    yield 'hugetlb allocation stage hg eligible anon_huge_kib peak_c'.split()
    for mode in ('default','0','1'):
        for kind in ('mmap','posix','repack'):
            folder = root/f'thp-{mode}-{kind}'
            _,peak,*_ = counters(folder)
            with (folder/'out').open() as f:
                rows = list(csv.reader(f))
            for stage,row in zip(('before','after'),rows,strict=True):
                if row[:2] != [kind,stage]:
                    raise ValueError('incorrect allocation or stage')
                hg,eligible,kib = map(int,row[2:])
                if hg not in (0,1) or eligible not in (0,1) or kib < 0:
                    raise ValueError('invalid smaps data')
                yield mode,kind,stage,hg,eligible,kib,peak


def control(root, modes=('default','arena','glibc0')):
    yield 'case peak_c peak_bytes source_ms pack_ms service_us compactions thp_alloc digest_match'.split()
    expected = None
    for mode in modes:
        folder = root/f'resident-3of8-{mode}'
        if mode == 'hybrid' and not (folder/'command').read_text().strip().endswith(' 3of8 hybrid'):
            raise ValueError('missing hybrid control')
        if mode == 'glibc0' and 'GLIBC_TUNABLES=glibc.malloc.hugetlb=0' not in (folder/'command').read_text():
            raise ValueError('missing allocator control')
        values,_,hashes = summarize(folder,True)
        if expected is None:
            expected = hashes
        if hashes != expected:
            raise ValueError('different packed weights')
        yield mode,values[1],values[2],*values[7:11],values[-1],1


if __name__ == '__main__':
    fn = {'mappings':mappings, 'control':control,
          'hybrid':lambda root: control(root, ('default','hybrid','arena'))}[sys.argv[1]]
    csv.writer(sys.stdout,lineterminator='\n').writerows(fn(Path(sys.argv[2])))
