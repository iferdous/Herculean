import json
import sys
from shutil import copytree

import pytest

from herculean_audit.review.batch import build_review_queue
from herculean_audit.review.cli import main


def test_batch_records_clear_findings_skips_and_invalid_inputs(balance_folder, tmp_path):
    clear = copytree(balance_folder, tmp_path / "clear")
    source = next(clear.glob("*_htm.xml"))
    source.write_bytes(source.read_bytes().replace(b"1234000", b"1230000"))
    inconclusive = copytree(clear, tmp_path / "incomplete")
    next(inconclusive.glob("*_cal.xml")).unlink()
    invalid = tmp_path / "invalid"
    review_queue = build_review_queue([clear, balance_folder, inconclusive, invalid])

    assert review_queue["counts"] == {"clear": 1, "review": 1, "inconclusive": 1, "invalid": 1}
    clear_entry, review, incomplete, invalid_entry = review_queue["filings"]
    assert clear_entry["status"] == "clear"
    assert review["findings"][0]["difference"] == "4000"
    assert review["calculation_exceptions"][0]["parent_line"] == 13
    assert len(review["filing_hash"]) == 64
    assert incomplete["issues"] == ["No calculation linkbase supplied"]
    assert "Filing directory does not exist" in invalid_entry["error"]


def test_batch_cli_writes_every_output_before_returning_review_status(
    balance_folder, tmp_path, monkeypatch
):
    target = tmp_path / "queue" / "audit.json"
    monkeypatch.setattr(
        sys, "argv", ["herculean-review", str(balance_folder), "--output", str(target)]
    )
    with pytest.raises(SystemExit) as exc:
        main()
    assert exc.value.code == 1
    assert json.loads(target.read_text())["counts"]["review"] == 1
