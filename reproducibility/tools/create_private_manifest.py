"""Write SHA-256 hashes of 16 historical source CSVs and saved outputs PRIVATELY.

Never upload the resulting manifest automatically. By design, this refuses an
output path inside the project directory or this public code package.
Modification times captured here reflect CURRENT file metadata, not necessarily
original 2026 collection or computation times.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import sys
from pathlib import Path as _Path
sys.path.insert(0, str(_Path(__file__).resolve().parents[1]))
from analysis.historical_compilation import SOURCE_FILENAMES

DEFAULT_ROOT = Path('/home/jovyan/Looksmaxxing_scraper')
EXTRA_FILES = (
    'MASTER_file_summary_20260615_1144.csv',
    'MASTER_threads_with_urls_20260615_1144.csv',
    'MASTER_threads_deidentified_for_analysis_20260615_1144.csv',
    'analysis_ready_threads_20260615_1658.csv',
    'analysis_ready_threads_filtered_20260616_1706.csv',
)
FINAL_SHA256 = '62354c72a2d5df59af79c07f86c14e891cc21a1751e021fffae34b701f5976b6'


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open('rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def generate(root: Path, destination: Path, package_root: Path | None = None) -> dict:
    root = root.resolve()
    destination = destination.expanduser().resolve()
    package_root = (package_root or Path(__file__).resolve().parents[1]).resolve()
    if destination.is_relative_to(root) or destination.is_relative_to(package_root):
        raise ValueError('Manifest destination must be OUTSIDE the research project and public code package')
    if destination.exists():
        raise FileExistsError('Refusing to overwrite an existing manifest')
    source_dir = root / 'data' / 'processed'
    names = list(SOURCE_FILENAMES) + list(EXTRA_FILES)
    files = []
    for name in names:
        path = source_dir / name
        if not path.is_file():
            raise FileNotFoundError(f'Missing expected historical input: {name}')
        stat = path.stat()
        files.append({
            'relative_path': f'data/processed/{name}',
            'size_bytes': stat.st_size,
            'sha256': sha256_file(path),
            'current_filesystem_mtime_utc_unverified': datetime.fromtimestamp(stat.st_mtime, timezone.utc).isoformat(),
        })
    final_matches = files[-1]['sha256'] == FINAL_SHA256
    manifest = {
        'manifest_type': 'private_historical_saved_file_fingerprint',
        'created_utc': datetime.now(timezone.utc).isoformat(),
        'source_scope': '16 selected historical source CSVs; 5 historical master/ready outputs',
        'provenance_caution': 'Not a record of historical collection timestamps. Hashes identify present file bytes only.',
        'saved_final_sha256_matches_adopted_bertopic_manifest': final_matches,
        'files': files,
    }
    destination.parent.mkdir(parents=True, exist_ok=True)
    # Exclusive creation; no silent overwrite. Private permissions on POSIX.
    with destination.open('x', encoding='utf-8') as f:
        json.dump(manifest, f, indent=2)
        f.write('\n')
    try:
        destination.chmod(0o600)
    except OSError:
        pass
    return {'file_count': len(files), 'final_hash_matches': final_matches}


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', type=Path, default=DEFAULT_ROOT)
    p.add_argument('--output', type=Path, default=Path.home() / 'BERTmaxxing_PRIVATE_source_fingerprints.json')
    args = p.parse_args()
    status = generate(args.root, args.output)
    print(f"PRIVATE manifest created: {status['file_count']} file fingerprints")
    print('Final saved file hash matches BERTopic:', status['final_hash_matches'])
    print('Keep the manifest private; do NOT commit it to GitHub.')

if __name__ == '__main__':
    main()
