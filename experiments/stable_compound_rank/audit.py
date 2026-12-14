"""Independent EXP018 fixed-receipt auditor; validates all raw timing pairs."""

import hashlib
import json
import lzma
from pathlib import Path
import statistics

from benchmark import ARMS, WORDS, ROUNDS, K_VALUES, SEED, fixture, frozen_digest
from tokenizer_engine.compounds import CompoundTokenizer
from tokenizer_engine.stable_compound_rank import compile_stable_compound_rank

ROOT = Path(__file__).parents[2]
ARCHIVE = Path(__file__).with_name('receipt_018.json.xz')
SOURCE_COMMIT = '3dae02fed68d59818138afd56a2fc2efe9f6a8b0'
ARCHIVE_SHA256 = 'c3949e4214546d309aa3c07e262cc7e15aa3fc991ba996bd3695ab5575e19ccc'
RAW_SHA256 = 'f5bed918f47a46d787504bd092f592fc2e230335093c75958cba32cecef6abf1'
SOURCE_SHA256 = {
    'experiments/stable_compound_rank/benchmark.py':
        'bcf2352da4c77e302a4186d8aeb2e47d1662f56f830287d5d2134d956756f6cf',
    'experiments/stable_compound_rank/test_stable_rank.py':
        '1c7b11c39a5fd25d6d81a35ddd1c108a95e7be0c650e98ca61994e9545376d79',
    'src/tokenizer_engine/compounds.py':
        '56b8bcd65fca058825880eb2861681752f351566771482ea8e0ba42c46585f66',
    'src/tokenizer_engine/stable_compound_rank.py':
        'bc840689009c8ddfbb3eee7506abf53e7044dba770028f3f806cd1a3e83c6c24',
    'src/tokenizer_engine/utf8.py':
        '1a6dab8567c479bb258a34342cbb21b997362ea33452c871351cfdf9727d9cf8',
}
PAIR_SHA256 = {
    'sparse_swedish_style': '8ecf378a9fcb753ba55c4ee2f4327d6c49da4fe20dd5355c3b0cc7db2f3f4f2c',
    'medium_ab': '04b0acd44fe8c23487af71075ed7cc5605531c7c42c2468ff653b385b612ca7f',
    'dense_ties': '33564ef0969c7eb0dc20f0168c5298adebfa9252771c0e1448b0317ba055c222',
}


def require(condition, failure):
    if not condition:
        raise ValueError(f'EXP018 evidence: {failure}')


def read_receipt(path=ARCHIVE):
    data = Path(path).read_bytes()
    require(len(data) <= 8192, 'oversize compressed receipt')
    require(hashlib.sha256(data).hexdigest() == ARCHIVE_SHA256, 'archive digest mismatch')
    raw = lzma.decompress(data)
    require(len(raw) <= 100_000, 'oversize uncompressed receipt')
    require(hashlib.sha256(raw).hexdigest() == RAW_SHA256, 'raw receipt digest mismatch')
    return json.loads(raw)


def verify_source(record):
    require(record['source_commit'] == SOURCE_COMMIT, 'wrong frozen source commit')
    require(record['source_sha256'] == SOURCE_SHA256, 'source hash field mismatch')
    for path, digest in SOURCE_SHA256.items():
        require(hashlib.sha256((ROOT / path).read_bytes()).hexdigest() == digest,
                f'checked-out source is not exact archived source: {path}')


def independent_summary(pairs):
    old = statistics.median(p['legacy_ns'] for p in pairs)
    new = statistics.median(p['new_ns'] for p in pairs)
    sliced = statistics.median(p['reused_slice_ns'] for p in pairs)
    return {
        'legacy_median_ns_per_64':old,
        'new_is_slower':bool(new > old),
        'new_median_ns_per_64':new,
        'new_over_legacy_runtime':new/old,
        'new_relative_speed':old/new,
        'reused_slice_median_ns_per_64':sliced,
    }


def audit(record, *, check_files=True, check_graphs=True):
    require(record['experiment'] == '018' and
            record['scope'] == 'fictional_exact_dyadic_component_only', 'study identity')
    require(record['model_fits'] == 0 and record['natural_swedish_scores'] == 0,
            'unsupported model or source claim')
    require(record['source_commit'] == SOURCE_COMMIT and
            record['source_sha256'] == SOURCE_SHA256, 'wrong source pin')
    require(record['seed'] == SEED and record['rounds'] == ROUNDS and
            record['words_per_arm'] == WORDS and tuple(record['k_values']) == K_VALUES,
            'frozen experiment grid mismatch')
    require(record['python_hash_seed'] == '0' and tuple(record['cpu_affinity']) == (0,1),
            'CPU/hash-seed control mismatch')
    require(record['source_files_byte_matched_github'] is True, 'source identity assertion')
    require(len(record['arms']) == len(ARMS), 'missing experiment arm')
    if check_files:
        verify_source(record)
    for i, arm in enumerate(ARMS):
        row=record['arms'][i]
        require(row['arm'] == arm and row['words'] == WORDS, f'{arm}: wrong arm identity')
        vocab, words = fixture(arm)
        require(row['lexemes'] == len(vocab), f'{arm}: vocabulary size')
        require(row['vocab_sha256'] == frozen_digest(sorted(vocab.items())) and
                row['words_sha256'] == frozen_digest(words), f'{arm}: fixture changed')
        require(row['total_target_bytes'] == sum(len(w.encode('utf-8')) for w in words),
                f'{arm}: source byte count changed')
        timings=row['paired_timings']
        require(len(timings) == ROUNDS, f'{arm}: missing timing pairs')
        for k, pair in enumerate(timings):
            require(pair['pair'] == k and
                    pair['order'] == ('legacy,new' if k%2 == 0 else 'new,legacy'),
                    f'{arm}: paired order changed')
            require(all(type(pair[key]) is int and pair[key] > 0
                        for key in ('legacy_ns','new_ns','reused_slice_ns')),
                    f'{arm}: invalid timed cost')
            require(pair['old_paths_checksum'] == row['legacy_returned_paths'] and
                    pair['new_paths_checksum'] == row['stable_returned_paths'],
                    f'{arm}: timed result checksum mismatch')
            require(type(pair['sliced_paths_checksum']) is int and pair['sliced_paths_checksum'] > 0,
                    f'{arm}: invalid slice count')
        timing_hash=hashlib.sha256(json.dumps(
            timings,sort_keys=True,separators=(',',':')).encode()).hexdigest()
        require(timing_hash == PAIR_SHA256[arm], f'{arm}: per-pair digest mismatch')
        require(row['summary'] == independent_summary(timings),
                f'{arm}: summary arithmetic mismatch')
        if check_graphs:
            model=CompoundTokenizer(vocab,max_parts=8,max_word_length=128)
            old = [model.analyze(w,top_k=16) for w in words]
            new = [compile_stable_compound_rank(model,w,max_k=16) for w in words]
            require(row['legacy_returned_paths'] == sum(len(x) for x in old),
                    f'{arm}: legacy paths mismatch')
            require(row['stable_returned_paths'] == sum(len(x.ranked) for x in new),
                    f'{arm}: stable paths mismatch')
            require(row['stable_edges'] == sum(x.source_edge_count for x in new) and
                    row['stable_updates'] == sum(x.examined_updates for x in new),
                    f'{arm}: source graph arithmetic mismatch')
            signatures=[[(v.score_units,v.analysis.status,
                          [(p.start,p.end,p.byte_start,p.byte_end,p.lexeme,p.linker,p.edit)
                           for p in v.analysis.pieces]) for v in x.ranked] for x in new]
            require(row['stable_rankings_sha256'] == frozen_digest(signatures),
                    f'{arm}: full ranking digest mismatch')
            observed_slices = sum(min(len(x.ranked),k) for x in new for k in K_VALUES)
            require(all(pair['sliced_paths_checksum'] == observed_slices for pair in timings),
                    f'{arm}: cached readout count mismatch')
    return {'experiment':'018', 'status':'verified_synthetic_component',
            'arms_checked':len(ARMS), 'words_checked':len(ARMS)*WORDS,
            'pairs_checked':len(ARMS)*ROUNDS}


if __name__ == '__main__':
    print(json.dumps(audit(read_receipt()),sort_keys=True))
