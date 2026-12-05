"""The HR assistant. answer() runs the steps in order: clean, search, model, extract, or "ask HR"."""
from __future__ import annotations

import os
import re
from pathlib import Path

from . import extract, guard, handbook, model, retrieve, text

ROOT = Path(__file__).resolve().parents[1]
ASK_HR = "The handbook does not cover this. Please ask HR."
MAX_LENGTH = 800
CANDIDATES = 5  # sections we check when there is no model
MODEL_SECTIONS = 4  # sections we show to the model
SAME_SECTION_BOOST = 1.5  # a follow-up question probably stays on the same topic

# where to cut a two-part question: after "?" or ";", or at "and how / and what ..."
PART_BREAK = re.compile(r"\?\s+|;\s*|,?\s+\b(?:and also|and|also)\b,?\s+(?=(?:how|what|when|who|which|where|can|do|does|"
                        r"is|are|will)\b)", re.IGNORECASE)
REFERS_BACK = re.compile(r"\b(it|that|them|this|those|these)\b", re.IGNORECASE)


def handbook_path() -> Path:
    # the graders set HANDBOOK_PATH to their own handbook (this function came with the starter)
    return Path(os.environ.get("HANDBOOK_PATH") or ROOT / "data" / "handbook.md")


def load_handbook() -> str:
    path = handbook_path()
    if not path.exists():
        raise FileNotFoundError(f"{path} not found: run  python data/generate.py --me <your email>  first")
    return path.read_text(encoding="utf-8")


def answer(question: str) -> dict:
    """Returns {"answer": str, "section": str | None}; section is None for "Please ask HR"."""
    question = guard.remove_instructions(str(question))
    if not text.tokens(question):
        return reply(ASK_HR, None)  # nothing meaningful left to answer

    index = retrieve.build(load_handbook())
    hits = index.search(question, MODEL_SECTIONS)
    if not hits:
        return reply(ASK_HR, None)

    # try the model first; None means there is no usable model reply
    from_model = model.answer(question, [hit.section for hit in hits])
    if from_model:
        answer_text, section = from_model
        return reply(answer_text if section else ASK_HR, section)

    return extractive_answer(index, question)


def reply(answer_text: str, section: handbook.Section | None) -> dict:
    if len(answer_text) > MAX_LENGTH:
        # cut at the last full word and add "..."
        answer_text = answer_text[: MAX_LENGTH - 3].rsplit(" ", 1)[0] + "..."
    return {"answer": answer_text, "section": section.name if section else None}


def split_parts(question: str) -> list[str]:
    pieces = [piece.strip(" ,.?") for piece in PART_BREAK.split(question)]
    # drop empty pieces, but keep ones like "and what is it?"
    parts = [piece for piece in pieces if text.tokens(piece) or REFERS_BACK.search(piece)]
    return parts or [question]


def rank_score(index: retrieve.Index, hit: retrieve.Hit, covered: float, asked: set[str],
               previous: handbook.Section | None) -> float:
    boost = SAME_SECTION_BOOST if hit.section == previous else 1.0
    # more of the title in the question = better ("sick leave" points straight at 4.3)
    title = index.title_tokens[hit.section.number]
    boost *= 1 + len(title & asked) / max(len(title), 1)
    return hit.score * (0.5 + covered) * boost


def find_section(index: retrieve.Index, question: str,
                 previous: handbook.Section | None = None) -> handbook.Section | None:
    concepts = index.concepts(question)
    asked = set(text.tokens(index.expand(question)))

    scored = []
    for hit in index.search(question, CANDIDATES):
        covered = guard.coverage(index, concepts, hit.section)
        if covered >= guard.COVERAGE_THRESHOLD:  # this is the "ask HR" gate
            scored.append((rank_score(index, hit, covered, asked, previous), hit.section))

    if not scored:
        return None
    return max(scored, key=lambda pair: pair[0])[1]


def answer_part(index: retrieve.Index, part: str, previous: handbook.Section | None):
    # returns (answer text, section), or None if this part is not covered
    if previous and REFERS_BACK.search(part):
        part = f"{part} ({previous.title})"  # tell the search what "it" means

    section = find_section(index, part, previous)
    if previous and not section:
        # second try with the earlier topic added
        part = f"{part} ({previous.title})"
        section = find_section(index, part, previous)
    if not section:
        return None

    found = extract.extract(index.expand(part), index.concepts(part), section)
    return (found, section) if found else None


def extractive_answer(index: retrieve.Index, question: str) -> dict:
    answers = []
    first_section = None  # the section we report
    for part in split_parts(question):
        result = answer_part(index, part, first_section)
        if first_section is None:
            if result is None:
                return reply(ASK_HR, None)  # the first part is not covered
            first_section = result[1]

        if result:
            answers.append(result[0])
        else:
            answers.append("For the rest of your question, please ask HR.")

    # dict.fromkeys removes a repeated sentence but keeps the order
    return reply(" ".join(dict.fromkeys(answers)), first_section)
