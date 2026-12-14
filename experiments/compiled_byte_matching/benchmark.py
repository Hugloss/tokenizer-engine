"""EXP015 paired, two-core repeated vocabulary matching; no models are fitted."""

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

from tokenizer_engine.byte_matching import compile_byte_matcher
from forward import compile_byte_lattice

SEED = 15015
SIZES = (8, 256, 2048, 8192)
NUM_WORDS = 64
ROUNDS = 9
BASE_ALPHABET = 'abcdeåö🐎\x00'


def fixture(size: int):
    if size not in SIZES:
        raise ValueError('unknown preregistered vocabulary size')
    rng = random.Random(SEED + size)
    source_alphabet = 'abc' if size == 8 else BASE_ALPHABET
    chars = source_alphabet
    singles = sorted(set(''.join(chars).encode('utf-8')))
    vocab = {i: bytes([b]) for i, b in enumerate(singles)}
    while len(vocab) < size:
        n = len(vocab)
        # Many shared initial-byte prefixes, but few accidental duplicates.
        piece = bytes(rng.choice(singles) for _ in range(rng.randint(2, 8)))
        vocab[n] = piece
    words = []
    while len(words) < NUM_WORDS:
        count = rng.randint(24, 40)
        text = ''.join(rng.choice(chars) for _ in range(count))
        length = len(text.encode('utf-8'))
        if 24 <= length <= 72:
            words.append(text)
    return vocab, tuple(words)


def fingerprint(data):
    return hashlib.sha256(json.dumps(data, ensure_ascii=False,
                                  sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def time_call(fn):
    was_enabled = gc.isenabled()
    if was_enabled:
        gc.disable()
    try:
        start = time.perf_counter_ns()
        checksum = fn()
        return time.perf_counter_ns() - start, checksum
    finally:
        if was_enabled:
            gc.enable()


def summarize_pairs(pairs, build_ns, size):
    baseline = [p['scan_ns'] for p in pairs]
    indexed = [p['reused_ns'] for p in pairs]
    scan = statistics.median(baseline)
    reuse = statistics.median(indexed)
    difference = scan - reuse
    return {
        'median_scan_ns_per_64': scan,
        'median_reused_ns_per_64': reuse,
        'median_reused_speedup': scan / reuse if reuse else None,
        'compile_once_ns': build_ns,
        'single_64_words_including_compilation_ns': build_ns + reuse,
        'single_64_words_scan_ns': scan,
        'break_even_words': math.ceil(build_ns * NUM_WORDS / difference) if difference > 0 else None,
        'net_speedup_after_64_words': scan / (build_ns + reuse),
        'word_count': NUM_WORDS,
        'vocabulary_size': size,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-commit', required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if len(args.source_commit) != 40 or any(c not in '0123456789abcdef' for c in args.source_commit):
        parser.error('exact frozen source commit required')
    if args.output.exists():
        parser.error('refuse to overwrite existing receipt')
    affinity = sorted(os.sched_getaffinity(0)) if hasattr(os, 'sched_getaffinity') else []
    if len(affinity) != 2:
        raise RuntimeError('exactly two CPU affinity cores are required')
    paths = (Path(__file__), Path(__file__).with_name('test_matcher.py'),
             Path(__file__).parents[2] / 'src/tokenizer_engine/byte_matching.py',
             Path(__file__).parents[1] / 'finite_state_byte_dp/forward.py')
    original_hashes = {str(path.relative_to(Path(__file__).parents[2])):
                       hashlib.sha256(path.read_bytes()).hexdigest() for path in paths}
    evidence = []
    for size in SIZES:
        vocab, words = fixture(size)
        index_ns, matcher = time_call(lambda: compile_byte_matcher(vocab))
        # No fitting and no iteration-dependent parameters are adjusted.
        vocab_hash = fingerprint([(k, v.hex()) for k, v in vocab.items()])
        words_hash = fingerprint(words)
        total_edges = total_paths = checks = 0
        for text in words:
            old = compile_byte_lattice(text, vocab)
            new = matcher.match_lattice(text)
            if (old.target, old.token_ids, old.pieces, old.edges,
                old.exact_path_count, old.edge_count) != (
                new.target, new.token_ids, new.pieces, new.edges,
                new.exact_path_count, new.edge_count):
                raise AssertionError('exact lattice mismatch; reject timing result')
            total_edges += new.edge_count
            total_paths += new.exact_path_count
            checks += new.byte_transition_checks
        def scan_all():
            return sum(compile_byte_lattice(text, vocab).edge_count for text in words)
        def reused_all():
            return sum(matcher.match_lattice(text).edge_count for text in words)
        if scan_all() != total_edges or reused_all() != total_edges:
            raise AssertionError('warm-up checksum mismatch')
        pairs = []
        for i in range(ROUNDS):
            if i % 2 == 0:
                scan_ns, scan_checksum = time_call(scan_all)
                reused_ns, indexed_checksum = time_call(reused_all)
                order = 'scan,reused'
            else:
                reused_ns, indexed_checksum = time_call(reused_all)
                scan_ns, scan_checksum = time_call(scan_all)
                order = 'reused,scan'
            if scan_checksum != indexed_checksum or scan_checksum != total_edges:
                raise AssertionError('timed checksum mismatch')
            pairs.append({'pair': i, 'order': order, 'scan_ns': scan_ns,
                          'reused_ns': reused_ns, 'edge_checksum': scan_checksum})
        entry = {
            'vocab_size': size, 'words': len(words), 'vocabulary_sha256': vocab_hash,
            'words_sha256': words_hash, 'total_target_bytes': sum(len(w.encode()) for w in words),
            'total_edges': total_edges, 'sum_exact_path_counts': total_paths,
            'compiled_trie_nodes': len(matcher.nodes),
            'compiled_trie_transitions': matcher.trie_transition_count,
            'compiled_piece_bytes': matcher.total_piece_bytes,
            'indexed_transition_checks': checks,
            'scan_startswith_trials_upper_bound': size * sum(len(w.encode()) for w in words),
            'paired_timings': pairs,
            'summary': summarize_pairs(pairs, index_ns, size),
        }
        evidence.append(entry)
        print(json.dumps({'vocab': size, 'speedup':entry['summary']['median_reused_speedup'],
                          'break_even_words':entry['summary']['break_even_words']}),flush=True)
    if original_hashes != {str(p.relative_to(Path(__file__).parents[2])):
                          hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}:
        raise RuntimeError('source changed during experiment')
    record = {'experiment':'015', 'status':'completed_component_benchmark',
              'source_commit':args.source_commit, 'source_sha256':original_hashes,
              'python':platform.python_version(), 'affinity':affinity,
              'hash_seed':os.environ.get('PYTHONHASHSEED'),
              'seed':SEED,'rounds':ROUNDS,'words_per_arm':NUM_WORDS,
              'synthetic_only':True,'model_fits':0,
              'arms':evidence}
    args.output.parent.mkdir(exist_ok=True,parents=True)
    with args.output.open('x',encoding='utf-8') as fp:
        json.dump(record,fp,ensure_ascii=False,sort_keys=True,allow_nan=False)
        fp.write('\n')


if __name__ == '__main__':
    main()
