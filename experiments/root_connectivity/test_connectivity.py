"""EXP010 independent fictional root-graph/cluster-bootstrap controls."""

from dataclasses import replace
from itertools import product
import random
import unittest

from connectivity import (audit_connectivity, boundary_word_f1,
                          cluster_bootstrap_delta, component_bucket,
                          connected_row_groups)
from preflight import (AuditedWord, ReviewedAlias, ReviewedWord,
                       paired_bootstrap_delta)


def reviewed(identifier, roots, formation="compound"):
    text = f"fictional_{identifier}"
    return ReviewedWord(identifier, text, tuple(roots), (len(text)//2,) if formation == "compound" else (), formation)


def synthetic_blocks(groups=30, compound_each=12, controls_each=2):
    words=[]
    for c in range(groups):
        roots=[f"root_{c:03d}_{i}" for i in range(3)]
        for j in range(compound_each):
            words.append(reviewed(f"c{c:03d}-{j:02d}", (roots[j%3],roots[(j+1)%3])))
        for j in range(controls_each):
            words.append(reviewed(f"r{c:03d}-{j:02d}", (roots[j%3],),"root"))
    return tuple(words)


def independently_reachable(root_sets):
    """Quadratic BFS oracle independent of union-find implementation."""
    adj=[set() for _ in root_sets]
    for i in range(len(root_sets)):
        for j in range(i+1,len(root_sets)):
            if set(root_sets[i]) & set(root_sets[j]):
                adj[i].add(j)
                adj[j].add(i)
    unseen=set(range(len(root_sets)))
    groups=[]
    while unseen:
        start=min(unseen)
        seen={start}
        stack=[start]
        unseen.remove(start)
        while stack:
            for nxt in adj[stack.pop()]:
                if nxt not in seen:
                    seen.add(nxt)
                    stack.append(nxt)
                    unseen.discard(nxt)
        groups.append(tuple(sorted(seen)))
    return tuple(sorted(groups,key=lambda g:g[0]))


class ConnectivityTests(unittest.TestCase):
    def test_exhaustive_small_graph_oracle(self):
        subsets=tuple(s for mask in range(1,8) for s in [tuple("abc"[i] for i in range(3) if mask & (1<<i))])
        for case in product(subsets, repeat=3):  # 343 independent brute-force graphs
            self.assertEqual(connected_row_groups(case), independently_reachable(case))

    def test_disconnected_blocks_retained_without_leakage(self):
        words=synthetic_blocks()
        audit=audit_connectivity(words)
        self.assertEqual(len(words),420)
        self.assertEqual(len(audit.components),30)
        self.assertEqual(sum(len(x) for x in audit.assigned_sources.values()),420)
        self.assertEqual(audit.largest_component_word_share,14/420)
        self.assertTrue(audit.no_exclusion_three_way_possible)
        self.assertEqual(sum(x["words"] for x in audit.by_bucket.values()),420)
        self.assertEqual(sum(x["compounds"] for x in audit.by_bucket.values()),360)
        self.assertEqual(sum(x["controls"] for x in audit.by_bucket.values()),60)
        buckets={r:b for b,ids in audit.assigned_sources.items() for r in ids}
        self.assertEqual(set(buckets),{w.source_id for w in words})
        for comp in audit.components:
            self.assertEqual(len({buckets[w] for w in comp.source_ids}),1)

    def test_one_giant_chain_is_not_lossless_three_way(self):
        roots=[f"fictional_chain_{i}" for i in range(240)]
        words=tuple(reviewed(f"e{i}",(roots[i],roots[i+1])) for i in range(239))
        audit=audit_connectivity(words)
        self.assertEqual(len(audit.components),1)
        self.assertEqual(audit.largest_component_word_share,1.)
        self.assertFalse(audit.no_exclusion_three_way_possible)
        self.assertFalse(audit.hashed_assignment_qualified)
        self.assertEqual(sum(len(x) for x in audit.assigned_sources.values()),239)

    def test_star_giant_component_and_singletons_have_distinct_failure(self):
        star=tuple(reviewed(f"s{i}",("hub",f"leaf{i}")) for i in range(100))
        solo=tuple(reviewed(f"s{i}",(f"root{i}",),"root") for i in range(100))
        a,b=audit_connectivity(star),audit_connectivity(solo)
        self.assertEqual(len(a.components),1)
        self.assertEqual(len(b.components),100)
        self.assertFalse(a.no_exclusion_three_way_possible)
        self.assertTrue(b.no_exclusion_three_way_possible)
        self.assertFalse(b.hashed_assignment_qualified)

    def test_reviewed_allomorph_merges_components(self):
        words=(reviewed("a",("long", "long")),reviewed("b",("short", "short")))
        independent=audit_connectivity(words)
        joined=audit_connectivity(words,(ReviewedAlias("long","short","review-1"),))
        self.assertEqual(len(independent.components),2)
        self.assertEqual(len(joined.components),1)
        self.assertEqual(len(joined.components[0].roots),1)

    def test_consistent_duplicates_accounted_and_permutation_invariant(self):
        words=synthetic_blocks(4,4,1)
        duplicate=replace(words[0],source_id="a-duplicate")
        allwords=words+(duplicate,)
        a=audit_connectivity(allwords)
        b=audit_connectivity(tuple(reversed(allwords)))
        self.assertEqual(a,b)
        self.assertEqual(a.source_rows,21)
        self.assertEqual(a.unique_surfaces,20)
        self.assertEqual(sum(len(ids) for ids in a.assigned_sources.values()),21)

    def test_ambiguous_homograph_fails_closed(self):
        a=reviewed("id0",("x","y"))
        for other in (replace(a,source_id="id1",root_ids=("x","z")),
                      replace(a,source_id="id1",boundaries=(2,)),
                      replace(a,source_id="id1",surface=a.surface.replace("i","i",1),formation="root",boundaries=())):
            with self.subTest(other=other),self.assertRaises(ValueError):
                audit_connectivity((a,other))

    def test_missing_roots_or_identifiers_rejected(self):
        base=reviewed("w",("a","b"))
        for wrong in (replace(base,root_ids=()),replace(base,source_id=""),
                      replace(base,formation="root"),replace(base,boundaries=()),
                      replace(base,source_id="w\ud800")):
            with self.subTest(wrong=repr(wrong)),self.assertRaises(ValueError):
                audit_connectivity((wrong,))
        with self.assertRaises(ValueError):
            audit_connectivity((base,base))

    def test_immutable_and_sorted_component_keys(self):
        with self.assertRaises(ValueError): component_bucket(("z","a"))
        with self.assertRaises(ValueError): component_bucket(("a","a"))
        self.assertEqual(component_bucket(("a","z")),component_bucket(("a","z")))
        with self.assertRaises(ValueError): connected_row_groups((("a",),()))
        with self.assertRaises(ValueError): connected_row_groups((("a",),("a\u0308",)))

    def test_qualification_requires_controls_and_validation(self):
        a=audit_connectivity(synthetic_blocks(),min_compounds=1,min_controls=1,min_clusters=1)
        if a.by_bucket["validation"]["compounds"] and a.by_bucket["train"]["compounds"] and a.by_bucket["test"]["compounds"] and a.by_bucket["test"]["controls"]:
            self.assertTrue(a.hashed_assignment_qualified)
        failed=audit_connectivity(synthetic_blocks(),min_compounds=999,min_controls=999)
        self.assertFalse(failed.hashed_assignment_qualified)


class BootstrapTests(unittest.TestCase):
    def make_rows(self,clusters=24,words_each=10):
        rows=[]
        a,b={},{}
        for c in range(clusters):
            for j in range(words_each):
                name=f"compound-{c}-{j}"
                row=AuditedWord(name,f"fictional_{c}_{j}",(f"root_{c}",f"root_{c}"),(2,),"compound",(name,))
                rows.append(row)
                a[name]=(2,) if c%2==0 else ()
                b[name]=() if c%2==0 else (2,)
        return tuple(rows),a,b

    def test_correlation_widens_cluster_ci_on_fixed_fixture(self):
        rows,a,b=self.make_rows()
        cluster=cluster_bootstrap_delta(rows,a,b,repetitions=2000,seed=1011)
        word=paired_bootstrap_delta(rows,a,b,repetitions=2000,seed=1011)
        self.assertTrue(cluster["qualified"])
        self.assertEqual((cluster["compound_n"],cluster["compound_clusters"]),(240,24))
        self.assertEqual(cluster["delta_word_macro_f1"],0.)
        self.assertGreater(cluster["ci95_high"]-cluster["ci95_low"],word["ci95_high"]-word["ci95_low"])

    def test_one_cluster_fails_ci_instead_of_fake_precision(self):
        rows,a,b=self.make_rows(clusters=1,words_each=20)
        x=cluster_bootstrap_delta(rows,a,b)
        self.assertEqual(x["compound_clusters"],1)
        self.assertEqual(x["reason"],"too_few_independent_clusters")
        self.assertIsNone(x["ci95_low"])
        self.assertIsNone(x["ci95_high"])
        self.assertEqual(x["bootstrap_repetitions"],0)
        self.assertEqual(x["delta_word_macro_f1"],1.)

    def test_minimum_cluster_gate(self):
        rows,a,b=self.make_rows(clusters=9,words_each=1)
        x=cluster_bootstrap_delta(rows,a,b)
        self.assertFalse(x["qualified"])
        self.assertEqual(x["compound_clusters"],9)
        ten,a,b=self.make_rows(clusters=10,words_each=1)
        y=cluster_bootstrap_delta(ten,a,b,repetitions=200)
        self.assertTrue(y["qualified"])
        self.assertIsInstance(y["ci95_low"],float)

    def test_identical_predictions_have_exact_zero_interval(self):
        rows,a,b=self.make_rows()
        x=cluster_bootstrap_delta(rows,a,a,repetitions=100)
        self.assertEqual((x["delta_word_macro_f1"],x["ci95_low"],x["ci95_high"]),(0.,0.,0.))

    def test_cluster_result_permutation_invariant(self):
        rows,a,b=self.make_rows()
        x=cluster_bootstrap_delta(rows,a,b,repetitions=500,seed=3)
        y=cluster_bootstrap_delta(tuple(reversed(rows)),a,b,repetitions=500,seed=3)
        self.assertEqual(x,y)

    def test_missing_prediction_and_duplicate_identity_rejected(self):
        rows,a,b=self.make_rows(clusters=3,words_each=2)
        with self.assertRaises(ValueError): cluster_bootstrap_delta(rows,{"unknown":()},b)
        with self.assertRaises(ValueError): cluster_bootstrap_delta(rows+(rows[0],),a,b)
        with self.assertRaises(ValueError): cluster_bootstrap_delta(rows,a,b,repetitions=99)
        with self.assertRaises(ValueError): cluster_bootstrap_delta(rows,a,b,min_clusters=1)

    def test_noncompound_only_has_no_effect_to_score(self):
        rows=(AuditedWord("root","simplex",("x",),(),"root",("root",)),)
        with self.assertRaises(ValueError):
            cluster_bootstrap_delta(rows,{"root":()},{"root":()})

    def test_root_only_bridge_is_counted_for_dependency(self):
        # Even if this is a contrived shape, controls can belong to a word cluster.
        rows,a,b=self.make_rows(clusters=12,words_each=2)
        ctrl=AuditedWord("root0","simplex0",("root_0",),(),"root",("root0",))
        rows=rows+(ctrl,)
        a["root0"]=()
        b["root0"]=()
        x=cluster_bootstrap_delta(rows,a,b,repetitions=200)
        self.assertEqual(x["compound_clusters"],12)
        self.assertEqual(x["compound_n"],24)

    def test_public_word_score_input_validation(self):
        self.assertEqual(boundary_word_f1((2,),(2,)),1.)
        self.assertEqual(boundary_word_f1((2,),None),0.)
        for bad in ((),(2,2),(2,1),(True,)):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                boundary_word_f1(bad,(2,))
        with self.assertRaises(ValueError): boundary_word_f1((2,),(True,))


if __name__ == "__main__":
    unittest.main()
