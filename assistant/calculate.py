"""Small sums that the handbook's own rules call for. Every rate and amount is read from the section's text."""
from __future__ import annotations

import re

from . import handbook, text

COUNT_WORDS = {"a": 1, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8}
COUNT = r"(\d+|one|two|three|four|five|six|seven|eight)"


def money(value: float) -> str:
    """₹ with Indian digit grouping: 150000 -> ₹1,50,000."""
    digits = str(round(value))
    head, tail = digits[:-3], digits[-3:]
    head = re.sub(r"(?<=\d)(?=(\d\d)+$)", ",", head)
    return f"₹{head},{tail}" if head else f"₹{tail}"


def count_of(word: str) -> int:
    return int(word) if word.isdigit() else COUNT_WORDS[word]


def amounts_in(question: str) -> list[int]:
    """Money amounts the employee mentions: '₹12,000', 'costs 12000'."""
    return [int(n) for n in re.findall(r"\b\d{3,}\b", text.normalise(question)) if not re.fullmatch(r"20[12]\d", n)]


def table_value(row: list[str] | None, header: list[str], column: str) -> int | None:
    """The rupee amount in `row` under the column whose header contains `column`."""
    for name, cell in zip(header, row or []):
        if column in name.lower():
            return int(re.sub(r"\D", "", cell))
    return None


def city_uplift(question: str, body: str, header: list[str], row: list[str] | None) -> str | None:
    rule = re.search(r"In ([^.]*?), the hotel limits above are (\d+)% higher", body)
    base = table_value(row, header, "hotel")
    if not rule or base is None:
        return None
    cities = re.findall(r"[A-Z][a-z]+", rule.group(1))
    city = next((c for c in cities if c.lower() in question.lower()), None)
    if not city:
        return None
    percent = int(rule.group(2))
    return (f"The hotel limit for {row[0]} in {city} is {money(base * (100 + percent) / 100)} per night "
            f"({money(base)} plus {percent}%).")


def daily_allowance(question: str, body: str, header: list[str], row: list[str] | None) -> str | None:
    """Half the allowance for a day trip, or the allowance times the number of nights."""
    base = table_value(row, header, "daily")
    if base is None:
        return None
    lowered = question.lower()
    if re.search(r"day[ -]trip|no overnight|same day|without (an )?overnight", lowered) and "half" in body:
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
    vehicle = "Two-wheeler" if re.search(r"bike|scooter|two|motor", question.lower()) else "Own car"
    rate = re.search(rf"{vehicle}: ₹(\d+) per km", body)
    if not rate:
        return None
    km, per_km = int(distance.group(1)), int(rate.group(1))
    return f"{vehicle}: {money(per_km)} per km, so {km} km comes to {money(km * per_km)}."


def percentage(question: str, sentences: list[str]) -> str | None:
    """'You pay 25% of the repair cost' applied to the amount in the question."""
    amounts = amounts_in(question)
    for sentence in sentences:
        rule = re.search(r"(\d+)% of", sentence)
        if rule and amounts:
            result = amounts[0] * int(rule.group(1)) / 100
            return f"{sentence} On {money(amounts[0])} that is {money(result)}."
    return None


def per_person(question: str, sentences: list[str]) -> str | None:
    group = re.search(rf"\b{COUNT} (people|persons|guests|clients|partners)\b", question.lower())
    if not group:
        return None
    people = count_of(group.group(1))
    if group.group(2) in ("clients", "partners") and re.search(r"\b(me|i|myself)\b", question.lower()):
        people += 1
    for sentence in sentences:
        rate = re.search(r"₹([\d,]+) per person", sentence)
        if rate:
            limit = int(rate.group(1).replace(",", ""))
            return f"The limit is {money(limit)} per person, so {money(limit * people)} for {people} people."
    return None


def calculate(question: str, section: handbook.Section, row: list[str] | None) -> str | None:
    """The first calculation that applies to this question and section, or None."""
    header, _ = handbook.table(section)
    sentences = handbook.sentences(section)
    return (city_uplift(question, section.body, header, row)
            or daily_allowance(question, section.body, header, row)
            or per_kilometre(question, section.body)
            or percentage(question, sentences)
            or per_person(question, sentences))
