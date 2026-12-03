import csv
from shutil import copytree

from herculean_audit.eval.snapshot import CALCULATION_CODE, evaluate_snapshot

DETAIL = """
The sum of these child components is 1,230,000.
Total Element : d:Assets
Total Value : 1,234,000
Total period : 2023-09-30
Dimensions :
Unit of Total : USD
"""


def test_snapshot_measures_exact_sums_and_preserves_uncovered_assertions(tmp_path, balance_folder):
    copytree(balance_folder, tmp_path / "10k-demo")
    path = tmp_path / "mathematical_reasoning.csv"
    row = {
        "assertion.code": CALCULATION_CODE,
        "assertion.detail": DETAIL,
        "folder_name": "10k-demo",
        "report.accession": "0000000001-23-000001",
        "report.base-taxonomy": "US GAAP 2023",
        "report.sec-url": "https://www.sec.gov/example",
    }
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(row))
        writer.writeheader()
        writer.writerow(row)
        writer.writerow({**row, "assertion.code": "DQC.US.0117.9574"})
    result = evaluate_snapshot(path)
    assert result["label_rows"] == 2
    assert result["family_results"]["DQC.US.0126"] == {
        "labels": 1,
        "in_scope": 1,
        "recovered": 1,
    }
    assert result["family_results"]["DQC.US.0117"]["outside_scope"] == 1
    assert result["calculation_expected_sum_matches"] == 1
    assert result["calculation_example"]["difference"] == "4000"


def test_snapshot_excludes_mixed_accessions_in_one_folder(tmp_path):
    path = tmp_path / "mathematical_reasoning.csv"
    row = {
        "assertion.code": CALCULATION_CODE,
        "assertion.detail": DETAIL,
        "folder_name": "10k-mixed",
        "report.accession": "0000000001-23-000001",
        "report.base-taxonomy": "US GAAP 2023",
        "report.sec-url": "https://www.sec.gov/example",
    }
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(row))
        writer.writeheader()
        writer.writerow(row)
        writer.writerow({**row, "report.accession": "0000000001-23-000002"})
    assert evaluate_snapshot(path)["family_results"]["DQC.US.0126"]["ambiguous_accession"] == 2
