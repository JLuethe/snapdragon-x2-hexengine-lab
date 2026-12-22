"""Extend the pinned dump-only natural probe to one selected query per session."""
from pathlib import Path
import sys

root = Path(sys.argv[1])
vm = root/'dsp/hex2_vm.c'
s = vm.read_text()
for old, new in [
    ('dump && pc == 0 && (step->flags & HEX2_LAB_MATCH)',
     'dump && pc == (step->dump_pc / 11U) * 11U && (step->flags & HEX2_LAB_MATCH)'),
    ('step->dump_pc > 1U', 'step->dump_pc > 298U || step->dump_pc % 11U > 1U'),
]:
    if s.count(old) != 2:
        raise ValueError(old)
    s = s.replace(old, new)
vm.write_text(s)

host = root/'host/hex2_main.c'
s = host.read_text()
anchor = 'if(n_prompt!=64 || prompt[0]==prompt[1] || strcmp(dump_env,"0,1,0,1,0,1")) goto trace_end;'
if s.count(anchor) != 1:
    raise ValueError('unknown trace interface')
host.write_text(s.replace(anchor, '''if(n_prompt!=64 || prompt[0]==prompt[1] || ih->n_instructions!=310) goto trace_end;
        unsigned lab_pc;
        if (sscanf(dump_env, "%3u", &lab_pc)!=1 || lab_pc>297 || lab_pc%11) goto trace_end;
        char expected[32];
        snprintf(expected,sizeof expected,"%u,%u,%u,%u,%u,%u",
                 lab_pc,lab_pc+1,lab_pc,lab_pc+1,lab_pc,lab_pc+1);
        if (strcmp(expected,dump_env) || prog[lab_pc].op!=HEX2_OP_RMSNORM ||
            prog[lab_pc+1].op!=HEX2_OP_MATMUL || prog[lab_pc+1].n!=1536) goto trace_end;'''))
