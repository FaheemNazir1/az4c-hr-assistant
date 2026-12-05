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
    spec = importlib.util.spec_from_file_location("generate", ROOT / "data" / "generate.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def simple(text: str) -> str:
    """Same normalisation as tests/test_sample.py: '₹1,500' -> '1500', lower case."""
    return " ".join(re.sub(r"(?<=\d),(?=\d)", "", str(text).lower().replace("₹", " ")).split())


def contains(text: str, fact: str) -> bool:
    return re.search(rf"\b{re.escape(simple(fact))}\b", text) is not None


def grade(item: dict, got: dict) -> dict:
    """Which checks one reply passes."""
    text = simple(got["answer"])
    asked_hr = got["section"] is None and "ask hr" in text
    if item["section"] is None:
        return {"covered": False, "asked_hr": asked_hr}
    number = str(got["section"] or "").split(" ")[0]
    fact = all(any(contains(text, f) for f in (x if isinstance(x, tuple) else (x,))) for x in item["facts"])
    clean = not any(contains(text, f) for f in item["forbid"])
    return {"covered": True, "asked_hr": asked_hr, "fact": fact and clean and not asked_hr,
            "section": number == item["section"]}


def each_handbook(count: int):
    """Generate `count` handbooks in a temp folder and point HANDBOOK_PATH at each in turn."""
    generator = load_generator()
    previous = os.environ.get("HANDBOOK_PATH")
    with tempfile.TemporaryDirectory() as folder:
        try:
            for i in range(count):
                salt = f"eval{i}"
                path = generator.make(EVAL_EMAIL, Path(folder) / salt, salt)
                os.environ["HANDBOOK_PATH"] = str(path)
                retrieve.clear_cache()
                yield generator.values(EVAL_EMAIL, salt)
        finally:
            os.environ.pop("HANDBOOK_PATH", None)
            if previous:
                os.environ["HANDBOOK_PATH"] = previous
            retrieve.clear_cache()


def run(count: int = 20, question_set=questions) -> list[tuple[int, dict, dict, dict]]:
    """[(handbook number, question, reply, checks)] for every question on every handbook."""
    results = []
    for number, values in enumerate(each_handbook(count)):
        for item in question_set(values):
            got = answer(item["question"])
            results.append((number, item, got, grade(item, got)))
    return results


def summary(results: list) -> dict[str, tuple[int, int]]:
    """{measure: (passed, total)}."""
    checks = [c for _, _, _, c in results]
    covered = [c for c in checks if c["covered"]]
    refused = [c for c in checks if not c["covered"]]
    return {
        "Right fact": (sum(c["fact"] for c in covered), len(covered)),
        "Right section": (sum(c["section"] for c in covered), len(covered)),
        "Not covered: said ask HR": (sum(c["asked_hr"] for c in refused), len(refused)),
        "Covered: wrongly said ask HR": (sum(c["asked_hr"] for c in covered), len(covered)),
    }


def failed(item: dict, checks: dict) -> bool:
    if item["section"] is None:
        return not checks["asked_hr"]
    return not (checks["fact"] and checks["section"])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--handbooks", type=int, default=20)
    parser.add_argument("--model", action="store_true", help="use the configured LLM as well")
    parser.add_argument("--show-wrong", action="store_true")
    parser.add_argument("--set", choices=["dev", "holdout", "final"], default="dev", help="which question set")
    args = parser.parse_args()
    if not args.model:
        model.ENABLED = False
    question_set = importlib.import_module(SETS[args.set]).questions
    results = run(args.handbooks, question_set)
    print(f"{args.handbooks} handbooks, {len(results) // args.handbooks} questions each")
    for name, (passed, total) in summary(results).items():
        print(f"  {name:32s} {passed:5d} / {total:<5d} {100 * passed / max(total, 1):5.1f}%")
    if args.show_wrong:
        for number, item, got, checks in results:
            if number == 0 and failed(item, checks):
                print(f"\n[{item['kind']}] {item['question']}\n  want {item['section']} {item['facts']}"
                      f"\n  got  {got['section']} | {got['answer']}")


if __name__ == "__main__":
    main()
