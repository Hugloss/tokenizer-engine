"""Frozen EXP011 toy causal token-path and decoded-byte probability comparison."""

import argparse
from dataclasses import asdict
import hashlib
import json
import math
import os
from pathlib import Path
import platform

from accounting import (exact_byte_string_score, prefix_token_revisions,
                        score_token_path)
import tokenizer_engine.utf8 as codec

EOS = -1
VOCAB = {1:b"a", 2:b"b", 3:b"ab"}


def uniform(vocab=VOCAB):
    p = -math.log(len(vocab)+1)
    return lambda prefix: {token:p for token in (*vocab, EOS)}


def conditional(prefix):
    if prefix==():
        probabilities={1:.4,2:.1,3:.4,EOS:.1}
    elif prefix==(1,):
        probabilities={1:.1,2:.7,3:.1,EOS:.1}
    elif prefix==(1,2):
        probabilities={1:.1,2:.1,3:.3,EOS:.5}
    elif prefix==(3,):
        probabilities={1:.1,2:.05,3:.05,EOS:.8}
    else:
        probabilities={1:.25,2:.25,3:.25,EOS:.25}
    return {i:math.log(probability) for i,probability in probabilities.items()}


def experiment():
    uniform_pred=uniform()
    canonical=score_token_path("ab",(3,),VOCAB,EOS,uniform_pred)
    alternative=score_token_path("ab",(1,2),VOCAB,EOS,uniform_pred)
    exact=exact_byte_string_score("ab",VOCAB,EOS,uniform_pred)
    single=score_token_path("a",(1,),VOCAB,EOS,uniform_pred)
    single_exact=exact_byte_string_score("a",VOCAB,EOS,uniform_pred)
    conditioned_path=score_token_path("ab",(3,),VOCAB,EOS,conditional)
    conditioned_exact=exact_byte_string_score("ab",VOCAB,EOS,conditional)
    byte_pieces={0:b"\xc3",1:b"\xa5",2:b"\x00",3:b"\xf0",4:b"\x9f",5:b"\x90",6:b"\x8e"}
    unicode_score=score_token_path("å\x00🐎",(0,1,2,3,4,5,6),byte_pieces,EOS,uniform(byte_pieces))

    def merged(prefix):
        return {"":(),"a":(1,),"ab":(3,)}[prefix]

    def by_char(prefix):
        return tuple({"a":1,"b":2}[c] for c in prefix)

    revisions={"merging":prefix_token_revisions("ab",merged,VOCAB,EOS),
               "bytewise":prefix_token_revisions("ab",by_char,VOCAB,EOS)}
    budget={"case":"overlapping_a_and_aa_path_explosion", "threshold":100,
            "observed":"not_evaluated"}
    try:
        many={1:b"a",2:b"aa"}
        exact_byte_string_score("a"*20,many,EOS,uniform(many),max_paths=100)
    except ValueError as exc:
        if str(exc)!="budget_exceeded: number of tokenization paths":
            raise
        budget["observed"]="budget_exceeded: number of tokenization paths"
    else:
        raise AssertionError("path-budget negative control should reject incomplete exact sums")
    # Independently check the two closed-form probabilities.
    if not math.isclose(math.exp(exact.log_probability_bytes),5/64,rel_tol=0,abs_tol=1e-14):
        raise AssertionError("uniform exact-byte mass mismatch")
    if not math.isclose(math.exp(conditioned_exact.log_probability_bytes),.46,rel_tol=0,abs_tol=1e-14):
        raise AssertionError("conditional exact-byte mass mismatch")
    return {
        "experiment":"011", "synthetic_only":True, "trained_models":0,
        "uniform_overlapping":{
            "canonical_token_path":asdict(canonical),
            "alternate_token_path":asdict(alternative),
            "exact_byte_string":asdict(exact),
            "canonical_probability":2**(-canonical.neg_log2_token_path),
            "alternate_probability":2**(-alternative.neg_log2_token_path),
            "exact_byte_probability":math.exp(exact.log_probability_bytes),
            "canonical_minus_exact_bpb":canonical.token_path_bits_per_byte-exact.exact_bits_per_byte,
        },
        "single_path_control":{
            "canonical":asdict(single),"exact":asdict(single_exact),
            "bpb_equal":math.isclose(single.token_path_bits_per_byte,single_exact.exact_bits_per_byte),
        },
        "conditional_model_control":{
            "canonical":asdict(conditioned_path),"exact":asdict(conditioned_exact),
            "closed_form_probability":.46,
        },
        "utf8_nul_emoji_control":asdict(unicode_score),
        "prefix_revision_control":revisions,
        "path_budget_negative_control":budget,
        "causal_callback_limitation":"only prior tokens passed, external closure/state not independently proven causal",
        "original_data_gate":"no rights-cleared original Swedish corpus or real tokenizer/LM fits",
    }


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-commit",required=True)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    if len(args.source_commit)!=40 or any(c not in "0123456789abcdef" for c in args.source_commit):
        raise RuntimeError("immutable source SHA is required")
    if args.output.exists():
        raise RuntimeError("do not overwrite existing receipt")
    affinity=sorted(os.sched_getaffinity(0))
    if len(affinity)!=2:
        raise RuntimeError("exactly two CPU-affinity cores required")
    import accounting
    paths=(Path(__file__),Path(accounting.__file__),Path(codec.__file__))
    source_hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    result=experiment()
    if source_hashes!={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}:
        raise RuntimeError("source changed while evaluating")
    receipt={"source_commit":args.source_commit,"source_sha256":source_hashes,
             "cpu_affinity":affinity,"python":platform.python_version(),"result":result}
    args.output.parent.mkdir(exist_ok=True,parents=True)
    with args.output.open("x",encoding="utf-8") as handle:
        json.dump(receipt,handle,indent=2,sort_keys=True,allow_nan=False)
        handle.write("\n")
    print(json.dumps({"experiment":result["experiment"],
                      "canonical_minus_exact_bpb":result["uniform_overlapping"]["canonical_minus_exact_bpb"],
                      "original_data_loaded":False},sort_keys=True))


if __name__=="__main__":
    main()
