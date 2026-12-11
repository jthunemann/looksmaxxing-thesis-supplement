"""One read-only run: synthetic tests, source privacy preflight, private saved-result audit.

No network, no model refit, and no research files written (Python may create
bytecode cache files). The private audit depends on the
restricted saved research files in the local JupyterLab project.
"""
from pathlib import Path
import argparse
import subprocess
import sys

BASE=Path(__file__).resolve().parents[1]

def run(cmd):
    print('\n'+'='*68,flush=True)
    result=subprocess.run([sys.executable,*cmd],cwd=BASE,check=False)
    if result.returncode:
        raise SystemExit(result.returncode)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--root',default='/home/jovyan/Looksmaxxing_scraper')
    ap.add_argument('--tests-only',action='store_true',help='No private audit; public tests only')
    args=ap.parse_args()
    run(['-m','unittest','discover','-s','tests','-v'])
    run(['tools/check_public_package.py'])
    if not args.tests_only:
        run(['tools/audit_saved_results.py','--root',args.root])
    print('\nONE-PASS COMPLETE: tests, privacy preflight'+('' if args.tests_only else ', historical audit')+' passed.',flush=True)
    return 0

if __name__=='__main__':raise SystemExit(main())
