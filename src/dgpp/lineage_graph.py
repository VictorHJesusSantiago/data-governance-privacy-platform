"""Bounded dataset-lineage graph operations for operational impact review."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from typing import Any, Iterable, Mapping

from .models import ConflictError, ValidationError


MAX_LINEAGE_RECORDS = 10_000


@dataclass(frozen=True, slots=True)
class LineageGraph:
    """Immutable dataset adjacency lists built from tenant-scoped metadata."""

    outgoing: Mapping[str, tuple[str, ...]]
    incoming: Mapping[str, tuple[str, ...]]
    edge_count: int

    @classmethod
    def from_records(cls, records: Iterable[Mapping[str, Any]]) -> "LineageGraph":
        """Index valid dataset edges and ignore source-to-dataset bootstrap rows."""

        outgoing: dict[str, set[str]] = {}
        incoming: dict[str, set[str]] = {}
        examined = 0
        for record in records:
            examined += 1
            if examined > MAX_LINEAGE_RECORDS:
                raise ValidationError("lineage graph exceeds the supported record limit")
            source = record.get("source_dataset_id")
            target = record.get("target_dataset_id")
            if source is None and isinstance(record.get("source_id"), str):
                continue
            if not isinstance(source, str) or not source or not isinstance(target, str) or not target:
                raise ValidationError("stored dataset lineage record is invalid")
            outgoing.setdefault(source, set()).add(target)
            incoming.setdefault(target, set()).add(source)
        outgoing_lists = {key: tuple(sorted(value)) for key, value in outgoing.items()}
        incoming_lists = {key: tuple(sorted(value)) for key, value in incoming.items()}
        count = sum(len(neighbors) for neighbors in outgoing_lists.values())
        return cls(outgoing=outgoing_lists, incoming=incoming_lists, edge_count=count)

    def descendants(self, dataset_id: str) -> list[dict[str, Any]]:
        """Return shortest downstream distances, handling historical cycles safely."""

        return self._walk(dataset_id, self.outgoing)

    def ancestors(self, dataset_id: str) -> list[dict[str, Any]]:
        """Return shortest upstream distances without repeating a dataset."""

        return self._walk(dataset_id, self.incoming)

    @staticmethod
    def _walk(start: str, adjacency: Mapping[str, tuple[str, ...]]) -> list[dict[str, Any]]:
        """Breadth-first traversal visits each reachable dataset at most once."""

        if not isinstance(start, str) or not start:
            raise ValidationError("dataset id is required")
        distances = {start: 0}
        queue = deque([start])
        while queue:
            current = queue.popleft()
            for neighbor in adjacency.get(current, ()):
                if neighbor not in distances:
                    distances[neighbor] = distances[current] + 1
                    queue.append(neighbor)
        return [
            {"dataset_id": identifier, "distance": distance}
            for identifier, distance in sorted(distances.items(), key=lambda item: (item[1], item[0]))
            if identifier != start
        ]

    def validate_new_edge(self, source: str, target: str) -> None:
        """Reject duplicate and cyclic edges against the complete loaded graph."""

        if not source or not target:
            raise ValidationError("source and target datasets are required")
        if source == target:
            raise ValidationError("lineage source and target must be different datasets")
        if target in self.outgoing.get(source, ()):
            raise ConflictError("lineage relationship already exists")
        reachable = {item["dataset_id"] for item in self.descendants(target)}
        if source in reachable:
            raise ConflictError("lineage relationship would create a cycle")

    def shortest_path(self, source: str, target: str) -> list[str] | None:
        """Find a deterministic shortest path, including both endpoints."""

        if not isinstance(source, str) or not source or not isinstance(target, str) or not target:
            raise ValidationError("source and target datasets are required")
        queue = deque([source])
        parents: dict[str, str | None] = {source: None}
        while queue and target not in parents:
            current = queue.popleft()
            for neighbor in self.outgoing.get(current, ()):
                if neighbor not in parents:
                    parents[neighbor] = current
                    queue.append(neighbor)
        if target not in parents:
            return None
        path: list[str] = []
        cursor: str | None = target
        while cursor is not None:
            path.append(cursor)
            cursor = parents[cursor]
        path.reverse()
        return path

    def cycle_members(self) -> list[str]:
        """Return nodes in cyclic strongly connected components, without recursion."""

        nodes = set(self.outgoing) | set(self.incoming)
        visited: set[str] = set()
        finish_order: list[str] = []
        for start in sorted(nodes):
            if start in visited:
                continue
            visited.add(start)
            stack = [(start, iter(self.outgoing.get(start, ())))]
            while stack:
                node, neighbors = stack[-1]
                neighbor = next(neighbors, None)
                if neighbor is None:
                    finish_order.append(node)
                    stack.pop()
                elif neighbor not in visited:
                    visited.add(neighbor)
                    stack.append((neighbor, iter(self.outgoing.get(neighbor, ()))))
        assigned: set[str] = set()
        cyclic: set[str] = set()
        for start in reversed(finish_order):
            if start in assigned:
                continue
            component: set[str] = {start}
            assigned.add(start)
            pending = [start]
            while pending:
                node = pending.pop()
                for neighbor in self.incoming.get(node, ()):
                    if neighbor not in assigned:
                        assigned.add(neighbor)
                        component.add(neighbor)
                        pending.append(neighbor)
            if len(component) > 1 or start in self.outgoing.get(start, ()):
                cyclic.update(component)
        return sorted(cyclic)

    def impact(self, dataset_id: str) -> dict[str, Any]:
        """Summarize upstream and downstream dependencies for human review."""

        upstream = self.ancestors(dataset_id)
        downstream = self.descendants(dataset_id)
        return {
            "dataset_id": dataset_id,
            "upstream": upstream,
            "downstream": downstream,
            "upstream_count": len(upstream),
            "downstream_count": len(downstream),
            "direct_upstream_count": sum(item["distance"] == 1 for item in upstream),
            "direct_downstream_count": sum(item["distance"] == 1 for item in downstream),
            "edge_count": self.edge_count,
            "historical_cycle_detected": bool(self.cycle_members()),
            "interpretation": "Recorded metadata only; review the impact with responsible people.",
        }
