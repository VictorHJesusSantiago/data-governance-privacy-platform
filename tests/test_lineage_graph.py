"""Graph and service tests for tenant-scoped lineage impact analysis."""

from __future__ import annotations

import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from dgpp.lineage_graph import LineageGraph, MAX_LINEAGE_RECORDS
from dgpp.models import ConflictError, NotFoundError, ValidationError
from dgpp.service import GovernanceService


def edge(source: str, target: str) -> dict[str, str]:
    return {"source_dataset_id": source, "target_dataset_id": target}


class LineageGraphTests(unittest.TestCase):
    def test_empty_graph_has_no_impact(self):
        graph = LineageGraph.from_records([])
        result = graph.impact("isolated")
        self.assertEqual(0, result["upstream_count"])
        self.assertEqual(0, result["downstream_count"])
        self.assertFalse(result["historical_cycle_detected"])

    def test_chain_reports_both_directions_and_distances(self):
        graph = LineageGraph.from_records([edge("a", "b"), edge("b", "c"), edge("c", "d")])
        result = graph.impact("b")
        self.assertEqual([{"dataset_id": "a", "distance": 1}], result["upstream"])
        self.assertEqual([{"dataset_id": "c", "distance": 1}, {"dataset_id": "d", "distance": 2}], result["downstream"])
        self.assertEqual(1, result["direct_downstream_count"])
        self.assertEqual(3, result["edge_count"])

    def test_diamond_uses_shortest_distance_and_removes_duplicates(self):
        graph = LineageGraph.from_records([
            edge("a", "b"), edge("a", "c"), edge("b", "d"), edge("c", "d"), edge("a", "d"),
        ])
        self.assertEqual([
            {"dataset_id": "b", "distance": 1},
            {"dataset_id": "c", "distance": 1},
            {"dataset_id": "d", "distance": 1},
        ], graph.descendants("a"))
        self.assertEqual(["a", "d"], graph.shortest_path("a", "d"))

    def test_shortest_path_is_deterministic_and_handles_missing_routes(self):
        graph = LineageGraph.from_records([edge("a", "c"), edge("a", "b"), edge("b", "d"), edge("c", "d")])
        self.assertEqual(["a", "b", "d"], graph.shortest_path("a", "d"))
        self.assertEqual(["a"], graph.shortest_path("a", "a"))
        self.assertIsNone(graph.shortest_path("d", "a"))
        with self.assertRaises(ValidationError):
            graph.shortest_path("", "a")

    def test_duplicate_edges_are_deduplicated_and_rejected_as_new_edges(self):
        graph = LineageGraph.from_records([edge("a", "b"), edge("a", "b")])
        self.assertEqual(1, graph.edge_count)
        with self.assertRaises(ConflictError):
            graph.validate_new_edge("a", "b")

    def test_reverse_transitive_and_self_links_are_rejected(self):
        graph = LineageGraph.from_records([edge("a", "b"), edge("b", "c")])
        with self.assertRaises(ConflictError):
            graph.validate_new_edge("c", "a")
        with self.assertRaises(ValidationError):
            graph.validate_new_edge("a", "a")
        graph.validate_new_edge("a", "c")

    def test_existing_cycles_terminate_and_identify_only_actual_members(self):
        graph = LineageGraph.from_records([
            edge("a", "b"), edge("b", "a"), edge("b", "bridge"),
            edge("bridge", "c"), edge("c", "d"), edge("d", "c"), edge("d", "tail"),
        ])
        self.assertEqual(["a", "b", "c", "d"], graph.cycle_members())
        self.assertTrue(graph.impact("bridge")["historical_cycle_detected"])
        self.assertEqual(3, len(graph.descendants("bridge")))

    def test_self_loop_in_historical_data_is_detected(self):
        graph = LineageGraph.from_records([edge("a", "a"), edge("a", "b")])
        self.assertEqual(["a"], graph.cycle_members())
        self.assertEqual([{"dataset_id": "b", "distance": 1}], graph.descendants("a"))

    def test_bootstrap_lineage_does_not_create_dataset_edge(self):
        graph = LineageGraph.from_records([{"source_id": "source", "dataset_id": "a"}, edge("a", "b")])
        self.assertEqual(1, graph.edge_count)
        self.assertEqual([], graph.ancestors("a"))

    def test_invalid_records_and_graph_limit_fail_closed(self):
        with self.assertRaises(ValidationError):
            LineageGraph.from_records([{"source_dataset_id": "a"}])
        with self.assertRaises(ValidationError):
            LineageGraph.from_records(edge("a", str(i)) for i in range(MAX_LINEAGE_RECORDS + 1))

    def test_long_chain_does_not_exceed_recursion_limit(self):
        graph = LineageGraph.from_records(edge(str(i), str(i + 1)) for i in range(1_500))
        self.assertEqual(1_500, len(graph.descendants("0")))
        self.assertEqual([], graph.cycle_members())


class LineageServiceTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="dgpp-lineage-")
        self.service = GovernanceService(str(Path(self.temporary.name) / "demo.db"))
        self.addCleanup(self.temporary.cleanup)
        self.addCleanup(self.service.storage.close)
        token, _ = self.service.auth.login(self.service.accounts["admin"], "demo-only-2026")
        self.admin = self.service.principal(token)
        token, _ = self.service.auth.login(self.service.accounts["viewer-other"], "demo-only-2026")
        self.other = self.service.principal(token)
        source = self.service.create_source(self.admin, {"name": "Local source", "connector_id": "synthetic_csv"})
        self.datasets = []
        for name in ("First dataset", "Second dataset", "Third dataset"):
            item = self.service.create_dataset(self.admin, {
                "name": name, "source_id": source["id"],
                "fields": [{"name": "record_key", "type": "text", "classification": "internal"}],
            })
            self.datasets.append(item["id"])

    def link(self, source: str, target: str) -> dict:
        return self.service.create_lineage(self.admin, {
            "source_dataset_id": source, "target_dataset_id": target, "operation": "transform",
        })

    def test_impact_reads_all_saved_relations_and_preserves_audit(self):
        first, second, third = self.datasets
        self.link(first, second)
        self.link(second, third)
        result = self.service.lineage_dependency_summary(self.admin, first)
        self.assertEqual([second, third], [item["dataset_id"] for item in result["downstream"]])
        self.assertTrue(self.service.storage.verify_audit(self.admin.organization_id)[0])
        self.assertEqual("lineage.created", self.service.storage.audit_events(self.admin.organization_id)[-1]["action"])

    def test_cycle_and_duplicate_leave_no_extra_record_or_audit(self):
        first, second, third = self.datasets
        self.link(first, second)
        self.link(second, third)
        before = self.service.storage.organization_summary(self.admin.organization_id)
        with self.assertRaises(ConflictError):
            self.link(third, first)
        with self.assertRaises(ConflictError):
            self.link(first, second)
        self.assertEqual(before, self.service.storage.organization_summary(self.admin.organization_id))

    def test_other_organization_cannot_see_or_link_dataset(self):
        with self.assertRaises(NotFoundError):
            self.service.lineage_dependency_summary(self.other, self.datasets[0])
        with self.assertRaises(NotFoundError):
            self.link(self.datasets[0], "00000000-0000-4000-8000-000000000000")

    def test_simultaneous_reverse_links_cannot_create_cycle(self):
        first, second, _ = self.datasets
        def attempt(source, target):
            try:
                self.link(source, target)
                return "created"
            except ConflictError:
                return "conflict"
        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(executor.map(lambda pair: attempt(*pair), [(first, second), (second, first)]))
        self.assertCountEqual(["created", "conflict"], results)
        self.assertTrue(self.service.storage.verify_audit(self.admin.organization_id)[0])


if __name__ == "__main__":
    unittest.main()
