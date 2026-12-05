"""Builds an answer without a model: a calculation, the matching table row, or the best sentences."""
from __future__ import annotations

import re

from . import calculate, handbook, text

ASKS_FOR_NUMBER = re.compile(r"how (many|much|long|often|late|soon|quickly)|what (time|age)|when|within|limit|"
                             r"maximum|period|quota|entitlement|allowance|bonus|cost|rate|cover", re.IGNORECASE)
HAS_NUMBER = re.compile(r"\d|\b(one|two|three|four|five|six|seven|eight|nine|ten|twelve)\b", re.IGNORECASE)
NUMBER_BONUS = 1.5
TYPED_WORD_BONUS = 0.5
FIRST_SENTENCE_BONUS = 0.5  # policies usually state the main fact first
RUNNER_UP_SHARE = 0.6  # add a second sentence only if it scores nearly as well


def best_row(question: str, rows: list[list[str]]) -> list[str] | None:
    """The table row the question names, judged by the first two cells ('G2 | Senior associates'). A word that
    appears in every row ('holiday', 'grade') cannot tell rows apart, so it is ignored."""
    asked = set(text.tokens(question))
    keys = [set(text.tokens(" ".join(row[:2]))) for row in rows]
    shared = set.intersection(*keys) if keys else set()
    scores = [len(asked & (key - shared)) for key in keys]
    best = max(scores, default=0)
    return rows[scores.index(best)] if best and scores.count(best) == 1 else None


def row_answer(question: str, header: list[str], row: list[str]) -> str:
    """'G2, Senior associates: Hotel limit per night ₹4,000.' Only the columns asked about, else all of them."""
    asked = set(text.tokens(question))
    value_columns = [i for i, cell in enumerate(row) if i > 0 and (re.search(r"\d", cell) or len(header) == 2)]
    wanted = [i for i in value_columns if asked & set(text.tokens(header[i]))] or value_columns
    label = ", ".join(cell for i, cell in enumerate(row) if i not in value_columns)
    return f"{label}: " + "; ".join(f"{header[i]} {row[i]}" for i in wanted) + "."


def sentence_score(question: str, concepts: list[frozenset[str]], sentence: str, position: int,
                   rarity: dict[frozenset[str], float]) -> float:
    stems = set(text.tokens(sentence))
    score = sum(rarity[c] for c in concepts if c & stems)
    score += TYPED_WORD_BONUS * len(stems & set(text.tokens(question)))  # the exact word beats a synonym
    if ASKS_FOR_NUMBER.search(question) and HAS_NUMBER.search(sentence):
        score += NUMBER_BONUS
    return score + (FIRST_SENTENCE_BONUS if position == 0 else 0.0)


def best_sentences(question: str, concepts: list[frozenset[str]], section: handbook.Section) -> str:
    """The best sentence, plus a close runner-up, in the order the handbook has them."""
    sentences = handbook.sentences(section)
    if not sentences:
        return ""
    stems = [set(text.tokens(s)) for s in sentences]
    # a concept found in few sentences says more about which sentence is wanted
    rarity = {c: 2.0 / (1 + sum(bool(c & s) for s in stems)) for c in concepts}
    scores = [sentence_score(question, concepts, s, i, rarity) for i, s in enumerate(sentences)]
    ranked = sorted(range(len(sentences)), key=lambda i: -scores[i])
    chosen = ranked[:1] + [i for i in ranked[1:2] if scores[i] >= RUNNER_UP_SHARE * scores[ranked[0]]]
    if ASKS_FOR_NUMBER.search(question) and not any(HAS_NUMBER.search(sentences[i]) for i in chosen):
        chosen += [i for i in ranked if HAS_NUMBER.search(sentences[i])][:1]
    return " ".join(sentences[i] for i in sorted(chosen))


def extract(question: str, concepts: list[frozenset[str]], section: handbook.Section) -> str:
    header, rows = handbook.table(section)
    row = best_row(question, rows)
    result = calculate.calculate(question, section, row)
    if result:
        return result
    if row:
        return row_answer(question, header, row)
    return best_sentences(question, concepts, section)
