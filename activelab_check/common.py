"""Shared types and file integrity checks. No control system dependencies."""
from hashlib import sha256
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

from .wire import CAMERAS

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'outputs' / 'ActiveLab_Challenge_v0.2'
PROTOCOL = BASE / 'protocol.json'
HOME = BASE / 'm01'
LAB = Path(__file__).with_name('lab_profile.json')
CASES = {'019': (48, 49, 50), 'T8': (59, 0), 'L-T1': (140, 0)}
BENCH = {'019': 'task_019', 'T8': 'T7', 'L-T1': 'L-T1'}
SCHEDULES = (15, 50)
FIELDS = tuple(
    key for arm in ('left', 'right', 'head')
    for key in ([f'{arm}.joint{x}.angle_rad' for x in range(1, 7)]
                + ([] if arm == 'head' else [f'{arm}.gripper.pos']))
)


class DataError(ValueError):
    """A missing or unverified replay prerequisite. Never a policy failure."""


def need(ok, message):
    if not ok:
        raise DataError(str(message))


def digest(path):
    result = sha256()
    with Path(path).open('rb') as file:
        for piece in iter(lambda: file.read(1024*1024), b''):
            result.update(piece)
    return result.hexdigest()


def child(root, rel):
    path = (root / rel).resolve(strict=True)
    need(path.is_relative_to(root.resolve()), f'Path outside root: {rel}')
    return path


def unique(items):
    out = {}
    for k, v in items:
        need(k not in out, f'duplicate key {k!r}')
        out[k] = v
    return out


def read(path):
    return json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=unique)


def write(path, obj):
    raw = json.dumps(obj, ensure_ascii=False, allow_nan=False, indent=2) + '\n'
    with NamedTemporaryFile('w', dir=path.parent, encoding='utf-8', delete=False) as fp:
        fp.write(raw)
        fp.flush()
        os.fsync(fp.fileno())
    Path(fp.name).replace(path)
    need(read(path) == obj, f'cannot read back {path}')


def tasks():
    plan = read(PROTOCOL)
    selected = {task['id']: task for task in plan['tasks'] if task['id'] in CASES}
    need(list(selected) == list(CASES) and len(plan['tasks']) == 16, 'check challenge revision')
    for key, task in selected.items():
        need(task['workbench_id'] == BENCH[key], f'wrong workbench mapping: {key}')
    need(selected['T8']['dataset_key'] == 'combination_skills_T7', 'T8 data key')
    return selected
