"""WSD015: synthetic, gold-blind source-vote and selective abstention controls."""

from dataclasses import FrozenInstanceError
import inspect
import itertools
import pickle
import unittest

from tokenizer_engine.binary_vote_portfolio import (
    BinaryVote, PreparedBinaryVotes, PortfolioDecision,
    POLICIES, prepare_binary_votes,
)

ROLES=("word_idf","char_idf","blend_50_50")
POLICY_NAMES=(
    "first_vote","second_vote","third_vote",
    "any_true","all_true","majority",
    "unanimous","first_second_agreement",
)


def make(*values):
    return prepare_binary_votes(
        "synthetic-Å-🐎", (BinaryVote(role,value)
                         for role,value in zip(ROLES,values)), roles=ROLES,
    )


class BinaryVotePortfolioTests(unittest.TestCase):
    def test_exact_frozen_policy_inventory(self):
        self.assertEqual(POLICIES,frozenset(POLICY_NAMES))
        self.assertEqual(
            set(inspect.signature(prepare_binary_votes).parameters),
            {"case_id","votes","roles"},
        )
        self.assertEqual(
            {f.name for f in PreparedBinaryVotes.__dataclass_fields__.values()},
            {"case_id","original_votes","source_sha256"},
        )
        self.assertNotIn("gold_same",set(PreparedBinaryVotes.__dataclass_fields__))

    def test_all_eight_boolean_source_vectors_against_original_truth_tables(self):
        for a,b,c in itertools.product((False,True),repeat=3):
            with self.subTest(votes=(a,b,c)):
                prepared=make(a,b,c)
                expected={
                    "first_vote":a,"second_vote":b,"third_vote":c,
                    "any_true":a or b or c,
                    "all_true":a and b and c,
                    "majority":sum((a,b,c))>=2,
                    "unanimous":a if a==b==c else None,
                    "first_second_agreement":a if a==b else None,
                }
                for name,result in expected.items():
                    choice=prepared.decide(name)
                    self.assertIsInstance(choice,PortfolioDecision)
                    self.assertIs(choice.decision,result)
                    self.assertEqual(choice.abstained,result is None)
                    self.assertEqual(choice.case_id,prepared.case_id)
                    self.assertEqual(choice.original_votes,prepared.original_votes)
                    self.assertEqual(choice.source_sha256,prepared.source_sha256)
                    self.assertEqual(choice.true_votes,sum((a,b,c)))
                    self.assertEqual(choice.false_votes,3-sum((a,b,c)))

    def test_missing_model_abstains_in_all_portfolios(self):
        for values in ((True,None,True),(None,False,False),
                       (True,False,None),(None,None,None)):
            x=make(*values)
            for name in POLICY_NAMES:
                with self.subTest(values=values,policy=name):
                    got=x.decide(name)
                    self.assertIsNone(got.decision)
                    self.assertEqual(got.reason,"missing_source_vote")
                    self.assertTrue(got.abstained)

    def test_only_disagreement_abstentions_cannot_mask_missing_data(self):
        self.assertEqual(make(True,False,True).decide("unanimous").reason,
                         "disagreement")
        self.assertEqual(make(True,False,True).decide(
            "first_second_agreement").reason,"disagreement")
        self.assertEqual(make(True,False,None).decide("unanimous").reason,
                         "missing_source_vote")
        self.assertEqual(make(True,True,False).decide(
            "first_second_agreement").decision,True)

    def test_input_order_invariant_with_explicit_roles(self):
        votes=[BinaryVote("blend_50_50",True),
               BinaryVote("word_idf",False),
               BinaryVote("char_idf",True)]
        a=prepare_binary_votes("k-123",iter(votes),roles=ROLES)
        b=prepare_binary_votes("k-123",iter(reversed(votes)),roles=ROLES)
        self.assertEqual(a,b)
        self.assertEqual(a.original_votes,(votes[1],votes[2],votes[0]))
        self.assertEqual(a.source_sha256,b.source_sha256)
        self.assertEqual(a.decide("majority"),b.decide("majority"))

    def test_consumes_original_iterator_once(self):
        class Once:
            used=False
            def __iter__(self):
                if self.used:
                    raise AssertionError("Original source rescanned")
                self.used=True
                for role,value in zip(ROLES,(True,False,True)):
                    yield BinaryVote(role,value)
        stream=Once()
        result=prepare_binary_votes("one-original",stream,roles=ROLES)
        self.assertTrue(stream.used)
        self.assertFalse(result.decide("all_true").decision)
        self.assertTrue(result.decide("any_true").decision)

    def test_source_and_role_evidence_fingerprint(self):
        a=prepare_binary_votes("case-a",(
            BinaryVote("word_idf",True),BinaryVote("char_idf",False),
            BinaryVote("blend_50_50",True),
        ),roles=ROLES)
        b=prepare_binary_votes("case-b",a.original_votes,roles=ROLES)
        c=prepare_binary_votes("case-a",(
            BinaryVote("word_idf",False),BinaryVote("char_idf",False),
            BinaryVote("blend_50_50",True),
        ),roles=ROLES)
        self.assertEqual(len(a.source_sha256),64)
        self.assertNotEqual(a.source_sha256,b.source_sha256)
        self.assertNotEqual(a.source_sha256,c.source_sha256)
        self.assertEqual(a.model_ids,ROLES)

    def test_immutable_and_pickle_stable(self):
        a=make(True,False,True)
        self.assertEqual(pickle.loads(pickle.dumps(a)),a)
        self.assertEqual(
            pickle.loads(pickle.dumps(a.decide("unanimous"))),
            a.decide("unanimous"),
        )
        with self.assertRaises(FrozenInstanceError):
            a.case_id="forged"
        with self.assertRaises(FrozenInstanceError):
            a.decide("first_vote").decision=True

    def test_malformed_model_roles_fail_closed(self):
        for roles in ((ROLES[0],ROLES[1]),tuple(ROLES[:2])+("word_idf",),
                      ("word idf","char_idf","blend_50_50"),
                      ("word_idf","char_idf","\ud800"),
                      list(ROLES),None):
            with self.subTest(roles=roles),self.assertRaises((ValueError,TypeError)):
                prepare_binary_votes(
                    "case",tuple(BinaryVote(k,True) for k in ROLES),
                    roles=roles,
                )

    def test_duplicated_unknown_or_missing_source_votes_rejected(self):
        for votes in (
            (BinaryVote("word_idf",True),BinaryVote("word_idf",False),
             BinaryVote("blend_50_50",True)),
            (BinaryVote("word_idf",True),BinaryVote("char_idf",True)),
            (BinaryVote("word_idf",True),BinaryVote("char_idf",True),
             BinaryVote("blend_50_50",True),BinaryVote("extra",False)),
            (BinaryVote("word_idf",True),BinaryVote("char_idf",True),
             BinaryVote("unknown",True)),
        ):
            with self.subTest(votes=votes),self.assertRaises(ValueError):
                prepare_binary_votes("case",votes,roles=ROLES)

    def test_boolean_like_ints_or_custom_records_not_accepted(self):
        for wrong in (1,0,"true",float("nan"),[],{},object()):
            with self.subTest(wrong=wrong),self.assertRaises((ValueError,TypeError)):
                prepare_binary_votes("case",(
                    BinaryVote(ROLES[0],wrong),
                    BinaryVote(ROLES[1],True),
                    BinaryVote(ROLES[2],False),
                ),roles=ROLES)
        with self.assertRaises(TypeError):
            prepare_binary_votes("case",(
                (ROLES[0],True),BinaryVote(ROLES[1],False),
                BinaryVote(ROLES[2],True),
            ),roles=ROLES)

    def test_case_id_unicode_and_invalid_surrogates(self):
        self.assertIn("Å",make(False,True,False).case_id)
        for cid in (""," "," a","a ","line\nbreak","x\x00y","\ud800",
                    "a"*513):
            with self.subTest(cid=repr(cid)),self.assertRaises(ValueError):
                prepare_binary_votes(cid,(
                    BinaryVote(ROLES[0],True),BinaryVote(ROLES[1],False),
                    BinaryVote(ROLES[2],True),
                ),roles=ROLES)

    def test_invalid_portfolio_policy_rejected_without_fallback(self):
        p=make(True,False,False)
        for bad in ("", "word_reference", "choose_gold", "unanimous ",
                    "UNANIMOUS",None,True):
            with self.subTest(policy=bad),self.assertRaises(ValueError):
                p.decide(bad)

    def test_controlled_votes_do_not_expose_accuracy_or_labels(self):
        out=make(True,True,False).decide("majority")
        self.assertEqual(out.decision,True)
        self.assertFalse(hasattr(out,"gold_same"))
        self.assertFalse(hasattr(out,"accuracy"))
        self.assertFalse(hasattr(out,"probability"))
        self.assertEqual(out.reason,"selected_majority")


if __name__=="__main__":
    unittest.main()
