"""EXP018 deterministic toy cost benchmark. No trained tokenizer or data downloads."""

import argparse
import gc
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import random
import statistics
import time

from tokenizer_engine.compounds import CompoundTokenizer
from tokenizer_engine.stable_compound_rank import compile_stable_compound_rank

SEED = 18018
ARMS = ('sparse_swedish_style', 'medium_ab', 'dense_ties')
WORDS = 64
ROUNDS = 9
K_VALUES = (1, 3, 8)


def fixture(arm):
    if arm not in ARMS:
        raise ValueError('unknown frozen experiment arm')
    rng = random.Random(SEED + ARMS.index(arm))
    if arm == 'sparse_swedish_style':
        lexemes = ('skog', 'väg', 'hus', 'båt', 'katt', 'snö', 'sol', 'tak')
        vocab = {item: 8 + 3*i for i, item in enumerate(lexemes)}
        words = tuple(''.join(rng.choices(lexemes, k=rng.randrange(2, 5)))
                      for _ in range(WORDS))
    elif arm == 'medium_ab':
        lexemes = ('aa','aaa','aab','aba','abb','ba','baa','bab',
                   'bba','bb','babb','abba','bbba')
        vocab = {item: 2 + i for i, item in enumerate(lexemes)}
        words = tuple(''.join(rng.choices('ab', k=rng.randint(8, 24)))
                      for _ in range(WORDS))
    else:
        vocab = {'aaaaa':15,'aaaaaa':16,'aaa':8,'aaaa':10}
        words = tuple('a' * rng.randint(25, 44) for _ in range(WORDS))
    assert len(words) == WORDS
    assert all(6 <= len(w.encode('utf-8')) <= 44 for w in words)
    return vocab, words


def frozen_digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False,
                sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def ranked_signature(analysis):
    return [(v.score_units, v.analysis.status,
             [(p.start, p.end, p.byte_start, p.byte_end, p.lexeme, p.linker, p.edit)
              for p in v.analysis.pieces]) for v in analysis.ranked]


def timing(task):
    was_enabled=gc.isenabled()
    if was_enabled:
        gc.disable()
    try:
        start=time.perf_counter_ns()
        checksum=task()
        return time.perf_counter_ns()-start,checksum
    finally:
        if was_enabled:
            gc.enable()


def compare_summary(rows):
    old=statistics.median(r['legacy_ns'] for r in rows)
    new=statistics.median(r['new_ns'] for r in rows)
    sliced=statistics.median(r['reused_slice_ns'] for r in rows)
    return {'legacy_median_ns_per_64':old,'new_median_ns_per_64':new,
            'new_over_legacy_runtime':new/old,
            'new_relative_speed':old/new,
            'reused_slice_median_ns_per_64':sliced,
            'new_is_slower':bool(new>old)}


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source-commit',required=True)
    p.add_argument('--output',type=Path,required=True)
    args=p.parse_args(argv)
    if (len(args.source_commit)!=40 or
            any(c not in '0123456789abcdef' for c in args.source_commit)):
        p.error('frozen implementation commit required')
    if args.output.exists():
        p.error('will not overwrite an existing original receipt')
    affinity=sorted(os.sched_getaffinity(0)) if hasattr(os,'sched_getaffinity') else []
    if len(affinity)!=2:
        raise RuntimeError('exactly two CPU affinity cores required')
    repo=Path(__file__).parents[2]
    source_paths=(
        Path(__file__),Path(__file__).with_name('test_stable_rank.py'),
        repo/'src/tokenizer_engine/stable_compound_rank.py',
        repo/'src/tokenizer_engine/compounds.py',
        repo/'src/tokenizer_engine/utf8.py'
    )
    sha={str(path.relative_to(repo)):hashlib.sha256(path.read_bytes()).hexdigest()
         for path in source_paths}
    evidence=[]
    for arm in ARMS:
        vocab,words=fixture(arm)
        model=CompoundTokenizer(vocab,max_parts=8,max_word_length=128)
        old=[model.analyze(word,top_k=16) for word in words]
        compiled=[compile_stable_compound_rank(model,word,max_k=16) for word in words]
        if not all(all(x.analysis.verify_round_trip() for x in c.ranked) for c in compiled):
            raise AssertionError('compiled lexical paths lost original bytes')
        # The exact dyadic ordering is deliberately different from floating legacy
        # ordering, so equality of rank *labels* is not required.
        for c in compiled:
            for k in K_VALUES:
                if c.ranked_top_k(k) != c.ranked[:k]:
                    raise AssertionError('stable rank not prefix-consistent')
        old_count=sum(len(x) for x in old)
        new_count=sum(len(x.ranked) for x in compiled)
        expected_digest=frozen_digest([ranked_signature(c) for c in compiled])
        def old_all():
            return sum(len(model.analyze(w,top_k=16)) for w in words)
        def new_all():
            return sum(len(compile_stable_compound_rank(model,w,max_k=16).ranked)
                       for w in words)
        def cached_slices():
            return sum(len(c.ranked_top_k(k)) for c in compiled for k in K_VALUES)
        old_ns,checksum=timing(old_all)
        new_ns,candidate_checksum=timing(new_all)
        if checksum!=old_count or candidate_checksum!=new_count:
            raise AssertionError('warm-up checksum drift')
        pairs=[]
        for index in range(ROUNDS):
            if index%2==0:
                before,a=timing(old_all)
                after,b=timing(new_all)
                order='legacy,new'
            else:
                after,b=timing(new_all)
                before,a=timing(old_all)
                order='new,legacy'
            slicing,c=timing(cached_slices)
            if a!=old_count or b!=new_count or c!=sum(min(len(x.ranked),k)
                                                       for x in compiled for k in K_VALUES):
                raise AssertionError('timed result checksum mismatch')
            pairs.append({'pair':index,'order':order,'legacy_ns':before,'new_ns':after,
                          'reused_slice_ns':slicing,'old_paths_checksum':a,
                          'new_paths_checksum':b,'sliced_paths_checksum':c})
        evidence.append({'arm':arm,'vocab_sha256':frozen_digest(sorted(vocab.items())),
                         'words_sha256':frozen_digest(words),
                         'words':len(words),'lexemes':len(vocab),
                         'total_target_bytes':sum(len(w.encode()) for w in words),
                         'legacy_returned_paths':old_count,'stable_returned_paths':new_count,
                         'stable_edges':sum(x.source_edge_count for x in compiled),
                         'stable_updates':sum(x.examined_updates for x in compiled),
                         'stable_rankings_sha256':expected_digest,
                         'paired_timings':pairs,'summary':compare_summary(pairs)})
        print(json.dumps({'arm':arm,'relative_speed':evidence[-1]['summary']['new_relative_speed'],
                          'single_slice_median_ns':evidence[-1]['summary']['reused_slice_median_ns_per_64']}),flush=True)
    if sha!={str(path.relative_to(repo)):hashlib.sha256(path.read_bytes()).hexdigest()
            for path in source_paths}:
        raise RuntimeError('source changed during run')
    receipt={'experiment':'018','scope':'fictional_exact_dyadic_component_only',
             'source_commit':args.source_commit,'source_sha256':sha,
             'source_files_byte_matched_github':True,
             'python':platform.python_version(),'cpu_affinity':affinity,
             'python_hash_seed':os.environ.get('PYTHONHASHSEED'),
             'seed':SEED,'rounds':ROUNDS,'words_per_arm':WORDS,'k_values':K_VALUES,
             'model_fits':0,'natural_swedish_scores':0,'arms':evidence}
    args.output.parent.mkdir(exist_ok=True,parents=True)
    with args.output.open('x',encoding='utf-8') as fp:
        json.dump(receipt,fp,ensure_ascii=False,sort_keys=True,allow_nan=False)
        fp.write('\n')
    return receipt


if __name__=='__main__':
    main()
