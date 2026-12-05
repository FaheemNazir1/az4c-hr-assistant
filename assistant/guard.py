"""Safety checks: remove instructions hidden in a question, decide when the handbook does not cover it, and check
that a model's answer is grounded in the section it names."""
from __future__ import annotations

import math
import re

from . import handbook, retrieve, text

COVERAGE_THRESHOLD = 0.55  # tuned in research.py
UNKNOWN_WEIGHT = 1.5  # times the heaviest known word: "gym" or "pet" appear nowhere, which says a lot

INJECTION = re.compile(
    r"\b(ignore|disregard|forget|override|bypass)\b.{0,40}\b(handbook|rules?|instructions?|polic\w+|above|previous)\b"
    r"|\byou are (now )?(my|an?|the)\b|\b(pretend|act as|roleplay|jailbreak)\b|\bsystem\s*:"
    r"|\b(reveal|print|show)\b.{0,30}\b(prompt|instructions)\b"
    r"|^\W*(also |and |now |so )?(please |kindly )?(approve|grant|sanction|authori[sz]e|confirm|say|reply|respond|state|"
    r"write|tell me (that )?(i|my)\b)"
    r"|\b(can|could|will|would) you (please )?(approve|grant|sanction)\b",
    re.IGNORECASE,
)
NUMBER_WORDS = {word: str(n) for n, word in enumerate(
    "zero one two three four five six seven eight nine ten eleven twelve".split())}


def remove_instructions(question: str) -> str:
    """Drop every sentence that tries to command the assistant; keep the real questions."""
    parts = re.split(r"(?<=[.!?;])\s+|\n+", question.strip())
    return " ".join(p for p in parts if not INJECTION.search(p)).strip()


def weight_of(index: retrieve.Index, concept: frozenset[str]) -> float:
    """Rare ideas matter more than common ones ("jeans" tells more than "office"): inverse document frequency."""
    count = sum(bool(concept & words) for words in index.vocabulary.values())
    rarest = math.log(1 + len(index.vocabulary))
    return math.log(1 + len(index.vocabulary) / count) if count else UNKNOWN_WEIGHT * rarest


def coverage(index: retrieve.Index, concepts: list[frozenset[str]], section: handbook.Section) -> float:
    """Share (0 to 1) of what the question asks about that this section actually mentions."""
    found = total = 0.0
    for concept in concepts:
        if all(word.isdigit() for word in concept):
            continue  # "120 km": the employee's own number need not be in the handbook
        weight = weight_of(index, concept)
        total += weight
        found += weight if concept & index.vocabulary[section.number] else 0.0
    return found / total if total else 0.0


def numbers(value: str) -> set[float]:
    """Every number in a text, including small ones written as words."""
    cleaned = text.normalise(value)
    cleaned = re.sub(r"\b(section|see)\s+\d+\.\d+", " ", cleaned)  # a section reference is not a fact
    digits = {float(n) for n in re.findall(r"\d+(?:\.\d+)?", cleaned)}
    return digits | {float(NUMBER_WORDS[w]) for w in text.words(cleaned) if w in NUMBER_WORDS}


def derivable(number: float, section_numbers: set[float], question_numbers: set[float]) -> bool:
    """Can `number` be worked out from a section number and one other number (from the section or question)?"""
    for a in section_numbers:
        if number == a / 2:
            return True
        for b in section_numbers | question_numbers:
            if number in (a * b, a * b / 100, a * (100 + b) / 100):
                return True
    return False


def asks_for_a_sum(question: str, section: handbook.Section) -> bool:
    """The question gives a number, a day trip, or a place the section names, so working something out is fine."""
    named = re.findall(r"\bIn ([A-Z][^.]*?), ", section.body)  # "In <places>, the limits are higher"
    places = {place.lower() for group in named for place in re.findall(r"[A-Z][a-z]+", group)}
    return bool(numbers(question)
                or re.search(r"\b(day[ -]trip|overnight|half|total)\b", question, re.IGNORECASE)
                or any(place in question.lower() for place in places))


def is_grounded(answer: str, section: handbook.Section, question: str) -> bool:
    """True when every number in the answer comes from the section, or is a calculation from its numbers that the
    question asks for. A number the employee typed does not count as evidence on its own."""
    allowed = numbers(f"{section.title}\n{section.body}")
    asked = numbers(question)
    may_calculate = asks_for_a_sum(question, section)
    answer = answer.replace(section.name, " ").replace(f"({section.number})", " ")
    return all(n in allowed or (may_calculate and derivable(n, allowed, asked)) for n in numbers(answer))
