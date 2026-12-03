from pathlib import Path

import pytest

from herculean_audit.xbrl.source import load_source


@pytest.fixture
def balance_folder():
    return Path(__file__).parent / "fixtures" / "synthetic" / "balance"


@pytest.fixture
def balance_source(balance_folder):
    return load_source(balance_folder)
