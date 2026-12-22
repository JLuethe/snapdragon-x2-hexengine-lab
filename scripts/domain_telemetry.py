"""Aggregate verified domain batches. Wall time includes setup and model loading."""
from pathlib import Path
import csv
import sys

from domain_report import load
from supervised_report import counters
from shutdown import classify


def report(root):
    for backend, suffix in [('cpu','-cpu'), ('dsp','')]:
        cases = root/f'answers{suffix}-domain'
        rows = load(cases)
        for i in range(10):
            folder = root/f'{backend}-{i}'
            if backend == 'dsp':
                if classify((cases/str(i)/'journal').read_text()) != 'no_error_seen':
                    raise ValueError('shutdown failure')
            correct = sum(hit for _,hit in rows[10*i:10*i+10])
            if (folder/'out').read_text().split() != [str(i), str(correct)]:
                raise ValueError('score mismatch')
            yield backend, i, correct, *counters(folder)


if __name__ == '__main__':
    out = csv.writer(sys.stdout, lineterminator='\n')
    out.writerow('backend group correct start_c peak_c peak_bytes available_kib psi'.split())
    out.writerows(report(Path(sys.argv[1])))
