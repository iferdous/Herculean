"""Build source pointers from parsed evidence without guessing filing anchors."""

from urllib.parse import urlsplit


def citations(report: dict, finding: dict) -> list[dict]:
    """Point to the audit input's exact XML location and verified filing source URL."""
    values = [
        {
            "key": "reported",
            "concept": finding["concept"],
            "line": finding["line"],
            "fact_id": finding["fact_id"],
            "value": finding["reported"],
        }
    ]
    for check in report["checks"]:
        if (
            check["parent_line"] == finding["line"]
            and check["role"] == finding["role"]
            and check["status"] == "failed"
        ):
            values.extend(
                {
                    "key": f"child-{index}",
                    "concept": child["concept"],
                    "line": child["line"],
                    "fact_id": child["fact_id"],
                    "value": child["value"],
                }
                for index, child in enumerate(check["children"], 1)
            )
            break
    source = report.get("source_url")
    record = urlsplit(source) if source else None
    url = source if record and record.scheme == "https" and record.netloc == "www.sec.gov" else None
    return [dict(value, filing_url=url) for value in values]
