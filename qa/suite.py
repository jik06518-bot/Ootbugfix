"""Run private emulator checks. --resume reuses only outputs of matching successful checks."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import platform
import subprocess
import sys
import tempfile

QA = Path(__file__).resolve().parent
CASES = ('recover', 'save', 'quick', 'tune', 'box', 'water', 'magic', 'heat',
         'normal', 'view', 'west', 'east', 'south')
SMALL = {'recover', 'quick', 'tune', 'box', 'water', 'magic', 'normal', 'west'}


def fingerprint(files):
    digest = hashlib.sha256()
    for path in files:
        digest.update(hashlib.sha256(path.read_bytes()).digest())
    return digest.hexdigest()


def dependencies(args):
    lib = args.prefix / 'lib/x86_64-linux-gnu'
    return [args.rom, args.save, args.linker, Path(__file__), QA / 'emulator.py',
            QA / 'save_slots.py', QA / 'observer.patch',
            args.ref / 'native/scripted_input.c', args.ref / 'scripts/emulator_fixture.py',
            args.prefix / 'games/mupen64plus', lib / 'libmupen64plus.so.2',
            lib / 'mupen64plus/mupen64plus-video-glide64mk2.so',
            lib / 'mupen64plus/mupen64plus-rsp-hle.so']


def script_for(name):
    if name in ('east', 'west', 'south'):
        return 'escape'
    if name in ('normal', 'view'):
        return 'camera'
    return {'box': 'cheat-box', 'recover': 'save'}.get(name, name)


def evidence(folder):
    return fingerprint([folder / 'trace.jsonl', *sorted((folder / 'data/mupen64plus/save').glob('*.sra'))])


def reusable(record, key):
    try:
        info = json.loads(record.read_text())
        folder = Path(info['folder'])
        if info['key'] == key and evidence(folder) == info['evidence']:
            return folder
    except (OSError, KeyError, ValueError, TypeError):
        pass
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('save', type=Path)
    parser.add_argument('linker', type=Path)
    parser.add_argument('ref', type=Path)
    parser.add_argument('--prefix', type=Path, default=Path('/usr'))
    parser.add_argument('--rom', type=Path, default=Path('private/ootfa-us12-plus.z64'))
    parser.add_argument('--only', nargs='+', choices=CASES)
    parser.add_argument('--jobs', type=int, choices=range(1, 5), default=2)
    parser.add_argument('--resume', action='store_true', help='allow matching successful local results')
    args = parser.parse_args()
    base = [sys.version, platform.platform(), fingerprint(dependencies(args))]
    cache = Path('private/qa-results')
    cache.mkdir(parents=True, exist_ok=True)

    def run(name):
        small = name in SMALL
        record = cache / (name + '.json')
        key = [*base, name, small, fingerprint([QA / (script_for(name) + '.txt')])]
        previous = reusable(record, key) if args.resume else None
        if previous:
            print(name, 'reused', previous, flush=True)
            return True
        record.unlink(missing_ok=True)
        cmd = [sys.executable, QA / 'emulator.py', name, args.save, args.linker, args.ref,
               '--prefix', args.prefix, '--rom', args.rom]
        result = subprocess.run(cmd + (['--small'] if small else []), text=True, capture_output=True)
        if result.returncode:
            print(name, 'failed', result.stdout, result.stderr[-900:], flush=True)
            return False
        folder = Path(result.stdout.split('Private results ', 1)[1].splitlines()[0])
        with tempfile.NamedTemporaryFile('w', dir=cache, delete=False) as tmp:
            json.dump(dict(key=key, folder=str(folder), evidence=evidence(folder)), tmp)
        Path(tmp.name).replace(record)
        print(name, 'passed', folder, flush=True)
        return True

    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        results = list(pool.map(run, dict.fromkeys(args.only or CASES)))
    print(sum(results), '/', len(results), 'successful or reused')
    return int(not all(results))


if __name__ == '__main__':
    sys.exit(main())
