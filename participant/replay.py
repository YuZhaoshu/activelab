"""One runner for debug, participant checks and organizer-only replays."""
import hashlib
import math
import os
from pathlib import Path
import re
import sys
import time

from common import (PROTOCOL, PROTOCOL_HASH, TASKS, fingerprint, now, require, uid, write,
                    read, dump, number)
from offline import inspect, digest_tree, PUBLIC
from participant import VERSION
from participant.grading import feedback, grade_actions, summary
from station.inference import PolicyProcess


def run(package, suites, out, *, gpu='cpu', timeout=120, task=None, request=None,
        scope='public', pin=PUBLIC):
    import numpy as np
    from activelab_check import m3_suite, wire
    require(sys.platform=='linux' and os.uname().machine=='x86_64', '需要 Linux x86_64。')
    require(gpu=='cpu' or re.fullmatch(r'GPU-[a-fA-F0-9]{8}(?:-[a-fA-F0-9]{4}){3}-[a-fA-F0-9]{12}',gpu),
            '请指定 cpu 或一张已分配显卡的 GPU UUID。')
    number(timeout, .01, 480, '推理时限')
    require(task is None or task in TASKS,'未知任务')
    require(request is None or (task and request in (1,2,3)),'请选择任务及请求编号 1–3。')
    package = Path(package).absolute()
    suites = Path(suites).resolve(strict=True)
    out = Path(out).resolve()
    require(package not in out.parents and suites not in out.parents and not out.exists(),
            '请指定独立的新结果目录。')
    m3_suite.PROTOCOL = PROTOCOL
    suite = m3_suite.ChallengeSuite(suites/scope, scope, pin)
    print('Verifying',package,flush=True)
    spec, digest = inspect(package)
    require(spec['kind'] in ('internal-adapter','example') and spec['horizon'] in (15,50),
            'SDK 只支持适配器或示例，动作窗口为 15 或 50。')
    out.mkdir(mode=0o700, parents=True)
    h = spec['horizon']
    guard = dict(suite.profile,execution_window=h)
    debug = task is not None
    rows, logs, times, warm, raw = [], [], [], [], {}
    report = dict(schema='activelab.m4.check/1',sdk=VERSION,run_id=uid('R'),scope=scope,
                  mode='debug' if debug else 'full',policy=spec['policy'],version=spec['version'],
                  submission_id=spec['submission_id'],artifact_sha256=digest,protocol_sha256=PROTOCOL_HASH,
                  suite_sha256=pin,guard_sha256=fingerprint(guard),window=h,source_step=50,error=None,
                  created_at=now(),tasks=rows,latency_ms=times,controls={},records=logs,
                  timeout_s=timeout,warmup_ms=warm,seed=0,verdict='REJECTED',
                  robot_authorized=False,official=False,hardware_io=False)
    first = next(k for k in suite.records if not task or k[0]==task)
    def predict(key, i, episode, rid, budget):
        f = suite.records[key][0]['schedules']['50']['functional'][i]
        obs = suite.observation(key,f,h,rid,i,episode)
        # Exclude the random per-process episode identifier for parity analysis.
        obs_hash = hashlib.sha256(wire.encode_observation(dict(obs,episode_id='replay'))).hexdigest()
        begin = time.monotonic()
        proc.request(obs,budget)
        actions = proc.receive()
        elapsed = round((time.monotonic()-begin)*1000,3)
        check = grade_actions(actions,obs['state'],guard)
        return actions, check, elapsed, f, obs_hash
    started = time.monotonic()
    journal = out/'requests.jsonl'
    try:
        with PolicyProcess(package,out,suites,gpu,startup=600,offline_sdk=True) as proc:
            report['load_s'] = round(time.monotonic()-started,3)
            report['controls'] = proc.controls
            print('Ready', spec['policy'], report['load_s'], 's', flush=True)
            if not debug:
                # Compile first-decision and history-dependent paths, then reset.
                episode = uid('W')
                proc.reset(episode,0)
                for i in range(2):
                    _, _, ms, _, _ = predict(first,i,episode,1001+i,480)
                    warm.append(ms)
            for key,(clip,_) in suite.records.items():
                name = key[0]
                if debug and name!=task:
                    continue
                episode = uid('E')
                row = dict(task=name,workbench_id=clip['workbench_id'],requests=0,
                           valid_actions=0,review=0,failed=0,projections=0,error=None)
                rows.append(row)
                proc.reset(episode,0)
                for i in range(request or 3):
                    row['requests']+=1
                    rid = len(logs)+1
                    values, check, ms, frame, obs_hash = predict(key,i,episode,rid,timeout)
                    times.append(ms)
                    row['projections']+=check['projection_count']
                    if check['ok']:
                        row['valid_actions']+=1
                    else:
                        key_count = 'review' if check['severity']=='REVIEW' else 'failed'
                        row[key_count]+=1
                        if not row['error'] or (key_count=='failed' and row['failed']==1):
                            row['error']=dict(check['errors'][0],request=i+1)
                    tag = f'r{rid:03d}'
                    raw[tag] = values
                    item = dict(id=tag,task=name,request=i+1,frame=frame,latency_ms=ms,
                                observation_sha256=obs_hash,action_sha256=hashlib.sha256(values.tobytes()).hexdigest(),
                                ok=check['ok'],severity=check['severity'],errors=check['errors'],
                                projections=check['projection_count'],
                                transition_frames=check['transition_frames'])
                    logs.append(item)
                    with journal.open('a') as f:
                        f.write(dump(item)+'\n')
                    if check['severity'] == 'FAIL':
                        print('FAIL', name, i+1, check['errors'], flush=True)
                    elif debug:
                        print(name, i+1, ms, 'ms', flush=True)
                    elif rid % 12 == 0:
                        print(scope, f'{rid}/48', flush=True)
    except Exception as exc:
        report['error'] = dict(code=type(exc).__name__,message=str(exc)[:320])
        print('FAILED',report['error'],'see',out/'model.log',flush=True)
    if raw:
        np.savez(out/'actions.npz',**raw)
    report['elapsed_s'] = round(time.monotonic()-started,3)
    if digest_tree(package)!=digest:
        report['error']=dict(code='PACKAGE_CHANGED',message='推理期间文件变动。')
    expected = (request or 3) if debug else 48
    report.update(summary(logs,expected,error=report['error'],debug=debug))
    report.update(expected=expected,completed=len(logs),
                  p95_ms=sorted(times)[math.ceil(.95*len(times))-1] if times else None)
    write(out/'report.json',report)
    if scope == 'public':
        view = feedback(report)
        write(out/'summary.json', view)
        for item in view['warnings']:
            print(f"WARNING {item['task']} #{item['request']} {item['channel']} "
                  f"initial gap {item['actual']:.2f}° > {item['limit']}°", flush=True)
        print('Debug' if debug else 'Offline replay', view['result'],
              f"{len(logs)}/{expected} completed,", len(view['warnings']), 'warnings,',
              out/'summary.json', flush=True)
        if view['result'] == 'FAIL':
            print('See', out/'report.json', 'and', out/'model.log', flush=True)
    else:
        print(report['verdict'], f"{report['valid']}/{expected}", 'review', report['review'],
              'failed', report['failed'], out/'report.json', flush=True)
    return report
