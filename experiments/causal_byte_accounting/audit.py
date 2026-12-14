"""Independent bounded replay and mathematical reconciliation of EXP011 evidence."""

import argparse
import hashlib
import json
import lzma
import math
from pathlib import Path

from benchmark import experiment

SOURCE_COMMIT = '17da20d5d5b6fa02d537536915c445d24670a9c8'
RAW_SHA256 = '18de226d561282160f0ecfb44e0bbbb9156167aee2208eef0e438eea9452705e'
PACKED_SHA256 = '235f227e55ff9a4c29bfae02e9b2dd09445bb2e09a7b704084f23ed3d4c5f06f'
EXPECTED_SOURCES = {
    'accounting.py': '4801a9002a4ca2bf7f11b1bce35f0395aa4ad6517ec76bc1f22cc9521459f555',
    'benchmark.py': 'b44b107b036ff3a2fc8e0d0c1264e6ffc793505b9c568f49d30dc9404e21a997',
    'utf8.py': '1a6dab8567c479bb258a34342cbb21b997362ea33452c871351cfdf9727d9cf8',
}
MAX_COMPRESSED = 16_384
MAX_RAW = 32_768


def audit_bytes(packed: bytes, *, source_paths: dict[str, Path]) -> dict:
    if not isinstance(packed, bytes) or len(packed) > MAX_COMPRESSED:
        raise ValueError('invalid packed receipt length/type')
    if hashlib.sha256(packed).hexdigest() != PACKED_SHA256:
        raise ValueError('packed receipt SHA-256 mismatch')
    decoder = lzma.LZMADecompressor(format=lzma.FORMAT_XZ)
    try:
        raw = decoder.decompress(packed, max_length=MAX_RAW+1)
    except (lzma.LZMAError, EOFError) as exc:
        raise ValueError('invalid xz stream') from None
    if not decoder.eof or decoder.unused_data or len(raw) > MAX_RAW:
        raise ValueError('truncated, oversized or appended stream')
    if hashlib.sha256(raw).hexdigest() != RAW_SHA256:
        raise ValueError('original receipt SHA-256 mismatch')
    try:
        receipt = json.loads(raw)
    except (UnicodeDecodeError, ValueError):
        raise ValueError('invalid JSON receipt') from None
    if receipt['source_commit'] != SOURCE_COMMIT:
        raise ValueError('source freeze changed')
    if receipt['source_sha256'] != EXPECTED_SOURCES:
        raise ValueError('source hashes changed')
    if set(source_paths) != set(EXPECTED_SOURCES):
        raise ValueError('source inventory incomplete or excessive')
    for key, path in source_paths.items():
        if hashlib.sha256(path.read_bytes()).hexdigest() != EXPECTED_SOURCES[key]:
            raise ValueError('source file does not match frozen benchmark')
    result=receipt['result']
    if receipt['cpu_affinity'] != [0,1] or result['trained_models'] != 0 or not result['synthetic_only']:
        raise ValueError('scope or hardware claims modified')
    # Closed-form checks independent of code under test.
    u = result['uniform_overlapping']
    if not (math.isclose(u['canonical_probability'],1/16,abs_tol=1e-14) and
            math.isclose(u['alternate_probability'],1/64,abs_tol=1e-14) and
            math.isclose(u['exact_byte_probability'],5/64,abs_tol=1e-14)):
        raise ValueError('independent uniform mass calculation inconsistent')
    if not math.isclose(u['canonical_minus_exact_bpb'],2-math.log2(64/5)/2,abs_tol=1e-12):
        raise ValueError('independent BPB delta inconsistent')
    if not result['single_path_control']['bpb_equal'] or not math.isclose(result['conditional_model_control']['closed_form_probability'],.46,abs_tol=1e-14):
        raise ValueError('single-tokenization or conditional control inconsistent')
    if result['path_budget_negative_control']['observed'] != 'budget_exceeded: number of tokenization paths':
        raise ValueError('truncation negative control not preserved')
    if result != experiment():
        raise ValueError('receipt does not deterministically replay')
    return {'verified':True, 'source_commit':SOURCE_COMMIT,
            'source_sha256':EXPECTED_SOURCES,
            'original_json_sha256':RAW_SHA256,'packed_xz_sha256':PACKED_SHA256,
            'toy_conditions':6,'trained_models':0,
            'note':'synthetic only; no language-model training or Swedish corpus'}


def audit_file(path: Path) -> dict:
    import accounting
    import benchmark
    import tokenizer_engine.utf8 as codec
    return audit_bytes(path.read_bytes(),source_paths={
        'accounting.py':Path(accounting.__file__),
        'benchmark.py':Path(benchmark.__file__),
        'utf8.py':Path(codec.__file__),
    })


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--receipt',type=Path,
                        default=Path(__file__).with_name('receipt_011.json.xz'))
    args=parser.parse_args()
    print(json.dumps(audit_file(args.receipt),sort_keys=True))


if __name__ == '__main__':
    main()
