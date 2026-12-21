"""Identify source interfaces requiring review before rebuilding the local experiments."""
import sys
from pathlib import Path

contracts={
    'include/llama.h': {
        'Inkling / Cascade / Qwen4':['llama_batch_ext_init','llama_batch_ext_set_pos','llama_process('],
        'Vulkan handoff':['llama_state_seq_get_data','llama_state_seq_set_data'],
        'suffix drafting':['llama_memory_seq_rm','llama_get_logits_ith']},
    'ggml/include/ggml.h':{'Vulkan precision':['ggml_prec_set_acc','GGML_PREC_F32']},
    'ggml/src/ggml-cpu/ggml-cpu.c':{
        'Inkling routing':['matrix_row_counts','atomic_current_chunk','ggml_compute_forward_mul_mat_id_scale'],
        'SME dispatch':['ggml_compute_forward_mul_mat_tiled(params, dst)','ggml_compute_forward_mul_mat_scale(params, dst)']},
    'ggml/src/ggml-opencl/ggml-opencl.cpp':{
        'OpenCL graph':['ggml_backend_opencl_graph_compute','ggml_opencl_op_rms_norm_fused','sync_with_other_backends']},
    'ggml/src/ggml-opencl/ops/mul_mat.cpp':{
        'OpenCL projection':['kernel_mul_mm_q4_0_f32_l4_lm','kernel_mul_mm_q4_1_f32_l4_lm']}
}

def missing(root):
    for path,checks in contracts.items():
        p=root/path
        source=p.read_text() if p.is_file() else ''
        for case,names in checks.items():
            for name in names:
                if name not in source:
                    yield f'{case} needs review in {path} for {name}'

if __name__=='__main__':
    issues=list(missing(Path(sys.argv[1])))
    for issue in issues:print(issue)
    print(len(issues),'missing source markers. Build and device validation remain separate.')
    sys.exit(bool(issues))
