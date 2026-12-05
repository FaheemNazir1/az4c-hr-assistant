"""Turns the handbook's Markdown into a list of sections. Superseded policies (Appendix A) are dropped here, so
no later step can ever answer from them."""
from __future__ import annotations

import re
from dataclasses import dataclass

SECTION_HEADING = re.compile(r"^###\s+([A-Z]?\.?\d+(?:\.\d+)?|[A-Z]\.\d+)\s+(.+)$")


@dataclass(frozen=True)
class Section:
    number: str  # "4.2"
    title: str  # "Earned leave"
    body: str  # everything under the heading, tables included

    @property
    def name(self) -> str:
        return f"{self.number} {self.title}"


def is_superseded(number: str, title: str) -> bool:
    return number.startswith("A.") or "superseded" in title.lower()


def parse(markdown: str) -> list[Section]:
    """One Section per `###` heading. A `##` heading closes the current section."""
    sections, heading, lines = [], None, []

    def close() -> None:
        if heading and not is_superseded(*heading):
            sections.append(Section(heading[0], heading[1], "\n".join(lines).strip()))

    for line in markdown.splitlines():
        if line.startswith("## ") or line.startswith("### "):
            close()
            match = SECTION_HEADING.match(line)
            heading, lines = (match.groups() if match else None), []
        else:
            lines.append(line)
    close()
    return sections


def abbreviations(sections: list[Section]) -> dict[str, str]:
    """{"el": "earned leave", ...} read from the handbook's own abbreviation list."""
    found = {}
    for section in sections:
        if section.title.lower() != "abbreviations":
            continue
        for short, long in re.findall(r"^- ([A-Z&]{2,}):\s*([^(,.]+)", section.body, re.MULTILINE):
            found[short.lower()] = long.strip().lower()
    return found


def split_sentences(paragraph: str) -> list[str]:
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+(?=[A-Z₹\"])", paragraph) if s.strip()]


def sentences(section: Section) -> list[str]:
    """The section's plain sentences. Worked examples and tables are left out: an example's numbers are about an
    imaginary person, and tables are read row by row elsewhere."""
    result = []
    for block in section.body.split("\n\n"):
        block = block.strip()
        if not block or block.startswith(("|", "Example:")):
            continue
        if re.match(r"^(- |\d+\. )", block):
            result += [re.sub(r"^(- |\d+\. )", "", line).strip() for line in block.splitlines()]
        else:
            result += split_sentences(block)
    return result


def table(section: Section) -> tuple[list[str], list[list[str]]]:
    """(header cells, rows) of the section's table, or ([], [])."""
    rows = [[cell.strip() for cell in line.strip().strip("|").split("|")]
            for line in section.body.splitlines() if line.startswith("|") and not line.startswith("|---")]
    return (rows[0], rows[1:]) if rows else ([], [])
