"""Extract the tar into a new directory and replay all public observations."""
import argparse
import os
from pathlib import Path
import sys

from common import Problem, ROOT
from participant.recheck import recheck


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description='用自己打包的原始归档重新跑满 16 题，仅使用公开样本。')
    parser.add_argument('--archive', required=True, type=Path, help='保留相邻 .tar.json 的 .tar 文件')
    parser.add_argument('--out', required=True, type=Path, help='新的解包和复测目录')
    parser.add_argument('--suites', type=Path, default=ROOT / 'suites')
    parser.add_argument('--gpu', default='cpu', help='cpu 或单张 GPU 的完整 UUID')
    parser.add_argument('--timeout', type=float, default=120, help='单次推理秒数')
    args = parser.parse_args()
    try:
        result = recheck(**vars(args))
        return int(result['verdict'] == 'REJECTED')
    except (Problem, OSError, ValueError, KeyError, TypeError, ImportError, RuntimeError) as exc:
        print('RECHECK BLOCKED', str(exc), file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
