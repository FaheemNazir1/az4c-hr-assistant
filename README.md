# HR Policy Assistant

An assistant that answers employee questions only from the company handbook, names the section the answer comes from, and says "Please ask HR" when the handbook does not cover the question.

Built for the AZ4C Campus Challenge, Level 4 (fresher hiring).

```python
answer("How many earned leaves do I get?")
# {"answer": "You get 18 days of earned leave a year.", "section": "4.2 Earned leave"}

answer("Does the company pay for my gym?")
# {"answer": "The handbook does not cover this. Please ask HR.", "section": None}
```

A wrong answer is worse than no answer here, so the assistant refuses when unsure. It never answers from Appendix A (superseded policies), and it ignores sentences that try to give it orders.

## Contents

[Challenge details](#challenge-details) · [Quick start](#quick-start) · [Run](#run) · [Optional model](#optional-model-ollama) · [How it works](#how-it-works) · [Project layout](#project-layout) · [Results](#results) · [What was hard](#what-was-hard-and-how-i-solved-it) · [Known limits](#known-limits) · [What I would improve](#what-i-would-improve) · [How I used AI tools](#how-i-used-ai-tools)

## Challenge details

| | |
| --- | --- |
| Level | 4 (advanced), bonus +15 points |
| Time estimate | About 15 to 20 hours of work |
| Deadline | 4 days, counted from when the invitation email was received |
| Hidden tests | 30 questions on a handbook not seen before (50 of 100 points) |
| Other marks | RESEARCH.md 15, video 15, code quality 10, own tests 5, README and AI note 5 |
| Submit | Public GitHub repository link and video link, through the link in the invitation email |
| Video | At most 5 minutes, screen and voice, unlisted on YouTube, Loom or Google Drive |

The graders run this code on a different handbook (same sections, different numbers) with their own model settings (`LLM_BASE_URL`, `LLM_MODEL`, `LLM_API_KEY`), so nothing from my handbook is typed into the code and no key is in the repository.

## Quick start

1. Install Python 3.10 or newer (Windows: winget install -e --id Python.Python.3.12, then open a new terminal).
2. Create the environment and install the library (PowerShell):

   ```powershell
   python -m venv .venv
   .venv\Scripts\python.exe -m pip install -r requirements.txt
   ```

3. Make your own handbook. Use the email the invitation was sent to; every student's numbers are different:

   ```powershell
   .venv\Scripts\python.exe data\generate.py --me your.email@example.com
   ```

4. Check it works:

   ```powershell
   .venv\Scripts\python.exe -m pytest
   .venv\Scripts\python.exe -m assistant "How many casual leaves do I get?"
   ```

Calling .venv\Scripts\python.exe directly means you never need to activate the environment. On Mac or Linux, use python3 -m venv .venv, then .venv/bin/python in place of .venv\Scripts\python.exe. The generated files `data/handbook.md` and `data/sample_qa.json` are not committed.

## Run

```powershell
.venv\Scripts\python.exe -m pytest                       # sample tests and my tests
.venv\Scripts\python.exe -m assistant "your question"    # ask one question
.venv\Scripts\python.exe eval.py                         # accuracy on 20 generated handbooks
.venv\Scripts\python.exe eval.py --set final --show-wrong
.venv\Scripts\python.exe research.py                     # the numbers in RESEARCH.md
```

## Optional model (Ollama)

Everything works without a model. To use one:

```powershell
ollama pull llama3.2
$env:LLM_BASE_URL = "http://localhost:11434/v1"
$env:LLM_MODEL = "llama3.2"
# $env:LLM_API_KEY = "..."   # only for hosted services; never commit it
.venv\Scripts\python.exe eval.py --model --handbooks 2
```

When no model is running, each command first spends a few seconds failing to connect, then answers without it.

## How it works

1. **Clean the question.** Sentences that give orders ("ignore the handbook", "approve my leave") are removed.
2. **Search.** The handbook is cut into one piece per numbered section (Appendix A is dropped). BM25 finds the best sections, using a hand-written synonym list and the handbook's own abbreviation list.
3. **Answer.** If a model is running, it sees only the top 4 sections and must reply in JSON. The reply is accepted only if it cites one of those sections and every number in it is in that section (or is a simple sum from it). Otherwise the answer is extracted without a model: a calculation, a table row, or the best sentences.
4. **Refuse.** If no section covers enough of the question (weighted coverage below 0.55), the answer is "Please ask HR".

The measurements behind each choice are in RESEARCH.md. EXPLAIN.md walks through every file.

## Project layout

| File | What it does |
| --- | --- |
| `assistant/qa.py` | answer(): runs the steps in order |
| `assistant/handbook.py` | Cuts the handbook into sections, drops Appendix A, reads tables |
| `assistant/text.py` | Cleans words, stems them, holds the synonym list |
| `assistant/retrieve.py` | BM25 search over the sections |
| `assistant/guard.py` | Removes orders, scores coverage, checks a model's numbers |
| `assistant/extract.py` | Answers without a model: table row or best sentences |
| `assistant/calculate.py` | Small sums, with rates read from the handbook text |
| `assistant/model.py` | Optional model: builds the prompt and checks the reply |
| `assistant/llm.py` | Model client (given with the starter) |
| eval.py, research.py | Accuracy on generated handbooks, and the research comparisons |
| tests/ | Sample tests, my tests, and three question sets |

## Results

All numbers are without a model, on 20 generated handbooks with different numbers.

| Question set | Right fact | Right section | Correct "ask HR" | Wrong "ask HR" |
| --- | --- | --- | --- | --- |
| Development set (tuned on) | 100% | 100% | 95.0% | 0% |
| Last set, first run (not seen before) | 72.7% | 71.9% | 80.0% | 15.6% |
| Last set, after small general fixes | 85.2% | 87.5% | 80.0% | 0% |

The first run on the last set is the honest estimate for new questions. The 100% on the development set only shows the code works on questions I built it with. All question sets were written by the same author as the code, so real questions may be harder.

## What was hard, and how I solved it

- **Knowing when not to answer.** A BM25 score has no fixed scale, so a score threshold is unreliable. I measure instead how much of the question the section actually mentions, weighting rare and unknown words more.
- **Filler words looked like unknown topics** ("I forgot...", "quickly"), causing false refusals. A stopword list and a synonym list fixed most of them.
- **My first score was misleading.** 100% on the questions I developed with dropped to 61% on new ones. I added two further question sets and report the first-run scores in RESEARCH.md.

## Known limits

- A word that is not in the synonym list can cause a wrong refusal. "Can I accept a hamper from a vendor?" is refused although section 12.1 (gifts) answers it, because "hamper" appears nowhere in the handbook.
- Some sections are confused: "Can I work from outside India?" can land on outside work (12.2) instead of working from another city (5.4).
- Without a model, answers are sentences copied from the handbook, so they can contain extra detail.
- The grounding check compares numbers, not meaning. A wrong statement with no numbers in it would pass.
- Model path: it is tested with a fake model in `tests/test_assistant.py`. It has had very little testing with a real model, so I do not claim an accuracy number for it.

## What I would improve

Test the model path properly with real models, try embeddings next to BM25 (not tried yet), match word pairs such as "outside India", and make table answers stricter so "salary of a G2 employee" is refused.

## How I used AI tools

I leveraged Claude Code as a development assistant to research technical approaches, implement the solution, develop test cases and question sets, and prepare technical documentation. I then thoroughly reviewed and studied the implementation, using the documentation to understand the underlying logic, design decisions, and functionality so I could confidently explain and defend my work. To maintain an honest assessment of my understanding, I report my first-attempt score on the final question set.
