"""Small console summary for the existing unit tests and private emulator suite."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
LOCAL = ROOT/'private/qa-local.json'


def command(config, args):
    classic = getattr(args,'classic',False)
    if classic:
        config = dict(config,linker='private/classic/game.map',rom='private/classic/ootfa-us12-classic.z64')
    cmd = [sys.executable, 'qa/suite.py', config['save'], config['linker'], config['ref'],
           '--prefix', config.get('prefix','/usr'), '--rom', config['rom'], '--jobs', str(args.jobs)]
    if classic:
        cmd.append('--classic')
    if not args.fresh:
        cmd.append('--resume')
    if args.only:
        cmd.extend(['--only', *args.only])
    return cmd


def summarize(output):
    counts = {'passed':0, 'reused':0, 'failed':0}
    for status in re.findall(r'^\w+ (passed|reused|failed)\b', output, re.M):
        counts[status] += 1
    return ' '.join(f'{key}={value}' for key,value in counts.items())


def run(cmd, label):
    result = subprocess.run(cmd, cwd=ROOT, text=True, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, errors='replace')
    output = result.stdout
    if label == 'suite':
        print(summarize(output), flush=True)
    else:
        print(output.strip() if not result.returncode else 'Unit tests failed', flush=True)
    if label == 'suite' or result.returncode:
        LOCAL.parent.mkdir(exist_ok=True)
        with tempfile.NamedTemporaryFile(mode='w', dir=LOCAL.parent, prefix='checks-',
                                         suffix='.log', delete=False) as report:
            report.write(output)
        if result.returncode:
            print(output[-550:], file=sys.stderr)
        print('Log', Path(report.name).relative_to(ROOT))
    return result.returncode


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--unit',action='store_true',help='only run tests without game files')
    group.add_argument('--only',nargs='+',help='scenario names accepted by qa/suite.py')
    parser.add_argument('--classic',action='store_true',help='target the private Classic image, map and tests')
    parser.add_argument('--fresh',action='store_true',help='ignore all earlier emulator results')
    parser.add_argument('--jobs',type=int,choices=range(1,5),default=2)
    args = parser.parse_args()
    rc = run([sys.executable,'-m','unittest','-q'], 'unit')
    if rc or args.unit:
        return rc
    try:
        config = json.loads(LOCAL.read_text())
        if not isinstance(config,dict) or not all(isinstance(config.get(k),str) and config[k]
                for k in ('save','linker','rom','ref')) or not isinstance(config.get('prefix','/usr'),str):
            raise ValueError('Expected paths for save, linker, rom, ref and optional prefix')
        cmd = command(config,args)
    except (OSError,ValueError) as err:
        parser.error(f'{err}. Set private/qa-local.json per QA.md or use --unit.')
    return run(cmd, 'suite')


if __name__ == '__main__':
    sys.exit(main())
