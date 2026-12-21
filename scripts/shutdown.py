"""Classify saved HexEngine journals without exporting PIDs, paths or handles."""
from collections import Counter
import json
from pathlib import Path
import re

ORDER = ('closed module libhex2_skel.so', 'listener thread exiting',
         'close_device_node: closed dev', 'domain_deinit done', 'fastrpc_apps_user_deinit done')


def classify(text):
    if len(set(re.findall(r'hex2_main\[(\d+)\]', text))) != 1:
        return 'ambiguous_pid'
    lines = text.splitlines()
    positions = []
    for marker in ORDER:
        hits = [i for i, line in enumerate(lines) if marker in line]
        if len(hits) != 1:
            return 'incomplete'
        positions.append(hits[0])
    close, listener = positions[:2]
    if sorted(positions) != positions or 'num of open handles: 0' not in lines[close]:
        return 'unexpected_order'
    errors = [i for i, line in enumerate(lines)
              if re.search(r'\berror\b|device lost|subsystem restart|munmap failed', line, re.I)]
    if not errors:
        return 'no_error_seen'
    if len(errors) == 1 and close < errors[0] < listener and re.search(
            r'listener_android\.c:\d+: Error 0x8000040d: listener response with result 0x0 ',
            lines[errors[0]]):
        return 'listener_badstate_during_close'
    if len(errors) == 1 and close < errors[0] < listener and re.search(
            r'listener_android\.c:\d+::error: 107: .*fastrpc_session_get\(domain\)',
            lines[errors[0]]):
        return 'session_not_initialized_during_close'
    return 'investigate'


def audit():
    for group, pattern in [('windows', 'windows/*/*/device.journal'),
                           ('diagnostic', 'pf-detail/logs/*.log.journal'),
                           ('paired', 'paired/*512*hex*.journal')]:
        counts = Counter()
        for journal in Path('local').glob(pattern):
            path = journal.with_suffix('') if group == 'diagnostic' else journal.with_suffix('.log')
            log = path.read_text(errors='replace')
            if 'CDSP session rc=0x0' not in log or 'Sampled peak' not in log:
                counts['unverified_session'] += 1
                continue
            counts[classify(journal.read_text(errors='replace'))] += 1
        if not counts:
            raise ValueError(group)
        yield group, counts


if __name__ == '__main__':
    print(json.dumps(dict(audit()), indent=2, sort_keys=True))
