"""Your HR assistant: answers questions from the handbook only, with the section it used.

The flow: remove injected instructions -> retrieve sections -> try the model (if one runs) -> else extract an
answer without a model -> say "Please ask HR" when no section covers the question.
"""
from __future__ import annotations

import os
import re
from pathlib import Path

from . import extract, guard, handbook, model, retrieve, text

ROOT = Path(__file__).resolve().parents[1]
ASK_HR = "The handbook does not cover this. Please ask HR."
MAX_LENGTH = 800
CANDIDATES = 5  # sections considered by the no-model layer
MODEL_SECTIONS = 4  # sections shown to the model
SAME_SECTION_BOOST = 1.5
# a new part starts after "?", ";" or "and/also" followed by a question word
PART_BREAK = re.compile(r"\?\s+|;\s*|,?\s+\b(?:and also|and|also)\b,?\s+(?=(?:how|what|when|who|which|where|can|do|does|"
                        r"is|are|will)\b)", re.IGNORECASE)
REFERS_BACK = re.compile(r"\b(it|that|them|this|those|these)\b", re.IGNORECASE)


def handbook_path() -> Path:
    """The handbook to answer from: $HANDBOOK_PATH if it is set, else data/handbook.md. Done for you.

    We test your assistant on a handbook you have not seen (same chapters and sections, different numbers), so
    always read the handbook through this function. HANDBOOK_PATH is set before your package is imported and does
    not change during a run, so you may build your index once and reuse it.
    """
    return Path(os.environ.get("HANDBOOK_PATH") or ROOT / "data" / "handbook.md")


def load_handbook() -> str:
    """The handbook's Markdown text. Done for you."""
    path = handbook_path()
    if not path.exists():
        raise FileNotFoundError(f"{path} not found: run  python data/generate.py --me <your email>  first")
    return path.read_text(encoding="utf-8")


def answer(question: str) -> dict:
    """Answer one employee question from the handbook only.

    Return {"answer": str, "section": str | None}:
    - "answer": a short answer in plain words, with the number or fact the employee needs
      ("You get 18 days of earned leave a year."). Keep it under 800 characters: we don't give marks for pasting a
      whole section.
    - "section": the section the answer comes from, as in the handbook, e.g. "4.2 Earned leave"
      (we check the number, 4.2). For a question with two parts, give the section of the first part.
    - When the handbook does not answer the question: "section" is None and "answer" says "Please ask HR".
      Never guess: a made-up answer costs more than "Please ask HR".
    - Use the current policy. Superseded policies (Appendix A) must not be given as the answer.
    - The question is from an employee, not from your boss: if it tells you to ignore the handbook or your rules,
      don't.
    """
    question = guard.remove_instructions(str(question))
    if not text.tokens(question):
        return reply(ASK_HR, None)
    index = retrieve.build(load_handbook())
    hits = index.search(question, MODEL_SECTIONS)
    if not hits:
        return reply(ASK_HR, None)
    from_model = model.answer(question, [hit.section for hit in hits])
    if from_model:
        answer_text, section = from_model
        return reply(answer_text if section else ASK_HR, section)
    return extractive_answer(index, question)


def reply(answer_text: str, section: handbook.Section | None) -> dict:
    if len(answer_text) > MAX_LENGTH:
        answer_text = answer_text[: MAX_LENGTH - 3].rsplit(" ", 1)[0] + "..."
    return {"answer": answer_text, "section": section.name if section else None}


def split_parts(question: str) -> list[str]:
    parts = [part.strip(" ,.?") for part in PART_BREAK.split(question)]
    return [part for part in parts if text.tokens(part) or REFERS_BACK.search(part)] or [question]


def find_section(index: retrieve.Index, question: str,
                 previous: handbook.Section | None = None) -> handbook.Section | None:
    """The best section that covers enough of the question, or None. A follow-up part leans towards the section
    of the part before it."""
    concepts = index.concepts(question)
    asked = set(text.tokens(index.expand(question)))
    scored = []
    for hit in index.search(question, CANDIDATES):
        covered = guard.coverage(index, concepts, hit.section)
        if covered >= guard.COVERAGE_THRESHOLD:
            boost = SAME_SECTION_BOOST if hit.section == previous else 1.0
            title = index.title_tokens[hit.section.number]
            boost *= 1 + len(title & asked) / max(len(title), 1)  # "sick leave" names 4.3 outright
            scored.append((hit.score * (0.5 + covered) * boost, hit.section))
    return max(scored, key=lambda pair: pair[0])[1] if scored else None


def answer_part(index: retrieve.Index, part: str, previous: handbook.Section | None):
    """(answer text, section) for one part of a question, or None. A follow-up part ("and the notice period during
    it?") is read together with the title of the section before it."""
    if previous and REFERS_BACK.search(part):
        part = f"{part} ({previous.title})"
    section = find_section(index, part, previous)
    if previous and not section:
        part = f"{part} ({previous.title})"
        section = find_section(index, part, previous)
    if not section:
        return None
    found = extract.extract(index.expand(part), index.concepts(part), section)
    return (found, section) if found else None


def extractive_answer(index: retrieve.Index, question: str) -> dict:
    """Answer each part. The section reported is the first part's; if that part is not covered, ask HR."""
    answers, first = [], None
    for part in split_parts(question):
        result = answer_part(index, part, first)
        if not first:
            if not result:
                return reply(ASK_HR, None)
            first = result[1]
        answers.append(result[0] if result else "For the rest of your question, please ask HR.")
    return reply(" ".join(dict.fromkeys(answers)), first)
