"""EXP020: fixed synthetic repeated exact policy rescoring, no model fitting."""

import argparse
import gc
import hashlib
import json
import os
from pathlib import Path
import platform
import statistics
import time

from tokenizer_engine.compounds import CompoundTokenizer
from tokenizer_engine.stable_compound_rank import compile_stable_compound_rank
from tokenizer_engine.policy_lattice_rerank import (
    CompoundScorePolicy, rerank_compiled_lexical_lattice,
)
from stable_benchmark_source import ARMS, WORDS, fixture, frozen_digest

SEED = 18018
ROUNDS = 9
K_VALUES = (1, 3, 8)
POLICIES = (
    CompoundScorePolicy(8, 2.0, 0.8, 0.5, 1.5, 0.0),
    CompoundScorePolicy(8, 1.5, 1.2, 0.6, 1.1, 0.0),
    CompoundScorePolicy(8, 3.0, 0.4, 1.0, 1.5, -1.0),
)


def configured(vocab, policy):
    return CompoundTokenizer(vocab,max_parts=policy.max_parts,max_word_length=128,
        split_penalty=policy.split_penalty,linker_penalty=policy.linker_penalty,
        edit_penalty=policy.edit_penalty,whole_bonus=policy.whole_bonus,
        unknown_score=policy.unknown_score)


def timed(fn):
    enabled=gc.isenabled()
    if enabled:
        gc.disable()
    try:
        start=time.perf_counter_ns()
        checksum=fn()
        return time.perf_counter_ns()-start,checksum
    finally:
        if enabled:
            gc.enable()


def summarize(pairs, source_build_ns):
    original=statistics.median(p['recompile_ns'] for p in pairs)
    rerank=statistics.median(p['rerank_ns'] for p in pairs)
    slices=statistics.median(p['cached_slices_ns'] for p in pairs)
    diff=original-rerank
    return {'recompile_median_ns_per_192':original,
            'rerank_median_ns_per_192':rerank,
            'rerank_relative_speed':original/rerank,
            'source_build_once_ns_per_64':source_build_ns,
            'first_three_policy_batches_including_source_ns':source_build_ns+rerank,
            'three_policy_batches_fresh_ns':original,
            'estimated_break_even_three_policy_batches':
                int((source_build_ns+diff-1)//diff) if diff>0 else None,
            'cached_slices_median_ns_per_192':slices,
            'rerank_regression':rerank>original}


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source-commit',required=True)
    p.add_argument('--output',required=True,type=Path)
    args=p.parse_args(argv)
    if (len(args.source_commit)!=40 or
            any(char not in '0123456789abcdef' for char in args.source_commit)):
        p.error('frozen implementation commit required')
    if args.output.exists():
        p.error('refuse to overwrite original receipt')
    affinity=sorted(os.sched_getaffinity(0)) if hasattr(os,'sched_getaffinity') else []
    if len(affinity)!=2:
        raise RuntimeError('exactly two CPU affinity cores required')
    root=Path(__file__).parents[2]
    pathnames=('experiments/policy_lattice_reuse/benchmark.py',
               'experiments/policy_lattice_reuse/test_policy_rerank.py',
               'experiments/policy_lattice_reuse/test_benchmark.py',
               'experiments/policy_lattice_reuse/stable_benchmark_source.py',
               'src/tokenizer_engine/policy_lattice_rerank.py',
               'experiments/stable_compound_rank/benchmark.py',
               'src/tokenizer_engine/stable_compound_rank.py',
               'src/tokenizer_engine/compounds.py',
               'src/tokenizer_engine/utf8.py')
    hashes={path:hashlib.sha256((root/path).read_bytes()).hexdigest()
            for path in pathnames}
    evidence=[]
    for arm in ARMS:
        vocab,words=fixture(arm)
        models=[configured(vocab,p) for p in POLICIES]
        # Original source compilation measured explicitly once; not a free cache.
        build_ns, sources=timed(lambda: tuple(
            compile_stable_compound_rank(models[0],word,max_k=16)
            for word in words))
        reference=[]
        reused=[]
        for model,policy in zip(models,POLICIES):
            reference.append(tuple(compile_stable_compound_rank(model,word,max_k=16)
                                   for word in words))
            reused.append(tuple(rerank_compiled_lexical_lattice(src,policy,max_k=16)
                                for src in sources))
        # Verify ALL public outputs, not just path-count checksums.
        for old_set,new_set in zip(reference,reused):
            for old,new in zip(old_set,new_set):
                if (old.ranked!=new.ranked or old.source_edges!=new.source_edges
                        or old.byte_offsets!=new.byte_offsets
                        or old.examined_updates!=new.examined_updates):
                    raise AssertionError('policy rerank mismatch; block timing')
        source_edge_count=sum(src.source_edge_count for src in sources)
        original_work=sum(len(r.ranked) for group in reference for r in group)
        new_work=sum(len(r.ranked) for group in reused for r in group)
        if original_work!=new_work:
            raise AssertionError('different number of ranked paths')
        def recompile_all():
            return sum(len(compile_stable_compound_rank(model,word,max_k=16).ranked)
                       for model in models for word in words)
        def rerank_all():
            return sum(len(rerank_compiled_lexical_lattice(src,policy,max_k=16).ranked)
                       for policy in POLICIES for src in sources)
        def cached_slices():
            return sum(len(r.ranked_top_k(k)) for group in reused for r in group
                       for k in K_VALUES)
        slice_work=cached_slices()
        if recompile_all()!=original_work or rerank_all()!=new_work:
            raise AssertionError('warm-up checksum mismatch')
        pairs=[]
        for i in range(ROUNDS):
            if i%2==0:
                baseline_ns,a=timed(recompile_all)
                candidate_ns,b=timed(rerank_all)
                order='recompile,rerank'
            else:
                candidate_ns,b=timed(rerank_all)
                baseline_ns,a=timed(recompile_all)
                order='rerank,recompile'
            slice_ns,c=timed(cached_slices)
            if a!=original_work or b!=new_work or c!=slice_work:
                raise AssertionError('timed result checksum mismatch')
            pairs.append({'pair':i,'order':order,'recompile_ns':baseline_ns,
                          'rerank_ns':candidate_ns,'cached_slices_ns':slice_ns,
                          'recompile_paths_checksum':a,
                          'rerank_paths_checksum':b,'slices_checksum':c})
        def signature(item):
            return (item.score_units,item.analysis.status,
                    [(p.start,p.end,p.byte_start,p.byte_end,p.lexeme,p.linker,p.edit)
                     for p in item.analysis.pieces])
        ranks_sha=frozen_digest([[[signature(x) for x in r.ranked] for r in group]
                                 for group in reused])
        evidence.append({'arm':arm,'vocab_sha256':frozen_digest(sorted(vocab.items())),
                         'words_sha256':frozen_digest(words),
                         'policies_sha256':frozen_digest([vars(p) for p in POLICIES]),
                         'lexemes':len(vocab),'words':len(words),
                         'source_edges':source_edge_count,
                         'source_compiler_updates':sum(src.examined_updates for src in sources),
                         'rerank_updates':sum(r.examined_updates for group in reused for r in group),
                         'recompile_returned_paths':original_work,
                         'rerank_returned_paths':new_work,
                         'sliced_returned_paths':slice_work,
                         'reranked_paths_sha256':ranks_sha,
                         'paired_timings':pairs,
                         'summary':summarize(pairs,build_ns)})
        print(json.dumps({'arm':arm,'relative_speed':evidence[-1]['summary']['rerank_relative_speed'],
              'first_use_net_speed':evidence[-1]['summary']['three_policy_batches_fresh_ns'] /
                                   evidence[-1]['summary']['first_three_policy_batches_including_source_ns']}),flush=True)
    if hashes!={path:hashlib.sha256((root/path).read_bytes()).hexdigest()
                for path in pathnames}:
        raise RuntimeError('source changed during run')
    record={'experiment':'020','synthetic_only':True,'model_fits':0,
            'source_commit':args.source_commit,'source_sha256':hashes,
            'python':platform.python_version(),'cpu_affinity':affinity,
            'hash_seed':os.environ.get('PYTHONHASHSEED'),
            'seed':SEED,'rounds':ROUNDS,'words_per_arm':WORDS,'policies':[
                vars(p) for p in POLICIES],
            'k_values':K_VALUES,'arms':evidence}
    args.output.parent.mkdir(exist_ok=True,parents=True)
    with args.output.open('x',encoding='utf-8') as fp:
        json.dump(record,fp,ensure_ascii=False,sort_keys=True,allow_nan=False)
        fp.write('\n')
    return record


if __name__=='__main__':
    main()
