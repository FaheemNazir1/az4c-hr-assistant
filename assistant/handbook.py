"""Reads the handbook and cuts it into one piece per section."""
from __future__ import annotations

import re
from dataclasses import dataclass

# a section heading looks like "### 4.2 Earned leave": group 1 is the number, group 2 the title
SECTION_HEADING = re.compile(r"^###\s+([A-Z]?\.?\d+(?:\.\d+)?)\s+(.+)$")
# bullet lines start with "- " and numbered steps with "1. "
LIST_MARKER = re.compile(r"^(- |\d+\. )")


@dataclass(frozen=True)
class Section:
    number: str  # "4.2"
    title: str  # "Earned leave"
    body: str  # all the text under the heading, tables too

    @property
    def name(self) -> str:
        return f"{self.number} {self.title}"


def is_superseded(number: str, title: str) -> bool:
    # Appendix A holds old policies that must never be used
    return number.startswith("A.") or "superseded" in title.lower()


def make_section(heading: tuple[str, str], body_lines: list[str]) -> Section:
    number, title = heading
    body = "\n".join(body_lines).strip()
    return Section(number, title, body)


def parse(markdown: str) -> list[Section]:
    sections = []
    heading = None  # (number, title) of the section we are inside, if any
    body_lines = []

    # the extra "## end" line makes the loop save the very last section too
    for line in markdown.splitlines() + ["## end"]:
        is_heading = line.startswith("## ") or line.startswith("### ")
        if not is_heading:
            body_lines.append(line)
            continue

        # a new heading means the previous section is finished
        if heading and not is_superseded(*heading):
            sections.append(make_section(heading, body_lines))

        match = SECTION_HEADING.match(line)
        heading = match.groups() if match else None  # chapter headings ("##") give None
        body_lines = []

    return sections


def abbreviations(sections: list[Section]) -> dict[str, str]:
    # gives {"el": "earned leave", ...} using the handbook's own list
    found = {}
    for section in sections:
        if section.title.lower() != "abbreviations":
            continue
        # a line looks like "- EL: earned leave (4.2)."
        pairs = re.findall(r"^- ([A-Z&]{2,}):\s*([^(,.]+)", section.body, re.MULTILINE)
        for short_form, long_form in pairs:
            found[short_form.lower()] = long_form.strip().lower()
    return found


def split_sentences(paragraph: str) -> list[str]:
    # cut after . ! or ? only when a capital letter, ₹ or a quote comes next
    pieces = re.split(r"(?<=[.!?])\s+(?=[A-Z₹\"])", paragraph)
    return [piece.strip() for piece in pieces if piece.strip()]


def sentences(section: Section) -> list[str]:
    result = []
    for block in section.body.split("\n\n"):
        block = block.strip()
        # tables are read separately, and example numbers belong to made-up people
        if not block or block.startswith(("|", "Example:")):
            continue

        if LIST_MARKER.match(block):
            # in a list, every line is its own sentence
            for line in block.splitlines():
                result.append(LIST_MARKER.sub("", line).strip())
        else:
            result.extend(split_sentences(block))
    return result


def table_cells(line: str) -> list[str]:
    # "| G1 | ₹800 |" becomes ["G1", "₹800"]
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def table(section: Section) -> tuple[list[str], list[list[str]]]:
    rows = []
    for line in section.body.splitlines():
        # "|---|" is only the divider under the header
        if line.startswith("|") and not line.startswith("|---"):
            rows.append(table_cells(line))

    if not rows:
        return [], []
    header = rows[0]
    return header, rows[1:]
