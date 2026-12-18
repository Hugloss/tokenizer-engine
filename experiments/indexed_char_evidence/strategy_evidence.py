"""Exact operation-count evidence; no timings or selection thresholds."""
from dataclasses import dataclass


@dataclass(frozen=True)
class PostingWork:
    document_visits: int
    group_visits: int
    matched_grams: int


def posting_work(indexed, grouped, query):
    """Count posting visits, not runtime; require the same fitted profile."""
    profile = indexed._profile
    if grouped.profile is not profile:
        raise ValueError("indexes must share a fitted profile")
    profile._checked_query(query)
    docs = groups = matched = 0
    for gram in query.grams:
        ids = indexed._postings.get(gram, ())
        gids = grouped.postings.get(gram, ())
        docs += len(ids)
        groups += len(gids)
        matched += bool(ids)
    return PostingWork(docs, groups, matched)
