"""Independent EXP020 original-timing and exact multi-policy graph replay auditor."""

import hashlib
import json
import lzma
from pathlib import Path
import statistics

from benchmark import ARMS, WORDS, ROUNDS, POLICIES, K_VALUES, fixture, frozen_digest, configured
from tokenizer_engine.stable_compound_rank import compile_stable_compound_rank
from tokenizer_engine.policy_lattice_rerank import rerank_compiled_lexical_lattice

ROOT = Path(__file__).parents[2]
ARCHIVE = Path(__file__).with_name('receipt_020.json.xz')
SOURCE_COMMIT = 'eeac65f30447f782dae79d24de82d0989d68d584'
RAW_SHA256 = 'e57ffb71a496ec584fdce40e75fcb909a296c09b295005c9c1098bbd3ac1f96b'
ARCHIVE_SHA256 = '3a75043cffdc5c89b1de1ca41884cbf8ecfb4bb031a9e9727c2059d4e933f651'
ARM_OBSERVATION_SHA256 = {
    'sparse_swedish_style': '99d2bdb84ac0b8872b18da93b98e080fc3c6390b4fea6e43426a0217a6ceb655',
    'medium_ab': 'f31317513de7807b224ffbb475a884c27b50c59c32f8f360fa22def483693625',
    'dense_ties': '24d8686cd4c89d6cae138e029dd3a996807099bb3707b881f71b013b062a9d81',
}
SOURCE_SHA256 = {
    'experiments/policy_lattice_reuse/benchmark.py':
        'bab6ad004f3bc73069b86345ef6ee97b35a6bbbd4eea6c2814b551a5814fb094',
    'experiments/policy_lattice_reuse/test_policy_rerank.py':
        '9b4b503b8ef6c9938856acb6c0988cc9816648b5abd8af54538410800962c938',
    'experiments/policy_lattice_reuse/test_benchmark.py':
        '7f9a549a8a169b0fe448e75dde3f1d80d2bba8abc0d17722403367ab3355cc32',
    'experiments/policy_lattice_reuse/stable_benchmark_source.py':
        'f6c56ee01d9b07e3e21d5f10176fa0a61fe6215cdbff16c8450f3645f4ce6680',
    'src/tokenizer_engine/policy_lattice_rerank.py':
        '429b86c10fe7d78bed5ecc6b3c394890a1e19a6f9d3ce97a5196db40de3347bb',
    'experiments/stable_compound_rank/benchmark.py':
        'bcf2352da4c77e302a4186d8aeb2e47d1662f56f830287d5d2134d956756f6cf',
    'src/tokenizer_engine/stable_compound_rank.py':
        'bc840689009c8ddfbb3eee7506abf53e7044dba770028f3f806cd1a3e83c6c24',
    'src/tokenizer_engine/compounds.py':
        '56b8bcd65fca058825880eb2861681752f351566771482ea8e0ba42c46585f66',
    'src/tokenizer_engine/utf8.py':
        '1a6dab8567c479bb258a34342cbb21b997362ea33452c871351cfdf9727d9cf8',
}


def require(ok, message):
    if not ok:
        raise ValueError(f'EXP020 audit: {message}')


def read_receipt(path=ARCHIVE):
    packed=Path(path).read_bytes()
    require(len(packed)<=8192,'packed receipt oversize')
    require(hashlib.sha256(packed).hexdigest()==ARCHIVE_SHA256,'packed receipt digest mismatch')
    raw=lzma.decompress(packed)
    require(len(raw)<=100_000,'raw receipt oversize')
    require(hashlib.sha256(raw).hexdigest()==RAW_SHA256,'raw receipt digest mismatch')
    return json.loads(raw)


def independently_recomputed_summary(pairs, build_ns):
    fresh=statistics.median(p['recompile_ns'] for p in pairs)
    reused=statistics.median(p['rerank_ns'] for p in pairs)
    readout=statistics.median(p['cached_slices_ns'] for p in pairs)
    diff=fresh-reused
    return {'recompile_median_ns_per_192':fresh,
            'rerank_median_ns_per_192':reused,
            'rerank_relative_speed':fresh/reused,
            'source_build_once_ns_per_64':build_ns,
            'first_three_policy_batches_including_source_ns':build_ns+reused,
            'three_policy_batches_fresh_ns':fresh,
            'estimated_break_even_three_policy_batches':
                int((build_ns+diff-1)//diff) if diff>0 else None,
            'cached_slices_median_ns_per_192':readout,
            'rerank_regression':reused>fresh}


def check_record(record, *, verify_files=True, verify_graphs=True):
    require(record['experiment']=='020' and record['synthetic_only'] is True and
            record['model_fits']==0, 'study or trained-model claims')
    require(record['source_commit']==SOURCE_COMMIT and
            record['source_sha256']==SOURCE_SHA256,'source pin identity')
    require(record['seed']==18018 and record['rounds']==ROUNDS and
            record['words_per_arm']==WORDS and tuple(record['k_values'])==K_VALUES,
            'frozen grid identity')
    require(record['policies']==[vars(p) for p in POLICIES], 'score policies were changed')
    require(record['hash_seed']=='0' and tuple(record['cpu_affinity'])==(0,1),
            'frozen two-core source environment')
    require(len(record['arms'])==len(ARMS), 'missing experiment arm')
    if verify_files:
        for path, digest in SOURCE_SHA256.items():
            require(hashlib.sha256((ROOT/path).read_bytes()).hexdigest()==digest,
                    f'altered source: {path}')
    for i, arm in enumerate(ARMS):
        row=record['arms'][i]
        require(row['arm']==arm and row['words']==WORDS, f'{arm}: wrong arm identity')
        vocab,words=fixture(arm)
        require(row['lexemes']==len(vocab) and
                row['vocab_sha256']==frozen_digest(sorted(vocab.items())) and
                row['words_sha256']==frozen_digest(words),f'{arm}: changed frozen fixture')
        require(row['policies_sha256']==frozen_digest([vars(p) for p in POLICIES]),
                f'{arm}: policy identity')
        pairs=row['paired_timings']
        require(len(pairs)==ROUNDS,f'{arm}: missing timing pair')
        for idx,pair in enumerate(pairs):
            require(pair['pair']==idx and
                    pair['order']==('recompile,rerank' if idx%2==0 else 'rerank,recompile'),
                    f'{arm}: wrong timing order')
            require(all(type(pair[x]) is int and pair[x]>0
                        for x in ('recompile_ns','rerank_ns','cached_slices_ns')),
                    f'{arm}: invalid raw timing')
            require(pair['recompile_paths_checksum']==row['recompile_returned_paths'] and
                    pair['rerank_paths_checksum']==row['rerank_returned_paths'] and
                    pair['slices_checksum']==row['sliced_returned_paths'],
                    f'{arm}: incorrect work checksum')
        build=row['summary']['source_build_once_ns_per_64']
        require(type(build) is int and build>0, f'{arm}: invalid original compilation cost')
        original_hash=hashlib.sha256(json.dumps(
            {'paired_timings':pairs,'source_build_once_ns_per_64':build},
            sort_keys=True,separators=(',',':')).encode()).hexdigest()
        require(original_hash==ARM_OBSERVATION_SHA256[arm],
                f'{arm}: original raw observations changed')
        require(row['summary']==independently_recomputed_summary(pairs,build),
                f'{arm}: incorrect timing arithmetic')
        if verify_graphs:
            models=[configured(vocab,p) for p in POLICIES]
            sources=[compile_stable_compound_rank(models[0],w) for w in words]
            reused=[[rerank_compiled_lexical_lattice(source,policy)
                     for source in sources] for policy in POLICIES]
            reference=[[compile_stable_compound_rank(model,w)
                        for w in words] for model in models]
            require(all(old.ranked==new.ranked and old.examined_updates==new.examined_updates
                        for group_old,group_new in zip(reference,reused)
                        for old,new in zip(group_old,group_new)),f'{arm}: changed predictions')
            require(row['source_edges']==sum(source.source_edge_count for source in sources) and
                    row['source_compiler_updates']==sum(source.examined_updates for source in sources) and
                    row['rerank_updates']==sum(v.examined_updates for group in reused for v in group),
                    f'{arm}: changed edge/update counts')
            require(row['recompile_returned_paths']==sum(len(v.ranked) for group in reference for v in group)
                    and row['rerank_returned_paths']==sum(len(v.ranked) for group in reused for v in group),
                    f'{arm}: changed ranked path counts')
            expected_slices=sum(len(v.ranked_top_k(k)) for group in reused for v in group
                                for k in K_VALUES)
            require(row['sliced_returned_paths']==expected_slices,
                    f'{arm}: changed cached output count')
            def sig(v):
                return (v.score_units,v.analysis.status,
                        [(p.start,p.end,p.byte_start,p.byte_end,p.lexeme,p.linker,p.edit)
                         for p in v.analysis.pieces])
            digest=frozen_digest([[[sig(item) for item in ranked.ranked]
                                   for ranked in group] for group in reused])
            require(row['reranked_paths_sha256']==digest,
                    f'{arm}: full ranking identity mismatch')
    return {'experiment':'020','status':'verified_synthetic_component',
            'words':len(ARMS)*WORDS,'policy_word_comparisons':len(ARMS)*WORDS*len(POLICIES),
            'original_paired_timings':len(ARMS)*ROUNDS}


if __name__=='__main__':
    print(json.dumps(check_record(read_receipt()),sort_keys=True))
