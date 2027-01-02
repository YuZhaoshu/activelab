"""Run the public SDK checks with any compatible policy, then optionally pack it."""
import argparse
from pathlib import Path

from common import ROOT, uid
from participant import cli


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--model', type=Path, help='Package directory (default: bundled example)')
    parser.add_argument('--out', type=Path, help='New report directory (default: runs/check-<id>)')
    parser.add_argument('--suites', help='Directory containing the public suite')
    parser.add_argument('--gpu', help='cpu (default) or one GPU UUID')
    parser.add_argument('--timeout', help='Seconds per request')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--task', help='Debug one task, e.g. 019')
    mode.add_argument('--pack', metavar='FILE.tar', help='Pack after self-check and replay the archive')
    parser.add_argument('--request', help='Replay through this request (requires --task)')
    args = parser.parse_args(argv)
    if args.request is not None and args.task is None:
        parser.error('--request requires --task')
    if args.pack is not None and args.model is None:
        parser.error('--pack requires --model. The bundled example is for self-check only.')

    out = args.out or Path('runs') / uid('check-')
    shared = ['--model', str(args.model or ROOT / 'example')]
    for name in ('suites', 'gpu', 'timeout'):
        value = getattr(args, name)
        if value is not None:
            shared.extend(['--' + name, value])
    replay = [*shared, '--out', str(out)]
    if args.task is not None:
        replay.extend(['--task', args.task])
        if args.request is not None:
            replay.extend(['--request', args.request])
        return cli.main('debug', replay)
    status = cli.main('selfcheck', replay)
    if status or args.pack is None:
        return status
    return cli.main('pack', [*shared, '--report', str(out / 'report.json'), '--out', args.pack])


if __name__ == '__main__':
    raise SystemExit(main())
