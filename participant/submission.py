"""Submission contract. Only a complete, matching public report can be sealed."""
from pathlib import Path
import re
from common import (PROTOCOL_HASH, TASKS, ROOT, require, read, sha, fingerprint, write)
from offline import inspect, PUBLIC
from participant import VERSION
from participant.archive_io import pack_submission, MAX_REPORT


def verify(model, report, *, diagnostic=False):
    report = Path(report)
    require(0 < report.stat().st_size <= MAX_REPORT and not report.is_symlink(), '请提供原始 report.json。')
    return verify_report(model, read(report), diagnostic=diagnostic)


def verify_report(model, r, *, diagnostic=False):
    """Validate either the archived self-check or the independently unpacked replay."""
    from participant.grading import summary
    require(r.get('sdk')==VERSION and r.get('mode')=='full' and r.get('scope')=='public'
            and r.get('schema')=='activelab.m4.check/1' and r.get('suite_sha256')==PUBLIC
            and r.get('protocol_sha256')==PROTOCOL_HASH and r.get('robot_authorized') is False
            and r.get('official') is False and r.get('hardware_io') is False
            and r.get('error') is None and r.get('seed')==0 and r.get('source_step')==50
            and r.get('completed')==r.get('expected')==48 and len(r['records'])==len(r['latency_ms'])==48,
            '需要完整的 16 题公开自测报告，单题调试或中断的运行不能打包。')
    controls = r['controls']
    require(controls['host_access']=='DENIED' and controls['no_new_privileges'] is True
            and controls['landlock_abi']>=3 and controls['internet_socket_tests']=={'AF_INET':'EPERM','AF_INET6':'EPERM'},
            '隔离自检记录无效。')
    require([v['task'] for v in r['tasks']]==list(TASKS),'任务顺序不符。')
    totals=summary(r['records'])
    require(all(r.get(k)==v for k,v in totals.items()), '检测结论与分级明细不一致。')
    for i,t in enumerate(r['tasks']):
        rows=r['records'][i*3:i*3+3]
        for j,v in enumerate(rows):
            pos=i*3+j
            require(v['request']==j+1 and v['task']==t['task'] and v['id']==f'r{pos+1:03d}'
                    and v['latency_ms']==r['latency_ms'][pos] and 0<=v['latency_ms']<=r['timeout_s']*1000+100
                    and v['ok'] is (not v['errors']) and all(re.fullmatch('[0-9a-f]{64}',v[key])
                    for key in ['action_sha256','observation_sha256']), '请求记录不一致。')
        task=summary(rows,3)
        require(t['requests']==3 and t['valid_actions']==task['valid']
                and all(t.get(k)==task[k] for k in ('review','failed'))
                and t['workbench_id']==TASKS[t['task']]['workbench_id']
                and (t['error'] is None)==(task['valid']==3),'任务汇总与明细不一致。')
    require(diagnostic or not totals['failed'], '存在阻断项，拒绝正常打包。修正模型后请重新自测。')
    require(diagnostic or (Path(model)/'runtime/python').is_dir(),
            '正常提交需要可迁移的 runtime/python 解释器及依赖。')
    spec,digest=inspect(model)
    guard=read(ROOT/'activelab_check/lab_profile.json')
    guard['execution_window']=spec['horizon']
    require(r['guard_sha256']==fingerprint(guard) and r['window']==spec['horizon'] in (15,50)
            and spec['kind'] in ('internal-adapter','example')
            and (diagnostic or spec['kind']=='internal-adapter')
            and r['artifact_sha256']==digest and all(spec[k]==r[k] for k in ['policy','submission_id','version']),
            '模型、运行环境或校验配置已变化，或把演示样例用于正常提交。')
    require(controls['interpreter']==('packaged' if (Path(model)/'runtime/python').is_dir() else 'host'),
            '推理解释器与提交目录不符。')
    return spec,r


def pack(model, report, out, diagnostic=False):
    out=Path(out).absolute()
    require(out.suffix=='.tar','请使用 .tar 作为输出后缀。')
    receipt=out.with_name(out.name+'.json')
    require(not receipt.exists() and not receipt.is_symlink(),'回执已存在。')
    spec,r=verify(model,report,diagnostic=diagnostic)
    if not diagnostic:
        from participant.runtime import configure
        configure(Path(model),dict(HOME='.',CUDA_VISIBLE_DEVICES='',PATH=''))
    status='DIAGNOSTIC_ONLY' if diagnostic else 'FOR_RETEST'
    print('Packing', spec['policy'], flush=True)
    digest=pack_submission(model,report,out)
    data=dict(schema='activelab.sdk.transport/1',sdk=VERSION,submission_id=spec['submission_id'],
              version=spec['version'],status=status,archive_sha256=digest,archive_bytes=out.stat().st_size,
              artifact_sha256=r['artifact_sha256'],report_sha256=sha(report),robot_authorized=False)
    write(receipt,data)
    print('DIAGNOSTIC ONLY' if diagnostic else 'SHA-256', digest, out, flush=True)
    return data
