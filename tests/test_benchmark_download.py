from pathlib import Path
from runpy import run_path

import pytest

pytest.importorskip("huggingface_hub")

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "download_benchmark.py"
manifest = run_path(str(SCRIPT))["corpus_manifest"]


def test_manifest_counts_real_folders_and_hashes_labels(tmp_path):
    xbrl = tmp_path / "auditing_env" / "XBRL"
    taxonomy = tmp_path / "auditing_env" / "US_GAAP_Taxonomy" / "gaap_chunks_2023"
    taxonomy.mkdir(parents=True)
    (xbrl / "10k-x").mkdir(parents=True)
    (xbrl / "10k-y").mkdir()
    (xbrl / "10k-x" / "x_htm.xml").write_text("<xbrl/>")
    labels = xbrl / "mathematical_reasoning.csv"
    labels.write_text("rule\n")
    old = manifest(tmp_path, "test-revision")
    assert old["filing_folders"] == 2
    assert old["filings_with_one_instance"] == 1
    assert old["missing_or_ambiguous_instances"] == ["10k-y"]
    assert old["taxonomy_directories"] == ["gaap_chunks_2023"]
    labels.write_text("rule\nCALC_SUM\n")
    assert old["label_file_sha256"] != manifest(tmp_path, "test-revision")["label_file_sha256"]
