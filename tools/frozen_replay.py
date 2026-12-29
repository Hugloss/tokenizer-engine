"""Offline replay of original tokenizer studies in isolated temporary trees."""

from contextlib import contextmanager
import io
import os
from pathlib import Path
import subprocess
import tarfile
import tempfile


# Completed research revisions (including the original receipts and audit
# code), not training revisions. Never infer a revision from a failing test.
REPLAY_COMMITS = {
    'adaptive_pair_fusion': 'c0d15fa2cab9a24040fc46d4d24e8388b4b518fc',
    'compound_ambiguity': '401fcbfacead80f35c9b6fbbc7df5576fd01a1d0',
    'compound_lattice': 'ab4ba40b7ca1624d95aa626f3f66d37ed07d61e8',
    'contextual_variant_retrieval': '1ae4a3d2a84442dee072c51a307883eba46f3fea',
    'exact_beam_insertion': '9649f2f1857ce3954e8cc246ae7e6975da57b771',
    'exact_prefix_keys': '4e75be9907cf584a1fab69006968e9774c9ded6a',
    'exact_score_floor': 'e162b4921f07e6c7f489305b74bb3224db2ec7a8',
    'hybrid_compounds': 'bf46348b9677227404b20001365a82e73ef44a80',
    'marker_free_compounds': '3b1185a3686962f2d9fb51f8c69550516e8d710e',
    'policy_lattice_reuse': '2d04cc81e9a0b401c92f57ada5e841d314fd7052',
    'sentencepiece_compounds': 'e0e1491b660abfeb9347b81c566df27b0269e1fb',
    'siamese_lexical_embeddings': 'edc09b89d042d91261615591111ff787412947ac',
    'six_view_neural_fusion': '1f908912edc903f10a2778b6ed6dd380113115be',
    'source_only_lexical': 'baf1f2be21153a2bcd897c0f64c3f1cc9b6c7d34',
    'spelling_variant_evidence': '5faffb397df3d745951b6aea5e6d4c9297f0b3b6',
    'stable_compound_rank': '94833e028ef840c691e64399776e3dd0e837116c',
    'stable_score_reuse': 'ce885b694b4cf740168d9476c42d2628a69ba617',
    'swedish_ascii_variants': '561bcbdca48e3a4e15460801d54b0feeb7968693',
    'swedish_initial_sound': '92064f0f90dc25fc3e3de01a12c04cb780a92981',
    'variant_source_agreement': '2ad2c143148adeaaa7e98d057d603c17ce83e952',
}


def historical_modules(study):
    """Keep live controls separate from tests tied to original source bytes."""
    if study not in REPLAY_COMMITS:
        return frozenset()
    modules = {'test_audit'}
    if study == 'source_only_lexical':
        modules.add('test_lexical_source_grid')
    if study == 'exact_prefix_keys':
        modules.add('test_audit_replay')
    return frozenset(f'experiments.{study}.{name}' for name in modules)


def _git(repo, *args):
    env = {k: v for k, v in os.environ.items() if not k.startswith('GIT_')}
    env['GIT_NO_LAZY_FETCH'] = '1'
    return subprocess.check_output(
        ['git', '--no-replace-objects', '-C', str(repo), *args],
        env=env, stderr=subprocess.PIPE, timeout=30)


@contextmanager
def replay_tree(repo: Path, study: str):
    """Run current controls against the original, independently pinned source.

    An archive never substitutes for a missing or altered local receipt.
    Keep the historical imports, package and package tests together. In
    particular, EXP022 predates the public atomic-work counter.
    """
    revision = REPLAY_COMMITS[study]
    relative = Path('experiments') / study
    live = repo / relative
    if live.is_symlink() or live.parent.is_symlink() or not live.is_dir():
        raise ValueError('missing or linked research directory')
    # Never hide local source changes behind a clean historical export.
    _git(repo, 'diff', '--quiet', '--no-ext-diff', 'HEAD', '--',
         'src', 'tests', 'docs', 'experiments')
    data = _git(repo, 'archive', '--format=tar', revision, 'src', 'tests', 'docs', 'experiments')
    with tempfile.TemporaryDirectory(prefix='tokenizer-replay-') as tmp:
        root = Path(tmp)
        with tarfile.open(fileobj=io.BytesIO(data), mode='r:') as archive:
            for item in archive:
                if item.isdir():
                    continue
                path = Path(item.name)
                if not item.isfile() or path.is_absolute() or '..' in path.parts:
                    raise ValueError('unsafe historical tree entry')
                target = root / path
                target.parent.mkdir(parents=True, exist_ok=True)
                with archive.extractfile(item) as source, target.open('xb') as dest:
                    dest.write(source.read())

        original = root / relative
        if not original.is_dir():
            raise ValueError('missing historical study')
        for frozen in original.rglob('*'):
            local = live / frozen.relative_to(original)
            if local.is_symlink() or local.is_dir() != frozen.is_dir():
                raise ValueError('linked or missing study input')
            if frozen.is_file():
                if not local.is_file():
                    raise ValueError('missing study input')
                if frozen == root / 'experiments/sentencepiece_compounds/test_audit.py':
                    # EXP010's original test used the wrong result key. Only
                    # the corrected test is supplied by the current checkout.
                    frozen.write_bytes(local.read_bytes())
                elif local.read_bytes() != frozen.read_bytes():
                    raise ValueError(f'changed original study input: {local.name}')
        yield root
