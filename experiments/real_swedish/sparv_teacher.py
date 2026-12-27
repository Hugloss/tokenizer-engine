"""Offline EXP008 strict-root training adapter. No downloads or automatic fits."""

from dataclasses import dataclass
import hashlib
from importlib.metadata import version
import io
import json
import math
from pathlib import Path
import pickle
import unicodedata
from zipfile import ZipFile

from preflight import byte_offsets_for_gaps, certify, certify_training_teacher_ids


def _check(raw, expected):
    if hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError("teacher artifact digest mismatch")
    return raw


class _ModelReader(pickle.Unpickler):
    """For the reviewed, digest-pinned Sparv release only."""

    def find_class(self, module, name):
        if module not in {"copy_reg", "__builtin__", "nltk.probability"}:
            raise ValueError("unrecognized model class")
        import copyreg
        from nltk.probability import FreqDist, LidstoneProbDist
        allowed = {
            ("nltk.probability", "FreqDist"): FreqDist,
            ("nltk.probability", "LidstoneProbDist"): LidstoneProbDist,
            ("copy_reg", "_reconstructor"): copyreg._reconstructor,
            ("__builtin__", "object"): object,
            ("__builtin__", "dict"): dict,
        }
        if (module, name) not in allowed:
            raise ValueError("unrecognized model class")
        return allowed[module, name]


def load_sparv(directory, *, manifest_sha256):
    """Pass an independently reviewed manifest digest, never one from an untrusted bundle."""
    root = Path(directory)
    meta = json.loads(_check((root / "provenance.json").read_bytes(), manifest_sha256))
    names = {"sparv-5.3.1-py3-none-any.whl", "models-MIT.txt", "saldo.compound.pickle",
             "nst_comp_pos.pickle", "stats.pickle"}
    files = {f["name"]: f for f in meta["files"]}
    if (meta["source_id"] != "TOK-D014" or set(files) != names
            or len(files) != len(meta["files"]) or version("sparv") != "5.3.1"):
        raise ValueError("unexpected teacher release")

    def read(name):
        item = files[name]
        receipt = json.loads(_check((root / (name + ".receipt.json")).read_bytes(),
                                    item["receipt_sha256"]))
        raw = _check((root / name).read_bytes(), item["sha256"])
        if (receipt["source_id"] != meta["source_id"] or receipt["original_filename"] != name
                or receipt["sha256"] != item["sha256"] or receipt["source_url"] != item["url"]
                or not len(raw) == receipt["bytes_verified"] == item["bytes"]):
            raise ValueError("teacher receipt mismatch")
        return raw

    read("models-MIT.txt")
    from sparv.modules.saldo import compound as engine
    with ZipFile(io.BytesIO(read("sparv-5.3.1-py3-none-any.whl"))) as wheel:
        if wheel.read("sparv/modules/saldo/compound.py") != Path(engine.__file__).read_bytes():
            raise ValueError("installed compound implementation differs from wheel")

    def model(name):
        return _ModelReader(io.BytesIO(read(name))).load()

    # Supply the verified objects without reopening a path in Sparv's pickle loader.
    lex = object.__new__(engine.SaldoCompLexicon)
    lex.lexicon = model("saldo.compound.pickle")
    stats = object.__new__(engine.StatsLexicon)
    stats.lexicon = model("stats.pickle")
    nst = model("nst_comp_pos.pickle")
    empty = engine.InFileLexicon([])

    def analyze(surface):
        # Isolated words have no independently supplied contextual POS.
        candidates = engine.compound(lex, empty, surface, msd=None)
        ranked = engine.rank_compounds(candidates, nst, stats)
        return bool(lex.lookup(surface)), tuple(
            Analysis(tuple(p[0] for p in parts), tuple(p[1] for p in parts), float(score))
            for score, parts in ranked
        )

    return analyze


@dataclass(frozen=True)
class Analysis:
    parts: tuple[str, ...]
    lemgrams: tuple[str, ...]
    score: float


@dataclass(frozen=True)
class Observation:
    source_id: str
    surface: str
    full_lookup: bool
    alternatives: tuple[Analysis, ...]
    status: str
    gaps: tuple[int, ...]
    byte_offsets: tuple[int, ...]


def observe(word, analyze):
    full, analyses = analyze(word.surface)
    gaps = ()
    status = "no_analysis"
    if analyses:
        top = analyses[0]
        if any(not math.isfinite(a.score) or a.score < 0 or len(a.parts) < 2
               or len(a.parts) != len(a.lemgrams) or not all(a.parts) for a in analyses):
            raise ValueError("invalid teacher analysis")
        tied = {a.parts for a in analyses
                if len(a.parts) == len(top.parts) and a.score == top.score}
        if len(tied) > 1:
            status = "ambiguous"
        elif "".join(top.parts) != word.surface:
            status = "nonliteral"
        elif len(top.parts) > 4:
            status = "over_capacity"
        else:
            status = "observed"
            gaps = tuple(len("".join(top.parts[:i])) for i in range(1, len(top.parts)))
    if any(unicodedata.combining(word.surface[g]) for g in gaps):
        status, gaps = "combining_mark", ()
    return Observation(word.source_id, word.surface, full, analyses, status, gaps,
                       byte_offsets_for_gaps(word.surface, gaps))


def training_observations(words, aliases, analyze, *, expected_manifest):
    """Re-certify immutable reviewed inputs before making any teacher call."""
    audit = certify(words, aliases)
    if audit.input_manifest_sha256 != expected_manifest:
        raise ValueError("reviewed inventory changed")
    if not audit.strict_root_qualified:
        raise ValueError("EXP008 strict-root minimum or fitting cohort missing")
    observations = tuple(observe(w, analyze) for w in audit.cohorts["train"])
    counts = certify_training_teacher_ids(audit, tuple(o.source_id for o in observations if o.gaps))
    return observations, counts


def _control(surface, gaps):
    """Change one teacher cut deterministically, without consulting gold."""
    for i in range(1, len(surface)):
        if i not in gaps and not unicodedata.combining(surface[i]):
            return tuple(sorted((*gaps[1:], i)))
    return ()


@dataclass(frozen=True)
class TrainingRow:
    source_id: str
    surface: str
    gold: tuple[int, ...]
    teacher: tuple[int, ...]
    wrong: tuple[int, ...]


def prepare_training(words, aliases, analyze, *, expected_manifest):
    """Bind all arms to a single audited set of words and one teacher pass."""
    audit = certify(words, aliases)
    eligible = [w for w in audit.cohorts["train"] if len(w.boundaries) <= 3]
    if any(not any(w.formation == "compound" and len(w.boundaries) <= 3
                   for w in audit.cohorts[group]) for group in ("train", "validation")):
        raise ValueError("no in-capacity fitting or validation compounds")
    if sum(w.formation == "compound" and len(w.boundaries) <= 3
           for w in audit.cohorts["test"]) < 50:
        raise ValueError("insufficient test compounds within model capacity")
    observations, counts = training_observations(
        words, aliases, analyze, expected_manifest=expected_manifest)
    labels = {o.source_id: o.gaps for o in observations}
    rows = []
    for w in eligible:
        gaps = labels[w.source_id]
        wrong = _control(w.surface, gaps) if gaps else ()
        rows.append(TrainingRow(w.source_id, w.surface, w.boundaries,
                                gaps if wrong else (), wrong))
    counts["gold_over_capacity"] = len(observations) - len(rows)
    counts["matched_exposures"] = sum(bool(r.teacher) for r in rows)
    return tuple(rows), observations, counts


def batch_loss(result, rows, arm):
    """Gold partition NLL plus positive-only auxiliary gap supervision."""
    import torch
    from tokenizer_engine.neural import segmentation_nll

    if arm not in ("gold", "teacher", "wrong"):
        raise ValueError("unknown arm")
    probs = result.boundary_probs
    if not rows or len(rows) != len(probs):
        raise ValueError("batch row mismatch")
    gold = torch.zeros_like(probs, dtype=torch.bool)
    auxiliary = []
    for i, row in enumerate(rows):
        if len(row.surface) > probs.shape[1]:
            raise ValueError("truncated surface")
        gold[i, list(row.gold)] = True
        gaps = () if arm == "gold" else getattr(row, arm)
        if gaps:
            p = probs[i, list(gaps)]
            auxiliary.append(-p.clamp_min(torch.finfo(p.dtype).tiny).log().mean())
    loss = segmentation_nll(result, gold)
    return loss + torch.stack(auxiliary).sum() / len(rows) if auxiliary else loss


def fit_matched(words, aliases, analyze, *, expected_manifest, permission_ref):
    """Opt-in EXP008 training only. No evaluation or writes. Caller controls CPU affinity."""
    if not isinstance(permission_ref, str) or not permission_ref.strip():
        raise PermissionError("separate EXP008 training permission required")
    rows, observations, counts = prepare_training(
        words, aliases, analyze, expected_manifest=expected_manifest)
    if not counts["matched_exposures"]:
        raise ValueError("no matched training supervision")
    import torch
    from exp008_neural import BATCH, EPOCHS, LR, SEEDS, GapModel, build_vocab, encode_batch
    from tokenizer_engine.neural import segment_pool

    torch.set_num_threads(2)
    vocab = build_vocab([{"surface": row.surface} for row in rows])
    models = {}
    for seed in SEEDS:
        for arm in ("gold", "teacher", "wrong"):
            torch.manual_seed(seed)
            generator = torch.Generator().manual_seed(seed)
            student = GapModel(len(vocab) + 2)
            optimizer = torch.optim.Adam(student.parameters(), lr=LR)
            for _ in range(EPOCHS):
                order = torch.randperm(len(rows), generator=generator).tolist()
                for start in range(0, len(rows), BATCH):
                    batch = [rows[j] for j in order[start:start + BATCH]]
                    inputs = [{"surface": r.surface, "boundaries": r.gold} for r in batch]
                    tokens, _ = encode_batch(inputs, vocab, max(len(r.surface) for r in batch))
                    result = segment_pool(*student(tokens))
                    loss = batch_loss(result, batch, arm)
                    optimizer.zero_grad()
                    loss.backward()
                    optimizer.step()
            models[seed, arm] = student
    return models, vocab, observations, counts
