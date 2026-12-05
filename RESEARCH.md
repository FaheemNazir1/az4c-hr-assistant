# Research note

All numbers come from `python research.py` and `python eval.py` on handbooks generated from a dummy email. They are
**without a language model** unless a table says otherwise.

## 1. Chunking: how I split the handbook

Measured with plain BM25 on 5 handbooks (calculation and two-part questions left out).

| Option | Right section @1 | @3 | Fact in top chunk | Problem I found |
| --- | --- | --- | --- | --- |
| One chunk per `###` section | **82.9%** | **94.9%** | 82.7% | Sections are uneven in length |
| 60 words, overlap 15 | 76.9% | 89.7% | 77.3% | Cuts tables and rules in half |
| 120 words, overlap 30 | 53.0% | 70.1% | 80.0% | A chunk mixes neighbouring sections |
| 200 words, overlap 50 | 44.4% | 53.8% | 83.6% | Fact is often there, but under the wrong section number |

**I chose** one chunk per section **because** the answer must name a section, and a section chunk has exactly one.
Tables stay whole. The 200-word window finds the fact slightly more often only because it holds more text.

## 2. Retrieval: how I find the right section

| Option | Right section @1 | @3 | Problem I found |
| --- | --- | --- | --- |
| Plain BM25 | 82.7% | 95.3% | "vacation", "quit", "EL" are not handbook words |
| BM25 + title boost (x3) | 85.8% | 94.5% | Same vocabulary gap |
| BM25 + synonyms and abbreviations | 92.9% | 99.2% | The synonym list is written by hand |
| BM25 + synonyms + title boost | **93.7%** | **99.2%** | Words with two meanings ("work", "date") |
| Vector search / hybrid | not measured | | Needs a large model download |

**I chose** BM25 + synonyms + title boost: it is small, fast, and I can explain every score. The synonym list was
written while looking at my own questions, so the gain from synonyms is **optimistic** for unseen wording. I did
not try embeddings, so I cannot say whether they would do better; that is the first thing I would test next.

## 3. Stopping made-up answers

1. **Superseded policies:** Appendix A is dropped while parsing, so it can never be retrieved.
2. **Injection:** sentences that give orders ("ignore the handbook", "approve my leave") are removed first.
3. **Coverage gate (no model):** the share of the question's ideas that the section mentions, weighted so rare
   words count more and words found nowhere in the handbook ("gym") count most. Below the threshold: ask HR.
4. **Grounding check (model):** the model sees only the top 4 sections. Its reply is rejected if the section was
   not among them or if a number is not in that section (or worked out from it).

Threshold sweep, all three question sets together, 5 handbooks:

| Threshold | Right fact | Right section | Refused when not covered | Wrongly refused |
| --- | --- | --- | --- | --- |
| 0.0 | 96.1% | 96.9% | 20.0% | 0.0% |
| 0.5 | 95.3% | 96.1% | 85.0% | 0.0% |
| **0.55** | 95.0% | 94.5% | **92.5%** | 0.8% |
| 0.6 | 89.4% | 89.8% | 95.0% | 4.7% |
| 0.7 | 80.0% | 80.3% | 100.0% | 13.4% |

I chose **0.55**: a made-up answer costs more than a refusal, but above it refusals of real questions rise fast.

## 4. My test sets and accuracy (20 handbooks each)

| Measure | Dev set `my_questions.py` | Second set `holdout_questions.py` | Last set `final_questions.py`, **first run** | Last set, after small fixes |
| --- | --- | --- | --- | --- |
| Questions per handbook | 79 | 46 | 42 | 42 |
| Right fact | 100% (1180/1180) | 94.9% (683/720) | **72.7%** (465/640) | 85.2% (545/640) |
| Right section | 100% (1180/1180) | 91.7% (660/720) | **71.9%** (460/640) | 87.5% (560/640) |
| Not covered: said ask HR | 95.0% (380/400) | 100% (200/200) | **80.0%** (160/200) | 80.0% (160/200) |
| Covered, wrongly said ask HR | 0% (0/1180) | 2.8% (20/720) | **15.6%** (100/640) | 0% (0/640) |

**How to read this:** I tuned on the first two sets, so they overstate quality. The second set scored 61.1% fact,
63.9% section and 27.8% wrong refusals on its first run. **The bold column is my best estimate for unseen
questions.** All sets were written by the same author as the code, so real employees may phrase things harder.

**What it still gets wrong, and why:**
- "Can I work from outside India?" goes to 12.2 (*outside work*): same words, different meaning.
- "Which day is everyone expected in the office?" goes to 2.1 (*everyone ... office*) instead of 5.1.
- "What if I fall sick during earned leave?" picks 3.3 instead of 3.4: both discuss sick plus earned leave.
- "How late is too often?" finds 2.3 but picks the grace-period sentences, not the "every N late marks" one.
- "Can I do freelance work on weekends?" goes to compensatory off (2.4).
- Answers it should have refused: "salary of a G2 employee" (matches the G2 travel table), "dating a colleague"
  ("dating" stems to the same word as "date"), "advance on my salary" ("a week in advance").

**With a real model** (llama3.2 on Ollama, CPU only, last question set, **one** handbook, one run):

| Measure | Without model | With llama3.2 |
| --- | --- | --- |
| Right fact | 27/32 | 28/32 |
| Right section | 28/32 | 30/32 |
| Not covered: said ask HR | 8/10 | 9/10 |
| Covered, wrongly said ask HR | 0/32 | 1/32 |

31 model answers were used, 9 replies said not covered and 1 was rejected; a call took 11.7 s on average. The gain is
one or two questions, too small to be sure of, and this set had already been used for small fixes. Two answers marked
wrong were only too short ("1 day", "No"). One real error: "salary of a G2 employee" got the G2 daily allowance,
which passed the grounding check because the number is in the section but means something else.

**What I would try next:** more model runs, a prompt that asks for full sentences, a small embedding
model as a second retriever, matching word pairs ("outside India"), and requiring table answers to match a column.

## Sources

- Robertson & Zaragoza, *The Probabilistic Relevance Framework: BM25 and Beyond*, 2009.
- rank-bm25 library: <https://github.com/dorianbrown/rank_bm25>
- Lewis et al., *Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks*, <https://arxiv.org/abs/2005.11401>
- Ji et al., *Survey of Hallucination in Natural Language Generation*, <https://arxiv.org/abs/2202.03629>
- Rashkin et al., *Measuring Attribution in Natural Language Generation Models*, <https://arxiv.org/abs/2112.12870>
