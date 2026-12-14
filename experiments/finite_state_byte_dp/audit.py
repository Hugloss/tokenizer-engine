"""Bounded independent frozen receipt and paired-timing reconciler for EXP013."""

import argparse
import hashlib
import json
import lzma
import math
from pathlib import Path
import statistics

from accounting import exact_byte_string_score
from benchmark import EOS, PROBS, STATES, TARGET, TOKENS, TRANS, next_tokens
from forward import compile_byte_lattice, compile_state_model, score_bytes_forward

COMMIT='355c9790d04e7124d6aa482ea16a2e4950ea18b6'
RAW_SHA='a1334b435febe158ea05718057736cb0fce46c8b7947498177abe1d1ce5f5d2a'
PACK_SHA='5b6d98d2c9fb3e2047bed7b286a54f873ada38acc92bb3128bba4b06c3ae3d09'
SOURCES={
    'accounting.py':'4801a9002a4ca2bf7f11b1bce35f0395aa4ad6517ec76bc1f22cc9521459f555',
    'benchmark.py':'b017b92f6ad201cd52856ab8fbfc667ede9667df442f5aba116a4cd7b32ab22f',
    'forward.py':'ad2db03ece39ab97260968e4aa6dd0ebff6e412f80329c842747dab8631e00b5',
    'utf8.py':'1a6dab8567c479bb258a34342cbb21b997362ea33452c871351cfdf9727d9cf8',
}


def audit_bytes(packed:bytes, source_paths:dict[str,Path])->dict:
    if type(packed) is not bytes or not 0<len(packed)<=32_768 or hashlib.sha256(packed).hexdigest()!=PACK_SHA:
        raise ValueError('packed receipt is wrong size or checksum')
    decoder=lzma.LZMADecompressor(format=lzma.FORMAT_XZ)
    try:
        raw=decoder.decompress(packed,max_length=65_537)
    except (lzma.LZMAError, EOFError):
        raise ValueError('invalid compressed receipt') from None
    if not decoder.eof or decoder.unused_data or len(raw)>65_536 or hashlib.sha256(raw).hexdigest()!=RAW_SHA:
        raise ValueError('receipt stream, length or original SHA mismatch')
    try:
        receipt=json.loads(raw)
    except (UnicodeDecodeError,ValueError):
        raise ValueError('invalid JSON') from None
    if receipt['source_commit']!=COMMIT or receipt['source_sha256']!=SOURCES:
        raise ValueError('frozen source identity differs')
    if set(source_paths)!=set(SOURCES):
        raise ValueError('source inventory incomplete')
    for name,p in source_paths.items():
        if hashlib.sha256(p.read_bytes()).hexdigest()!=SOURCES[name]:
            raise ValueError('frozen source bytes differ')
    result=receipt['result']
    if receipt['cpu_affinity']!=[0,1] or result['trained_models']!=0 or not result['synthetic_only']:
        raise ValueError('scope or CPU guarantee changed')
    if result['pairs']!=9 or len(result['timings'])!=9:
        raise ValueError('missing paired timing observations')
    lattice=compile_byte_lattice(TARGET,TOKENS)
    model=compile_state_model(lattice,STATES,0,EOS,PROBS,TRANS)
    dp=score_bytes_forward(lattice,model)
    baseline=exact_byte_string_score(TARGET,TOKENS,EOS,next_tokens,max_paths=50_000)
    if result['dp']!={key:getattr(dp,key) for key in dp.__dataclass_fields__}:
        raise ValueError('DP output disagrees with source replay')
    if result['exact_reference']!={key:getattr(baseline,key) for key in baseline.__dataclass_fields__}:
        raise ValueError('exhaustive oracle disagrees with source replay')
    if dp.exact_path_count!=28_657 or dp.evaluated_state_edges!=82 or dp.reusable_byte_match_edges!=43:
        raise ValueError('expected independent topology counts changed')
    for index,row in enumerate(result['timings']):
        if row['pair']!=index or set(row['order'])!={'baseline','dp_hot','dp_cold'}:
            raise ValueError('timing pair missing or re-ordered')
        if row['order']!=(['baseline','dp_hot','dp_cold'] if index%2==0 else ['dp_cold','dp_hot','baseline']):
            # json encodes the Python ordering tuple as a list
            raise ValueError('pre-registered alternating order not respected')
        for name in ('baseline','dp_hot','dp_cold'):
            val=row[name]
            if type(val) not in (int,float) or not math.isfinite(val) or val<=0:
                raise ValueError('invalid observed time')
        for label in ('hot','cold'):
            if not math.isclose(row[f'ratio_baseline_to_{label}'],row['baseline']/row[f'dp_{label}'],rel_tol=1e-12):
                raise ValueError('timing ratio arithmetic wrong')
    for name in ('baseline','dp_hot','dp_cold'):
        vals=[row[name] for row in result['timings']]
        if not math.isclose(result['timing_summary'][name]['median_s'],statistics.median(vals),rel_tol=1e-12):
            raise ValueError('median timing arithmetic mismatch')
    for label in ('hot','cold'):
        vals=[row[f'ratio_baseline_to_{label}'] for row in result['timings']]
        if not math.isclose(result['timing_summary'][label+'_paired_ratio']['median'],statistics.median(vals),rel_tol=1e-12):
            raise ValueError('paired ratio arithmetic mismatch')
    return {'verified':True,'frozen_commit':COMMIT,'original_sha256':RAW_SHA,
            'compressed_sha256':PACK_SHA,'pairs':9,'paths':dp.exact_path_count,
            'component_only':True,'training_fits':0}


def audit_file(path:Path)->dict:
    import accounting
    import benchmark
    import forward
    import tokenizer_engine.utf8 as codec
    return audit_bytes(path.read_bytes(),{
        'accounting.py':Path(accounting.__file__),
        'benchmark.py':Path(benchmark.__file__),
        'forward.py':Path(forward.__file__),
        'utf8.py':Path(codec.__file__),
    })


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--receipt',type=Path,
                        default=Path(__file__).with_name('receipt_013.json.xz'))
    args=parser.parse_args()
    print(json.dumps(audit_file(args.receipt),sort_keys=True))


if __name__=='__main__':
    main()
