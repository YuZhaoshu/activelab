"""Public commands never select a hidden suite or a physical station."""
import argparse
import os
from pathlib import Path
import sys
from common import Problem, ROOT, TASKS
from participant.replay import run


def main(cmd):
    os.umask(0o077)
    p=argparse.ArgumentParser(description='ActiveLab Participant SDK 1.1 · '+cmd)
    p.add_argument('--model',required=True,type=Path,help='package 目录')
    p.add_argument('--out',required=True,type=Path,help='新结果目录或提交文件')
    p.add_argument('--suites',type=Path,default=ROOT/'suites')
    p.add_argument('--gpu',default='cpu',help='cpu 或单张 GPU 的完整 UUID')
    p.add_argument('--timeout',type=float,default=480 if cmd=='debug' else 120)
    if cmd=='pack':
        p.add_argument('--report',type=Path,required=True)
        p.add_argument('--diagnostic',action='store_true',help='仅内部故障诊断，不能用于正常提交')
        p.add_argument('--recheck-out',type=Path,help='默认为归档旁的 <名称>.recheck 目录')
    else:
        if cmd=='debug':
            p.add_argument('--task',choices=list(TASKS),required=True)
            p.add_argument('--request',type=int,choices=(1,2,3),help='保留所需历史，执行到该次请求')
        else:
            p.add_argument('--all',action='store_true',help='全量 16 题（默认）')
    a=p.parse_args()
    try:
        if cmd=='pack':
            from participant.submission import pack
            from participant.recheck import recheck
            dest=a.recheck_out or a.out.with_suffix('.recheck')
            if not a.diagnostic and (os.path.lexists(dest) or dest.resolve().is_relative_to(a.model.resolve())):
                p.error('请使用独立、全新的解包复测目录。')
            pack(a.model,a.report,a.out,a.diagnostic)
            if a.diagnostic:
                return 0
            result=recheck(a.out,dest,suites=a.suites,gpu=a.gpu,timeout=a.timeout)
            return int(result['verdict']=='REJECTED')
        result=run(a.model,a.suites,a.out,gpu=a.gpu,timeout=a.timeout,
                   task=getattr(a,'task',None),request=getattr(a,'request',None))
        return int(result['verdict']=='REJECTED')
    except (ValueError,KeyError,TypeError,OSError,Problem,ImportError,RuntimeError) as exc:
        print('ERROR',str(exc),file=sys.stderr)
        return 2
