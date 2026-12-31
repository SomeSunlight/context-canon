"""I2 generic graph contract: identity, occurrence, scope, traversal and uncertainty."""
import unittest

from contextcanon.dependency_core import (
    Availability, BoundaryReason, Coverage, DependencyGraph, Direction, Edge,
    EdgeBinding, GraphError, ObjectId, OccurrenceId, Selection, Vertex,
)


def oid(kind, namespace, identity):
    return ObjectId(kind, namespace, identity)


def vertex(identity, scope="repo-a", slot="authored", revision="rev-1", *,
           owner=None, label=None, aliases=(), availability=Availability.KNOWN):
    return Vertex(OccurrenceId(identity, scope, slot, revision),
                  label or identity.local_id, availability, owner, aliases=aliases)


class DependencyCoreTests(unittest.TestCase):
    def setUp(self):
        self.a = oid("context", "node", "A")
        self.b = oid("context", "node", "B")
        self.rule = oid("rule", "B", "R#17")
        self.unknown = oid("context", "node", "unknown")
        self.va = vertex(self.a)
        self.vb = vertex(self.b, "repo-b", revision="new")
        self.old_b = vertex(self.b, slot="accepted-A", revision="old", owner=self.a)
        self.vr = vertex(self.rule, "repo-b", owner=self.b, aliases=("DW#17",))
        self.old_r = vertex(self.rule, slot="accepted-A", revision="old",
                            owner=self.a, aliases=("DW#17",))
        self.missing = vertex(self.unknown, scope="repo-c", revision=None,
                              availability=Availability.UNKNOWN)
        self.coverage = (
            Coverage("repo-a", Availability.KNOWN, "snapshot-a"),
            Coverage("repo-b", Availability.KNOWN, "snapshot-b"),
            Coverage("repo-c", Availability.UNKNOWN, reason="not loaded"),
        )
        self.vertices = (self.va, self.vb, self.old_b, self.vr, self.old_r, self.missing)
        self.edges = (
            Edge("repo-a", "parent-a", "parent", self.va.identity, self.old_b.identity,
                 EdgeBinding("confirmed-a", "old", "export")),
            Edge("repo-a", "topic-a", "navigation", self.va.identity, self.old_b.identity),
            Edge("repo-a", "contains-old-r", "contains", self.old_b.identity, self.old_r.identity),
            Edge("repo-b", "contains-r", "contains", self.vb.identity, self.vr.identity),
            Edge("repo-a", "reference-unknown", "reference", self.old_b.identity, self.missing.identity),
            Edge("repo-a", "loop", "navigation", self.old_b.identity, self.va.identity),
        )
        self.graph = DependencyGraph(self.vertices, self.edges, self.coverage)
        self.all = Selection(frozenset(("repo-a", "repo-b", "repo-c")))

    def test_stable_address_roundtrip_and_occurrences(self):
        weird = ObjectId("resource", "a/b + Zürich", "R:#17/100%")
        self.assertEqual(weird, ObjectId.parse(weird.address))
        occurrence = OccurrenceId(weird, "repo/1", "accepted#old", "sha256:abc")
        self.assertEqual(occurrence, OccurrenceId.parse(occurrence.address))
        self.assertEqual(self.missing.identity, OccurrenceId.parse(self.missing.identity.address))
        for bad in ("cc:rule/a/%zz", "cc:rule/a/%FF", "cc:rule/a/x/y", "cc:Rule/a/x"):
            with self.assertRaises(GraphError):
                ObjectId.parse(bad)
        view = self.graph.select(self.all)
        self.assertEqual({self.vb, self.old_b}, set(view.occurrences(self.b)))
        self.assertEqual((self.old_b,), view.lookup(self.old_b.identity.address))
        self.assertEqual({self.vr, self.old_r}, set(view.lookup("DW#17")))

    def test_scope_and_view_filters_independent(self):
        a = self.graph.select(Selection(frozenset(("repo-a", "repo-b")), frozenset((self.a,))))
        self.assertEqual({self.va, self.old_b, self.old_r}, set(a.vertices()))
        self.assertEqual((self.old_r,), a.vertices(kinds=frozenset(("rule",))))
        self.assertEqual((self.old_r,), a.lookup("DW#17"))
        self.assertEqual(3, len(a.vertices()))  # filtering never changes selection
        self.assertEqual(4, len(a.edges()))
        self.assertEqual(5, len(a.edges(incident=True)))
        with self.assertRaises(GraphError):
            self.graph.select(Selection(frozenset(("not-authorized",))))

    def test_stable_bfs_parallel_edges_cycles_and_unknown(self):
        view = self.graph.select(self.all)
        walk = view.traverse(self.va.identity, direction=Direction.OUTGOING)
        self.assertEqual([self.va.identity, self.old_b.identity,
                          self.old_r.identity, self.missing.identity],
                         [v.identity for v in walk.visits])
        self.assertEqual([0, 1, 2, 2], [v.depth for v in walk.visits])
        self.assertEqual(5, len(walk.edges))
        self.assertFalse(walk.truncated)
        self.assertFalse(walk.complete)
        self.assertEqual(BoundaryReason.UNKNOWN, walk.boundaries[0].reason)
        reversed_graph = DependencyGraph(reversed(self.vertices), reversed(self.edges),
                                         reversed(self.coverage))
        self.assertEqual(walk, reversed_graph.select(self.all).traverse(
            self.va.identity, direction=Direction.OUTGOING))

    def test_directions_scope_boundaries_and_limits(self):
        view = self.graph.select(Selection(frozenset(("repo-a",))))
        parents = view.traverse(self.va.identity, direction=Direction.OUTGOING,
                                kinds=frozenset(("parent",)))
        self.assertTrue(parents.complete)
        self.assertEqual([self.va.identity, self.old_b.identity],
                         [v.identity for v in parents.visits])
        incoming = view.traverse(self.old_b.identity, direction=Direction.INCOMING,
                                 kinds=frozenset(("parent",)))
        self.assertEqual([self.old_b.identity, self.va.identity],
                         [v.identity for v in incoming.visits])
        result = view.traverse(self.va.identity, direction=Direction.BOTH)
        self.assertTrue(any(b.reason == BoundaryReason.OUTSIDE_SELECTION for b in result.boundaries))
        for kwargs, reason in (({"max_depth": 0}, BoundaryReason.DEPTH_LIMIT),
                               ({"max_nodes": 1}, BoundaryReason.NODE_LIMIT),
                               ({"max_edges": 1}, BoundaryReason.EDGE_LIMIT)):
            walk = view.traverse(self.va.identity, direction=Direction.OUTGOING, **kwargs)
            self.assertTrue(walk.truncated)
            self.assertFalse(walk.complete)
            self.assertTrue(any(b.reason == reason for b in walk.boundaries))
        # A restrictive lens cannot cause an unbounded scan of high-degree nodes.
        walk = view.traverse(self.va.identity, direction=Direction.OUTGOING,
                             kinds=frozenset(("other",)), max_edges=1)
        self.assertTrue(walk.truncated)
        self.assertEqual(BoundaryReason.EDGE_LIMIT, walk.boundaries[0].reason)

    def test_search_reports_ambiguity_coverage_and_limit(self):
        result = self.graph.select(self.all).search("dw#17", limit=1)
        self.assertTrue(result.truncated)
        self.assertEqual(1, len(result.matches))
        self.assertEqual(self.coverage, result.coverage)
        result = self.graph.select(self.all).search("dw#17")
        self.assertEqual({self.vr, self.old_r}, set(result.matches))
        self.assertFalse(result.truncated)

    def test_strict_graph_invariants_and_independent_baselines(self):
        binding = self.edges[0].binding
        self.assertEqual("confirmed-a", binding.source_revision)
        self.assertNotEqual(binding.source_revision, self.va.identity.revision)
        self.assertEqual("old", binding.target_revision)
        with self.assertRaises(GraphError):
            DependencyGraph((*self.vertices, self.va), self.edges, self.coverage)
        with self.assertRaises(GraphError):
            DependencyGraph(self.vertices, (*self.edges, self.edges[0]), self.coverage)
        with self.assertRaisesRegex(GraphError, "explicitly observed"):
            DependencyGraph(self.vertices[:-1], self.edges, self.coverage)
        with self.assertRaises(GraphError):
            Vertex(OccurrenceId(self.a, "repo-a", "missing", None), "known?")
        with self.assertRaises(GraphError):
            Coverage("repo-c", Availability.UNKNOWN)
        with self.assertRaises(GraphError):
            self.graph.select(self.all).traverse(self.va.identity, direction=Direction.OUTGOING,
                                                 max_nodes=0)


if __name__ == "__main__":
    unittest.main()
