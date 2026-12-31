"""Create a new package from a local checkpoint, adapter and standalone prefix."""
import argparse
from pathlib import Path
import os
import shutil
import stat
import tempfile
from common import PROTOCOL_HASH, TASKS, Problem, ident, require, text, write
from participant.runtime import configure


def copy_dir(src, dest):
    def check(folder,names):
        for name in names:
            mode=(Path(folder)/name).lstat().st_mode
            require(stat.S_ISREG(mode) or stat.S_ISDIR(mode),
                    '发现链接或特殊文件。请先准备只含普通文件的干净目录 '+name)
            require(name not in ('.git','.ssh','.aws','.env','.netrc','.pypirc','.npmrc','.huggingface',
                                 'id_rsa','id_ed25519','credentials.json'),
                    '请移除私密文件、开发目录或缓存 '+name)
        return [name for name in names if name in ('__pycache__','.DS_Store') or name.endswith(('.pyc','.pyo'))]
    require(src.is_dir() and not src.is_symlink() and src.resolve() not in dest.parents and any(src.iterdir()),
            '请提供独立的非空源目录，输出不得位于其中。')
    shutil.copytree(src,dest,ignore=check,copy_function=shutil.copy)


def prepare(a):
    dest=a.out.absolute()
    require(dest.resolve()==dest and not os.path.lexists(dest),'提交目录必须是新路径。')
    require(a.policy.is_file() and not a.policy.is_symlink(),'请提供单独的 policy.py。')
    require(not (a.python_prefix/'pyvenv.cfg').exists(),'标准 venv 依赖外部解释器，请使用独立可迁移的 Python 前缀。')
    meta=dict(schema='activelab.challenge.package/1',submission_id=ident(a.id),kind='internal-adapter',
              version=ident(a.version),policy=text(a.name,'模型名称',90),tasks=list(TASKS),
              protocol_sha256=PROTOCOL_HASH,horizon=a.horizon)
    dest.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        root=Path(tmp)/'package'
        (root/'runtime').mkdir(parents=True)
        write(root/'manifest.json',meta)
        shutil.copyfile(a.policy,root/'policy.py')
        copy_dir(a.weights,root/'weights')
        if a.src:
            copy_dir(a.src,root/'runtime/src')
        copy_dir(a.python_prefix,root/'runtime/python')
        configure(root,dict(HOME=tmp,CUDA_VISIBLE_DEVICES='',PATH='/usr/bin:/bin'))
        require(not os.path.lexists(dest),'目标路径已存在。')
        root.rename(dest)
    print('Prepared',dest)


if __name__=='__main__':
    os.umask(0o077)
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('weights','policy','python-prefix','out'):
        p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--src',type=Path)
    p.add_argument('--id',required=True)
    p.add_argument('--name',required=True)
    p.add_argument('--version',default='v1')
    p.add_argument('--horizon',type=int,choices=(15,50),default=15)
    try:
        prepare(p.parse_args())
    except (ValueError,Problem,OSError) as exc:
        p.exit(2,str(exc)+'\n')
