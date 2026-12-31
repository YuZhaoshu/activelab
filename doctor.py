"""Check prerequisites without loading the policy, interpreter or weights."""
import argparse
import ctypes
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys


def check(folder, gpu):
    ok=True
    def item(label,valid,detail):
        nonlocal ok
        print('OK  ' if valid else 'FAIL',label,detail)
        ok &= bool(valid)
    item('Host',sys.platform=='linux' and platform.machine()=='x86_64',platform.platform())
    item('Python',sys.version_info>=(3,10),sys.version.split()[0])
    for name in ('numpy','PIL'):
        try:
            item(name,True,__import__(name).__version__)
        except (ImportError,OSError) as exc:
            item(name,False,str(exc))
    if sys.platform=='linux' and platform.machine()=='x86_64':
        try:
            ctypes.CDLL('libseccomp.so.2')
            item('libseccomp',True,'so.2')
        except OSError as exc:
            item('libseccomp',False,str(exc))
        abi=ctypes.CDLL(None).syscall(444,0,0,1)
        item('Landlock ABI',abi>=3,abi)
    if gpu!='cpu':
        if not re.fullmatch('GPU-[a-fA-F0-9-]{36}',gpu):
            item('GPU',False,'Specify full UUID.')
        else:
            try:
                values=subprocess.check_output(['nvidia-smi','-i',gpu,
                    '--query-gpu=uuid,name,driver_version,memory.free,utilization.gpu',
                    '--format=csv,noheader'],timeout=15,text=True).strip()
                item('GPU',values.startswith(gpu+','),values)
            except (OSError,subprocess.SubprocessError) as exc:
                item('GPU',False,str(exc))
    if folder:
        item('Package',all((folder/n).exists() for n in ('weights','runtime','policy.py','manifest.json')),folder)
        if (folder/'runtime/python').exists():
            from participant.runtime import configure
            try:
                cmd=configure(folder,dict(HOME='.',CUDA_VISIBLE_DEVICES='' if gpu=='cpu' else gpu,PATH=''))
                item('Python prefix',True,cmd[0])
            except Exception as exc:
                item('Python prefix',False,str(exc))
        else:
            print('INFO No standalone Python prefix. Suitable only for host-side debugging or examples.')
    print('INFO Available disk (GiB)',shutil.disk_usage('.').free//2**30)
    return int(not ok)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--model',type=Path)
    p.add_argument('--gpu',default='cpu')
    a=p.parse_args()
    sys.exit(check(a.model,a.gpu))
