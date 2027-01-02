"""Manifest and artifact checks shared by all participant commands."""
from pathlib import Path
from common import PROTOCOL_HASH, TASKS, fingerprint, read, sha, text, require, ident

PUBLIC='6b8be8d7d67cb7f1f8828f4a10868cb4a1292b6a981c5cbb658bd0c78c5712db'


def digest_tree(folder):
    """Hash the full tree on import, on retest and again before use."""
    root=Path(folder).absolute()
    require(root.resolve()==root and root.is_dir(),'请提供独立的制品目录。')
    items={}
    for p in sorted(root.rglob('*')):
        require(not p.is_symlink() and (p.is_file() or p.is_dir()),'不允许软链接、设备文件或管道。')
        if p.is_file():
            require(p.stat().st_nlink==1,'请先将硬链接展开为普通文件。')
            items[str(p.relative_to(root))]=sha(p)
    return fingerprint(items)


def inspect(folder):
    folder=Path(folder)
    digest=digest_tree(folder)
    m=read(folder/'manifest.json')
    required={'schema','submission_id','version','kind','policy','protocol_sha256','horizon','tasks'}
    require(set(m)==required and m['schema']=='activelab.challenge.package/1' and
            m['kind'] in ('internal-adapter','regression','example') and m['protocol_sha256']==PROTOCOL_HASH
            and m['tasks']==list(TASKS) and type(m['horizon']) is int and 1<=m['horizon']<=50,
            '提交包格式、题目顺序、协议或动作步数无效。')
    ident(m['submission_id'])
    ident(m['version'])
    text(m['policy'],'模型名称',90)
    require((folder/'weights').is_dir() and any(p.is_file() for p in (folder/'weights').rglob('*')),
            '未提供权重。')
    if m['kind']=='regression':
        require(sha(folder/'protocol.json')==PROTOCOL_HASH and m['horizon']==50,'参考包不匹配。')
    else:
        require((folder/'runtime').is_dir() and any(p.is_file() for p in (folder/'runtime').rglob('*'))
                and (folder/'policy.py').is_file(),'缺少推理环境或 policy.py。')
        require({p.name for p in folder.iterdir()}=={'weights','runtime','policy.py','manifest.json'},'制品含未声明的顶层文件。')
    return m,digest
