"""Command line:  python -m assistant "How many casual leaves do I get?"  """
from __future__ import annotations

import sys

from .qa import answer


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")  # the Windows console cannot print ₹ by default
    question = " ".join(sys.argv[1:]).strip()
    if not question:
        sys.exit('usage: python -m assistant "your question"')
    result = answer(question)
    print(result["answer"])
    print(f"Section: {result['section'] or '-'}")


if __name__ == "__main__":
    main()
