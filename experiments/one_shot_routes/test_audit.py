"""EXP025 independent receipt-forgery controls, no SentencePiece training."""
import copy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

import audit
sys.path.insert(0,str(audit.ROOT/"experiments/compound_lattice"))
from fixture import make_fixture  # noqa: E402


def valid():
    lexicon,splits=make_fixture()
    assert len(lexicon)==37 and len(splits["test"])==93
    models=[]
    for family,cap,policy in audit.GRID:
        rows=[]
        for i,row in enumerate(splits["test"]):
            if family=="bpe":
                whole=2+(i<(12 if policy=="raw" else 8))
            else:
                whole=3+(i<(59 if policy=="raw" else 57))
            gain=family=="bpe" and i<(4 if policy=="raw" else 3) and row.group!="known_simplex"
            route=whole-int(gain)
            selected="compound" if gain else "whole"
            original={
                arm:dict(sorted({
                    "whole":1, **({"accepted":1} if gain else {})
                }.items())) for arm in audit.ARMS[1:]
            }
            rows.append({
                "source_id":row.source_id,"word":row.word,"group":row.group,
                "n_bytes":len(row.word.encode("utf-8")),
                "whole":whole,"direct_k1":route,"direct_k3":route,
                "snapshot16_k1":route,"snapshot16_k3":route,
                "public_parity_k1":True,"public_parity_k3":True,
                "selected":{a:selected for a in audit.ARMS[1:]},
                "route_decision_reasons":{a:(
                    "known_word_protected" if row.group=="known_simplex"
                    else "shorter_compound" if gain else "no_verified_savings")
                    for a in audit.ARMS[1:]},
                "route_candidate_outcomes":original,
                "original_bytes_exact":True,
                "unknown_whole":0,"unknown_direct_k1":0,
                "known_simplex":row.group=="known_simplex",
                "whole_protected":row.group=="known_simplex",
            })
        medians={arm+"_ns":(
            {"codec_only":1000,"direct_k1":5500,"direct_k3":7000,
             "snapshot16_k1":8000,"snapshot16_k3":10000}[arm]+4*10)
            for arm in audit.ARMS}
        pairs=[]
        for i in range(9):
            order=list(audit.ARMS[i%len(audit.ARMS):]+audit.ARMS[:i%len(audit.ARMS)])
            pairs.append({"round":i,"order":order,
                          **{arm+"_ns":{
                              "codec_only":1000,"direct_k1":5500,
                              "direct_k3":7000,"snapshot16_k1":8000,
                              "snapshot16_k3":10000,
                          }[arm]+i*10 for arm in audit.ARMS}})
        ratios={
            "snapshot16_k1_over_direct_k1":medians["snapshot16_k1_ns"]/medians["direct_k1_ns"],
            "snapshot16_k3_over_direct_k3":medians["snapshot16_k3_ns"]/medians["direct_k3_ns"],
            "direct_k1_over_codec_only":medians["direct_k1_ns"]/medians["codec_only_ns"],
            "direct_k3_over_codec_only":medians["direct_k3_ns"]/medians["codec_only_ns"],
        }
        models.append({
            "model":{
                "family":family,"requested_cap":cap,"policy":policy,
                "realized_vocab":512 if family=="bpe" else (379 if policy=="raw" else 371),
                "model_sha256":"a"*64,"canonical_model_sha256":"b"*64,
                "training_sha256":("c" if policy=="raw" else "d")*64,
                "exposure":{"original_utf8_bytes":11366},
                "trainer_options":{
                    "model_type":family,"vocab_size":512,
                    "byte_fallback":True,"normalization_rule_name":"identity",
                    "add_dummy_prefix":False,"remove_extra_whitespaces":False,
                    "split_by_whitespace":False,"num_threads":2
                },
            },
            "test_rows":rows,"test_signature_sha256":"e"*64,
            "test_summary":audit.summarize(rows),
            "timing":{
                "arms":list(audit.ARMS),"rounds":pairs,
                "rounds_sha256":hashlib.sha256(json.dumps(
                    pairs,sort_keys=True,separators=(",",":")).encode()).hexdigest(),
                "median_ns":medians,"ratios":ratios,
            },
        })
    return {
        "schema_version":1,"experiment":"EXP025",
        "environment":{
            "hashseed":"0","sentencepiece":"0.2.1",
            "timing_unit":"nanoseconds","cpu_affinity":[0,1],
        },
        "workload":{
            "train":122,"validation":98,"test":93,"lexicon_size":37,
            "grid":[list(x) for x in audit.GRID],
            "arms":list(audit.ARMS),"rounds_per_model":9,
            "real_swedish_gold":False,
        },
        "source_sha256":{
            name:hashlib.sha256((audit.ROOT/name).read_bytes()).hexdigest()
            for name in audit.SOURCES
        },
        "models":models,
    }


class MutationControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.good=valid()

    def reject(self,action,pattern):
        bad=copy.deepcopy(self.good);action(bad)
        with self.assertRaisesRegex(ValueError,pattern):
            audit.audit_receipt(bad,check_sources=False)

    def test_complete_fake_receipt_and_negative_cost(self):
        scored=audit.audit_receipt(self.good)
        self.assertEqual(len(scored),4)
        self.assertEqual(scored["bpe:512:raw"]["whole_tokens"],198)
        self.assertEqual(scored["bpe:512:hybrid"]["whole_tokens"],194)
        self.assertGreater(scored["bpe:512:raw"]["speedups"][
            "direct_k1_over_codec_only"],1.0)

    def test_missing_model(self):
        self.reject(lambda x:x["models"].pop(),"expected four")

    def test_mismatched_training_data(self):
        self.reject(lambda x:x["models"][2]["model"].update(
            training_sha256="f"*64),"training text differed")

    def test_forged_test_fold(self):
        self.reject(lambda x:x["models"][0]["test_rows"][0].update(
            source_id="EXP008|test|forged"),"test source identity")

    def test_byte_roundtrip_loss(self):
        self.reject(lambda x:x["models"][0]["test_rows"][0].update(
            original_bytes_exact=False),"roundtrip")

    def test_missing_five_way_arm(self):
        self.reject(lambda x:x["models"][0]["timing"]["arms"].pop(),
                    "five-arm timing metadata")

    def test_missing_original_timing_round(self):
        self.reject(lambda x:x["models"][0]["timing"]["rounds"].pop(),
                    "incomplete five-way")

    def test_corrupted_nonmedian_pair(self):
        self.reject(lambda x:x["models"][0]["timing"]["rounds"][0].update(
            direct_k1_ns=999999),"original nonmedian timing changed")

    def test_fake_speedup(self):
        self.reject(lambda x:x["models"][0]["timing"]["ratios"].update(
            direct_k1_over_codec_only=0.1),"speedup arithmetic")

    def test_change_route_tokens(self):
        self.reject(lambda x:x["models"][0]["test_rows"][0].update(
            direct_k1=0),"token monotonicity")

    def test_bad_source_sha(self):
        bad=copy.deepcopy(self.good)
        bad["source_sha256"]["experiments/one_shot_routes/benchmark.py"]="f"*64
        with self.assertRaisesRegex(ValueError,"source SHA mismatch"):
            audit.audit_receipt(bad)

    def test_duplicate_json_key(self):
        with tempfile.TemporaryDirectory() as d:
            filename=Path(d)/"duplicate.json"
            filename.write_text('{"experiment":"EXP025","experiment":"EXP024"}')
            with self.assertRaisesRegex(ValueError,"duplicate JSON key"):
                audit.read_receipt(filename)


if __name__=="__main__":
    unittest.main()
