"""US-GAAP balance identity checks derived from DQC US 0004."""

from decimal import Decimal, localcontext

from herculean_audit.calcgraph.intervals import ARITHMETIC_PRECISION, ZERO
from herculean_audit.calcgraph.walk import numeric_groups, select_numeric
from herculean_audit.xbrl.model import Filing

from .model import Finding
from .taxonomy import is_standard, local_name

VERSION = "dqc-v31.0.6-2023-preview.1"
IDENTITIES = (
    ("DQC.US.0004.16", "Assets", ("LiabilitiesAndStockholdersEquity",)),
    ("DQC.US.0004.9280", "Assets", ("AssetsCurrent", "AssetsNoncurrent")),
    ("DQC.US.0004.9281", "Liabilities", ("LiabilitiesCurrent", "LiabilitiesNoncurrent")),
)


def balance_findings(filing: Filing) -> list[Finding]:
    """Check the supported identities where USD facts exist in the same context."""
    results = []
    grouped = numeric_groups(filing)
    with localcontext() as ctx:
        ctx.prec = ARITHMETIC_PRECISION
        for rule, target, components in IDENTITIES:
            for concept, target_groups in grouped.items():
                if not is_standard(concept, "us-gaap", target):
                    continue
                namespace = concept.rsplit("}", 1)[0] + "}"
                for key, targets in target_groups.items():
                    if key[1] != (("{http://www.xbrl.org/2003/iso4217}USD",), ()):
                        continue
                    observations = [
                        targets,
                        *(grouped.get(namespace + name, {}).get(key, []) for name in components),
                    ]
                    selected = [select_numeric(facts) for facts in observations]
                    if any(item is None for item in selected):
                        continue
                    target_fact, *children = [item.fact for item in selected]
                    accuracies = [
                        f.decimals for f in [target_fact, *children] if f.decimals != "INF"
                    ]
                    tolerance = Decimal(2).scaleb(-min(accuracies)) if accuracies else ZERO
                    expected = sum((fact.value for fact in children), ZERO)
                    reported = target_fact.value
                    if abs(reported - expected) > tolerance:
                        results.append(
                            Finding(
                                rule,
                                VERSION,
                                concept,
                                filing.labels.get(concept, local_name(concept)),
                                target_fact.context_id,
                                target_fact.unit_id,
                                target_fact.id,
                                target_fact.line,
                                reported,
                                expected,
                                reported - expected,
                                tolerance,
                                f"Reported {target} differs from {' plus '.join(components)}.",
                            )
                        )
    return results
