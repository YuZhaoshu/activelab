"""Choose a reviewed relocatable Python prefix without using pip or shell activation."""
from pathlib import Path
import os
import re
import sys
from common import require

def configure(package, env):
    runtime = Path(package) / 'runtime'
    prefix = runtime / 'python'
    env.update(HF_HOME=str(Path(env['HOME'])/'hf'), LANG='C.UTF-8',
               TOKENIZERS_PARALLELISM='false', NUMEXPR_NUM_THREADS='1',
               JAX_PLATFORMS='cuda' if env['CUDA_VISIBLE_DEVICES'] else 'cpu',
               JAX_ENABLE_COMPILATION_CACHE='false', CUDA_CACHE_DISABLE='1')
    if not prefix.exists():
        return [sys.executable, '-I', '-B', '-u']
    options = [p for p in (prefix/'bin').glob('python3.*')
               if re.fullmatch(r'python3\.1[0123]',p.name)]
    require(len(options)==1, '请提供一份完整的可迁移 CPython 3.10–3.13 目录。')
    python = options[0]
    site = prefix/'lib'/python.name/'site-packages'
    require(os.access(python,os.X_OK) and site.is_dir() and (site.parent/'os.py').is_file(),
            '包内解释器不可执行，或缺少标准库、site-packages。')
    nvcc = site/'nvidia/cuda_nvcc'
    if env['CUDA_VISIBLE_DEVICES'] and nvcc.exists():
        require(os.access(nvcc/'bin/ptxas',os.X_OK), 'ptxas 缺失或不可执行。')
        env['PATH'] = str(nvcc/'bin')+':'+env['PATH']
        env['XLA_FLAGS'] = '--xla_gpu_cuda_data_dir='+str(nvcc)
    return [str(python), '-I', '-S', '-B', '-u']
