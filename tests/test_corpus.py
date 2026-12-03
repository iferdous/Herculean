from shutil import copytree

import pytest

from herculean_audit.eval.corpus import Labels, run_corpus


def test_corpus_publishes_unlabelled_coverage_separately(tmp_path, balance_folder):
    labelled_folder = tmp_path / "10k-a"
    unlabelled_folder = tmp_path / "10k-b"
    copytree(balance_folder, labelled_folder)
    copytree(balance_folder, unlabelled_folder)
    csv = tmp_path / "mathematical_reasoning.csv"
    csv.write_text(
        "rule,filing,concept,context\nCALC_SUM,10k-a,Assets,current\nUNKNOWN,10k-a,X,current\n",
        encoding="utf-8",
    )
    result = run_corpus(csv, Labels("rule", "filing", "concept", "context", "local"))
    assert result["filings"] == 2
    assert result["unlabelled_filings"] == 1
    assert result["unlabelled_filing_flag_rate"] == 1.0
    assert result["all_labelled_rules"]["overall"]["recall"] == 0.5
    assert result["implemented_rules"]["overall"]["recall"] == 1.0
    assert result["unsupported_labelled_rules"] == ["UNKNOWN"]


def test_corpus_rejects_rule_schema_without_supported_keys(tmp_path, balance_folder):
    copytree(balance_folder, tmp_path / "10k-a")
    csv = tmp_path / "mathematical_reasoning.csv"
    csv.write_text("rule,filing,concept\nCALCULATIONS,10k-a,Assets\n", encoding="utf-8")
    with pytest.raises(ValueError, match="No exact rule IDs"):
        run_corpus(csv, Labels("rule", "filing", "concept", None, "local"))
