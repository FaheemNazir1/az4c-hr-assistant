"""Answers without a model: a sum, a table row, or the best sentences of the section."""
from __future__ import annotations

import re

from . import calculate, handbook, text

# question words that suggest the answer is a number
ASKS_FOR_NUMBER = re.compile(r"how (many|much|long|often|late|soon|quickly)|what (time|age)|when|within|limit|"
                             r"maximum|period|quota|entitlement|allowance|bonus|cost|rate|cover", re.IGNORECASE)
HAS_NUMBER = re.compile(r"\d|\b(one|two|three|four|five|six|seven|eight|nine|ten|twelve)\b", re.IGNORECASE)

# points used to rank sentences
NUMBER_BONUS = 1.5
TYPED_WORD_BONUS = 0.5
FIRST_SENTENCE_BONUS = 0.5  # policies usually say the main fact first
RUNNER_UP_SHARE = 0.6  # a second sentence must score at least 60% of the best one


def best_row(question: str, rows: list[list[str]]) -> list[str] | None:
    if not rows:
        return None
    asked = set(text.tokens(question))
    # the first two cells name the row, e.g. "G2 | Senior associates"
    row_names = [set(text.tokens(" ".join(row[:2]))) for row in rows]
    in_every_row = set.intersection(*row_names)  # such words can't tell rows apart

    scores = [len(asked & (name - in_every_row)) for name in row_names]
    best = max(scores)
    # answer only if exactly one row wins
    if best == 0 or scores.count(best) > 1:
        return None
    return rows[scores.index(best)]


def row_answer(question: str, header: list[str], row: list[str]) -> str:
    asked = set(text.tokens(question))

    # value columns hold numbers (in a two-column table the second one is always the value)
    value_columns = []
    for i, cell in enumerate(row):
        if i > 0 and (re.search(r"\d", cell) or len(header) == 2):
            value_columns.append(i)

    # show only the columns the question mentions, or all of them if it mentions none
    mentioned = [i for i in value_columns if asked & set(text.tokens(header[i]))]
    wanted = mentioned or value_columns

    label = ", ".join(cell for i, cell in enumerate(row) if i not in value_columns)
    details = "; ".join(f"{header[i]} {row[i]}" for i in wanted)
    return f"{label}: {details}."


def concept_rarity(concepts: list[frozenset[str]], sentence_words: list[set[str]]) -> dict[frozenset[str], float]:
    # an idea found in few sentences helps more to pick the right one
    rarity = {}
    for concept in concepts:
        sentences_with_it = sum(bool(concept & words) for words in sentence_words)
        rarity[concept] = 2.0 / (1 + sentences_with_it)
    return rarity


def sentence_score(question: str, concepts: list[frozenset[str]], sentence: str, position: int,
                   rarity: dict[frozenset[str], float]) -> float:
    sentence_words = set(text.tokens(sentence))
    score = sum(rarity[concept] for concept in concepts if concept & sentence_words)
    # the employee's exact words count more than a synonym
    score += TYPED_WORD_BONUS * len(sentence_words & set(text.tokens(question)))
    if ASKS_FOR_NUMBER.search(question) and HAS_NUMBER.search(sentence):
        score += NUMBER_BONUS
    if position == 0:
        score += FIRST_SENTENCE_BONUS
    return score


def choose_sentences(question: str, sentences: list[str], scores: list[float]) -> list[int]:
    # returns the positions of the sentences we will answer with
    ranked = sorted(range(len(sentences)), key=lambda i: -scores[i])  # best first
    best = ranked[0]
    chosen = [best]

    # add the second best if it is close
    if len(ranked) > 1 and scores[ranked[1]] >= RUNNER_UP_SHARE * scores[best]:
        chosen.append(ranked[1])

    # the question wants a number but we picked none: add the best sentence that has one
    has_number = any(HAS_NUMBER.search(sentences[i]) for i in chosen)
    if ASKS_FOR_NUMBER.search(question) and not has_number:
        with_numbers = [i for i in ranked if HAS_NUMBER.search(sentences[i])]
        chosen += with_numbers[:1]
    return chosen


def best_sentences(question: str, concepts: list[frozenset[str]], section: handbook.Section) -> str:
    sentences = handbook.sentences(section)
    if not sentences:
        return ""
    rarity = concept_rarity(concepts, [set(text.tokens(s)) for s in sentences])
    scores = [sentence_score(question, concepts, s, i, rarity) for i, s in enumerate(sentences)]
    chosen = choose_sentences(question, sentences, scores)
    # sorted() puts them back in handbook order
    return " ".join(sentences[i] for i in sorted(chosen))


def extract(question: str, concepts: list[frozenset[str]], section: handbook.Section) -> str:
    header, rows = handbook.table(section)
    row = best_row(question, rows)

    # 1) a calculation, 2) a table row, 3) sentences
    result = calculate.calculate(question, section, row)
    if result:
        return result
    if row:
        return row_answer(question, header, row)
    return best_sentences(question, concepts, section)
