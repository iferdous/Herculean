"""Build role-specific adjacency lists and identify unsupported networks."""

from collections import defaultdict
from dataclasses import dataclass

from herculean_audit.xbrl.model import Relationship

SUMMATION_ARCROLES = {
    "http://www.xbrl.org/2003/arcrole/summation-item",
    "https://xbrl.org/2023/arcrole/summation-item",
}


@dataclass
class CalculationNetwork:
    """One role and arcrole's effective relationships and network problems."""

    role: str
    arcrole: str
    edges: dict[str, list[Relationship]]
    ambiguous: set[str]
    cyclic: set[str]


def _cycle_nodes(edges: dict[str, list[Relationship]]) -> set[str]:
    # Two iterative passes avoid both recursion limits and a graph walk per parent.
    children = {parent: [arc.child for arc in arcs] for parent, arcs in edges.items()}
    parents: dict[str, list[str]] = defaultdict(list)
    for parent, successors in children.items():
        for child in successors:
            parents[child].append(parent)

    visited = set()
    finished = []
    for start in children:
        pending = [(start, False)]
        while pending:
            node, done = pending.pop()
            if done:
                finished.append(node)
            elif node not in visited:
                visited.add(node)
                pending.append((node, True))
                pending.extend((child, False) for child in children.get(node, ()))

    cyclic = set()
    assigned = set()
    for start in reversed(finished):
        if start in assigned:
            continue
        component = {start}
        assigned.add(start)
        pending_nodes = [start]
        while pending_nodes:
            for parent in parents.get(pending_nodes.pop(), ()):
                if parent not in assigned:
                    assigned.add(parent)
                    component.add(parent)
                    pending_nodes.append(parent)
        if len(component) > 1 or start in children.get(start, ()):
            cyclic.update(component)
    return cyclic


def networks(relationships: tuple[Relationship, ...]) -> list[CalculationNetwork]:
    """Apply arc priority and prohibition, keeping each role and arcrole independent."""
    candidates: dict[tuple, list[Relationship]] = defaultdict(list)
    grouped: dict[tuple, dict[str, list[Relationship]]] = defaultdict(lambda: defaultdict(list))
    ambiguities: dict[tuple, set[str]] = defaultdict(set)
    for arc in relationships:
        if arc.kind == "cal" and arc.arcrole in SUMMATION_ARCROLES:
            candidates[arc.role, arc.arcrole, arc.parent, arc.child].append(arc)
    for (role, arcrole, parent, _), arcs in sorted(candidates.items()):
        priority = max(arc.priority for arc in arcs)
        active = [arc for arc in arcs if arc.priority == priority]
        if any(arc.prohibited for arc in active):
            continue
        grouped[role, arcrole][parent].append(min(active, key=lambda arc: arc.order))
        if len({arc.weight for arc in active}) > 1:
            ambiguities[role, arcrole].add(parent)
    return [
        CalculationNetwork(
            role, arcrole, dict(edges), ambiguities[role, arcrole], _cycle_nodes(edges)
        )
        for (role, arcrole), edges in sorted(grouped.items())
    ]
