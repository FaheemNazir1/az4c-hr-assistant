"""Runs `answer()` on my question set across several generated handbooks and prints the accuracy.

    python eval.py                  # no model (what the tests do)
    python eval.py --model          # also use the model set by LLM_BASE_URL / LLM_MODEL
    python eval.py --show-wrong     # list every miss on the first handbook
"""
from __future__ import annotations

import argparse
import importlib
import importlib.util
import os
import re
import tempfile
from pathlib import Path

from assistant import answer, model, retrieve
from tests.my_questions import questions

ROOT = Path(__file__).resolve().parent
EVAL_EMAIL = "eval@example.com"
SETS = {"dev": "tests.my_questions", "holdout": "tests.holdout_questions", "final": "tests.final_questions"}


def load_generator():
    # data/ is not a package, so we load generate.py straight from its file path
    spec = importlib.util.spec_from_file_location("generate", ROOT / "data" / "generate.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def simple(text: str) -> str:
    # same cleaning as tests/test_sample.py: "₹1,500" -> "1500", lower case
    without_rupee = str(text).lower().replace("₹", " ")
    return " ".join(re.sub(r"(?<=\d),(?=\d)", "", without_rupee).split())


def contains(text: str, fact: str) -> bool:
    # \b stops "5" from matching inside "15"
    return re.search(rf"\b{re.escape(simple(fact))}\b", text) is not None


def has_fact(text: str, fact) -> bool:
    # a tuple means "any one of these is fine"
    choices = fact if isinstance(fact, tuple) else (fact,)
    return any(contains(text, choice) for choice in choices)


def grade(item: dict, got: dict) -> dict:
    # marks one answer
    text = simple(got["answer"])
    asked_hr = got["section"] is None and "ask hr" in text
    if item["section"] is None:
        return {"covered": False, "asked_hr": asked_hr}

    section_number = str(got["section"] or "").split(" ")[0]
    has_all_facts = all(has_fact(text, fact) for fact in item["facts"])
    has_old_value = any(contains(text, old) for old in item["forbid"])
    return {"covered": True,
            "asked_hr": asked_hr,
            "fact": has_all_facts and not has_old_value and not asked_hr,
            "section": section_number == item["section"]}


def restore_handbook_path(previous: str | None) -> None:
    os.environ.pop("HANDBOOK_PATH", None)
    if previous:
        os.environ["HANDBOOK_PATH"] = previous
    retrieve.clear_cache()


def each_handbook(count: int):
    # makes `count` different handbooks in a temp folder and switches to each one in turn
    generator = load_generator()
    previous = os.environ.get("HANDBOOK_PATH")
    with tempfile.TemporaryDirectory() as folder:
        try:
            for i in range(count):
                salt = f"eval{i}"  # a different salt gives different numbers
                path = generator.make(EVAL_EMAIL, Path(folder) / salt, salt)
                os.environ["HANDBOOK_PATH"] = str(path)
                retrieve.clear_cache()
                yield generator.values(EVAL_EMAIL, salt)
        finally:
            restore_handbook_path(previous)


def run(count: int = 20, question_set=questions) -> list[tuple[int, dict, dict, dict]]:
    # one row per question per handbook: (handbook number, question, reply, marks)
    results = []
    for number, values in enumerate(each_handbook(count)):
        for item in question_set(values):
            got = answer(item["question"])
            results.append((number, item, got, grade(item, got)))
    return results


def summary(results: list) -> dict[str, tuple[int, int]]:
    # measure name -> (how many passed, out of how many)
    marks = [mark for _, _, _, mark in results]
    covered = [m for m in marks if m["covered"]]
    not_covered = [m for m in marks if not m["covered"]]
    return {
        "Right fact": (sum(m["fact"] for m in covered), len(covered)),
        "Right section": (sum(m["section"] for m in covered), len(covered)),
        "Not covered: said ask HR": (sum(m["asked_hr"] for m in not_covered), len(not_covered)),
        "Covered: wrongly said ask HR": (sum(m["asked_hr"] for m in covered), len(covered)),
    }


def failed(item: dict, marks: dict) -> bool:
    if item["section"] is None:
        return not marks["asked_hr"]
    return not (marks["fact"] and marks["section"])


def read_options() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--handbooks", type=int, default=20)
    parser.add_argument("--model", action="store_true", help="use the configured LLM as well")
    parser.add_argument("--show-wrong", action="store_true")
    parser.add_argument("--set", choices=list(SETS), default="dev", help="which question set")
    return parser.parse_args()


def print_wrong(results: list) -> None:
    # only the first handbook, so the list stays short
    for number, item, got, marks in results:
        if number == 0 and failed(item, marks):
            print(f"\n[{item['kind']}] {item['question']}\n  want {item['section']} {item['facts']}"
                  f"\n  got  {got['section']} | {got['answer']}")


def main() -> None:
    options = read_options()
    if not options.model:
        model.ENABLED = False
    question_set = importlib.import_module(SETS[options.set]).questions
    results = run(options.handbooks, question_set)

    print(f"{options.handbooks} handbooks, {len(results) // options.handbooks} questions each")
    for name, (passed, total) in summary(results).items():
        print(f"  {name:32s} {passed:5d} / {total:<5d} {100 * passed / max(total, 1):5.1f}%")
    if options.show_wrong:
        print_wrong(results)


if __name__ == "__main__":
    main()
