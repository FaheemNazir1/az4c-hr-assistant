"""Search: finds the handbook sections that best match a question, using BM25."""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

from rank_bm25 import BM25Okapi

from . import handbook, text

TITLE_WEIGHT = 3  # a word in a section title counts 3 times
TYPED_WEIGHT = 2  # a word the employee typed counts double compared with a synonym


@dataclass(frozen=True)
class Hit:
    section: handbook.Section
    score: float


class Index:
    def __init__(self, markdown: str, title_weight: int = TITLE_WEIGHT, use_synonyms: bool = True):
        sections = handbook.parse(markdown)
        self.use_synonyms = use_synonyms
        self.abbreviations = handbook.abbreviations(sections)

        # the abbreviation list mentions every topic, so we don't search it
        self.policies = [s for s in sections if s.title.lower() != "abbreviations"]

        self.title_tokens = {}  # section number -> words of its title
        self.vocabulary = {}  # section number -> every word in the section
        documents = []  # one word list per section, in the same order as self.policies
        for section in self.policies:
            title_words = text.tokens(section.title)
            document = title_words * title_weight + text.tokens(section.body)  # repeating = boosting
            documents.append(document)
            self.title_tokens[section.number] = set(title_words)
            self.vocabulary[section.number] = set(document)

        self.all_words = set().union(*self.vocabulary.values())
        self.bm25 = BM25Okapi(documents)

    def expand(self, question: str) -> str:
        if not self.use_synonyms:
            return question
        return text.expand_abbreviations(question, self.abbreviations)

    def concepts(self, question: str) -> list[frozenset[str]]:
        return text.concepts(self.expand(question), self.use_synonyms)

    def build_query(self, question: str) -> list[str]:
        typed = text.tokens(self.expand(question))
        synonyms = set()
        for concept in self.concepts(question):
            synonyms.update(word for word in concept if word not in typed)
        # sorted() so the order is the same on every run
        return typed * TYPED_WEIGHT + sorted(synonyms)

    def search(self, question: str, top: int = 4) -> list[Hit]:
        query = self.build_query(question)
        if not set(query) & self.all_words:
            return []  # not a single word is in the handbook

        scores = self.bm25.get_scores(query)
        # highest score first
        ranked = sorted(zip(self.policies, scores), key=lambda pair: -pair[1])
        return [Hit(section, float(score)) for section, score in ranked[:top]]


# lru_cache remembers the result, so the index is built only once per handbook
@lru_cache(maxsize=4)
def build(markdown: str) -> Index:
    return Index(markdown)


def clear_cache() -> None:
    build.cache_clear()
