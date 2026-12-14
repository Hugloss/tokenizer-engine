"""Frozen synthetic paired benchmark for reusable contextual evidence.

No real corpus, neural model, semantics or production runtime claim.
See PROTOCOL.md for preregistered workload and acceptance boundaries.
"""

from dataclasses import dataclass
import gc
import hashlib
import json
import os
import random
import statistics
import time
from types import MappingProxyType

from tokenizer_engine.sense_fusion import SenseCandidate, word_spans
from tokenizer_engine.sense_router import (
    CompiledExpansionTemplates, ContextDocument, EvidenceSignal,
    ExpansionTemplate, render_approved, route_evidence,
)


SEED = 14030
REPEATS = 7


def pin_two_cores() -> tuple[int, int]:
    if not hasattr(os, "sched_getaffinity") or not hasattr(os, "sched_setaffinity"):
        raise RuntimeError("two-CPU affinity unavailable; do not time")
    permitted = sorted(os.sched_getaffinity(0))
    if len(permitted) < 2:
        raise RuntimeError("fewer than two available CPUs; do not time")
    cores = tuple(permitted[:2])
    os.sched_setaffinity(0, set(cores))
    if len(os.sched_getaffinity(0)) != 2:
        raise RuntimeError("failed two-CPU affinity check")
    return cores


def paired(first, second, *, repeats=REPEATS):
    a_ns, b_ns = [], []
    garbage_collection_enabled = gc.isenabled()
    gc.disable()
    try:
        for i in range(repeats):
            tasks = ((first, a_ns), (second, b_ns))
            if i % 2:
                tasks = tasks[::-1]
            for function, output in tasks:
                start = time.perf_counter_ns()
                function()
                output.append(time.perf_counter_ns() - start)
    finally:
        if garbage_collection_enabled:
            gc.enable()
    return {
        "first_ns": a_ns, "second_ns": b_ns,
        "first_median_ns": statistics.median(a_ns),
        "second_median_ns": statistics.median(b_ns),
        "steady_ratio_first_over_second":
            statistics.median(a_ns) / statistics.median(b_ns),
    }


def original_builder(text):
    """Independent source-faithful original ContextDocument.from_text work."""
    raw = text.encode("utf-8")
    offsets = [0]
    for character in text:
        offsets.append(offsets[-1] + len(character.encode("utf-8")))
    words = word_spans(text)
    return ContextDocument(
        text, hashlib.sha256(raw).hexdigest(), words, tuple(offsets),
        MappingProxyType({word.start: i for i, word in enumerate(words)}),
        None,
    )


def measure():
    cores = pin_two_cores()
    rng = random.Random(SEED)
    vocabulary = ("bilade", "Åsa", "källare", "reser", "räksmörgås",
                  "STRASSE", "Straße", "Europa", "upp", "teknik")
    source = " ".join(rng.choice(vocabulary) for _ in range(2048))
    queries = tuple(rng.choice(vocabulary + ("saknas",)) for _ in range(1200))
    document = ContextDocument.from_text(source)

    def scan():
        return sum(len(tuple(w for w in document.words
                             if w.surface.casefold() == query.casefold()))
                   for query in queries)

    def indexed():
        return sum(len(document.mentions(query)) for query in queries)

    if scan() != indexed():
        raise AssertionError("source scan and indexed mention count disagree")
    for query in set(queries):
        assert document.mentions(query) == tuple(
            w for w in document.words if w.surface.casefold() == query.casefold())

    original = original_builder(source)
    if (original.text, original.sha256, original.words, original.byte_offsets,
            dict(original.word_start_index)) != (
            document.text, document.sha256, document.words, document.byte_offsets,
            dict(document.word_start_index)):
        raise AssertionError("original builder source evidence changed")

    mentions_time = paired(scan, indexed)
    construction_time = paired(lambda: original_builder(source),
                               lambda: ContextDocument.from_text(source))

    passage = " ".join(("bilade ner till Europa",) * 32) + "."
    doc = ContextDocument.from_text(passage)
    senses = (SenseCandidate("travel", "körde bil"),
              SenseCandidate("demolition", "mejslade"))
    signals = (EvidenceSignal("travel", "syntax-toy", "syntax", 2.2),
               EvidenceSignal("travel", "lexicon-toy", "lexicon", 1.8))
    decisions = tuple(route_evidence(doc, m, senses, signals)
                      for m in doc.mentions("bilade"))
    templates = tuple(ExpansionTemplate(f"fictional.sense.{i}", "bilade", "x")
                      for i in range(1500)) + (
        ExpansionTemplate("travel", "bilade", "körde bil", ("ner", "till")),
        ExpansionTemplate("demolition", "bilade", "mejslade", ("upp",)),
    )
    compiled = CompiledExpansionTemplates(templates)
    baseline = render_approved(doc, decisions, templates)
    if baseline != render_approved(doc, decisions, compiled):
        raise AssertionError("compiled rendering differs from original full scan")

    def legacy_renders():
        for _ in range(4):
            render_approved(doc, decisions, templates)

    def compiled_renders():
        for _ in range(4):
            render_approved(doc, decisions, compiled)

    def cold_compiled():
        index = CompiledExpansionTemplates(templates)
        render_approved(doc, decisions, index)

    template_time = paired(legacy_renders, compiled_renders)
    cold_time = paired(lambda: render_approved(doc, decisions, templates),
                       cold_compiled)
    return {
        "protocol": "experiments/context_reuse/PROTOCOL.md",
        "seed": SEED,
        "repetitions": REPEATS,
        "python": __import__("sys").version.split()[0],
        "cpu_affinity": list(cores),
        "source_occurrences": len(document.words),
        "surface_queries": len(queries),
        "templates": len(templates),
        "render_mentions": len(decisions),
        "renders_per_pair": 4,
        "identical_scan_count": scan(),
        "identical_render": True,
        "mentions": mentions_time,
        "construction": construction_time,
        "template_reuse": template_time,
        "cold_compiled": cold_time,
    }


if __name__ == "__main__":
    print("BENCHMARK_JSON=" + json.dumps(measure(), sort_keys=True))
