"""Tests use ONLY temp files with fictional content; no private research files."""
from pathlib import Path
from tempfile import TemporaryDirectory
import pytest
from tools.create_private_manifest import generate, SOURCE_FILENAMES, EXTRA_FILES


def test_private_output_prevented_inside_research_root(tmp_path):
    with pytest.raises(ValueError,match='OUTSIDE'):
        generate(tmp_path, tmp_path / 'manifest.json')


def test_output_protection_inside_package(tmp_path):
    package = tmp_path / 'public'
    package.mkdir()
    with pytest.raises(ValueError,match='OUTSIDE'):
        generate(tmp_path / 'private', package / 'manifest.json', package_root=package)


def test_manifest_contains_hashes_not_contents(tmp_path):
    root = tmp_path/'research'
    processed=root/'data'/'processed'
    processed.mkdir(parents=True)
    for name in (*SOURCE_FILENAMES, *EXTRA_FILES):
        (processed/name).write_text('PRIVATE_SYNTHETIC_TEST_ONLY',encoding='utf-8')
    out=tmp_path/'manifest.json'
    status=generate(root,out)
    assert status['file_count']==21
    assert not status['final_hash_matches']
    content=out.read_text()
    assert 'PRIVATE_SYNTHETIC_TEST_ONLY' not in content
    assert 'current_filesystem_mtime_utc_unverified' in content
    with pytest.raises(FileExistsError):
        generate(root,out)
