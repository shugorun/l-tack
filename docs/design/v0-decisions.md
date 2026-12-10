# What we decided for l-tack v0

This records what we agreed on the P0 questions of the [design brief](./research-harness-design-brief.md) in the Grill Me session on 2026-12-10. It settles which of the brief's hypotheses v0 adopts and which it holds for later.

## Positioning

- l-tack is a research harness. It lives in its own repository (`shugorun/l-tack`, public), separate from s-tack (for software development).
- pstack is the starting point. l-tack inherits its way of verifying and its design methodology, and rewrites the contents for research over time.
- Use s-tack (the contents of pstack) to write the code of l-tack itself.
- Research records do not go into l-tack. They go into a private research repository (tentatively `C:\Users\shugo\dev\research`).
- The research topic will be decided later. Candidates include continual learning, grounding, and interpretability; any field is fine.

## Lessons carried over from cl-research-loop

Facts confirmed in the hypothesis ledger of `~/dev/cl-research-loop`:

- There were 18 hypotheses, and none reached "supported". 2 were later found to be covered by existing work (H-008 → arXiv 2404.10844, H-016 → 2603.16127).
- A single hypothesis packed "training setup + several mechanisms + baseline + metric" into one sentence, so its parts could not be checked one by one.
- The project started from a single paper, so it re-tested by experiment things the literature would have shown right away.

## Principles

- AI makes the creative judgments too. It produces them one small unit at a time, with deterministic checks in between.
- A model other than the one that generated an idea judges it (Codex judges Claude's ideas, Claude judges Codex's). The judge gives no scores. It outputs only things that can be checked: existing papers, counterexamples, errors in derivations.
- Read the full text of every paper used as evidence. Subagents read the full texts; the main agent does not.
- Every citation in the records goes through the verification script. Each piece of evidence carries the path to the full-text file and the extracted quote, and the script checks that the quote appears verbatim in the full text.
- Web search may be used to widen the view. Only papers read in full count as evidence.

## When the human steps in

1. Before using large resources. The AI produces a one-page packet (claim, confirmed evidence, strongest alternative, smallest decisive experiment, unconfirmed points, list of dropped candidates). The human replies `advance`, `hold`, or `drop` with a one-line reason.
2. When the harness changes. The human looks at the diff and the before/after comparison, and decides whether to adopt or reject the change.
3. When the AI cannot resolve something (checks contradict each other, a paper cannot be read, lab rules or permissions).
4. When nothing moves for 1–2 days. If no candidate has reached the case-1 packet in that time, the AI tells the human.

Beyond these, the AI may ask whenever it judges it necessary.

## Resource limits

| Resource | Rule |
|---|---|
| Small CPU computation (symbolic math, small numeric examples) | Use without asking |
| Local GPU (RTX 3060 Ti) | Use without asking if each check takes 30 minutes or less |
| Lab GPU server | Always ask (case 1) |
| Subagents per research run | Up to 20 |
| Papers read in full per research run | Up to 30 |

If a limit is about to be exceeded, stop and report how far the run got.

## What v0 contains

- Build only one entry skill. Define the input and output artifacts of each stage, so stages can be split out later.
- One research run starts from a rough field (one line) that the human gives.
  1. Find needs (the angles in §2.2) → `needs.md`
  2. Survey prior work (paraphrase search, follow citations in both directions, read the closest few papers in full) → `prior-art.md`
  3. Redesign the mechanism (the five steps in §4.2; one mechanism per claim) → `candidates.md`
  4. A different model judges → `checks.md`
  5. Decide reject / hold / continue, and make the case-1 packet → `packet.md`
- Human ideas also enter the same flow midway, as a need or as a candidate.
- For the same need, also make a plain LLM generation (`baseline.md`). The human reads `blind.md`, which hides which idea came from where, before the packet.
- No automatic experiment execution.
- Port `verify_citations.py`, `fetch_arxiv.py`, and `s2_graph.py` from cl-research-loop. Replace the `fcntl` use so it also works on Windows, and extend verification to ACL Anthology IDs and DOIs through Semantic Scholar.

## v0 done conditions

1. Given a one-line field, one run goes through to the end. It produces either a case-1 packet, or a report that no candidate passed plus a list of dropped candidates (with reasons).
2. The run's ideas can be lined up blind against a plain LLM generation for the same need.
3. The records pass citation verification and quote verification.
4. The human's reply is kept in `feedback.tsv`.
5. The improver proposes at least one improvement from that run's records.

## Record layout in the research repository

```text
research/
  runs/<date>-<short-field-name>/
    input.md  needs.md  prior-art.md  candidates.md  checks.md
    baseline.md  blind.md  packet.md  decisions.tsv
    blind-key.tsv  key for the blind comparison (blind.md does not show origins)
    searches.tsv   search log
  evidence.tsv   evidence ledger (claim, paper ID, title, full-text path, extracted quote, verification result)
  literature/    full texts of papers (also bring in the 208 papers from cl-research-loop)
  feedback.tsv   human replies (time, run, candidate, advance/hold/drop, reason)
  harness.tsv    harness improvements (target failure, change, SHAs before and after, metrics, adopted/rejected)
  eval/          evaluation needs (fixed, protected by hashes)
```

Write the l-tack commit SHA in every run's `input.md`.

## How harness improvement works

- Run research and harness improvement as separate flows at the same time. The improver works in a separate session. It reads the research records and the human's replies, and makes each improvement proposal as a branch.
- No fundamental rewrite for now. Make such changes inside the improvement flow, based on the records.
- Improvement has two tiers.
  - Small changes (instruction wording or steps): propose one after each research run. Decide adopt or reject with one change and one measurement at a time.
  - Structural changes (splitting a stage into a skill, turning a check into a script, enforcing a rule with a hook, adding a path): propose one when the same kind of failure happens twice, when a rule turns out not to be followed as written instructions, or when a stage grows too large. Choose from the map of the final architecture.
- How to judge "it got better":
  - Record, as numbers, metrics counted mechanically from the records: the share of candidates that advanced and were later found to duplicate existing work, the number of citation verification failures, the number of mechanisms per claim, and the number of candidates that reached case 1 and the cost per candidate.
  - Compare before and after, blind, on the fixed evaluation needs.
  - The human makes the final call on novelty and effect. Do not turn one rejection reason into a permanent rule right away.
  - The human fixes the evaluation inputs, criteria, and aggregation scripts, and protects them with hashes.

## Deferred

- Evaluation by having the model predict past papers (using papers published after the model's training data cutoff).
- The deduction, induction, transfer, and reformulation paths.
- Explanatory research.
- Paper databases and embedding search.
- Automatic experiment execution.
