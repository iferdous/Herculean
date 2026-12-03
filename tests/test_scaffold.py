from decimal import Decimal

import pytest

from herculean_audit import __version__
from herculean_audit.eval.inventory import inventory
from herculean_audit.explainer.budget import BudgetExceeded, BudgetLedger


def test_budget_reservations_survive_restart(tmp_path):
    assert __version__
    path = tmp_path / "budget.sqlite"
    ledger = BudgetLedger(path, Decimal("0.01"))
    call = ledger.reserve("mock", Decimal("0.01"))
    reopened = BudgetLedger(path, Decimal("0.01"))
    with pytest.raises(BudgetExceeded):
        reopened.reserve("mock", Decimal("0.01"))
    reopened.settle(call, Decimal("0.003"), 40, 10)
    assert ledger.committed_usd() == Decimal("0.003")


def test_inventory_matches_folder_labels(tmp_path):
    (tmp_path / "10k-a").mkdir()
    (tmp_path / "10k-b").mkdir()
    csv = tmp_path / "truth.csv"
    csv.write_text("rule,filing\nDQC_1,10k-a\nDQC_1,10k-a\n")
    result = inventory(csv, "rule", "filing")
    assert result.rows == 2
    assert result.rules == {"DQC_1": 2}
    assert result.zero_assertion_folders == ("10k-b",)
    csv.write_text("rule,filing\nDQC_1,unmapped\n")
    assert inventory(csv, "rule", "filing").zero_assertion_folders is None
