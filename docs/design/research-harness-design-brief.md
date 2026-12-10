# Research Harness — Design Philosophy and Pre-Implementation Handoff

**2026-12-10 | Design brief for Claude Code / pstack / Grill Me**

> This document is not an implementation spec. It hands over a discussion between a human and ChatGPT about a harness that helps generate research ideas and move research forward. It is a starting point: Claude Code should investigate the actual pstack, then use Grill Me to settle the design. I want to keep the design philosophy from that discussion, start using a minimal implementation for real research today, and improve it through feedback.

## 0. For Claude: how to use this document

First read this document to the end. Then investigate the current repository, the installed pstack, the plugin layout, skills, routing, verification, record-keeping, and improvement mechanisms. After that, use the installed `/grill-me` (or the equivalent skill) to settle the design with me.

- Keep three things apart: **goals and principles already agreed**, **current design hypotheses**, and **open questions**. Do not implement this document's hypotheses as a fixed spec.
- First investigate the facts you can learn from the code or docs. Ask the human only about what the human should decide, such as value judgments and trade-offs.
- Ask one important question at a time. With each question, give a recommendation, the reason, alternatives, and how the implementation changes with the answer. Order the questions by the dependencies between decisions.
- Do not re-ask goals already stated. But if you find a contradiction or a serious gap, raise it again and explain why.
- Do not try to discuss every possibility before implementing. Items that do not block today's minimal setup can be held as hypotheses to decide during real use.
- Do not fix the implementation method or file layout up front. Decide which existing pstack mechanisms to reuse, extend, or change based on the actual code and version.
- At this stage, do not suddenly rewrite the core at large scale, and do not settle the final design on your own. Once we agree on the minimal design, move on to implementation and checking that it works.

After the design is settled, move the research forward and improve the harness in parallel. Do not finish the harness first and only then start the research.

---

## 1. Background and top-level goal (agreed)

The research topic itself is not decided yet. I want to try submitting to ACL Rolling Review (ARR) on January 4, 2027. The target is research at the level valued at ACL / EMNLP / ICLR. I want to avoid small research done only to have something to submit. I am also job hunting, so the human time I can put into research is limited.

I want LLMs to support as much of the work as possible: literature survey, proposing research ideas, critique, making ideas concrete, experiment design, implementation, and checking results. I also want my own ideas to be critiqued, checked, and developed through the same system.

But the final goal is neither "AI writes papers automatically" nor "make the research harness more polished". The goal is **to actually produce academically meaningful research and carry it out on solid evidence**. I have not decided to make the harness itself a paper topic.

### 1.1 Failures to fix

I have the following concerns about typical LLM-based research idea generation. (This is not a conclusion from an exhaustive empirical comparison of individual harnesses.)

- Ideas end up as combinations or small tweaks of existing methods. Even if they work, nothing changes.
- It proposes experiments whose results are almost predictable. Even if they answer the question, the answer is not scientifically important.
- Ideas look innovative on paper. In substance they are rephrasings or duplicates of existing work, or differ only in comparison conditions.
- The research goal, the concrete mechanism, the hypothesis, and the testable claim are not kept separate.
- Running experiments or passing code tests becomes the goal, and the value of the research is never checked.
- The LLM generates an idea, a similar LLM rates it highly with a plausible explanation, and that is the end.

I want the harness to curb these failures not by adding "be innovative" to the prompt, but through the structure of the search, how information is given, what evidence is required, feedback, and verification.

### 1.2 Two directions of research

| Direction | What changes if it succeeds | Typical contribution |
|---|---|---|
| Explanatory | Human understanding of the world | New phenomena, theory, explanations, clear formulations or tests |
| Creative | The range of what humans can do | New methods, architectures, algorithms, capabilities, breakthroughs in efficiency or constraints |

The two are not exclusive. A method proposal can also bring new scientific knowledge.

In this discussion we focused first on **creative** research. Explanatory research will be explored separately later. Do not assume that search and evaluation for explanatory research are fully designed. But leave room to add them later.

For explanatory research, we noted that overturning existing assumptions is not the only source of value. There is also value in giving a clean formulation to a problem people only vaguely recognized, and testing it clearly with a minimal phenomenon. Simplicity matters, but it does not by itself guarantee impact or novelty. This lesson carries over to creative research too.

---

## 2. What to search for in creative research

### 2.1 Start mainly from known, important needs (current policy)

Research takes at least the following three forms.

1. **Known need, known formulation, new method**: solve a problem whose importance is known, with a new mechanism.
2. **Known need, new formulation, new method**: keep the goal, but change what counts as a variable, what counts as a constraint, and what kind of problem it is solved as.
3. **New need, new method**: present both the value of the problem itself and how to solve it.

Given the time limit and my concerns about LLM capability, forms 1 and 2 look most promising as the main axis. Form 2 in particular leaves room for creativity while relying on the existing agreement that the problem matters. But form 1 can also produce breakthroughs, so reformulation is not required.

Form 3 has to convince people of both the value of the problem and the effectiveness of the solution. I think it is also harder for an LLM to judge its value. This is not a statistical claim that new tasks are rarely accepted, though. Some new needs become important, for example as AI becomes more agentic. So keep form 3 as a secondary search path.

### 2.2 How to find valuable needs (hypothesis)

The Limitations and Future Work sections of existing papers hint at needs. But other researchers know them too, so they alone do not set an idea apart. Re-proposing what a paper gave up is not enough. You need to check whether the reason it was given up can now be removed.

Angles to look at:

- `compromise`: properties that existing methods cannot achieve together, so they sacrifice one of them.
- `given up`: research or uses that constraints have kept anyone from even trying.
- `waste`: computation, data, human labor, or steps that may be unnecessary for the real goal.
- `goal-metric mismatch`: the gap between what you really want to achieve and the quantity that is actually optimized.
- `fixed assumption`: assumptions, operations, or training and inference conditions taken for granted in the existing problem setting.
- `new capability`: technical progress makes possible what used to be impossible, or a new capability creates a different need.

When judging value, make concrete who will be able to do what once the need is met, and which existing research or work it will affect. Being a known need is not in itself a reason to reject. Keep three things apart: the novelty of the need, the novelty of the solution, and the value if it succeeds.

---

## 3. The structure of novelty and creativity (design hypothesis)

### 3.1 Do not confuse "what is new" with "how it is produced"

The discussion so far found the following axes, but they are not settled as an exhaustive taxonomy.

| Where the novelty or contribution lies | Example |
|---|---|
| Concept, viewpoint, formulation | Capture the essence of an existing problem in a different mathematical or conceptual framework |
| Mechanism, method | Build a new operation, structure, training objective, or algorithm |
| Combination, transfer | A non-obvious link between known principles, or an effective transplant to another field |
| Empirical discovery | Find a large, previously unknown effect or regularity, even from a small change |
| Other | New theoretical guarantees, generalization or unification, new conditions of applicability, and so on. Do not force these into the existing categories |

These can overlap. The size of a performance gain is not novelty in itself. It is an aspect of value and impact. But if an unexpected performance gain holds up robustly, that fact can itself be a new empirical finding.

Also, do not assume a one-to-one mapping between these axes and the search paths. One method can come from several paths, and one path can produce several kinds of contribution.

### 3.2 Different search paths that produce research

There are five candidates for now. Grill Me will decide how far to implement each one independently and which to run first. We have not agreed to build them all as fixed prompt chains.

| Path | Main inputs | How it generates | Initial checks |
|---|---|---|---|
| Deduction, mathematical derivation | Equations, objective functions, assumptions, theory | Equivalent transformation, decomposition, duality, auxiliary variables, removing unneeded steps, deriving alternative solutions | Assumptions, equations, conditions for equivalence or approximation |
| Construction, mechanism redesign | Desired properties, existing mechanisms, constraints | Work backward from the need to redesign operations, representations, information paths, training objectives, and so on | Why the mechanism meets the need, the conditions under which it holds, side effects |
| Transfer and synthesis of principles | Existing mechanisms, properties, and effects; knowledge from other fields | Deep structural correspondence, giving an existing capability a new role, linking complementary mechanisms | Whether the correspondence is essential, whether the link removes the constraint |
| Induction, experimental exploration | Existing methods, changeable design variables, budget | Try small changes, interventions, and ablations to look for unexpected useful effects | Experiment cost, information gained, confounds, independent re-checking |
| Problem reformulation, abstraction | Existing needs, problem settings, evaluation metrics, several related tasks | Keep the goal but change fixed conditions or the granularity of the problem, and search for other solutions or a unifying principle | Whether it truly meets the original need, what it breaks through in the old formulation |

Different paths are not just the same LLM with different role names. They should differ in input information, search operations, the intermediate artifacts they keep, initial verification methods, and what can be evaluated before an experiment.

In inductive search especially, some candidates have unknown value before the experiment. Do not drop them just because they do not look novel or their explanation is not flashy. On the other hand, more trials make it easier to pick up chance improvements, so keep exploration results apart from confirmation results.

How the search paths relate to each other is also undecided. One option is to start them independently and let another path develop intermediate results. For example, the deductive path explains a phenomenon the inductive search found, and the mechanism is then redesigned using that explanation. But the initial setup need not force complex communication between paths.

### 3.3 Reference examples for understanding idea paths

The following look at the structure of research results. They do not confirm the order in which the authors actually came up with the ideas. The goal is also not to make topics similar to these.

- **DPO**: a mathematical reformulation of the existing preference optimization objective that avoids the steps of explicit reward model training and RL optimization.
- **FlashAttention**: keeps the definition of attention unchanged and focuses on how memory I/O and computation are executed, which addresses the real bottleneck.
- **Deep Sets**: starts from the need for permutation invariance and builds a mechanism for processing sets.
- **LoRA**: constrains weight updates to a low-rank parameterization, which cuts the resources needed for adaptation.
- **Self-Instruct**: uses the ability to follow instructions to also generate instruction data.
- **Toolformer**: links the capabilities of language models and external tools so they complement each other.
- **T5**: handles many tasks in one shared text-to-text framework.
- **SimCSE**: shows that a very simple trick, passing the same sentence through different dropout masks, gives an effective training signal.

---

## 4. Where to focus creativity

### 4.1 Forward direction: find new possibilities from existing mechanisms

Listing every "capability" of a technology is hard. And classifying by use, such as translation, classification, or text generation, depends on known uses and may miss unknown ones.

So we considered describing a technology, as far as needed, at the following granularity.

- **Mechanism**: what it does and how.
- **Property**: what mathematical or empirical regularities are observed in it or derived from it.
- **Effect**: what state changes can be caused by using that property.
- **Conditions**: inputs and outputs, scope, assumptions, reliability, cost, dependencies, known limits.

For example, instead of describing an LLM only as a "text generator", break it into effects that matter for research, such as generating candidate counterexamples to a hypothesis or generating similar cases from a few examples. But record observed capabilities and inferred capabilities separately.

To decide whether linking two effects means anything, consider three stages: (1) whether they can be connected at all, for example through their inputs and outputs; (2) whether the link causally removes an existing constraint; (3) whether removing it opens up an important possibility. Matching types or formats alone does not make a meaningful link.

The scope of existing technology is not limited to LLM research. But we also do not aim to cover all the world's technology in advance. It is more realistic to search and study principles and technologies from other fields once the search shows which properties or effects are needed.

### 4.2 Backward direction: build new mechanisms from desired properties

Transferring known effects alone sometimes cannot produce an essentially new architecture or method. So the path that works backward to a mechanism that meets the need also matters.

1. Make clear the properties an ideal method should have.
2. Find which structures or assumptions of current methods block them.
3. Separate the constraints that are essential to keep the goal from mere design choices.
4. For the degrees of freedom that can change, consider different operations or configurations.
5. Check why the result meets the need, and what its side effects and failure conditions are.

Examples of design degrees of freedom: representation format, operations, information propagation paths, parameter sharing, training objective, computation order, module split, approximation and precision, resource allocation, the roles of training and inference.

Examples of operations: equivalent transformation, decomposition and recombination, removal, sharing, relaxing constraints, introducing auxiliary variables, changing information paths, abstracting to a different granularity, trading computation for memory. These are candidate operations for search, not a fixed recipe for invention.

### 4.3 The boundary between deterministic and creative processing

The goal is not to make invention itself deterministic. It is **to narrow the places that need creative judgment and make everything else as reproducible as possible**.

| Processing that is easy to proceduralize (once inputs and conditions are fixed) | Processing where creative or semantic judgment remains |
|---|---|
| Running searches, recording sources and versions, checking data formats | Which problems, papers, or properties are essential |
| Listing candidates from stated assumptions, comparison axes, and design variables | What to abstract, what to keep, and what to change |
| Running equation checkers, tests, experiment runners, and numeric comparisons | Which equations or mechanisms are promising, and what to test |
| Applying known duplicate IDs, budgets, state transitions, and confirmed rejection rules | Semantic duplication, non-obvious structural correspondence, judging research value |
| Saving logs, results, versions, and user ratings | Interpreting the causes of failure, forming improvement hypotheses |

Extracting meaning from papers, classifying the properties of technologies, and judging whether two things are substantively the same are not necessarily deterministic. A scientific judgment does not become deterministic just because an LLM wrote it as JSON, the temperature was set to 0, or it was turned into a rule.

---

## 5. Curbing convergence to small research (the central problem)

This is what decides the harness's value. Adding more search paths alone cannot remove ideas that change nothing even if they succeed.

### 5.1 Solutions to avoid

- Just telling the LLM again and again to "come up with high-impact, novel research that will get into a top conference".
- Scoring novelty and impact out of 10 with no evidence.
- An evaluator agent rubber-stamping the sales pitch a generator agent wrote.
- Requiring every candidate up front to promise a big surprise or a large performance gain. That drops simple but promising experimental ideas.
- Setting a uniform performance-gain threshold and treating anything above it as valuable. The size of a meaningful improvement differs by field and by comparison setting.

We also discussed "defining the conditions for impact first". But deciding what achievement would matter is itself a creative judgment, so this may only move the problem one step earlier. So do not assume that this definition can be generated deterministically.

### 5.2 Reject deterministically only where it can be clearly proven

We arrived at a hypothesis: removing clearly worthless candidates is easier to implement than fully defining and selecting good research.

Grounds for rejection, once the needed evidence is in:

- Mathematical equivalence to an existing method is confirmed, and there is no other contribution in computation, implementation, generalization, explanation, or the like.
- The main claim is substantively the same as the results of existing work, with no distinguishable new finding or condition.
- Under a fair comparison, it is worse than existing methods on every relevant evaluation axis, with no other scientific contribution.
- A premise the claim needs is confirmed false, and no revision keeps the claim alive.

In practice, judgments like "no other contribution" or "substantively the same" still involve semantic evaluation. So collecting evidence and checking its validity is a separate step that comes before applying a rejection rule. Do not confuse lack of evidence with rejection.

Consider states that can handle uncertainty, such as `reject / hold (insufficient evidence) / continue`. Do not make a final duplicate judgment from similarity, search hits, or LLM ratings alone. Do not casually drop unknown candidates. Record the next investigation or experiment they need.

### 5.3 Separate the value if it succeeds from the chance it succeeds

Do not reduce an idea's value early to one score that mixes probability of success, experiment cost, value if it succeeds, and novelty.

The value if it succeeds has at least these different aspects.

- **Possibility and practical value**: what becomes possible that was not possible before. Which constraint it removes, and whose behavior changes.
- **Intellectual value**: how current understanding gets updated. This includes explanation, generalization, theoretical guarantees, and so on.
- **Surprise**: how hard the result is to predict from current knowledge. Is there evidence behind that prediction?

These are not AND conditions. Do not require all of them. An overwhelmingly useful technology has value even with little surprise, and a discovery can be intellectually important even with little practical use.

I want to avoid picking only small improvements with a high chance of success. But I also do not want to search low-probability ideas without limit. Treat feasibility before ARR as a separate constraint, and leave room to prioritize cheap experiments that test the core of an idea.

### 5.4 Candidate checkpoints for creative evaluation

Instead of scores, have the model produce concrete claims, comparison targets, evidence, and remaining uncertainty. The following are candidate questions. They will not necessarily be forced mechanically on every path.

1. **Counterfactual of full success**: Suppose the proposal succeeds in its best form. What is different from today? Would people still have a reason to keep using existing methods?
2. **Strongest alternative**: Could existing methods also achieve the proposed result? If existing methods are tuned well, does a gap remain?
3. **Mechanism behind the difference**: Which design change, property, equation, or causal mechanism produces the new result? Can it be told apart from a mere combination or a change of explanation?
4. **Grounds for surprise**: What do existing theory, experiments, and common sense predict? What is the basis for calling the result unexpected? Can the prediction be recorded before the experiment?
5. **Generality and reach**: Under what conditions does it hold, and does it extend to other tasks? If it holds only under narrow conditions, is there a reason it still matters?
6. **Decisive test**: What is the cheapest, clearest evidence that separates success from failure? What result would make us withdraw the claim?

For inductive search that looks for unexpected effects, separate the evaluation at idea generation from the evaluation of value after the experiment. Early on, consider a trial's information value, cost, and search range. Once results are in, check whether the effect reproduces on independent data or under independent conditions.

These principles matter, but no effective filter or evaluation method has been proven yet. Building a complete research validation mechanism from the start is not a goal. Apply the checks to real ideas and improve them while watching for false rejections, worthless candidates getting through, and overtrust in LLM ratings.

---

## 6. Why build on pstack, and design policy

pstack is chosen because it designs the agent workflow, verification, decision records, and retrospectives fairly explicitly. I want to use and improve that structure for research.

Public information checked on 2026-12-10 shows that pstack has an official adapter for Claude Code. Several community ports also exist. This document does not settle which version to adopt or which version the user has installed. Check the local implementation.

Candidate existing features came up: poteto-mode, which controls the overall workflow; arena, which compares several options; interrogate, which does critical review; verification skills; and decision records and retrospectives. But skill names, how they are invoked, the tools they depend on, and the properties they actually guarantee may differ by version. Confirm them from the actual code. Do not assume features or guarantees that do not exist.

### 6.1 What to investigate in the existing pstack

- The plugin manifest, how skills are discovered and triggered, hooks, agents, and workflow control.
- What counts as "verified". Does it just ask the LLM to verify, or are there mechanical gates and saved verification results?
- How comparing several options and critical review work. Can models or contexts be kept separate?
- Where decisions, failures, verification evidence, and retrospectives are saved, and how the next session uses them.
- Whether existing skills can be reused, whether to extend them with a separate lab plugin, or whether a managed fork is needed. Compare the parts that change, keeping up with upstream updates, license, tests, and operating cost.

Existing verification that ensures code is correct is not the same as verification that ensures a research claim's validity, novelty, and value. Reuse the former as much as possible, and add only the processing specific to the latter. There is no need to apply every existing workflow to research blindly.

The earlier discussion also raised the idea of "extending pstack without modifying its core directly". That is a proposal, not a decision. What the user wants is a lab research plugin built on pstack. Look at the implementation and choose the simpler, more maintainable approach.

---

## 7. Two improvement loops (direction agreed, details open)

### 7.1 Research loop: move the target research forward

```text
Known important research problem / human idea / intermediate experiment results
  -> check literature, constraints, comparison targets
  -> generate or develop candidates with the needed search paths
  -> check claim, evidence, value, existing alternatives, uncertainty
  -> human feedback / choose the next investigation or minimal experiment
  -> record experiments, results, failures, evidence
  -> on to the next hypothesis, search path, or idea improvement
```

Ideas brought by humans must be able to enter this flow too. The LLM does not always need to come up with ideas from scratch. Nor should it simply affirm the human's judgment. It should move the idea forward through critique, alternatives, and experiments.

How far experiments can be automated depends on the environment, budget, and safety. Do not require the whole process to run autonomously from day one.

### 7.2 Harness improvement loop: improve the system that moves research forward

```text
Generated candidates, intermediate judgments, verification results, human ratings
  -> record what kind of failure happened
  -> form a hypothesis about which processing, search path, input, instruction, or evaluation caused it
  -> propose and implement the smallest harness change
  -> compare before and after (with shared conditions and independent evaluation examples where possible)
  -> adopt / hold / roll back
  -> feed into the next real research loop
```

When a human rejects a candidate, record a reason, as short as possible. For example: "no difference from existing methods", "small value even if it works", "good question but shallow method", "wrong premise", "does not fit the budget", "not enough to judge right now". Do not limit reasons to fixed labels. Allow free text.

The key is to keep fixing a failed idea apart from fixing the harness that caused the failure.

Principles for improvement:

- Record the settings, code, prompts, models, and so on before a change, so changes can be tracked and restored.
- Do not overfit to human rejections and lose search diversity. Do not turn one rejection reason into a permanent rule right away.
- The generator must not change the evaluation conditions on its own to rate itself higher. If the evaluation conditions really need to change, treat that as a separate, explicit change.
- Compare before and after with the same tasks, budget, and model settings where possible. Also check on tasks and ideas that were not used for the improvement.
- Do not measure improvement only by the amount of good-looking text, the LLM's self-scores, or plain completion rate.
- Keep the examples used for improvement apart from the examples used for checking. Do not claim an improvement is proven from a few human ratings.

Permissions for automatic changes, the size of the evaluation set, and how to decide adoption are undecided. For the minimal setup, I recommend at least that a human can review each improvement proposal and its diff, and that a failed change can be rolled back.

---

## 8. Proposed minimal setup (to be pruned in Grill Me)

The day-one goal is not to finish the harness. It is **to actually process one research problem or idea, record the human's rating, and connect it to the next research step or improvement**.

Candidate minimal features:

1. A lab pstack extension or derived plugin can be launched, reusing existing mechanisms as much as possible.
2. It accepts both existing research problems and research ideas brought by humans.
3. It investigates literature, existing alternatives, and key constraints, and chooses the search paths needed. Starting with only a few paths is fine.
4. It can briefly present a candidate's substantive contribution, value if it succeeds, minimal test, and remaining uncertainty.
5. A human can give accept, hold, revise, and reasons, and none of it gets lost.
6. It records next research actions and harness improvement proposals separately. Small changes can be applied, compared, and restored.

Do not bring in experiment runners, literature databases, graph DBs, distributed agents, custom schedulers, fully automatic peer review, and the like unless they are confirmed necessary on day one. It is fine to start with simple tools like Markdown, JSONL, existing skills, and Git. This too is a proposal to avoid over-engineering, not a decision on the implementation method.

### 8.1 Candidate initial record fields

This does not require a new DB or a strict schema. Keep only the information needed at first.

| Target | Minimal information to keep |
|---|---|
| Research problem | Goal, evidence that it is known to matter, representative existing methods and their limits, budget and assumptions |
| Idea | Origin (human, LLM, experiment, etc.), search path, claim, mechanism, difference from existing work, what changes if it succeeds, next test, unconfirmed points |
| Evidence and judgment | Source or experiment result, conditions, verdict, reason, unconfirmed points, human feedback |
| Harness change | Target failure, versions before and after, change hypothesis, diff, comparison examples, result, adopted or not |

Do not mix up known research facts, model inferences, predictions, experimental results, and unconfirmed claims. Do not fabricate sources or run results.

### 8.2 How to check the initial prototype

At first, consider comparing plain LLM generation with harness-mediated generation on one real research problem, or comparing several search paths. Check whether the same flow also works for an idea a human brought.

Observe whether the candidates differ in substance, how small proposals were handled, whether important claims are backed, and whether the human's comments were reflected in the next action. If paths differ only in name and converge to the same proposal, revisit their inputs and search operations.

The few cases gained here are material for improving the design. They do not prove that the whole harness is superior or that the work can be accepted at a top conference.

---

## 9. Design questions to settle in Grill Me

This is not a questionnaire. It is a list of open questions for checking design dependencies. Claude should first resolve what the code investigation can answer, then ask for the needed decisions one question at a time. Priorities may be adjusted to fit the actual code and the goal of starting research today.

### P0: Decide to get it running today

- **pstack base**: What is the actual version, and which mechanisms can be reused? Among an extension plugin, a fork, a thin wrapper, and so on, which is the smallest form that is easy for the lab to maintain?
- **Day-one done condition**: Starting from a research problem, which state must one pass reach to count as success? Running an experiment, or is presenting a minimal experiment plan enough?
- **Entry point**: Should the harness also choose the known important problem, or start from the human's problems and ideas? How should it get the literature and comparison targets it needs?
- **Minimal search setup**: Which path to implement first? Through which inputs, outputs, and operations should the paths differ? Is branching inside one skill enough?
- **Checkpoints**: Where in the actual code to split deterministic processing from creative judgment? How to handle insufficient evidence, duplicates, and unknown value? Where does the human step in?
- **Improvement entry point**: Where to save the human's free text and rejection reasons, and how to connect them to the next research step or harness change? Which changes can be made without human review?
- **Budget and stop conditions**: What are today's compute, API, and experiment budgets, the existing environment, and the conditions for stopping the search? How are costly or slow steps approved?

### P1: Can be decided through real use

- Independence of search paths, sharing intermediate information, synthesis, resource allocation and switching. Updating the allocation based on success and failure.
- Concrete instructions and checkpoints in creative prompts. Which instruction change to try for which failure.
- Granularity for representing papers and technologies, search scope, comparison baselines, semantic duplicate detection against existing work.
- Details of research-specific verification, experiment runners, reproducibility, confounds, independent confirmation data, review mechanisms.
- Fixed conditions for measuring harness improvement, held-out examples, independent evaluation sets, the burden of human evaluation, concrete operation of adoption and rollback.
- Explanatory research, search for unknown needs, adding larger autonomous experiments and writing.

"Not deciding now" is also a valid decision. But if an open question would break current safety or correctness, handle it first.

---

## 10. Research operation after implementation, and cautions

- Put real research progress ahead of harness usability or design polish. Keep in mind the pilot experiments, main experiments, and literature survey that can be done before the deadline.
- The human must understand the research and be able to verify the final claims, citations, and experiment conditions. Do not treat LLM-generated results or interpretations as fact.
- Handle unpublished research data, manuscripts, credentials, and compute resources according to lab rules. Check permissions and budget before sending data to external services or incurring large compute costs.
- Check the venue's latest policies on LLM use, author responsibility, research ethics, peer review, and reproducibility. The harness does not guarantee acceptance.
- How the existing pstack enforces verification, and how far research-specific rules can be enforced, remain unverified until the actual behavior is checked.

## 11. References

Links checked as public information on 2026-12-10. Claude Code should re-check which local version to adopt and how it actually behaves.

- Official guide by the pstack author (includes the official Claude Code adapter): https://poteto.fyi/en/pstack/
- Official pstack source: https://github.com/cursor/plugins/tree/main/pstack
- Examples of community ports (not a recommendation to adopt them): https://github.com/PickleBoxer/pstack, https://github.com/bemoat/pstack
- Matt Pocock's skills, including Grill Me: https://github.com/mattpocock/skills/
- Official ACL 2027 Call for Papers (ARR submission deadline 2027-01-04 AoE): https://2027.aclweb.org/calls/main/
- ARR schedule: https://github.com/acl-org/aclrollingreview/blob/main/dates.md

### What Claude does first

Using this document as design background, first investigate the repository and the pstack implementation, and identify the differences and open questions that affect today's minimal setup. Then start Grill Me and decide the minimal setup based on my answers. Once we agree, move on to implementation and testing, feed in today's real research idea, and start the cycle of research and harness improvement.
