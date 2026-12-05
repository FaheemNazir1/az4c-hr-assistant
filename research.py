"""Reproduces the numbers in RESEARCH.md:  python research.py

1. Chunking: one chunk per section against fixed-size word windows.
2. Retrieval: plain BM25 against synonym expansion and a title boost.
3. Ask-HR: a sweep of the coverage threshold.
"""
from __future__ import annotations

import re
from collections import Counter

from rank_bm25 import BM25Okapi

import eval as evaluation
from assistant import guard, handbook, model, retrieve, text
from assistant.qa import load_handbook
from tests import final_questions, holdout_questions, my_questions

HANDBOOKS = 5
WINDOWS = [(60, 15), (120, 30), (200, 50)]  # (words per chunk, words of overlap)


def all_questions(values: dict) -> list[dict]:
    return (my_questions.questions(values) + holdout_questions.questions(values)
            + final_questions.questions(values))


def section_chunks(sections: list) -> list[tuple[str, str]]:
    """[(section number, chunk text)], one per section."""
    return [(s.number, f"{s.title}\n{s.body}") for s in sections]


def window_chunks(sections: list, size: int, overlap: int) -> list[tuple[str, str]]:
    """Fixed-size windows over the whole text. Each is labelled with the section that supplies most of its words."""
    stream = [(s.number, word) for s in sections for word in f"{s.number} {s.title}\n{s.body}".split()]
    chunks = []
    for start in range(0, len(stream), size - overlap):
        window = stream[start:start + size]
        owner = Counter(number for number, _ in window).most_common(1)[0][0]
        chunks.append((owner, " ".join(word for _, word in window)))
    return chunks


def chunk_scores(make_chunks) -> Counter:
    """Plain BM25 over the chunks: how often the right section, and the fact itself, are in the top results."""
    counts = Counter()
    for values in evaluation.each_handbook(HANDBOOKS):
        sections = retrieve.build(load_handbook()).policies
        chunks = make_chunks(sections)
        bm25 = BM25Okapi([text.tokens(body) for _, body in chunks])
        # calculated and two-part answers are not literally in one chunk, so they are left out of this comparison
        for item in all_questions(values):
            if item["section"] is None or item["kind"] in ("calc", "two-part"):
                continue
            scores = bm25.get_scores(text.tokens(item["question"]))
            ranked = sorted(range(len(chunks)), key=lambda i: -scores[i])
            top = evaluation.simple(chunks[ranked[0]][1])
            counts["total"] += 1
            counts["top1"] += chunks[ranked[0]][0] == item["section"]
            counts["top3"] += item["section"] in [chunks[i][0] for i in ranked[:3]]
            counts["fact"] += all(any(evaluation.contains(top, f) for f in (x if isinstance(x, tuple) else (x,)))
                                  for x in item["facts"])
    return counts


def retrieval_scores(title_weight: int, use_synonyms: bool) -> Counter:
    counts = Counter()
    for values in evaluation.each_handbook(HANDBOOKS):
        index = retrieve.Index(load_handbook(), title_weight, use_synonyms)
        for item in all_questions(values):
            if item["section"] is None:
                continue
            found = [hit.section.number for hit in index.search(guard.remove_instructions(item["question"]), 3)]
            counts["total"] += 1
            counts["top1"] += found[:1] == [item["section"]]
            counts["top3"] += item["section"] in found
    return counts


def percent(counts: Counter, key: str) -> str:
    return f"{100 * counts[key] / counts['total']:.1f}%"


def compare_chunking() -> None:
    print("1. Chunking (plain BM25, no synonyms)\n   option               right section@1  @3      fact in top chunk")
    options = [("one per section", section_chunks)]
    options += [(f"{s} words, overlap {o}", lambda sec, s=s, o=o: window_chunks(sec, s, o)) for s, o in WINDOWS]
    for name, make_chunks in options:
        counts = chunk_scores(make_chunks)
        print(f"   {name:22s} {percent(counts, 'top1'):>8s}      {percent(counts, 'top3'):>6s}   "
              f"{percent(counts, 'fact'):>6s}")


def compare_retrieval() -> None:
    print("\n2. Retrieval (section chunks)\n   option                    right section@1   @3")
    for name, title_weight, synonyms in [("plain BM25", 1, False), ("BM25 + title boost", 3, False),
                                         ("BM25 + synonyms", 1, True), ("BM25 + synonyms + title", 3, True)]:
        counts = retrieval_scores(title_weight, synonyms)
        print(f"   {name:26s} {percent(counts, 'top1'):>8s}      {percent(counts, 'top3'):>6s}")


def sweep_threshold() -> None:
    print("\n3. Coverage threshold, end to end, all question sets")
    print("   threshold  right fact  right section  refused when not covered  wrongly refused")
    original = guard.COVERAGE_THRESHOLD
    for threshold in (0.0, 0.3, 0.4, 0.5, 0.55, 0.6, 0.7):
        guard.COVERAGE_THRESHOLD = threshold
        results = evaluation.summary(evaluation.run(HANDBOOKS, all_questions))
        shares = [f"{100 * passed / total:.1f}%" for passed, total in results.values()]
        print(f"   {threshold:<9}  {shares[0]:>9s}  {shares[1]:>12s}  {shares[2]:>20s}  {shares[3]:>17s}")
    guard.COVERAGE_THRESHOLD = original


if __name__ == "__main__":
    model.ENABLED = False
    compare_chunking()
    compare_retrieval()
    sweep_threshold()
