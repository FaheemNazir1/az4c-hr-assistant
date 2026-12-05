"""Finds the sections most likely to answer a question: BM25 over one chunk per section, with synonym expansion
and a boost for words in the section title. The index is built once per handbook and reused."""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

from rank_bm25 import BM25Okapi

from . import handbook, text

TITLE_WEIGHT = 3  # a title word counts this many times
TYPED_WEIGHT = 2  # a word the employee typed counts more than a synonym


@dataclass(frozen=True)
class Hit:
    section: handbook.Section
    score: float


class Index:
    def __init__(self, markdown: str, title_weight: int = TITLE_WEIGHT, use_synonyms: bool = True):
        self.sections = handbook.parse(markdown)
        self.abbreviations = handbook.abbreviations(self.sections)
        # the abbreviation list mentions every topic, so it would only get in the way of real policies
        self.policies = [s for s in self.sections if s.title.lower() != "abbreviations"]
        self.use_synonyms = use_synonyms
        self.title_tokens = {s.number: set(text.tokens(s.title)) for s in self.policies}
        documents = [text.tokens(s.title) * title_weight + text.tokens(s.body) for s in self.policies]
        self.vocabulary = {s.number: set(doc) for s, doc in zip(self.policies, documents)}
        self.all_words = set().union(*self.vocabulary.values())
        self.bm25 = BM25Okapi(documents)

    def expand(self, question: str) -> str:
        return text.expand_abbreviations(question, self.abbreviations) if self.use_synonyms else question

    def concepts(self, question: str) -> list[frozenset[str]]:
        return text.concepts(self.expand(question), self.use_synonyms)

    def search(self, question: str, top: int = 4) -> list[Hit]:
        typed = text.tokens(self.expand(question))
        synonyms = [t for concept in self.concepts(question) for t in concept if t not in typed]
        query = typed * TYPED_WEIGHT + sorted(set(synonyms))
        if not set(query) & self.all_words:
            return []
        scores = self.bm25.get_scores(query)
        ranked = sorted(zip(self.policies, scores), key=lambda pair: -pair[1])
        return [Hit(section, float(score)) for section, score in ranked[:top]]


@lru_cache(maxsize=4)
def build(markdown: str) -> Index:
    return Index(markdown)


def clear_cache() -> None:
    build.cache_clear()
