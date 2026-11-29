# Pre-registered hypotheses: article search (final RMT paper)

Fixed on 2026-11-11, **before** any article-level evaluation run. Do not edit after results exist.
Any change needs a dated note at the bottom saying what changed and why, and the paper must report it.

Systems:
- M1: FTS
- M3e: multilingual-e5-small vector
- M3g: Gemini Embedding 2 vector
- H: RRF(M1, M3e, M3g), k=60
- He: RRF(M1, M3e)

All metrics are computed on `eval/queries_articles.jsonl` (team-reviewed version). Significance is a paired randomization test (10,000 permutations, seed 12345), Holm-corrected across HA1–HA2, α = 0.05.

| id | hypothesis | metric | supported if |
|---|---|---|---|
| HA1 | Hybrid fusion beats the best single method | nDCG@10, all queries | H − best of {M1, M3e, M3g} ≥ +0.03 and adjusted p < 0.05 |
| HA2 | Gemini embeddings beat e5-small for cross-lingual queries (query language ≠ every language of the target papers) | nDCG@10, cross-lingual subset | M3g − M3e > 0 and adjusted p < 0.05 |
| HA3 | Cyrillic/Latin author unification is accurate and improves author search | pairwise F1 on `eval/authors_gold.json`; Recall@10 on author-type queries | F1 ≥ 0.90 **and** F1 > exact-string baseline **and** author-query Recall@10 (unified) > Recall@10 (raw string ILIKE) |
| HA4 | RAG answers are grounded | citation precision (share of cited papers judged relevant), invalid-citation rate, faithfulness rating (1–5, two raters) | citation precision ≥ 0.80 **and** invalid-citation rate ≤ 0.05 **and** median faithfulness ≥ 4 |

Secondary (descriptive, no hypothesis): MRR@10, Recall@10 per query type and language; latency p50/p95 per system; Cohen's κ for the relevance judgements and the RAG ratings.

## Change log
- 2026-11-11: **HA3 dataset changed. Threshold and metric unchanged.**
  - The Opus review found `eval/authors_gold.json` circular: it was drafted by the agent that built the clusterer, all positives share a blocking key, and it has only 3 hard negatives. It is renamed in role to the *development set* and is not used for HA3.
  - HA3 is tested on `eval/authors_test_pairs.csv`. This is a stratified sample drawn without the clusterer:
    - (i) same key, conflicting full given names
    - (ii) same key, initial vs full name
    - (iii) different key, similar family name
    - (iv) cross-script
    - (v) random merged and unmerged pairs
  - Both team members label it blind to system output. Cohen's κ is reported.
  - F1 is weighted by stratum size. The ≥ 0.90 threshold is unchanged.
  - The clustering evidence rules were also revised after the review, before any test-set labels existed. The paper reports the revision.
- 2026-11-11 19:35: **Method corrections after the S6 Opus review.**
  - Made after Gemini vectors were built but **before any M3g/H/Hg/H4 metric was computed**. Interim numbers so far exist only for B0, M1, M2, M3e and He on the automatically judged queries.
  - Thresholds unchanged.
  1. **HA3 author-search recall.** The automatic author qrels were circular: the targets were a subset of what the system returns by construction, and the Cyrillic queries came from the inverse of the system's own transliteration. The fix:
     - Author qrels are built by **human pooled judging**. For each sampled name, the candidate papers (loose family-name blocking, both name orders, initial-only variants included) are labelled same-person by both raters.
     - The Cyrillic author queries are written by a team member as a Kazakh user would type them.
     - Report P@10 and Recall@10, split by script.
  2. **Typo queries** are built from 15 *fresh* sampled targets, not from paraphrase targets, so query pairs stay independent.
  3. **HA1 and HA2 stay undecided** until the topic qrels exist ("all queries" means all 120).
  4. **Pooling is done once**, on the final system set (all reported systems: B0, M1, M2, M3e, M3g, H, He, Hg, H4), so raters stay blind.
  5. **HA4 citation precision** is computed over all answers that cite ≥1 paper, out-of-corpus questions included. HA4 stays undecided unless all 30 questions have an answer, and an LLM failure counts as a failure.
  6. **Recall@k** is defined as |relevant ∩ top-k| / min(|relevant|, k). This is stated in the results file and the paper.
- 2026-11-11 19:35: **Exploratory sensitivity analysis (post-hoc, specified before any H/M3g number).**
  - Background: interim results showed He < M3e. The diagnosis is that M1 ORs every query token, so its list is always full and RRF promotes documents found by both lists.
  - One exploratory variant is added: **M1-and**, where all query tokens are required (AND). H-and = RRF(M1-and, M3e, M3g).
  - It is reported as exploratory only: no Holm, no "supported" claim, and it never replaces the primary M1/H results. No other variants will be tried.
- 2026-11-14: human raters replaced by two LLM judges (rater 1/A: gemini-pro-latest; rater 2/B: gemma-4-31b-it) at the user's decision because of the deadline; thresholds, metrics, queries unchanged; labels are ai_draft; the paper reports it.
