"""Small sums that the handbook's rules ask for. All rates are read from the handbook text."""
from __future__ import annotations

import re

from . import handbook, text

COUNT_WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8}
COUNT = r"(\d+|one|two|three|four|five|six|seven|eight)"  # a count written as digits or a word


def money(value: float) -> str:
    # Indian style commas: 150000 -> ₹1,50,000
    digits = str(round(value))
    head, last_three = digits[:-3], digits[-3:]
    head = re.sub(r"(?<=\d)(?=(\d\d)+$)", ",", head)  # a comma every 2 digits
    if not head:
        return f"₹{last_three}"
    return f"₹{head},{last_three}"


def count_of(word: str) -> int:
    if word.isdigit():
        return int(word)
    return COUNT_WORDS[word]


def amounts_in(question: str) -> list[int]:
    # numbers with 3 or more digits, skipping years like 2026
    found = re.findall(r"\b\d{3,}\b", text.normalise(question))
    return [int(n) for n in found if not re.fullmatch(r"20[12]\d", n)]


def table_value(row: list[str] | None, header: list[str], column: str) -> int | None:
    # the number in this row under the column whose name contains `column`
    for name, cell in zip(header, row or []):
        if column in name.lower():
            return int(re.sub(r"\D", "", cell))  # keep digits only
    return None


def city_uplift(question: str, body: str, header: list[str], row: list[str] | None) -> str | None:
    # hotel limit is some percent higher in certain cities
    rule = re.search(r"In ([^.]*?), the hotel limits above are (\d+)% higher", body)
    base = table_value(row, header, "hotel")
    if not rule or base is None:
        return None

    cities = re.findall(r"[A-Z][a-z]+", rule.group(1))
    city = next((c for c in cities if c.lower() in question.lower()), None)
    if not city:
        return None

    percent = int(rule.group(2))
    higher = base * (100 + percent) / 100
    return (f"The hotel limit for {row[0]} in {city} is {money(higher)} per night "
            f"({money(base)} plus {percent}%).")


def daily_allowance(question: str, body: str, header: list[str], row: list[str] | None) -> str | None:
    # half for a day trip, or the daily amount times the number of nights
    base = table_value(row, header, "daily")
    if base is None:
        return None
    lowered = question.lower()

    is_day_trip = re.search(r"day[ -]trip|no overnight|same day|without (an )?overnight", lowered)
    if is_day_trip and "half" in body:
        return f"A day trip gets half the daily allowance: {money(base / 2)} for {row[0]} (half of {money(base)})."

    nights = re.search(rf"\b{COUNT}[ -]nights?\b", lowered)
    if nights and "hotel" not in lowered:
        count = count_of(nights.group(1))
        return f"The daily allowance for {row[0]} is {money(base)} a night, so {count} nights is {money(base * count)}."
    return None


def per_kilometre(question: str, body: str) -> str | None:
    distance = re.search(r"\b(\d+)\s*(km|kms|kilomet)", question.lower())
    if not distance:
        return None

    is_two_wheeler = re.search(r"bike|scooter|two|motor", question.lower())
    vehicle = "Two-wheeler" if is_two_wheeler else "Own car"
    rate = re.search(rf"{vehicle}: ₹(\d+) per km", body)
    if not rate:
        return None

    km = int(distance.group(1))
    per_km = int(rate.group(1))
    return f"{vehicle}: {money(per_km)} per km, so {km} km comes to {money(km * per_km)}."


def percentage(question: str, sentences: list[str]) -> str | None:
    # e.g. "you pay 25% of the repair cost" applied to the amount in the question
    amounts = amounts_in(question)
    if not amounts:
        return None
    for sentence in sentences:
        rule = re.search(r"(\d+)% of", sentence)
        if rule:
            result = amounts[0] * int(rule.group(1)) / 100
            return f"{sentence} On {money(amounts[0])} that is {money(result)}."
    return None


def per_person(question: str, sentences: list[str]) -> str | None:
    group = re.search(rf"\b{COUNT} (people|persons|guests|clients|partners)\b", question.lower())
    if not group:
        return None

    people = count_of(group.group(1))
    speaker_included = re.search(r"\b(me|i|myself)\b", question.lower())
    if group.group(2) in ("clients", "partners") and speaker_included:
        people += 1  # "me and two clients" is three people

    for sentence in sentences:
        rate = re.search(r"₹([\d,]+) per person", sentence)
        if rate:
            limit = int(rate.group(1).replace(",", ""))
            return f"The limit is {money(limit)} per person, so {money(limit * people)} for {people} people."
    return None


def calculate(question: str, section: handbook.Section, row: list[str] | None) -> str | None:
    header, _ = handbook.table(section)
    sentences = handbook.sentences(section)
    # "or" tries each rule in turn and stops at the first one that gives an answer
    return (city_uplift(question, section.body, header, row)
            or daily_allowance(question, section.body, header, row)
            or per_kilometre(question, section.body)
            or percentage(question, sentences)
            or per_person(question, sentences))
