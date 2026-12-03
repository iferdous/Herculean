import json
from pathlib import Path
from runpy import run_path

ROOT = Path(__file__).resolve().parents[1]
replay = run_path(str(ROOT / "scripts" / "replay_use_cases.py"))["replay"]


def test_public_case_snapshot_records_three_distinct_reasons_and_matches():
    cases = json.loads((ROOT / "examples/use-cases.json").read_text())
    snapshot = json.loads((ROOT / "frontend/src/use-cases.json").read_text())
    outputs = replay(cases)
    assert json.loads(json.dumps(outputs)) == snapshot

    expected = {
        "rtb-digital": "unit",
        "sec-share-scale": "numeric value",
        "apple-period": "period",
    }
    for case in outputs:
        original, corrected = case["observations"]
        assert original["status"] == "review"
        assert len(original["reasons"]) == 1
        assert expected[case["id"]] in original["reasons"][0]
        assert corrected["status"] == "matched"
