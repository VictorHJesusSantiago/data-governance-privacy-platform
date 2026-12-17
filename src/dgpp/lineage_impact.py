"""Bounded lineage traversal for human review of downstream change impact."""
from __future__ import annotations

from collections import deque
from typing import Any, Mapping, Sequence


def build_graph(datasets: Sequence[Mapping[str, Any]], lineage: Sequence[Mapping[str, Any]]) -> tuple[dict[str, set[str]], dict[str, set[str]], int]:
    """Use dataset-to-dataset edges whose endpoints are in the snapshot."""
    identifiers = {item['id'] for item in datasets if isinstance(item.get('id'), str)}
    forward = {identifier: set() for identifier in identifiers}
    reverse = {identifier: set() for identifier in identifiers}
    ignored = 0
    for edge in lineage:
        source = edge.get('source_dataset_id')
        target = edge.get('target_dataset_id')
        if source is None and target is None:
            continue
        if not isinstance(source, str) or not isinstance(target, str):
            ignored += 1
            continue
        if source not in identifiers or target not in identifiers:
            ignored += 1
            continue
        forward[source].add(target)
        reverse[target].add(source)
    return forward, reverse, ignored


def shortest_paths(graph: Mapping[str, set[str]], start: str) -> dict[str, list[str]]:
    """Find deterministic shortest paths, including the zero-length origin."""
    paths = {start: [start]}
    queue = deque([start])
    while queue:
        current = queue.popleft()
        for neighbor in sorted(graph.get(current, ())):
            if neighbor not in paths:
                paths[neighbor] = [*paths[current], neighbor]
                queue.append(neighbor)
    return paths


def cyclic_components(graph: Mapping[str, set[str]]) -> list[list[str]]:
    """Find strongly connected components without recursive stack growth."""
    visited: set[str] = set()
    finish: list[str] = []
    for start in sorted(graph):
        if start in visited:
            continue
        visited.add(start)
        stack = [(start, iter(sorted(graph.get(start, ()))))]
        while stack:
            vertex, neighbors = stack[-1]
            try:
                neighbor = next(neighbors)
            except StopIteration:
                finish.append(vertex)
                stack.pop()
                continue
            if neighbor not in visited:
                visited.add(neighbor)
                stack.append((neighbor, iter(sorted(graph.get(neighbor, ())))))
    reverse: dict[str, set[str]] = {vertex: set() for vertex in graph}
    for source, neighbors in graph.items():
        for target in neighbors:
            reverse.setdefault(target, set()).add(source)
    assigned: set[str] = set()
    components: list[list[str]] = []
    for start in reversed(finish):
        if start in assigned:
            continue
        members: list[str] = []
        pending = [start]
        assigned.add(start)
        while pending:
            vertex = pending.pop()
            members.append(vertex)
            for neighbor in sorted(reverse.get(vertex, ()), reverse=True):
                if neighbor not in assigned:
                    assigned.add(neighbor)
                    pending.append(neighbor)
        if len(members) > 1 or start in graph.get(start, ()):
            components.append(sorted(members))
    return sorted(components)


def _summarize_paths(paths: Mapping[str, list[str]], start: str) -> list[dict[str, Any]]:
    entries = []
    for identifier, path in paths.items():
        if identifier == start:
            continue
        entries.append({'dataset_id': identifier, 'hops': len(path) - 1, 'path': path})
    return sorted(entries, key=lambda entry: (entry['hops'], entry['dataset_id']))


def analyze_lineage(dataset_id: str, datasets: Sequence[Mapping[str, Any]], lineage: Sequence[Mapping[str, Any]], totals: Mapping[str, int]) -> dict[str, Any]:
    """Describe reachable datasets and cycles, with snapshot limitations."""
    forward, reverse, ignored = build_graph(datasets, lineage)
    if dataset_id not in forward:
        raise ValueError('dataset is outside the lineage snapshot')
    downstream = shortest_paths(forward, dataset_id)
    upstream = shortest_paths(reverse, dataset_id)
    relevant = set(downstream) | set(upstream)
    components = [component for component in cyclic_components(forward) if relevant.intersection(component)]
    sampled = {'datasets': len(datasets), 'lineage': len(lineage)}
    truncated = {
        key: {'examined': sampled[key], 'total': totals.get(key, 0)}
        for key in sampled
        if totals.get(key, 0) > sampled[key]
    }
    edges = sum(len(neighbors) for neighbors in forward.values())
    return {
        'dataset_id': dataset_id,
        'downstream': _summarize_paths(downstream, dataset_id),
        'upstream': _summarize_paths(upstream, dataset_id),
        'cycles': components,
        'examined_dataset_count': len(forward),
        'examined_edge_count': edges,
        'ignored_dangling_edges': ignored,
        'truncated_collections': truncated,
        'interpretation': 'Catalog lineage evidence only; review change impact with responsible people.',
    }
