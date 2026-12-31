"""Shared constants for the private ActiveLab Challenge service. No hardware imports."""
import datetime
import hashlib
import json
import math
import os
from pathlib import Path
import re
import secrets
import time

ROOT = Path(__file__).resolve().parent
CONFIG = ROOT / 'config'
PROTOCOL = CONFIG / 'protocol.json'
PROTOCOL_HASH = '0e9d5bb52187b456421a9866b80f1364bfb703e54191a5ada430e8a25ed54409'
VISUAL = ('head.active_view', 'left.wrist', 'right.wrist', 'hikvision.third')
GROUPS = ('atomic', 'combination', 'long')
MODES = ('demo', 'internal')
APP_VERSION = '4.6.0'


class Problem(Exception):
    def __init__(self, message, status=422):
        self.status = status
        super().__init__(message)


def require(condition, message, status=422):
    if not condition:
        raise Problem(message, status)


def dump(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False)


def unique(items):
    result = {}
    for k, v in items:
        require(k not in result, 'JSON 存在重复字段。')
        result[k] = v
    return result


def invalid(constant):
    raise Problem('数字必须有限。')


def loads(data):
    return json.loads(data, object_pairs_hook=unique, parse_constant=invalid)


def read(path):
    return loads(Path(path).read_bytes())


def write(path, value):
    path = Path(path)
    tmp = path.with_name('.' + path.name + '.' + secrets.token_hex(5))
    with tmp.open('x', encoding='utf-8') as f:
        f.write(dump(value)+'\n')
        f.flush()
        os.fsync(f.fileno())
    tmp.replace(path)


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for data in iter(lambda: f.read(1024 * 1024), b''):
            h.update(data)
    return h.hexdigest()


def fingerprint(obj):
    return hashlib.sha256(dump(obj).encode()).hexdigest()


def now():
    return round(time.time(), 3)


def iso(ts):
    return datetime.datetime.fromtimestamp(ts, datetime.timezone.utc).isoformat(timespec='milliseconds')


def uid(prefix):
    return prefix + secrets.token_hex(8).upper()


def ident(value, label='标识'):
    require(type(value) is str and re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9._-]{0,63}', value), label+'格式无效。')
    return value


def text(value, label, limit=500, optional=False):
    require(type(value) is str and len(value) <= limit and (optional or value.strip()) and
            not re.search(r'[\x00-\x08\x0b-\x1f\x7f]',value), f'请核对{label}，上限 {limit} 字。')
    return value.strip()


def number(value, low, high, label):
    require(type(value) in (int,float) and math.isfinite(value) and low <= value <= high, '请核对'+label+'。')
    return value


def scoped(base, path, must_exist=True):
    """Never follow escaped or redirected paths including intermediate symlinks."""
    base = Path(base).resolve(strict=True)
    candidate = base / path
    actual = candidate.resolve(strict=must_exist)
    require(base in actual.parents and candidate == actual, '文件路径不属于当前批次。', 403)
    return actual


require(sha(PROTOCOL) == PROTOCOL_HASH, 'Challenge 协议与 M3 不一致。')
SPEC = read(PROTOCOL)
TASKS = {t['id']: t for t in SPEC['tasks']}
require(len(TASKS) == 16 and [sum(t['group']==g for t in TASKS.values()) for g in GROUPS] == [8,5,3], '任务数量有误。')
