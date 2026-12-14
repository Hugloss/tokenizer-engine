"""Frozen EXP013 finite-state exact-byte likelihood equivalence and timing grid."""

import argparse
from dataclasses import asdict
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import statistics
import time

from accounting import exact_byte_string_score
from forward import compile_byte_lattice, compile_state_model, score_bytes_forward
import tokenizer_engine.utf8 as codec

EOS=-1
TOKENS={1:b'a',2:b'aa'}
STATES=(0,1)
PROBS={0:{1:math.log(.55),2:math.log(.35),EOS:math.log(.10)},
       1:{1:math.log(.25),2:math.log(.50),EOS:math.log(.25)}}
TRANS={(state,t):(1-state if t==2 else state) for state in STATES for t in TOKENS}
TARGET='a'*22
PAIRS=9


def next_tokens(prefix):
    state=0
    for token_id in prefix:
        state=TRANS[(state,token_id)]
    return PROBS[state]


def experiment():
    lattice=compile_byte_lattice(TARGET,TOKENS)
    model=compile_state_model(lattice,STATES,0,EOS,PROBS,TRANS)
    def baseline():
        return exact_byte_string_score(TARGET,TOKENS,EOS,next_tokens,max_paths=50_000)
    def dp_hot():
        return score_bytes_forward(lattice,model)
    def dp_cold():
        new_lattice=compile_byte_lattice(TARGET,TOKENS)
        new_model=compile_state_model(new_lattice,STATES,0,EOS,PROBS,TRANS)
        return score_bytes_forward(new_lattice,new_model)
    reference=baseline()
    observed=dp_hot()
    if (reference.supported_tokenizations!=observed.exact_path_count or
        not math.isclose(reference.log_probability_bytes,observed.exact_log_probability,rel_tol=0,abs_tol=1e-12)):
        raise AssertionError('DP and original exhaustive oracle disagree')
    assert observed.exact_path_count==28657
    for method in (baseline,dp_hot,dp_cold):
        method()  # fixed untimed warmup for each arm
    rows=[]
    for i in range(PAIRS):
        order=(('baseline','dp_hot','dp_cold') if i%2==0 else ('dp_cold','dp_hot','baseline'))
        methods={'baseline':baseline,'dp_hot':dp_hot,'dp_cold':dp_cold}
        timings={}
        for name in order:
            t0=time.perf_counter()
            outcome=methods[name]()
            timings[name]=time.perf_counter()-t0
            actual=outcome.log_probability_bytes if name=='baseline' else outcome.exact_log_probability
            if not math.isclose(actual,reference.log_probability_bytes,rel_tol=0,abs_tol=1e-12):
                raise AssertionError(f'measured {name} lost probability mass')
        timings['pair']=i
        timings['order']=order
        timings['ratio_baseline_to_hot']=timings['baseline']/timings['dp_hot']
        timings['ratio_baseline_to_cold']=timings['baseline']/timings['dp_cold']
        rows.append(timings)
    metrics={name:{'median_s':statistics.median(r[name] for r in rows),
                   'min_s':min(r[name] for r in rows),
                   'max_s':max(r[name] for r in rows)}
             for name in ('baseline','dp_hot','dp_cold')}
    for label in ('hot','cold'):
        ratios=[r[f'ratio_baseline_to_{label}'] for r in rows]
        metrics[label+'_paired_ratio']={'median':statistics.median(ratios),
                                        'min':min(ratios),'max':max(ratios)}
    return {'experiment':'013','synthetic_only':True,'trained_models':0,
            'frozen_bytes':len(TARGET.encode('utf-8')),
            'vocabulary':{str(k):v.hex() for k,v in TOKENS.items()},
            'states':STATES,'eos':EOS,'pairs':PAIRS,
            'exact_reference':asdict(reference),
            'dp':asdict(observed),
            'timings':rows,'timing_summary':metrics,
            'qualification':'finite-state toy component only; oracle replays prefix transitions; no transformer speedup',
            'rights_gate':'no publisher original or permitted real Swedish corpus'}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-commit',required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    if len(args.source_commit)!=40 or any(c not in '0123456789abcdef' for c in args.source_commit):
        raise RuntimeError('exact frozen source commit required')
    if args.output.exists():
        raise RuntimeError('do not overwrite original frozen result')
    affinity=sorted(os.sched_getaffinity(0))
    if len(affinity)!=2:
        raise RuntimeError('run on exactly two CPU cores')
    import forward
    import accounting
    source_paths=(Path(__file__),Path(forward.__file__),Path(accounting.__file__),Path(codec.__file__))
    source_hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in source_paths}
    result=experiment()
    if source_hashes!={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in source_paths}:
        raise RuntimeError('source changed during benchmark')
    receipt={'source_commit':args.source_commit,'source_sha256':source_hashes,
             'cpu_affinity':affinity,'python':platform.python_version(),'result':result}
    args.output.parent.mkdir(exist_ok=True,parents=True)
    with args.output.open('x',encoding='utf-8') as handle:
        json.dump(receipt,handle,sort_keys=True,allow_nan=False,indent=2)
        handle.write('\n')
    print(json.dumps({'scenario_paths':result['dp']['exact_path_count'],
                      'hot_paired_median_ratio':result['timing_summary']['hot_paired_ratio']['median'],
                      'cold_paired_median_ratio':result['timing_summary']['cold_paired_ratio']['median']},sort_keys=True))


if __name__=='__main__':
    main()
