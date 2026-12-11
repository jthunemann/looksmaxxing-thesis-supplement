"""Run BOTH prior read-only historical audits in the existing project environment.

No network calls. Both audit programs read private CSV files in memory and
print only aggregates. They do not write to the dataset or public repository.
"""
from pathlib import Path
import argparse
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
DEFAULT = Path('/home/jovyan/Looksmaxxing_scraper')

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=DEFAULT)
    args = parser.parse_args()
    tasks = (
        ('Master compilation', 'verify_master_compilation.py'),
        ('Analysis-ready preprocessing', 'verify_preprocessing_in_memory.py'),
    )
    for name, script in tasks:
        print(f'\n=== {name} ===', flush=True)
        command = [sys.executable, str(ROOT / 'private_checks' / script), '--root', str(args.root)]
        result = subprocess.run(command, cwd=ROOT, check=False)
        if result.returncode:
            print(f'FAILED: {name} (exit={result.returncode})')
            return result.returncode
    print('\nPASS: Both historical read-only audits completed successfully.')
    print('LIMIT: Source-file mtimes and exclusion rationale are not independently authenticated.')
    print('LIMIT: The scraper itself was not rerun or proven equivalent to a historical live scrape.')
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
