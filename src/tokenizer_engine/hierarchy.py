"""Hierarchical context-preserving views (F6) over F5 segmentation.

Document -> paragraph -> sentence tree where every node is an exact
span of the source and children partition their parent. Context is
preserved structurally: any node can recover its parent span and its
siblings, so a consumer that uses a sentence or segment never loses
where it came from. Which level to use, and whether chunking helps
at all, is the consumer's decision (G-series ablation); this module
claims no chunking benefit.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from .contract import Annotation, Provenance, SourceText, Span
from .sentences import find_sentences

_BLANK_LINE = re.compile(r"\n[ \t]*\n")


@dataclass(frozen=True)
class Node:
    kind: str  # document | paragraph | sentence
    start: int
    end: int
    children: tuple["Node", ...] = ()

    def surface(self, text: str) -> str:
        return text[self.start:self.end]

    def walk(self):
        yield self
        for child in self.children:
            yield from child.walk()


def _paragraph_spans(text: str) -> list[tuple[int, int]]:
    spans, start = [], 0
    for match in _BLANK_LINE.finditer(text):
        spans.append((start, match.start()))
        start = match.end()
    spans.append((start, len(text)))
    return [(s, e) for s, e in spans if text[s:e].strip()]


def document_tree(text: str) -> Node:
    """Exact-span tree; children partition each parent's content."""
    if not text.strip():
        return Node("document", 0, len(text), ())
    paragraphs = []
    for p_start, p_end in _paragraph_spans(text):
        sentences = tuple(
            Node("sentence", p_start + span.start, p_start + span.end)
            for span in find_sentences(text[p_start:p_end]))
        paragraphs.append(Node("paragraph", p_start, p_end, sentences))
    return Node("document", 0, len(text), tuple(paragraphs))


def context_of(tree: Node, node: Node) -> Node | None:
    """Parent node of ``node`` in ``tree``, or None for the root."""
    for candidate in tree.walk():
        if node in candidate.children:
            return candidate
    return None


def hierarchy_annotations(source: SourceText) -> tuple[Annotation, ...]:
    """Layer annotations (overlapping by design, not a partition)."""
    provenance = Provenance(
        origin="heuristic", producer="tokenizer_engine.hierarchy")
    tree = document_tree(source.text)
    annotations = []
    for depth, node in enumerate(tree.walk()):
        if node.kind == "document":
            continue
        annotations.append(Annotation(
            kind=node.kind if node.kind == "sentence" else "segment",
            span=Span.of(source, node.start, node.end),
            attributes=(("level", node.kind),) if node.kind != "sentence"
            else (),
            provenance=provenance))
    return tuple(annotations)
