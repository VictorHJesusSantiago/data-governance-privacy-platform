"""Lineage impact graph and organization-scoped service tests."""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from dgpp.lineage_impact import analyze_lineage, build_graph, cyclic_components, shortest_paths
from dgpp.models import NotFoundError
from dgpp.service import GovernanceService


def record(identifier):
    return {'id': identifier, 'name': 'Synthetic ' + identifier}


def edge(source, target):
    return {'source_dataset_id': source, 'target_dataset_id': target}


class LineageGraphTests(unittest.TestCase):
    def test_chain_returns_upstream_and_downstream_shortest_paths(self):
        datasets = [record(name) for name in 'abcd']
        edges = [edge('a', 'b'), edge('b', 'c'), edge('c', 'd')]
        result = analyze_lineage('b', datasets, edges, {'datasets': 4, 'lineage': 3})
        self.assertEqual([{'dataset_id': 'a', 'hops': 1, 'path': ['b', 'a']}], result['upstream'])
        self.assertEqual(['c', 'd'], [item['dataset_id'] for item in result['downstream']])
        self.assertEqual(['b', 'c', 'd'], result['downstream'][1]['path'])
        self.assertEqual([], result['cycles'])
        self.assertEqual({}, result['truncated_collections'])

    def test_shortest_path_is_deterministic_when_routes_tie(self):
        graph = {'a': {'c', 'b'}, 'b': {'d'}, 'c': {'d'}, 'd': set()}
        self.assertEqual(['a', 'b', 'd'], shortest_paths(graph, 'a')['d'])

    def test_cycles_are_reported_only_when_connected_to_selected_node(self):
        datasets = [record(name) for name in 'abcdef']
        edges = [edge('a', 'b'), edge('b', 'c'), edge('c', 'b'), edge('e', 'f'), edge('f', 'e')]
        result = analyze_lineage('a', datasets, edges, {})
        self.assertEqual([['b', 'c']], result['cycles'])
        self.assertEqual(['b', 'c'], [item['dataset_id'] for item in result['downstream']])
        self.assertEqual([], result['upstream'])

    def test_cycle_including_origin_does_not_repeat_origin_as_affected(self):
        result = analyze_lineage('a', [record('a'), record('b')], [edge('a', 'b'), edge('b', 'a')], {})
        self.assertEqual([['a', 'b']], result['cycles'])
        self.assertEqual(['b'], [item['dataset_id'] for item in result['downstream']])
        self.assertEqual(['b'], [item['dataset_id'] for item in result['upstream']])

    def test_duplicate_edges_are_not_counted_twice(self):
        result = analyze_lineage('a', [record('a'), record('b')], [edge('a', 'b'), edge('a', 'b')], {})
        self.assertEqual(1, result['examined_edge_count'])
        self.assertEqual(1, len(result['downstream']))

    def test_dangling_and_malformed_edges_are_counted(self):
        datasets = [record('a'), record('b')]
        edges = [edge('a', 'missing'), edge('a', None), edge('a', 'b'), {'source_id': 'fixture', 'dataset_id': 'a'}]
        forward, reverse, ignored = build_graph(datasets, edges)
        self.assertEqual(2, ignored)
        self.assertEqual({'b'}, forward['a'])
        self.assertEqual({'a'}, reverse['b'])

    def test_truncation_in_either_collection_is_explicit(self):
        result = analyze_lineage('a', [record('a')], [], {'datasets': 501, 'lineage': 700})
        self.assertEqual({'examined': 1, 'total': 501}, result['truncated_collections']['datasets'])
        self.assertEqual({'examined': 0, 'total': 700}, result['truncated_collections']['lineage'])

    def test_unknown_origin_is_rejected(self):
        with self.assertRaises(ValueError):
            analyze_lineage('missing', [record('a')], [], {})

    def test_long_graph_does_not_use_python_recursion(self):
        graph = {str(i): {str(i + 1)} for i in range(1200)}
        graph['1200'] = set()
        self.assertEqual([], cyclic_components(graph))
        self.assertEqual(1201, len(shortest_paths(graph, '0')))

    def test_self_loop_is_a_cycle_even_if_not_created_by_the_ui(self):
        self.assertEqual([['a']], cyclic_components({'a': {'a'}}))

    def test_result_does_not_copy_catalog_names(self):
        result = analyze_lineage('a', [record('a'), record('b')], [edge('a', 'b')], {})
        self.assertNotIn('Synthetic', str(result))
        self.assertIn('review change impact', result['interpretation'])


class LineageServiceTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.service = GovernanceService(str(Path(self.temporary.name) / 'lineage.db'))
        token, _ = self.service.auth.login('cedar-steward', 'demo-only-2026')
        self.steward = self.service.principal(token)
        token, _ = self.service.auth.login('birch-viewer', 'demo-only-2026')
        self.other = self.service.principal(token)
        source = self.service.create_source(self.steward, {'name': 'Fixture source', 'connector_id': 'synthetic_csv', 'owner': 'Demo steward'})
        self.datasets = [self.service.create_dataset(self.steward, {
            'name': 'Dataset ' + suffix,
            'source_id': source['id'],
            'fields': [{'name': 'record_key', 'type': 'identifier', 'classification': 'internal'}],
        }) for suffix in ('Alpha', 'Beta', 'Gamma')]

    def tearDown(self):
        self.service.storage.close()
        self.temporary.cleanup()

    def test_service_follows_recorded_lineage(self):
        a, b, c = [item['id'] for item in self.datasets]
        self.service.create_lineage(self.steward, {'source_dataset_id': a, 'target_dataset_id': b, 'operation': 'transform'})
        self.service.create_lineage(self.steward, {'source_dataset_id': b, 'target_dataset_id': c, 'operation': 'transform'})
        result = self.service.lineage_impact(self.steward, {'dataset_id': a})
        self.assertEqual([b, c], [item['dataset_id'] for item in result['downstream']])
        self.assertEqual([a, b, c], result['downstream'][1]['path'])
        self.assertEqual(0, result['ignored_dangling_edges'])

    def test_other_organization_cannot_analyze_foreign_dataset(self):
        with self.assertRaises(NotFoundError):
            self.service.lineage_impact(self.other, {'dataset_id': self.datasets[0]['id']})

    def test_existing_source_edges_do_not_create_false_dataset_edges(self):
        result = self.service.lineage_impact(self.steward, {'dataset_id': self.datasets[0]['id']})
        self.assertEqual(0, result['examined_edge_count'])
        self.assertEqual([], result['downstream'])
        self.assertEqual(0, result['ignored_dangling_edges'])


if __name__ == '__main__':
    unittest.main()
