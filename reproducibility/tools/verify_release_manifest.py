"""Check integrity of complete local release-candidate code tree (not research dataset)."""
from pathlib import Path
import hashlib

ROOT=Path(__file__).resolve().parents[1]
MANIFEST=ROOT/'docs/FINAL_CANDIDATE_FILES.sha256'
SKIP={'__pycache__','.pytest_cache','.git','.mypy_cache'}

def included(p):
    rel=p.relative_to(ROOT)
    return p.is_file() and not p.is_symlink() and p!=MANIFEST and not set(rel.parts).intersection(SKIP)

def run():
    if not MANIFEST.is_file():
        print('FAIL: candidate checksum ledger missing')
        return 1
    saved={}
    for line in MANIFEST.read_text(encoding='utf-8').splitlines():
        if not line.strip():continue
        digest,separator,path=line.partition('  ')
        if not separator or len(digest)!=64 or path in saved:
            print('FAIL: invalid or repeated checksum ledger entry')
            return 1
        saved[path]=digest
    actual={p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest()
            for p in ROOT.rglob('*') if included(p)}
    missing=sorted(set(saved)-set(actual))
    extra=sorted(set(actual)-set(saved))
    changed=sorted(k for k in set(actual)&set(saved) if actual[k]!=saved[k])
    if missing or extra or changed:
        print(f'REVIEW REQUIRED: candidate changed: missing={len(missing)}, unexpected={len(extra)}, mismatched_sha={len(changed)}')
        return 1
    print(f'PASS: local candidate file-integrity manifest matches {len(actual)} files (not historical source authentication)')
    return 0

if __name__=='__main__':raise SystemExit(run())
