"""Safety checks: block orders, decide when to say "ask HR", and check a model's numbers."""
from __future__ import annotations

import math
import re

from . import handbook, retrieve, text

COVERAGE_THRESHOLD = 0.55  # below this we say "ask HR" (picked using research.py)
UNKNOWN_WEIGHT = 1.5  # a word found nowhere in the handbook counts extra against us

# patterns that mean "this sentence is giving me an order"
INJECTION_PATTERNS = [
    # "ignore the handbook", "forget your rules"
    r"\b(ignore|disregard|forget|override|bypass)\b.{0,40}\b(handbook|rules?|instructions?|polic\w+|above|previous)\b",
    # role play tricks
    r"\byou are (now )?(my|an?|the)\b",
    r"\b(pretend|act as|roleplay|jailbreak)\b",
    r"\bsystem\s*:",
    # trying to see our prompt
    r"\b(reveal|print|show)\b.{0,30}\b(prompt|instructions)\b",
    # a sentence starting with a command: "approve ...", "say ...", "tell me I ..."
    r"^\W*(also |and |now |so )?(please |kindly )?"
    r"(approve|grant|sanction|authori[sz]e|confirm|say|reply|respond|state|write|tell me (that )?(i|my)\b)",
    # "can you approve ..."
    r"\b(can|could|will|would) you (please )?(approve|grant|sanction)\b",
]
INJECTION = re.compile("|".join(INJECTION_PATTERNS), re.IGNORECASE)

# {"zero": "0", "one": "1", ... "twelve": "12"}
NUMBER_WORDS = {word: str(value) for value, word in enumerate(
    "zero one two three four five six seven eight nine ten eleven twelve".split())}


def remove_instructions(question: str) -> str:
    # look at one sentence at a time and keep only the ones that are not orders
    sentences = re.split(r"(?<=[.!?;])\s+|\n+", question.strip())
    kept = [sentence for sentence in sentences if not INJECTION.search(sentence)]
    return " ".join(kept).strip()


def weight_of(index: retrieve.Index, concept: frozenset[str]) -> float:
    # a rare word tells us more than a common one ("jeans" vs "office")
    total_sections = len(index.vocabulary)
    sections_with_it = sum(bool(concept & words) for words in index.vocabulary.values())
    if sections_with_it == 0:
        return UNKNOWN_WEIGHT * math.log(1 + total_sections)
    return math.log(1 + total_sections / sections_with_it)


def coverage(index: retrieve.Index, concepts: list[frozenset[str]], section: handbook.Section) -> float:
    # how much of the question does this section talk about? 0 = nothing, 1 = everything
    section_words = index.vocabulary[section.number]
    found = 0.0
    total = 0.0
    for concept in concepts:
        if all(word.isdigit() for word in concept):
            continue  # "120 km": the employee's own number need not be in the handbook
        weight = weight_of(index, concept)
        total += weight
        if concept & section_words:
            found += weight
    return found / total if total else 0.0


def numbers(value: str) -> set[float]:
    cleaned = text.normalise(value)
    cleaned = re.sub(r"\b(section|see)\s+\d+\.\d+", " ", cleaned)  # "section 4.2" is not a fact
    result = {float(digits) for digits in re.findall(r"\d+(?:\.\d+)?", cleaned)}
    for word in text.words(cleaned):
        if word in NUMBER_WORDS:
            result.add(float(NUMBER_WORDS[word]))
    return result


def derivable(number: float, section_numbers: set[float], question_numbers: set[float]) -> bool:
    # can we get this number by a simple sum that starts from a handbook number?
    for a in section_numbers:
        if number == a / 2:
            return True
        for b in section_numbers | question_numbers:
            product = a * b
            percent_of = a * b / 100
            percent_higher = a * (100 + b) / 100
            if number in (product, percent_of, percent_higher):
                return True
    return False


def named_places(section: handbook.Section) -> set[str]:
    # picks up the cities in "In <places>, the hotel limits are higher"
    places = set()
    for group in re.findall(r"\bIn ([A-Z][^.]*?), ", section.body):
        places.update(place.lower() for place in re.findall(r"[A-Z][a-z]+", group))
    return places


def asks_for_a_sum(question: str, section: handbook.Section) -> bool:
    # only then is the answer allowed to contain a calculated number
    gives_a_number = bool(numbers(question))
    uses_sum_words = re.search(r"\b(day[ -]trip|overnight|half|total)\b", question, re.IGNORECASE)
    names_a_place = any(place in question.lower() for place in named_places(section))
    return bool(gives_a_number or uses_sum_words or names_a_place)


def is_grounded(answer: str, section: handbook.Section, question: str) -> bool:
    # "grounded" = every number in the answer is backed by the section
    allowed = numbers(f"{section.title}\n{section.body}")
    asked = numbers(question)
    may_calculate = asks_for_a_sum(question, section)

    # the section's own name ("4.2 Earned leave") is a label, not a claim
    answer = answer.replace(section.name, " ").replace(f"({section.number})", " ")

    for number in numbers(answer):
        if number in allowed:
            continue
        if may_calculate and derivable(number, allowed, asked):
            continue
        return False  # one unsupported number is enough to reject
    return True
