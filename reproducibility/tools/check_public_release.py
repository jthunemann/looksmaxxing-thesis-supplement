"""Conservative static privacy preflight for BERTmaxxing public-code package.

This detects file types, directory names and certain literal credentials/links.
It cannot guarantee no private information is present; human review is required.
No network calls. Does not read data outside this code package.
"""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
FORBIDDEN_SUFFIXES = {'.csv','.jsonl','.parquet','.npy','.npz','.pkl','.joblib','.ipynb','.pdf','.docx'}
FORBIDDEN_FILENAMES = {'.env','credentials.json','cookies.txt'}
FORBIDDEN_DIRS = {'data','logs','private','private_data'}
SKIP = {'__pycache__','.pytest_cache','.git'}


def run() -> int:
    problems = []
    nfiles = 0
    for p in ROOT.rglob('*'):
        rel = p.relative_to(ROOT)
        if any(part in SKIP for part in rel.parts):
            continue
        if p.is_symlink():
            problems.append(f'symlink needs manual review: {rel}')
            continue
        if not p.is_file():
            continue
        nfiles += 1
        if p.suffix.lower() in FORBIDDEN_SUFFIXES or p.name.lower() in FORBIDDEN_FILENAMES:
            problems.append(f'prohibited file type/name: {rel}')
        if set(rel.parts) & FORBIDDEN_DIRS:
            problems.append(f'prohibited data directory: {rel}')
        if p.suffix.lower() not in {'.py','.md','.txt','.html','.sha256'} and p.name != '.gitignore':
            problems.append(f'unsupported file type (review it manually): {rel}')
        contents=p.read_text(encoding='utf-8',errors='replace')
        # Detect literal individual forum URLs, excluding intentionally fictional fixtures.
        urls = re.findall(r'https?://forum\.looksmaxxing\.com/threads/[^\s"\'<>)]{6,}',contents)
        if any('synthetic' not in url and 'alpha.1' not in url for url in urls):
            problems.append(f'possible individual forum URL in source: {rel}')
        # The following checks are heuristic and can have false positives.
        if re.search(r'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----', contents):
            problems.append(f'possible embedded secret: {rel}')
    if problems:
        print('REVIEW REQUIRED: possible unsafe public files')
        for item in problems:
            print(' -',item)
        return 1
    print(f'PASS: static public package preflight checked {nfiles} files.')
    print('LIMIT: This cannot prove absence of private text or credentials; review manually before publishing.')
    return 0

if __name__ == '__main__':
    raise SystemExit(run())
