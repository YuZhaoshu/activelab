"""Offline, observation-only M4 package checker. Contains no robot or host dataset."""
import argparse
import os
from pathlib import Path
import re
import sys
import time
from common import (PROTOCOL, PROTOCOL_HASH, TASKS, ROOT, Problem, fingerprint, now, read, sha,
                    uid, text, require, ident, number, write)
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


def run_suite(package,suites,scope,output,*,pin=PUBLIC,gpu='cpu',timeout=10,guard=None):
    from activelab_check import m3_suite
    from activelab_check.guards import validate_actions
    from station.inference import PolicyProcess, ModelError
    m3_suite.PROTOCOL=PROTOCOL
    require(gpu=='cpu' or re.fullmatch(r'GPU-[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}',gpu),
            '请填写 cpu 或单个 GPU UUID。')
    number(timeout,.01,120,'单次推理时限')
    opt,digest=inspect(package)
    dest=Path(output).resolve()
    require(Path(package).resolve() not in dest.parents and Path(suites).resolve() not in dest.parents,
            '结果目录应与模型包、样本目录分开。')
    suite=m3_suite.ChallengeSuite(suites/scope,scope,pin)
    h=opt['horizon']
    config={**(guard or suite.profile),'execution_window':h}
    output.mkdir(mode=0o700,parents=True,exist_ok=False)
    tasks=[]
    elapsed=[]
    controls={}
    failure=None
    try:
        with PolicyProcess(package,output,suites,gpu) as p:
            controls=p.controls
            for key,(clip,_) in suite.records.items():
                task=key[0]
                episode=uid('E')
                row=dict(task=task,workbench_id=clip['workbench_id'],requests=0,valid_actions=0,projections=0,error=None)
                tasks.append(row)
                p.reset(episode,0)
                for i,f in enumerate(clip['schedules']['50']['functional']):
                    obs=suite.observation(key,f,h,(len(tasks)-1)*3+i+1,i,episode)
                    if guard:
                        import numpy as np
                        bounds=np.deg2rad(np.asarray(guard['joint_bounds_mdeg']).reshape(3,6,2)/1000)
                        obs['bounds']=dict(zip(('left','right','head'),bounds.tolist()))
                    start=time.monotonic()
                    row['requests']+=1
                    p.request(obs,timeout)
                    values=p.receive()
                    elapsed.append(round(1000*(time.monotonic()-start),2))
                    check=validate_actions(values,obs['state'],config)
                    row['projections']+=check['projection_count']
                    if check['ok']:
                        row['valid_actions']+=1
                    elif not row['error']:
                        row['error']={**check['errors'][0],'request':i+1}
    except (TimeoutError,ModelError,RuntimeError,ValueError,Problem,BrokenPipeError,OSError,KeyError,TypeError) as exc:
        failure={'code':type(exc).__name__,'message':str(exc)[:300]}
        if tasks and tasks[-1]['error'] is None:
            tasks[-1]['error']=failure
    require(digest_tree(package)==digest,'复测期间模型目录发生变化。')
    ok=failure is None and len(tasks)==16 and sum(r['valid_actions'] for r in tasks)==48
    report=dict(schema='activelab.m4.check/1',run_id=uid('R'),scope=scope,policy=opt['policy'],
                version=opt['version'],submission_id=opt['submission_id'],artifact_sha256=digest,
                protocol_sha256=PROTOCOL_HASH,suite_sha256=pin,guard_sha256=fingerprint(config),
                window=h,source_step=50,error=failure,created_at=now(),tasks=tasks,latency_ms=elapsed,controls=controls,
                verdict='SMOKE_OK' if ok else 'REJECTED',robot_authorized=False,official=False)
    write(output/'report.json',report)
    return report



def selfcheck(argv=None):
    p=argparse.ArgumentParser(description='ActiveLab M4 离线推理自测。只读取公开样本。')
    p.add_argument('package',type=Path)
    p.add_argument('suites',type=Path,help='包含 public 的样本目录')
    p.add_argument('output',type=Path)
    p.add_argument('--gpu',default='cpu',help='cpu 或设备 GPU-... UUID')
    p.add_argument('--timeout',type=float,default=10)
    args=p.parse_args(argv)
    os.umask(0o077)
    require(sys.platform=='linux' and sys.version_info>=(3,10),'需要支持 Landlock 的 Linux x86_64 与 Python 3.10+。')
    require(not args.package.is_symlink(),'制品目录不能是软链接。')
    report=run_suite(args.package.resolve(),args.suites.resolve(),'public',args.output.resolve(),
                     gpu=args.gpu,timeout=args.timeout)
    print(report['verdict'],sum(t['valid_actions'] for t in report['tasks']),'/ 48')
    print('制品 SHA-256',report['artifact_sha256'])
    print(args.output/'report.json')
    if report['verdict']!='SMOKE_OK':
        for t in report['tasks']:
            if t['error']:
                print(t['task'],t['error'])
        if report['error']:
            print(report['error'])
        return 1
    return 0


if __name__=='__main__':
    try:
        sys.exit(selfcheck())
    except (Problem,OSError,ValueError,KeyError,TypeError) as e:
        sys.exit('未通过 · '+str(e))
