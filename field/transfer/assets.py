"""Read-only inventory of locally supplied CUA weights and common model-cache locations."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import sys
import zipfile

targets = ['LFM3-1.7B-Q4_K_M.gguf','Qwen3.5-2B-Q4_K_M.gguf','Qwen3.5-4B-Q4_K_M.gguf']
base = Path(sys.argv[1]).resolve()
if not base.is_dir():
    raise SystemExit('Specify the directory of authorized CUA resources.')
roots = {
    'lab':base,'supplied_files':Path('/workspace/library-files'),
    'hf_hub':Path.home()/'.cache/huggingface/hub','llama_cache':Path.home()/'.cache/llama.cpp',
    'ollama':Path.home()/'.ollama/models', 'models':Path('/models'), 'opt_models':Path('/opt/models')
}
out = {}
for tag,root in roots.items():
    if not root.is_dir():
        out[tag] = {'present':False}
        continue
    summary = dict(present=True, exact_names=[], gguf_files=0, archives=0, archive_gguf_members=0,
                   unreadable_zip=0, runner_files=0, other_weight_formats=0, large_files=0)
    for p in root.rglob('*'):
        if p.is_symlink() or not p.is_file():
            continue
        summary['large_files'] += int(p.stat().st_size>100000000)
        summary['runner_files'] += int(p.name in ('llama-server','llama-cli','llama-server.exe'))
        summary['other_weight_formats'] += int(p.suffix.lower() in ('.ggml','.pt','.safetensors','.onnx','.ckpt'))
        if p.name in targets:
            summary['exact_names'].append(p.name)
        if p.suffix.lower()=='.gguf':
            summary['gguf_files']+=1
        elif p.suffix.lower()=='.zip':
            summary['archives']+=1
            try:
                with zipfile.ZipFile(p) as z:
                    summary['archive_gguf_members']+=sum(m.lower().endswith('.gguf') for m in z.namelist())
            except zipfile.BadZipFile:
                summary['unreadable_zip']+=1
    out[tag]=summary
vectors=base/'work9/package/wink-embeddings-sg-100d.json'
v=None
if vectors.is_file():
    with vectors.open('rb') as f:
        v=dict(size=vectors.stat().st_size,sha256=hashlib.file_digest(f,'sha256').hexdigest())
print(json.dumps(dict(targets=targets,workflow='84e7fbdcd49a95acdf789117f190a12dedd79070',roots=out,
                      CUA_PLANNER_configured=bool(os.getenv('CUA_PLANNER')),
                      programs={k:bool(shutil.which(k)) for k in ('llama-server','llama-cli','ollama')},
                      python={k:bool(importlib.util.find_spec(k)) for k in ('llama_cpp','transformers','torch','mlx')},
                      wink_vectors=v),indent=2))
