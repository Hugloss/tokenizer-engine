"""Independent EXP015 evidence audit: exact source, fixture and timing arithmetic."""

import hashlib
import json
import lzma
import math
from pathlib import Path
import statistics

from tokenizer_engine.byte_matching import compile_byte_matcher
from benchmark import fixture, fingerprint, SIZES, NUM_WORDS, ROUNDS, SEED

ROOT = Path(__file__).parents[2]
ARCHIVE = Path(__file__).with_name('receipt_015.json.xz')
ARCHIVE_SHA256 = 'fcec6a1bb4615d6797316d44a58808be4cf45d7b157b2866e9f3fbe8ad00e8d6'
RAW_SHA256 = '136cb87e01b14df527e6fe146ebb68adcd8c39e328823f50052ee11b48b59b17'
FROZEN_COMMIT = '6495385936b70a10346fc47ce9b56674011981fd'
TIMING_SHA256 = {
    8: '77440a96acc2322b8b78b96d5102ba06b5bf977fc12063a17ab24d8899b322cf',
    256: '84df51fbfc05e35222abd35e82d6884e16cbe6d0a79eaba2a1c1d71ce30c0a8c',
    2048: '193a6f3489309ad8ec615eaf4089bd8709530d159f678bd38d0e4081b297db90',
    8192: 'be8cd2e4b5cdd388e9c5000b884fb43c48337b3423a730c8e0252f25328b51e5',
}
PINNED_SOURCES = {
    'experiments/compiled_byte_matching/benchmark.py':
        '1ac02d3ef5026b077aed71c72712599790259efd027b079336cc1bd01bfe33a9',
    'experiments/compiled_byte_matching/test_matcher.py':
        '3e77fd50042e9246f5531240f4cbbe253f6fb5ee4107a6cf81bc1324179772a4',
    'experiments/finite_state_byte_dp/forward.py':
        'ad2db03ece39ab97260968e4aa6dd0ebff6e412f80329c842747dab8631e00b5',
    'src/tokenizer_engine/byte_matching.py':
        '640377a3c2c76762af41689e02f2344c99b037c1f9cf88fc49cf3d39fc198bab',
}


def _must(ok, why):
    if not ok:
        raise ValueError(f'EXP015 audit: {why}')


def read_receipt(archive=ARCHIVE):
    packed = Path(archive).read_bytes()
    _must(len(packed) <= 8192, 'oversize packed receipt')
    _must(hashlib.sha256(packed).hexdigest() == ARCHIVE_SHA256, 'packed digest mismatch')
    raw = lzma.decompress(packed)
    _must(len(raw) <= 100_000, 'oversize raw receipt')
    _must(hashlib.sha256(raw).hexdigest() == RAW_SHA256, 'original receipt digest mismatch')
    return json.loads(raw)


def check_source(record):
    _must(record['source_sha256'] == PINNED_SOURCES, 'source pin field mismatch')
    _must(record['source_commit'] == FROZEN_COMMIT, 'frozen pre-timing commit mismatch')
    for path, digest in PINNED_SOURCES.items():
        content = (ROOT / path).read_bytes()
        _must(hashlib.sha256(content).hexdigest() == digest, f'changed source: {path}')


def check_evidence(record, *, verify_files=True):
    _must(record['experiment'] == '015' and record['status'] == 'completed_component_benchmark', 'study identity')
    _must(record['synthetic_only'] is True and record['model_fits'] == 0, 'incorrect domain claim')
    _must(record['source_commit'] == FROZEN_COMMIT and record['source_sha256'] == PINNED_SOURCES, 'source pins')
    _must(record['seed'] == SEED and record['rounds'] == ROUNDS and
          record['words_per_arm'] == NUM_WORDS, 'experiment grid identity')
    _must(record['hash_seed'] == '0' and len(record['affinity']) == 2, 'environment contract')
    _must(len(record['arms']) == len(SIZES), 'missing or duplicated vocabulary arm')
    if verify_files:
        check_source(record)
    for i, size in enumerate(SIZES):
        arm = record['arms'][i]
        _must(arm['vocab_size'] == size and arm['words'] == NUM_WORDS, 'arm size')
        vocab, words = fixture(size)
        matcher = compile_byte_matcher(vocab)
        graphs = [matcher.match_lattice(word) for word in words]
        values = {
            'vocabulary_sha256': fingerprint([(k,v.hex()) for k,v in vocab.items()]),
            'words_sha256': fingerprint(words),
            'total_target_bytes': sum(len(g.target) for g in graphs),
            'total_edges': sum(g.edge_count for g in graphs),
            'sum_exact_path_counts': sum(g.exact_path_count for g in graphs),
            'compiled_trie_nodes': len(matcher.nodes),
            'compiled_trie_transitions': matcher.trie_transition_count,
            'compiled_piece_bytes': matcher.total_piece_bytes,
            'indexed_transition_checks': sum(g.byte_transition_checks for g in graphs),
            'scan_startswith_trials_upper_bound': size * sum(len(g.target) for g in graphs),
        }
        for field, expected in values.items():
            _must(arm[field] == expected, f'{size}: {field} drift')
        timings = arm['paired_timings']
        _must(len(timings) == ROUNDS, f'{size}: missing pairs')
        for pair_idx, pair in enumerate(timings):
            _must(pair['pair'] == pair_idx, f'{size}: pair order')
            _must(pair['order'] == ('scan,reused' if pair_idx%2==0 else 'reused,scan'),
                  f'{size}: alternating A/B order')
            _must(all(type(pair[x]) is int and pair[x] > 0 for x in ('scan_ns','reused_ns')),
                  f'{size}: nonpositive/noninteger timing')
            _must(pair['edge_checksum'] == arm['total_edges'], f'{size}: mismatched timing checksum')
        timing_digest = hashlib.sha256(json.dumps(
            timings, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
        _must(timing_digest == TIMING_SHA256[size], f'{size}: original per-pair digest mismatch')
        scan = statistics.median(sorted(x['scan_ns'] for x in timings))
        reuse = statistics.median(sorted(x['reused_ns'] for x in timings))
        summary = arm['summary']
        _must(type(summary['compile_once_ns']) is int and summary['compile_once_ns'] > 0,
              f'{size}: invalid build timing')
        build = summary['compile_once_ns']
        diff = scan - reuse
        expected_summary = {
            'median_scan_ns_per_64': scan,
            'median_reused_ns_per_64': reuse,
            'median_reused_speedup': scan / reuse,
            'compile_once_ns': build,
            'single_64_words_including_compilation_ns': build + reuse,
            'single_64_words_scan_ns': scan,
            'break_even_words': math.ceil(build*NUM_WORDS/diff) if diff > 0 else None,
            'net_speedup_after_64_words': scan / (build + reuse),
            'word_count': NUM_WORDS,
            'vocabulary_size': size,
        }
        _must(summary == expected_summary, f'{size}: summary arithmetic mismatch')
    return {'experiment':'015', 'status':'verified', 'vocab_sizes': list(SIZES),
            'word_lattices_verified':len(SIZES)*NUM_WORDS,
            'timing_pairs_verified':len(SIZES)*ROUNDS}


if __name__ == '__main__':
    print(json.dumps(check_evidence(read_receipt()), sort_keys=True))
