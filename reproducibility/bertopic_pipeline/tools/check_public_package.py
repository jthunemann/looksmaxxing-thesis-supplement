"""Conservative static inspection of this code-only GitHub release subtree.

Detects common unsafe extensions and literal forum thread links. These checks
are NOT sufficient to prove absence of all private content or credentials.
"""
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parents[1]
FORBIDDEN_SUFFIX={'.csv','.tsv','.jsonl','.parquet','.npy','.npz','.pkl',
                  '.joblib','.ipynb','.pdf','.docx','.xlsx','.zip','.env'}
FORBIDDEN_NAMES={'.env','credentials.json','cookies.txt'}
ALLOWED_SUFFIX={'.py','.md','.txt','.sha256'}
SKIP={'__pycache__','.pytest_cache','.git'}

def check():
    problems=[];n=0
    for p in ROOT.rglob('*'):
        rel=p.relative_to(ROOT)
        if any(s in SKIP for s in rel.parts):continue
        if p.is_symlink():problems.append(f'Symlink requires review: {rel}');continue
        if not p.is_file():continue
        n+=1
        if p.suffix.lower() in FORBIDDEN_SUFFIX or p.name.lower() in FORBIDDEN_NAMES:
            problems.append(f'Forbidden type: {rel}')
        if p.suffix.lower() not in ALLOWED_SUFFIX and p.name!='.gitignore':
            problems.append(f'Unexpected file type: {rel}')
        raw=p.read_text(encoding='utf-8',errors='replace')
        # Do not let real thread URLs slip into public source code or comments.
        if re.search(r'https?://[^\s]+/threads/[^\s]+',raw):
            problems.append(f'Possible individual thread URL: {rel}')
        if re.search(r'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----',raw):
            problems.append(f'Possible embedded credential: {rel}')
    if problems:
        print('REVIEW REQUIRED:');[print('-',p) for p in problems];return 1
    print(f'PASS: static source preflight ({n} files). Human review still required.')
    return 0

if __name__=='__main__':raise SystemExit(check())
