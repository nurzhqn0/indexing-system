# P5c: Rule-based content analysis of RAG failures (qualitative part)
> Status: done (eval code and results in git, paper text not). Commit: DIP-37.

The Methods section promises that weak answers are sorted by failure type. No results file has that sort yet.
Add it as a **deterministic, rule-based** sort over the existing judge labels and answer records. No new LLM calls and no new human labels.
It is descriptive only: it does not touch HA4 or any threshold.

## Hard constraints
- Do not change any existing metric, threshold or HA4 logic in `eval/rag_score.py`. Only add a new descriptive block to its output.
- No network. Add unit tests for the new rule function with small fixtures.
- Don't touch `eval/judging/`. The user is editing adjudication files there; read the rag CSVs only.
- Don't commit.

## Work
1. In `eval/rag_score.py`, add `failure_types`. It is computed per question from:
   - `eval/rag_questions.jsonl` (`answerable`)
   - the answers file (the per-answer status, citations, and the not-covered flag `rag_score.py` already uses for `not_covered_rate_descriptive`)
   - `rag_rater1.csv` / `rag_rater2.csv`
2. Categories. A question can fall into several. Report the count and question ids for each:
   - `ooc_declined_with_closest_citations`: out-of-corpus question, the model said the records do not cover it, and it still cited the closest records. This is the design behaviour, and it lowers citation precision.
   - `ooc_answered_as_if_covered`: out-of-corpus question, with no not-covered statement.
   - `answerable_declined`: an answerable question that was answered as not covered.
   - `answerable_unsupported_citation`: answerable, and at least one cited paper is marked relevant by **neither** judge. Also report the looser count, where at least one judge did not mark it.
   - `low_faithfulness`: mean of the two judges < 4.
   - `low_usefulness`: mean of the two judges < 4.
   - `judges_disagree_usefulness`: |rater1 − rater2| ≥ 2. This explains the low κ.
   - Add a `rules` string to the output that defines each category exactly as coded.
3. Re-run `rag_score.py` only. It does not depend on the topic or author adjudication. Confirm that every existing field in the new `*_rag_eval.json` equals the previous file's value, except `date`/`stamp` and the new block.
4. In `scripts/build_final_paper.py`:
   - Replace the "not yet in the result files" content-analysis sentence with 2–3 sentences generated from `failure_types`.
   - Say the categories are rule-based over the judges' labels.
   - Explain the gap between overall citation precision and answerable-only citation precision using the `ooc_declined_with_closest_citations` count.
   - Humanizer rules apply. Keep the paper ≤ +80 words.
   - Update the matching line in `docs/paper/checklist_audit.md` from USER to FIXED.
5. Rebuild to `/tmp/p5c.docx` with `/tmp/paperenv`. Run `bash scripts/check.sh`; it must pass.

## Report
- The counts per category with their ids.
- The diff check from step 3.
- The new paper sentences, with their JSON paths.
