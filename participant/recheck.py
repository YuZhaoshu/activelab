"""Rehearse the delivered tar in a clean directory, using public samples only.

The external receipt binds a second report to the exact tar without repacking it.
This is participant evidence, not a signature, an organizer result or robot approval.
"""
import hashlib
from pathlib import Path
import shutil
import stat
import time

from common import ROOT, dump, number, read, require, sha, write
from offline import PUBLIC
from participant import VERSION
from participant.archive_io import MAX_ARCHIVE, MAX_REPORT, unpack_tree
from participant.grading import feedback
from participant.replay import run
from participant.submission import verify, verify_report


def _read_receipt(path, limit):
    info = Path(path).lstat()
    require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and 0 < info.st_size <= limit,
            '回执必须为大小符合规范的普通文件。')
    data = read(path)
    require(isinstance(data, dict), '回执格式错误。')
    return data


def compare(left, right):
    """Allow floating-point differences. Report grading changes separately."""
    keys = ('id', 'task', 'request', 'frame', 'observation_sha256')
    pairs = [(a, b) for a, b in zip(left['records'], right['records'])
             if all(a[k] == b[k] for k in keys)]
    changes = [[a['task'], a['request']] for a, b in pairs if a['severity'] != b['severity']]
    return dict(same_inputs=len(pairs),
                exact_outputs=sum(a['action_sha256'] == b['action_sha256'] for a, b in pairs),
                same_decisions=len(pairs) - len(changes), differing_decisions=changes)


def _evidence(pkg, participant, archive_sha256, report):
    """Recompute all receipt fields from the two validated public reports."""
    original = Path(pkg).parent / 'selfcheck.json'
    require(dump(read(original)) == dump(participant), '归档中的自测报告已变化。')
    require(report['run_id'] and report['run_id'] != participant['run_id'],
            '请从解包目录重新运行全量自测，不能复用打包前的报告。')
    verify_report(pkg, report)
    parity = compare(participant, report)
    require(parity['same_inputs'] == 48, '解包前后的 48 条公开观测不一致。')
    require(all(a['action_sha256'] != b['action_sha256'] or a['severity'] == b['severity']
                for a, b in zip(participant['records'], report['records'])),
            '同一输入和动作出现不同检测分级。')
    verdict = 'REVIEW' if 'REVIEW' in (participant['verdict'], report['verdict']) else 'SMOKE_OK'
    encoded = (dump(report) + '\n').encode()
    require(len(encoded) <= MAX_REPORT, '归档复测报告过大。')
    return dict(schema='activelab.sdk.archive-recheck/1', sdk=VERSION, verdict=verdict,
                robot_authorized=False, official=False, hardware_io=False,
                archive_sha256=archive_sha256, artifact_sha256=participant['artifact_sha256'],
                selfcheck_sha256=sha(original), report_sha256=hashlib.sha256(encoded).hexdigest(),
                submission_id=participant['submission_id'], version=participant['version'],
                policy=participant['policy'], parity=parity, report=report)


def verify_recheck(path, pkg, participant, archive_sha256):
    """Call after unpack_tree and submission.verify, before starting the host replay."""
    sidecar = _read_receipt(path, MAX_REPORT + 65536)
    expected = _evidence(pkg, participant, archive_sha256, sidecar['report'])
    require(dump(sidecar) == dump(expected), '归档复测回执与归档、自测或复测明细不符。')
    return expected


def recheck(archive, out, *, suites=ROOT / 'suites', gpu='cpu', timeout=120):
    """Run against the extracted bytes. A failed replay never yields a delivery receipt."""
    archive = Path(archive).absolute()
    suites = Path(suites).resolve(strict=True)
    out = Path(out).absolute()
    require(out.resolve() == out and suites not in out.parents and not out.exists(),
            '请指定与样本独立且不含链接的新复测目录。')
    number(timeout, .01, 480, '推理时限')
    info = archive.lstat()
    require(archive.suffix == '.tar' and stat.S_ISREG(info.st_mode) and 0 < info.st_size <= MAX_ARCHIVE,
            '请指定 pack 生成的 .tar 文件。')
    ticket = _read_receipt(archive.with_suffix('.tar.json'), 65536)
    require(ticket['schema'] == 'activelab.sdk.transport/1' and ticket['sdk'] == VERSION
            and ticket['status'] == 'FOR_RETEST' and ticket['robot_authorized'] is False
            and ticket['archive_bytes'] == info.st_size, '缺少有效的打包回执，诊断包不能复测提交。')
    out.mkdir(parents=True, mode=0o700)
    require(shutil.disk_usage(out).free > info.st_size + 2 * 1024 ** 3, '解包磁盘余量不足。')
    start = time.monotonic()
    inbox = out / 'unpacked'
    print('Unpacking', archive, flush=True)
    unpack_tree(archive, inbox, ticket['archive_sha256'])
    pkg = inbox / 'package'
    _, participant = verify(pkg, inbox / 'selfcheck.json')
    require(ticket['report_sha256'] == sha(inbox / 'selfcheck.json')
            and all(ticket[k] == participant[k] for k in ('artifact_sha256', 'submission_id', 'version')),
            '解包内容与打包回执不符。')
    report = run(pkg, suites, out / 'public', scope='public', pin=PUBLIC, gpu=gpu, timeout=timeout)
    if report['verdict'] == 'REJECTED':
        write(out / 'summary.json', feedback(report, prior=participant))
        print('Archive check FAIL', out / 'public/report.json', flush=True)
        return dict(verdict='REJECTED', report=report, robot_authorized=False)
    data = _evidence(pkg, participant, ticket['archive_sha256'], report)
    require(data['report_sha256'] == sha(out / 'public/report.json')
            and data['selfcheck_sha256'] == ticket['report_sha256'], '复测期间报告文件有变化。')
    receipt = out / 'recheck.json'
    write(receipt, data)
    view = feedback(report, prior=participant)
    write(out / 'summary.json', view)
    print('Archive check', view['result'], round(time.monotonic() - start, 2), 's,',
          len(view['warnings']), 'warnings across both runs', flush=True)
    print('Delivery files', archive, receipt, sep='\n', flush=True)
    return data
