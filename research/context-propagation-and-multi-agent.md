# Context propagation & multi-agent coordination for a recursive goal tree

Research date: 2026-08-30. Companion to `prior-art.md` (same directory) — that file surveys
*systems*; this one answers the two mechanism questions.

## Research-access caveat (affects every confidence label below)

This session's egress proxy allowed **only** `github.com`, `raw.githubusercontent.com`,
`code.claude.com`, `docs.claude.com`, `api.github.com`. `anthropic.com`, `arxiv.org`,
`openai.com`, `openreview.net`, `huggingface.co`, `trychroma.com`, `medium.com`,
`learn.microsoft.com`, `kernel.org` etc. were all blocked (403 at CONNECT).

So the labels mean:

- **VERIFIED** — I fetched the primary source directly and read the text. In practice this is
  Claude Code's own docs and GitHub issues/files.
- **REPORTED** — the claim comes from a search-engine summary of the source, not the source
  itself. This includes Anthropic's engineering blog and every arXiv paper. Treat numbers as
  approximately right and re-check any you plan to build on.
- **UNKNOWN** — I looked and found nothing.

Anywhere the distinction matters I say so explicitly. Do not let a REPORTED number carry a
load-bearing design decision without re-reading the source when you have open web access.

---
---

# PART A — CONTEXT PROPAGATION DOWN A DEEP TREE

## A.1 Techniques table

| Technique | What it does | Evidence it works | Cost |
|---|---|---|---|
| **Lazy path-scoped loading** (ancestor eager / descendant on-read) | Filesystem depth *is* the context selector. Claude Code loads every `CLAUDE.md` from FS root down to cwd at launch; subdirectory ones load only when Claude reads a file in that subdir | **VERIFIED** — shipped and documented behaviour, Claude Code memory docs | Zero engineering. Cost is that ancestors load *whole*, so fat ancestors are pure tax |
| **Progressive disclosure via catalog+body** (Skills model) | Keep name+description of every unit permanently in context; load the body only on use | **VERIFIED** — Skills work exactly this way; description+`when_to_use` truncated at **1,536 chars** in the listing; body loads on invoke | Listing cost ≈ 1.5 KB × N units. Body cost only when used |
| **Just-in-time retrieval over eager injection** | Hold lightweight identifiers (paths, IDs, queries); fetch at execution time | **REPORTED** — Anthropic's stated context-engineering principle | Extra tool-call round trips; agent may fail to fetch |
| **Per-node compiled context pack ("brief")** | Condense upstream into a fixed token budget for the child | **VERIFIED as a failure mode** (BMAD #2767, below). Works only with an omission channel | The most dangerous technique here. Silent, undetectable loss |
| **"Brief in / summary out" subagent contract** | Child gets a written task description, not a transcript; returns a summary, not its working set | **VERIFIED** — Claude Code subagent contract; **REPORTED** — Anthropic research system | Loses everything the child saw. Irreversible unless the child writes artifacts |
| **Sub-agent context isolation** | Fresh window per child; parent context stays clean | **VERIFIED** — documented exactly what does/doesn't load | Child re-derives what the parent already knew → token duplication |
| **Goal re-anchoring** (restate root objective at each hop) | Re-inject the objective independent of accumulated trajectory | **REPORTED** — standard mitigation in goal-drift literature; no controlled ablation found | ~1 line per ancestor. Cheapest thing in the table |
| **Never-compact channel** (`persistent_facts` / `devLoadAlwaysFiles`) | Named contract files bypass the summariser and load verbatim every run | **VERIFIED** — BMAD ships both; it is the accepted fix for #2767 | Verbatim files consume budget at every node forever |
| **Dropped-sources footer** | Compiled brief lists what it excluded and where it lives | **VERIFIED** — proposed and adopted in BMAD #2767 | ~50 tokens. Converts a silent failure into a visible one |
| **Structured IDs + sidecar records** | Requirements get stable IDs; agents resolve IDs, not prose | **VERIFIED as a proposal** — spec-kit #4164, still open | Schema discipline forever; retrofit is painful |
| **Hierarchical/recursive summarisation** | Summaries of summaries up/down a tree | **REPORTED, with a warning** — error amplification and "loss of minority details" compound with depth | Loss is multiplicative in depth. Avoid ≥2 chained summarisation hops |
| **Full context reset from a structured handoff file** | Tear the session down; rebuild from artifacts on disk, not from a summary | **REPORTED** — Anthropic's long-running-agent harness explicitly did this because compaction was insufficient | Requires artifacts to be complete enough to restart from |
| **Compaction** | Summarise near the limit and reinitialise | **VERIFIED** mechanically (survival table below) | Lossy and silent. A fallback, not a design |

---

## A.2 What the primary sources actually say

### A.2.1 Claude Code's memory system is a working context-propagation engine (VERIFIED)

Source: <https://code.claude.com/docs/en/memory> (fetched directly).

This is the single most useful thing I found, because it is shipped, documented, and free.

**Load semantics**
- `CLAUDE.md` and `CLAUDE.local.md` are loaded from cwd **and every directory above it**, at
  launch. All discovered files are **concatenated, not overridden**, ordered filesystem-root
  → cwd, so the nearest file is read *last*.
- Subdirectory `CLAUDE.md` files are **discovered but loaded on demand** — "they are included
  when Claude reads files in those subdirectories."
- `@path` imports: relative to the importing file, **max depth 4 hops**, and **expanded at
  launch** — imports organise, they do **not** save context.
- Size: "target under 200 lines per CLAUDE.md file. Longer files consume more context and
  reduce adherence." A file over **4 MiB** is skipped entirely.
- `.claude/rules/*.md` with `paths:` glob frontmatter load **only when Claude reads a matching
  file**. Budget: one rule's whole `paths` list shares **1,000 expanded patterns and 4 MiB**.
- `claudeMdExcludes` (glob, any settings layer) skips ancestor files — the escape hatch for a
  deep tree where an ancestor is irrelevant.

**Two facts with sharp design consequences**

1. **CLAUDE.md is not the system prompt.** "CLAUDE.md content is delivered as a user message
   after the system prompt, not as part of the system prompt itself. Claude reads it and tries
   to follow it, but there's no guarantee of strict compliance." Anything that *must* happen is
   a hook, not a memory file.
2. **Conflicts across levels are undefined.** "If two rules contradict each other, Claude may
   pick one arbitrarily." Note this **directly contradicts** widely-repeated practitioner
   folklore that "the deeper CLAUDE.md wins" — I found blog posts asserting both "deeper takes
   precedence" and "treat cross-level conflicts as undefined behaviour" in the same search.
   The docs side with *undefined*. Do not design an override hierarchy on top of nesting.
   (VERIFIED for the doc claim; the folklore is REPORTED and, per the docs, wrong.)

**Compaction survival table** (VERIFIED, <https://code.claude.com/docs/en/context-window>) —
this is your real inheritance contract, because a deep run *will* compact:

| Mechanism | After compaction |
|---|---|
| System prompt / output style | unchanged (not in message history) |
| Project-root CLAUDE.md + unscoped rules | **re-injected from disk** |
| Auto memory | re-injected from disk |
| Plan written in plan mode | re-injected from disk |
| Rules with `paths:` frontmatter | reload only when a matching file is read again |
| **Nested CLAUDE.md in subdirectories** | reload only when a file in that subdir is read again |
| Files Claude read/edited | re-reads **up to five**, most-recently-modified first; a file over **5,000 tokens** returns as a path reference **without content** |
| Invoked skill bodies | re-injected, **5,000 tokens/skill, 25,000 total**, oldest dropped first; truncation keeps the *start* of the file |

**Consequence for your tree**: root-level context is durable; **deep node context is not.**
After a compaction, a leaf's inherited nested `CLAUDE.md` is gone until it happens to touch a
file in that directory again. The docs' own advice — "If a rule must persist across compaction,
drop the `paths:` frontmatter or move it to the project-root CLAUDE.md" — is the tell: the
lazy mechanism that makes deep trees affordable is exactly the mechanism that does not survive.

**Auto memory is progressive disclosure, shipped** (VERIFIED): `MEMORY.md` is an index, "first
200 lines or 25KB, whichever comes first," loaded every session; topic files are **not** loaded
at startup and are read on demand. If the index exceeds the limit the write succeeds but
"everything past the limit is dropped on the next load" — and Claude Code returns an error
telling Claude to rewrite the index. That index-plus-detail-files shape is precisely what a
node catalog should look like.

### A.2.2 Skills = the reference implementation of progressive disclosure (VERIFIED)

Source: <https://code.claude.com/docs/en/skills>.

- Descriptions are in context always; **bodies load only on invocation**.
- `description` + `when_to_use` are **truncated at 1,536 characters** in the listing.
- Once invoked, a skill body "enters the conversation as a single message and stays there
  across later turns… Claude Code does **not** re-read the skill file on later turns." Write
  standing instructions, not one-time steps.
- `paths:` frontmatter also exists on skills (auto-load only when working with matching files).

This is the pattern to copy for node briefs: **a permanently-resident one-line catalog, plus
bodies fetched on demand** — not a compiled digest of everything above you.

### A.2.3 Anthropic's stated context-engineering principles (REPORTED)

<https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents> — blocked;
summarised via search. The principles as reported: treat context as a finite **attention
budget**; prefer **just-in-time** loading, keeping "lightweight identifiers like file paths,
stored queries, and web links" and resolving them at execution time; allow **progressive
disclosure** so the agent discovers context incrementally through exploration (file sizes,
naming conventions, timestamps as relevance signals); use **compaction**, **structured
note-taking**, and **multi-agent architectures** to fight context pollution.

<https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents> (REPORTED,
Nov 2025) is the more relevant one for you and I could not read it directly. As reported: an
**initializer agent** builds structured artifacts on first run (feature lists, git repo,
progress files); a coding agent then makes incremental progress session by session. Critically —
**summarisation-as-compaction was not enough for very long jobs**, so the harness does full
context resets, tearing the session down and rebuilding from a **structured handoff file**.

That is a direct endorsement of your design: the *filesystem* is the memory, and the context
window is disposable. Worth re-reading properly when you have access.

---

## A.3 Does an inherited-instruction chain still work at 5–6 levels?

### A.3.1 Direct evidence: **none. UNKNOWN.**

I searched specifically for empirical work on nested `CLAUDE.md`/`AGENTS.md` at depth and found
**no measurement of any kind** — no benchmark, no ablation, no writeup with numbers. What exists
is opinion, and it is contradictory:

- One guide: "Most monorepos work well with 2–3 levels… going deeper than 4 levels usually
  means the rules are too granular." (REPORTED, opinion, no data.)
- Guides disagree with each other and with the docs on conflict precedence (§A.2.1).

Anthropic's own docs give the only hard constraint — `@` imports cap at 4 hops, files >4 MiB
are skipped, target <200 lines — and an explicit *warning* rather than a guarantee about
adherence. **Nobody has measured this. Say so and test it (Experiment 1 & 2, below).**

### A.3.2 Indirect evidence: everything relevant points the same way — degradation is real, gradual, and silent

These are all REPORTED (arXiv/Chroma blocked), but they converge:

- **Lost in the middle** (Liu et al., arXiv 2307.03172): accuracy is a **U-shaped** function of
  position — best at the start and end of context, degrading **>30%** when the needed
  information sits in the middle. Replicated across six model families.
  *Consequence for you*: in a root→cwd concatenation, the **middle levels of a 6-deep chain sit
  exactly in the U's trough.* Level 3 of 6 is the most likely to be ignored, not level 6.
- **Context rot** (Chroma, 18 frontier models incl. GPT-4.1, Claude 4, Gemini 2.5, Qwen3):
  every model degrades at every input-length increment tested, **non-uniformly**; a 200K-window
  model can show significant degradation at **50K**. Distractors, needle-question similarity and
  haystack structure all change the curve.
- **IFScale** (arXiv 2507.11538, "How Many Instructions Can LLMs Follow at Once?"): 500
  keyword-inclusion instructions, ~20 models. Best frontier models reach only **68% accuracy at
  500 instructions**. Three degradation patterns (threshold / linear / exponential); exponential
  decayers floor at **7–15%**. Crucially: a measured **bias toward earlier instructions**.
  A 2026 follow-up claim (REPORTED, weaker sourcing) says reliable capacity has moved from
  ~200–300 simultaneous constraints into the low thousands.
  *Consequence*: instruction count, not just token count, is the budget. Six levels × 20 rules
  = 120 simultaneous constraints — inside the safe zone on 2026 models, but only if you keep
  each level small.
- **Multi-turn degradation** (Laban et al., arXiv 2505.06120, 15 models, 6 task families):
  when a single instruction is sharded across turns, performance drops **~39%** vs single-turn;
  decomposed as **−15% aptitude but +112% unreliability**. "Once LLMs take a wrong turn… they
  get lost and don't recover."
  *Consequence — and this is the important one*: **a deep tree traversed conversationally is a
  multi-turn conversation.** Handing a leaf its context by dribbling it down through six
  interactive hops is the exact failure geometry Laban measured. A single well-formed written
  brief is the single-turn condition. This is the strongest argument in the whole report for
  **compile-then-hand-off over converse-your-way-down**.

### A.3.3 The honest synthesis

Depth is not the variable that hurts. **Accumulated tokens, accumulated instruction count, and
number of conversational hops** are the variables that hurt, and depth correlates with all
three. A 6-level chain of 200-line files (~1.2 KB × 6 ≈ 8 KB, maybe 120 rules) is very probably
fine on 2026 frontier models. A 6-level chain where each level dumps its full brief is not.

**Nobody has published the measurement. It is a one-hour experiment (Experiments 1–2).**

---

## A.4 Goal drift over long horizons

**Evidence** (all REPORTED):

- *Technical Report: Evaluating Goal Drift in Language Model Agents* (arXiv 2505.02709). Finding
  as summarised: frontier models "can maintain strong goal adherence over long context lengths,
  but **all** evaluated agents exhibit goal drift upon encountering **competing objectives** or
  after **extended periods of instrumental goal pursuit**." Claude 3.5 Sonnet held adherence to
  ~**100,000 tokens**; GPT-4o mini drifted at **all** tested sequence lengths.
  *Two triggers, not one*: competing objectives, and long stretches of means-focused work. Your
  tree manufactures both — every branch is a competing objective, and every leaf is instrumental.
- The same paper is the source of the prior-art finding that agents given decomposition freedom
  **under-split** (too few sub-tasks).
- *Push Your Agent / PushBench* (arXiv 2605.23574) measures "quantitative goal persistence" —
  whether an agent keeps working until an external verifier confirms enough distinct valid items
  — and measures repeated work, duplicate submissions, **false completion**, and progress drift
  directly. False completion is your real risk at leaf level.
- Practitioner synthesis (zylos.ai, REPORTED): the named gaps are "goal re-anchoring at context
  boundaries" and "**explicit goal injection when spawning subagents**", plus the claim that "if
  planning and execution share the same context window and inference pass, goals become
  diluted."

**Standard mitigations, and how much they're actually backed:**

| Mitigation | Backing |
|---|---|
| Restate the objective at each hop / re-anchor at context boundaries | REPORTED as standard; **no controlled ablation found**. Costs one line. Do it anyway |
| Verify against the **parent's** acceptance criteria, not the child's own restatement | REPORTED (MAST's "task verification" category is one of three top-level failure classes) |
| **External** verifier rather than self-assessment | REPORTED, strong — see §B.3; this is the difference between Reflexion working and Self-Refine not |
| Separate planning context from execution context | REPORTED, mechanism-plausible, not measured |
| Cap instrumental runs (max turns / max spend per node) | VERIFIED as available tooling (`--max-turns`, `--max-budget-usd`) |

**Note the sharp asymmetry:** re-anchoring is universally recommended and never measured;
external verification is measured and works. Spend your effort on the verifier.

---

## A.5 Named failure modes

### A.5.1 BMAD #2767 — compiled context silently drops reference-only requirements (VERIFIED)

<https://github.com/bmad-code-org/BMAD-METHOD/issues/2767> — fetched directly. This is the
canonical bug for your design and worth reading in full.

`compile-epic-context` condenses story files into a consolidated epic context document. Stories
carried "Special requirements" blocks pointing at design contracts (`design.md`,
`experience.md`) with an explicit note *"do not restate tokens here."* **Three individually
sensible compilation rules combined to delete them:**

1. "Describe by purpose, not by source" → removes the file pointer itself
2. "No full copies. Never quote source documents" → prevents inlining the content
3. Token budget **800–1500 tokens** → a 25 KB design contract could never fit anyway

Result: the compiled context contained **zero mentions of those files and no design tokens**.
The implementing agent produced misplaced elements, improvised styling and redrawn icons. The
output *looked complete*. The defect was "only discovered through manual comparison with the
design specification."

**The two adopted fixes** (both cheap, both generalisable):
- **Dropped-sources footer**: a closure note listing every referenced source excluded from
  compilation — literally "Sources referenced by the epic but not inlined: design.md,
  experience.md."
- **`persistent_facts` never-compact channel**: contract files declared in config reach every
  implementation run "regardless of compiler decisions." The team's working fix was a
  `_bmad/custom/bmad-dev-auto.toml` override loading both design files as persistent facts.

BMAD has a second instance of the same primitive: **`devLoadAlwaysFiles`**, files the Dev agent
loads at activation in addition to core config (REPORTED). Two independent never-compact
channels in one framework is a strong signal that you need one.

### A.5.2 Comparable failures elsewhere

- **spec-kit #4164 — "Stop grep-based spec alignment, structured IDs + context packs"**
  (VERIFIED, open). Prose-based cross-artifact discovery fails the moment a requirement is
  **reworded**: when "charge on Pay" becomes "show a confirm modal," grep misses the link and
  you get silent duplicate/contradictory live requirements. `/speckit.analyze` "only catches
  issues already in context." The proposal is a five-phase fix — YAML **sidecar** files with
  machine-readable records (`id, status, story, files, coverage`); a **complete live inventory**
  per command instead of grepping; **context packs** = "focused JSON payloads containing one
  task, its referenced requirements, matching plan bullets, and research notes" instead of
  dumping whole files; an optional local embedding index for paraphrase matching; and
  **classify-on-write** so a new requirement is resolved against the live set before insertion.
  <https://github.com/github/spec-kit/issues/4164>
- **BMAD #1638** — upstream decisions are not captured into stories, so implementing agents
  re-litigate settled choices (REPORTED via prior-art; consistent with everything above).
- **spec-kit #4065** — unstable positional IDs make the tree unrefactorable (REPORTED).
- **BMAD #1588** — `create-story` never loads `project-context.md` (VERIFIED as an open bug
  title). Same class: the compiler *silently* fails to pick up a context source.
- **Recursive summarisation, generally** (REPORTED): hierarchical pipelines are "vulnerable to
  error amplification and hallucination unless intermediate summaries are grounded in input
  context"; deep abstraction produces "generic outputs and **loss of minority details**." The
  named mitigations are exactly BMAD's: keep access to the input, force **citation alignment**
  for traceability.

**The unifying lesson**: every summarisation hop between root and leaf deletes the *unusual,
specific, reference-only* item preferentially — because that is what a "describe by purpose,
don't quote" rule is designed to delete. The fix is never better summarisation. The fix is
(a) make omission visible, and (b) provide a channel the summariser cannot touch.

---

## A.6 CONCRETE recommended node-brief template

### A.6.0 The design rule that matters most

**Do not put briefs in `CLAUDE.md`.** Ancestor `CLAUDE.md` files load *eagerly and whole*. If
each node's brief lives in its `CLAUDE.md`, launching an agent at depth 6 loads six full briefs
— five of which are about work that is not this task. That is the opposite of progressive
disclosure and it puts the relevant one in the U-shaped trough.

Split the two things `CLAUDE.md` is being asked to do:

| Plane | File | Loading | Content |
|---|---|---|---|
| **Rules** (inherited, durable) | `CLAUDE.md` (+ `AGENTS.md` symlink/import) | eager up the chain — free inheritance | house rules for this subtree. **≤ 40 lines**, ideally ≤ 2 KB |
| **Catalog** (navigation) | one line inside that `CLAUDE.md` per child | eager | `ID · title · one-sentence purpose · path` |
| **Brief** (task content) | `brief.md` in the node dir | **read on demand** | the template below |
| **Contracts** (never-compact) | `contracts/` + explicit list in the brief | verbatim, always | the acceptance criteria and any spec the leaf must not improvise |
| **Wiki** (how-to) | shared, OKF-style | on demand | reusable procedure knowledge |

Budget: keep each level's `CLAUDE.md` at **2–4 KB**. Codex concatenates root→cwd under a
**32 KiB** `project_doc_max_bytes` cap (REPORTED, from prior-art) — at 4 KB/level you get 8
levels before Codex silently truncates. At 200 lines/level you get ~2.

### A.6.1 `brief.md` — recommended field list

Fields marked **[N]** are the never-compact set: they are copied verbatim into any compiled
child context and are never summarised.

```markdown
---
id: N-7Q3F                     # stable, non-positional, allocated in blocks. Survives moves.
parent: N-2B1A
depth: 4
status: active                 # active | blocked | superseded-by:<id> | archived
type: branch                   # branch | leaf
compiled_from: <git sha>       # provenance of the parent state this was derived from
compiled_at: 2026-08-30T14:02Z
compiled_by: claude-opus-5
budget: { usd: 3.00, turns: 40, max_child_depth: 2 }
---

# <Node title>

## 1. Goal chain                                                      [N]
<!-- Goal re-anchoring. ONE line per ancestor, root first. Never summarised, never omitted. -->
- ROOT: Make the most money with the least effort.
- L1 · N-0001 AI-security as the revenue vehicle — chosen because <5 words>
- L2 · N-0A4C Revenue before product — chosen because <5 words>
- L3 · N-2B1A Marketing as the current bottleneck — chosen because <5 words>
- L4 · THIS NODE: <one line>

## 2. Objective                                                       [N]
<!-- ONE imperative sentence. If it needs two, this node needs splitting. -->

## 3. Acceptance criteria (set by the PARENT)                         [N]
<!-- Verifiable. The reviewer checks against THIS, not the child's restatement. -->
- [ ] AC-1 …
- [ ] AC-2 …

## 4. Out of scope — explicitly NOT your job                          [N]
<!-- Anthropic's research system names this as the fix for subagents duplicating work
     and leaving gaps. Name the sibling that owns each excluded thing. -->
- <thing> — owned by N-2B1C
- <thing> — deliberately deferred, see decision D-014

## 5. Inherited constraints                                           [N]
<!-- Hard limits from anywhere above. Short. If it can be violated, it belongs here. -->

## 6. Contracts — read these verbatim before acting                   [N]
<!-- The persistent_facts / devLoadAlwaysFiles channel. Paths, not summaries. -->
- ../contracts/positioning.md — the only approved positioning language
- /wiki/outreach-compliance.md — legal limits on cold contact

## 7. Decisions already made — do NOT relitigate
<!-- BMAD #1638. Each: what was decided, one-line why, link to the ADR. -->
- D-011 Target mid-market, not enterprise — sales cycle. → ../decisions/D-011.md
- D-014 No paid ads until CAC is known → ../decisions/D-014.md

## 8. Open questions / assumptions
<!-- Each assumption gets a falsifier. This is what makes a branch prunable. -->
- A-3 Assumes buyers search for "AI pentest". Falsified if <test> shows <threshold>.

## 9. Source pointers (read on demand — NOT inlined)
<!-- Just-in-time channel. One line of WHY per pointer, so the agent can decide. -->
- ../raw-input.md — the user's original words, verbatim
- ../../research/market-scan.md — sizing numbers, if you need to justify a target

## 10. Dropped sources                                                [N]
<!-- BMAD #2767's fix. MANDATORY. If nothing was dropped, write "none". -->
Referenced upstream but not included here: <file> (<why>), <file> (<why>).

## 11. Output contract
- Produce: <artifact> at <path>
- Return upward: <= 300 words — what changed, which ACs are met, what is blocked
- Commit: one commit, message `<id>: <what>`

## 12. Decomposition check (branches only)
- [ ] Children sum to 100% of this node — nothing missing, nothing extra (WBS 100% rule)
- [ ] Each child has its own verifiable acceptance criteria
- [ ] Rejected alternative decompositions recorded in ../decisions/
```

### A.6.2 Why each field is there (traceability)

| Field | Justification |
|---|---|
| 1 Goal chain | Goal re-anchoring; counters drift-from-instrumental-pursuit (REPORTED) |
| 2 Objective | Anthropic: subagents need "an objective… and clear task boundaries" (REPORTED) |
| 3 Acceptance criteria from parent | MAST's third failure category is *task verification* (REPORTED); gives the reviewer a target |
| 4 Out of scope | Anthropic: without explicit boundaries "agents duplicate work, leave gaps"; the reported fix was explicit "don't research X, that's another subagent's job" (REPORTED) |
| 5 + 6 Contracts, verbatim | BMAD `persistent_facts` / `devLoadAlwaysFiles` (VERIFIED as the #2767 fix) |
| 7 Decisions | BMAD #1638 (REPORTED); MADR supersession (prior-art) |
| 8 Assumptions + falsifier | Impact-mapping/lean-experiment framing (prior-art); makes archiving a branch meaningful |
| 9 Source pointers | Just-in-time retrieval (REPORTED, Anthropic) |
| 10 Dropped sources | BMAD #2767 (VERIFIED) — the highest-value 50 tokens in the file |
| 11 Output contract | "brief in / summary out" (VERIFIED for Claude Code subagents) |
| 12 Decomposition check | WBS 100% rule as the human gate (prior-art) |

### A.6.3 Mapping onto the user's 4 files

| User's file | Recommendation |
|---|---|
| **raw input brief** | Keep **verbatim, immutable**. Spec Kit does exactly this (`**Input**: User description: "$ARGUMENTS"` — VERIFIED in `templates/spec-template.md`). It is the only thing that survives every summarisation bug. Never regenerate it. |
| **formalised brief** | The template above. Regenerating it is a **data-loss event** unless done as an explicit merge (spec-kit #4156, BMAD #2527 — REPORTED). Version it; never blind-overwrite. |
| **agent process definition** | The subagent definition. In Claude Code: `.claude/agents/<name>.md` (fields in §B.1). Keep it about *how*, never *what* — the what belongs to the brief. |
| **wiki** | On-demand only. Reference by path from field 9. Do not inline. OKF format (prior-art). |

### A.6.4 Sizing

- Brief total: **≤ 1,500 tokens**, of which the `[N]` never-compact fields should be ≤ 600.
  (BMAD's compiler budget was 800–1500 tokens and it was the budget pressure that caused #2767 —
  so keep the budget but add the footer and the verbatim channel.)
- Fields 1–6 and 10 always present, even when empty. **An empty "Dropped sources" must say
  "none"** — a missing footer is indistinguishable from a footer nobody wrote.

---
---

# PART B — MULTI-AGENT COMMUNICATION OVER ONE TASK

## B.1 What Claude Code can actually do today (VERIFIED unless noted)

All from <https://code.claude.com/docs/en/sub-agents>, `/hooks`, `/agent-teams`, `/costs`,
`/cli-reference`, fetched directly 2026-08-30.

### B.1.1 Subagents — `.claude/agents/*.md`

**Discovery order** (highest first): managed settings → `--agents` CLI flag → `.claude/agents/`
(project) → `~/.claude/agents/` (user) → plugin `agents/`.

**Frontmatter fields**: `name` (req), `description` (req), `tools`, `disallowedTools`, `model`
(`sonnet|opus|haiku|fable|<id>|inherit`), `permissionMode`, `maxTurns`, `skills` (preload),
`mcpServers`, `hooks`, `memory` (`user|project|local`), `background`, `effort`
(`low|medium|high|xhigh|max`), **`isolation: worktree`**, `color`, `initialPrompt`,
`experimental.cacheTtl` (`5m`/`1h`).

**What a non-fork subagent receives**: its own system prompt (custom, *not* the full Claude
Code prompt) + environment details; the **delegation message** the parent wrote; **the full
CLAUDE.md hierarchy** the parent loaded; a git-status snapshot from parent session start;
**full content of any `skills:` preloaded** (note: preloaded skills are injected *whole* at
startup, unlike the normal listing-then-body behaviour); and a roster of sibling named agents
(v2.1.206+). Explore and Plan agents **skip** CLAUDE.md and git status.

**What it does NOT receive**: conversation history, previously invoked skills, files the parent
already read, the parent's output style, **the parent's auto memory**, the parent's context
window size.

**What it can return**: essentially **one text summary**. "Verbose output stays in the
subagent's context while only the relevant summary returns." There is no structured return
channel — if you need structure, have the child **write a file** and return its path. (For the
top-level session only, `-p --json-schema` gives validated JSON output.)

**Fork** (`fork`): inherits the entire conversation, system prompt, tools, model, permissions.
Its tool calls still stay out of the parent; only the final result returns. Use when a subagent
would need too much background to be useful.

**Hard limits**:
- **Nesting depth: 3 layers** below the main conversation by default;
  `CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH` (1 = no nesting, 2 = one layer). At the limit the
  `Agent` tool is withheld from every subagent except a fork, and a fork's `Agent` call errors.
  **"Only the top-level subagent's summary returns to you."**
- **Concurrency: 20** concurrent subagents default; `CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS`.
- **Description budget: ~15,000 tokens combined** across all custom subagents (startup warning).
- `maxTurns` caps turns and marks output partial.
- Tools removed from *all* subagents: `AskUserQuestion`, `EnterPlanMode`, `EndConversation`,
  `ScheduleWakeup`, `TaskOutput`, `Workflow`, `WaitForMcpServers` (and `Agent` at depth limit).
  **A subagent cannot ask the user a question** — it must return and let the parent ask.
- Subagent output is **scanned**: `<system-reminder>`, `Human:`, `Assistant:` and
  instruction-shaped patterns get escaped/marked (v2.1.210+). Nothing is removed. Relevant if
  your briefs contain such text.
- Background subagents lose most non-core tools; results land in
  `~/.claude/projects/{project}/{sessionId}/subagents/agent-{agentId}.jsonl`.

**Rule restated in the docs and worth heeding**: "The main conversation reads Explore and Plan
results with full CLAUDE.md context, so most rules don't need to reach the subagent itself. If
a rule must… **restate it in the prompt you give Claude when delegating.**" That is the
brief-in contract, in Anthropic's words.

### B.1.2 Agent teams (experimental) — the closest thing to your orchestrator/executor/reviewer

Gated behind `CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1`. Teammates are **separate Claude Code
instances**, each with its own context window, that message each other directly and share a
task list.

- **Shared task list**: three states (pending / in progress / completed) + **dependencies** — a
  pending task with unresolved dependencies cannot be claimed. Lead assigns, or teammates
  **self-claim** the next unassigned unblocked task.
- **"Task claiming uses file locking to prevent race conditions."** ← Anthropic's own
  coordination primitive is a file lock. Note this for §B.4.
- **Storage**: team config `~/.claude/teams/{team}/config.json`; **mailbox per agent**
  `~/.claude/teams/{team}/inboxes/{agent}.json`; task list `~/.claude/tasks/{team}/`. Config is
  removed at session end; the task list persists locally. **There is no project-level
  equivalent** — a `.claude/teams/teams.json` in your repo is treated as an ordinary file.
- **Documented limitations** (verbatim-ish): **no nested teams** — "teammates cannot spawn their
  own teammates. Only the lead can manage the team." One team per session. Lead is fixed and
  cannot be transferred. No session resumption for in-process teammates (`/resume` and `/rewind`
  don't restore them). **"Task status can lag: teammates sometimes fail to mark tasks as
  completed, which blocks dependent tasks."** Permissions set at spawn. Shutdown is slow.
- **Sizing guidance**: "Start with **3-5 teammates**… If you have 15 independent tasks, 3
  teammates is a good starting point. Three focused teammates often outperform five scattered
  ones."
- **File conflicts**: the docs' entire mitigation is *"Two teammates editing the same file leads
  to overwrites. Break the work so each teammate owns a different set of files."* There is no
  merge machinery.
- Not available in `-p`/headless or the Agent SDK — teammates require an interactive session.

**Assessment**: this is real and it is the right shape, but "experimental, no nesting, lead
fixed, one team per session, status lags" means **you cannot build a recursive tree on agent
teams.** Use them for one node at a time.

### B.1.3 Other primitives

- **Hooks** (VERIFIED, 30+ events): `SessionStart`, `Setup`, **`InstructionsLoaded`**,
  `UserPromptSubmit`, `UserPromptExpansion`, `PreToolUse`, `PermissionRequest`, `PostToolUse`,
  `PostToolUseFailure`, `PostToolBatch`, `PermissionDenied`, `SubagentStart`, `SubagentStop`,
  **`TaskCreated`**, **`TaskCompleted`**, `Stop`, `StopFailure`, `TeammateIdle`, `ConfigChange`,
  `CwdChanged`, `DirectoryAdded`, **`FileChanged`**, `WorktreeCreate`, `WorktreeRemove`,
  `PreCompact`, `PostCompact`, `PreModelSwitch`, `PostModelSwitch`, `SessionEnd`, `Elicitation`.
  - Hooks are the **only enforcement layer** — the docs are explicit that CLAUDE.md "is context,
    not enforced configuration. To block an action regardless of what Claude decides, use a
    PreToolUse hook."
  - `TaskCreated` supports **exit code 2 to prevent creation and send feedback** — this is your
    hook for enforcing a decomposition budget.
  - `InstructionsLoaded` gives `file_path`, `memory_type`, `load_reason`
    (`session_start | nested_traversal | path_glob_match | include | compact`), `globs`,
    `trigger_file_path`, `parent_file_path`. **Observability only, cannot block.** This is the
    instrument that makes Experiment 1 possible.
  - `SessionStart` matching source `compact` re-injects context after compaction — the supported
    way to make your never-compact channel actually never-compact.
- **Worktrees**: `isolation: worktree` on a subagent runs it in its own git worktree;
  `EnterWorktree`/`ExitWorktree` tools; `WorktreeCreate`/`WorktreeRemove` hooks. This is the
  only *file-level* isolation that genuinely works — at the cost of deferring conflicts to merge.
- **Background execution**: `background: true` per subagent, `run_in_background` on Bash.
  Background subagents notify in a later turn. **In-process teammates cannot spawn background
  subagents** (a teammate's background work can't outlive the lead's process).
- **Plan mode**: `permissionMode: plan`; the plan written in plan mode is **re-injected from
  disk after compaction** — one of only four things that survives.
- **Output styles**: replace the system prompt for the main session; **not inherited by
  subagents**.
- **Cross-session messaging** (VERIFIED): `ListAgents` + `SendMessage` let independent sessions
  message each other, including across machines. A delivered message "counts toward usage like a
  prompt you type." Messages can be Delivered / Held / Refused; size caps and inbox burst limits
  apply; `@` mentions are **not** resolved into attachments on the receiving side.
- **Budget/turn caps** (VERIFIED, print mode only): `--max-budget-usd` — "Spend from subagents
  counts toward the cap. Once spend reaches the cap, spawning another subagent fails with
  `Budget limit reached`, and Claude Code stops background subagents that are still running"
  (v2.1.217+). Plus `--max-turns`.

### B.1.4 The hard limits, collected

| Limit | Value | Override |
|---|---|---|
| Subagent nesting depth | **3** below main | `CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH` |
| Concurrent subagents | **20** | `CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS` |
| Combined subagent descriptions | **~15,000 tokens** | — |
| Nested agent *teams* | **not possible** | — |
| Teams per session | **1** | — |
| Subagent return | one text blob | write a file instead |
| Subagent → user questions | **impossible** | must return to parent |
| `@` import depth in CLAUDE.md | **4 hops** | — |
| CLAUDE.md file size | skipped over **4 MiB**; target **<200 lines** | — |
| Skill listing text | **1,536 chars** | — |
| Post-compaction skill re-attach | **5,000/skill, 25,000 total** | — |
| Post-compaction file re-read | **5 files**, none over 5,000 tokens | — |
| Auto-memory index | **200 lines / 25 KB** | — |

**The load-bearing consequence for your design**: your tree is arbitrary-depth, but the *agent
spawn tree* is capped at 3. **Tree depth and spawn depth must be decoupled.** Do not map one
node to one nested subagent. Instead: one session works at one node, spawns at most 1–2 levels
of helpers, writes results to the filesystem, and a *new* session picks up the next node. The
filesystem is the recursion; the spawn tree is not.

---

## B.2 Codex / ChatGPT equivalents and cross-tool state (all REPORTED)

I could not reach `openai.com` or `developers.openai.com`. Everything here is secondhand and
should be re-verified.

- **Codex subagents** reached GA around March 2026. Built-in agents: **default, worker
  (implementation/bug fixes), explorer (read/search/understand)**. Custom agents are **TOML**
  files with name, description, instructions, and optional model, reasoning, sandbox, MCP and
  skill settings. Each subagent runs in its own context window.
- **`/goal` mode** (Codex CLI 0.128.0, ~Apr 30 2026): a persistent agentic loop that runs until
  it completes, **hits a configured token budget**, or hits a blocker. Goals persist across
  sessions via app-server APIs — surviving crashes and reboots. Published budget tiers
  (REPORTED, from an unofficial Codex knowledge base): small goal ~20 files → **50k–150k
  tokens**; medium ~50 files → **150k–500k**; large 100+ files → **500k–2M+**. Multi-agent goal
  delegation and goal-chaining are described as **groundwork, not yet shipped**.
- **`AGENTS.md`** (REPORTED, from prior-art): starts at the **git root**, walks **down** to cwd,
  concatenating — deeper files appear later. Per level: `AGENTS.override.md`, then `AGENTS.md`,
  then fallbacks. **Hard cap `project_doc_max_bytes` = 32 KiB**, and it stops adding files at
  the limit.
- Codex added a **one-liner to import Claude Code configuration** (REPORTED); Claude Code
  likewise has `/import` (VERIFIED, v2.1.213+) which appends `AGENTS.md` into the matching
  `CLAUDE.md` and carries over MCP servers, commands, subagents and skills.
- Cost note (REPORTED): GPT-5.4-mini subagents ≈ **30%** the cost of a GPT-5.4 call.

**Can a Claude subagent and a Codex run share state through the filesystem?**
Yes — but only through *files*, and with three conventions:

1. **One instruction file, two entry points** (VERIFIED for the Claude side): write the real
   content in `AGENTS.md` at each node; add a `CLAUDE.md` whose first line is `@AGENTS.md`.
   Claude Code explicitly documents this, plus the symlink alternative (`ln -s AGENTS.md
   CLAUDE.md`) and warns that **symlinks on Windows need Administrator or Developer Mode** — use
   the import form. On an SMB share, prefer the import form regardless (§B.4).
2. **Budget for the tighter of the two loaders.** Codex caps the concatenated chain at 32 KiB
   and truncates silently; Claude Code has no comparable chain cap but eagerly loads all
   ancestors. **2–4 KB per node** keeps both honest. Note the semantics still differ — Claude
   Code also lazily loads *descendants*, Codex does not — so the two tools will not see the same
   context at the same node. Do not rely on parity.
3. **Neither tool has a shared runtime.** There is no cross-tool lock, no shared task list, no
   message bus. The only durable shared state is files + git. Every handoff must be a file the
   other tool can find by convention, not by being told at runtime.

**UNKNOWN**: I found no published evaluation of a Claude-subagent ↔ Codex-run handoff over a
shared tree. No benchmarks, no war stories with numbers. If you build it you are the first data
point.

---

## B.3 Orchestrator / executor / critic — the evidence

### B.3.1 For

- **Anthropic's research system** (REPORTED): orchestrator-worker; lead agent plans, spawns
  **3–5 subagents in parallel**, synthesises, then runs a **separate citation pass** as its own
  agent. Beat single-agent Claude Opus 4 by **90.2%** on their internal research eval (Opus lead
  + Sonnet subagents). On BrowseComp, three factors explained **95% of variance**, of which
  **token usage alone was ~80%**; tool calls and model choice were the rest — "upgrading to
  Sonnet 4 beat doubling the token budget on Sonnet 3.7."
  Their embedded **scaling rules**: simple fact-finding → 1 agent, 3–10 tool calls; direct
  comparison → 2–4 subagents, 10–15 calls each; complex research → 10+ subagents.
- **CriticGPT** (OpenAI, REPORTED): a critic model on code containing naturally-occurring LLM
  errors — critiques **preferred over human critiques in 63%** of cases, catching more bugs than
  paid human contractors, with fewer nitpicks and fewer hallucinated issues than the ChatGPT
  baseline. **The important qualifier**: "when people use CriticGPT, the AI augments their
  skills, resulting in more comprehensive critiques than when people work alone, **and fewer
  hallucinated bugs than when the model works alone.**" Human+critic > critic alone.
- **Reflexion-style loops with an external signal** (REPORTED): work when there is a real
  verifier (tests, a compiler, a checker). Effectiveness "is limited by the accuracy and
  consistency of the critic."
- **AgentRoom** (arXiv 2608.23740, REPORTED — the most directly relevant recent result):
  concurrent coding agents given a coordination room with **file-level claim semantics, an
  append-only broadcast log, and per-agent status**, exposed as MCP tools, over a CRDT
  workspace. At matched compute across five frontier coding CLIs: the **give-up failure mode
  collapses (pooled odds ratio 13.7, 95% CI [3.9, 48])**, and it beats naive parallel-merge by
  **+0.213** on LLM-judge quality. **The ablation is the finding**: "stripping out the MCP layer
  shows the **coordination tools carry most of that gain, not the CRDT substrate.**"
  → *Cheap explicit coordination beat sophisticated merge machinery.* Build the claim log, skip
  the CRDT.

### B.3.2 Against

- **Intrinsic self-correction degrades performance** (Huang et al., ICLR 2024, arXiv 2310.01798,
  REPORTED). Asking a model to review and revise its own answer with **no external signal**
  consistently *reduces* accuracy on reasoning benchmarks. The headline methodological finding:
  earlier positive results used **oracle labels to decide when to stop correcting**, so the
  model only ever corrected already-wrong answers. **If your reviewer is the same model with the
  same context and no ground truth, expect it to make things worse.**
- **LLM-as-judge is systematically unreliable** (REPORTED, multiple 2024–2026 papers):
  position bias, verbosity bias, **self-preference bias** (GPT-4's ranges reported at −38% to
  +90% on ArenaHard); **comparative verdicts flip ~35% of the time** on a slightly tweaked
  prompt; a response scored 8/10 can lose a pairwise comparison to one scored 7 (circular
  preferences). Validation by exact-match agreement "systematically overstates discriminative
  ability" — **kappa deflation of 33–41 percentage points** on MT-Bench. And the honest coda:
  standard defenses (ensembling, order reversal, inter-judge agreement) "address variance within
  the judge population but **not the systematic biases shared across it**."
  → A rubber-stamping critic is the *expected* outcome, not the pathological one.
- **MAST — Why Do Multi-Agent LLM Systems Fail?** (arXiv 2503.13657, NeurIPS 2025, REPORTED).
  Taxonomy from 150 expertly-annotated traces (κ=0.88), dataset 1600+ traces across 7 MAS
  frameworks: **14 failure modes in 3 categories — specification issues, inter-agent
  misalignment, and task verification.** Interventions (better prompts, adding verification)
  gave **+15.6% on ChatDev** but "simple fixes are still insufficient… task completion rates
  still remain low." The paper's thesis is that failures are **not** mostly model limitations —
  they are design, coordination and verification choices. **Adding a critic is one of the
  interventions that only partly worked.**
- **Cognition, "Don't Build Multi-Agents"** (Walden Yan, REPORTED): two principles — (1) share
  as much context as possible across decisions, including **full agent traces, not just
  individual messages**; (2) **actions carry implicit decisions**, so splitting decision-making
  produces conflicting outputs. The canonical example: a Flappy Bird clone where one subagent
  builds a Super Mario background while another builds a bird in a different art style. Their
  current, sharper position: **"multi-agent systems work best today when writes stay
  single-threaded and the additional agents contribute intelligence rather than actions."**
- **Anthropic's own boundary** (REPORTED): "domains that require all agents to share the same
  context or involve many dependencies between agents are not a good fit for multi-agent systems
  today" — which is why **coding** is their stated weak case.
- **Cost multiplier** — see §B.5.

### B.3.3 The synthesis, and what it means for your three roles

The evidence is not "critics good" or "critics bad." It splits cleanly on **one variable: does
the critic have an independent signal?**

| Critic design | Expected result |
|---|---|
| Same model, same context, "review your work" | **Degrades output** (Huang et al.) |
| Separate agent, fresh context, but judging on taste/quality | Unreliable; self-preference and 35% verdict instability |
| Separate agent, fresh context, **checking against written acceptance criteria it did not author** | This is the design that survives the evidence |
| Critic + human | Best measured configuration (CriticGPT) |
| Critic with a real executable verifier (tests, schema, a script) | Best of the automated options |

**Therefore, for your tree:**

- **Orchestrator**: decomposes, writes the child briefs, never writes deliverables. Its output
  is briefs and acceptance criteria.
- **Executor**: fresh context per node, gets the brief, writes files, commits, returns ≤300 words.
- **Reviewer**: **fresh context, given the parent's acceptance criteria (field 3) and the
  executor's output, and NOT given the executor's reasoning trace.** Its job is a checklist
  verdict per AC — `met / not met / cannot tell` — plus the "dropped sources" cross-check.
  **Do not ask it "is this good?"** Ask it "does this satisfy AC-1, AC-2, AC-3?"
- Follow Cognition on writes: **one writer per node.** The reviewer contributes intelligence
  (a verdict + findings), never actions (edits). If the reviewer could edit, you have re-created
  the conflicting-decisions failure.
- **Cap the loop at one review round**, then escalate to a human. There is no evidence that a
  second automated round helps and the doom-loop/cost risk is real. (No published measurement of
  optimal round count found — **UNKNOWN**.)
- Prefer a **deterministic checker** wherever the AC allows one. A script that greps for the
  required references is worth more than a model that opines, and it is free.

---

## B.4 File-based coordination on a shared tree — and SMB

### B.4.1 What works (mechanics)

- **One file, one writer.** This is the only mechanism with unanimous support: Anthropic's team
  docs ("break the work so each teammate owns a different set of files"), Cognition
  ("writes single-threaded"), and the fact that the docs offer **no** merge machinery.
- **Append-only logs** rather than mutable state files. Both AgentRoom and the file-coordination
  practitioner writeups converge on an **append-only broadcast log** plus per-agent status. An
  append never conflicts with another append the way a read-modify-write does.
- **State in the namespace, not in file bodies.** The convention that keeps recurring:
  `TASK_001_IN_PROGRESS_AGENT_A.json` → `TASK_001_COMPLETED.json`. Any agent can `ls` and see
  the state. This is the same idea as OpenSpec's `active/` vs `archive/` directories from
  prior-art, and it has the huge advantage that **claiming is a create/rename, not an edit.**
- **Claim + release + query, explicitly** (AgentRoom's ablation, REPORTED): the coordination
  *protocol* delivered the gain; the clever merge substrate did not. Build `claim(file)`,
  `release(file)`, `broadcast(note)`, `who-holds-what`. Skip CRDTs.
- **A single committer.** One designated process/agent performs git operations; everyone else
  only touches working files. This removes the entire class of concurrent-index bugs.
- **Anthropic's own choice**: agent-team task claiming "uses file locking to prevent race
  conditions" (VERIFIED). Even they reach for a lock — and they run it on a *local* filesystem.

### B.4.2 Why single-JSON-file stores fail (VERIFIED as a structural argument)

`task-master`'s `tasks.json` is the named example (prior-art). The failure is mechanical, not
about quality:
- Every mutation is a **read-modify-write of the whole file** → last-writer-wins; a concurrent
  update is silently lost.
- Every mutation touches every line's context → **git merge conflicts on essentially every
  parallel edit**, and the conflicts are unresolvable by hand at scale.
- It defeats per-node history: you cannot `git log` one task.
- It caps hierarchy: task-master is **hard-limited to two levels** (tasks → subtasks, no
  deeper), which is disqualifying on its own for an arbitrary-depth tree.

**One node = one directory = several small files** inverts all four properties.

### B.4.3 SMB caveats — this is where the design is most at risk

The user's premise is "directory structure is PRIMARY, on a Samba/SMB share, git is a versioning
copy." Concretely, here is what breaks. (Protocol/kernel claims are **REPORTED** — kernel.org
and learn.microsoft.com were both blocked; the Samba HOWTO items are widely reproduced and
consistent across sources.)

| Mechanism | On SMB/CIFS | Consequence for you |
|---|---|---|
| `open(O_CREAT\|O_EXCL)` as a lock | **Racy.** "Holding the directory lock is sufficient for providing O_EXCL for local filesystems, but it is **not** sufficient for remote filesystems." There is a known VFS race on network filesystems | **Your claim-file lock can double-acquire.** The classic `O_EXCL` mutex is not a mutex here |
| `rename()` / `unlink()` of an **open** file | Returns **EBUSY** — a documented CIFS protocol limitation. SMB2 also requires the handle to carry the DELETE access bit or `SetInfo` fails with `STATUS_ACCESS_DENIED` | **Write-temp-then-rename — the standard atomic-write idiom — can fail outright.** Do not assume atomic replace |
| Opportunistic locks (oplocks) | On slow/unreliable networks "oplock breaks can become lost, exposing files to likely data corruption when local UNIX or NFS users access files cached by Windows clients." Samba's own guidance: turn oplocks **off** when the same files are accessed from both UNIX and SMB clients | Mixed-client access (an agent on Linux + a user on Windows) is a **corruption** risk, not just a locking one. Set `oplocks = no`/`kernel oplocks` appropriately |
| Case sensitivity | SMB is typically **case-insensitive**, case-preserving | `Brief.md` and `brief.md` collide. Two agents "creating" different files silently create one. **Enforce lowercase-only, ASCII node names.** |
| Symlinks | Depend on CIFS Unix extensions / `vfs_widelinks`; unreliable across clients; **Windows needs Administrator or Developer Mode to create them at all** | **Never use `ln -s AGENTS.md CLAUDE.md` on the share.** Use the `@AGENTS.md` import line (VERIFIED as the documented alternative) |
| `flock`/`fcntl` byte-range locks | Semantics vary by server, client and mount options; cross-protocol locking is a known trouble area | Do not build correctness on advisory locks over the share |
| `mmap`, timestamps, latency | mmap over CIFS is fragile; clock skew between clients is normal | Never use mtime comparison as a correctness signal between agents |

**Is a git repo on an SMB share advisable? No.** (REPORTED, but the mechanism is clear and the
practitioner reports are consistent.) Git's index protocol is `.git/index.lock` created
exclusively then **renamed over** `.git/index` — which is precisely the two operations that are
racy (`O_EXCL`) and can fail (`rename` of an open file → EBUSY) on SMB. Reported symptoms are
exactly this: rename failures updating `index.lock`, and stale locks left behind, on Samba
shares. Add latency-amplified `.git` object churn and you get slow *and* fragile.

**Recommended layout instead** — keep the user's premise, move git off the wire:

```
//share/goaltree/          <- SMB. PRIMARY store. Node dirs, briefs, contracts, logs.
                              No .git here.
/local/goaltree-git/       <- local disk on ONE designated machine ("the committer")
                              a clone whose working tree mirrors the share
/local/goaltree.git        <- or a bare repo the committer pushes to
```

Three workable variants, in order of preference:

1. **Single committer, local clone, scheduled sync.** One machine rsyncs the share → local
   working tree, commits, pushes. Every agent reads/writes only the share. Git never touches
   SMB. Simple, robust, and it gives you the "single committer" property from §B.4.1 for free.
2. **`git --separate-git-dir`**: working tree on the share, `.git` on local disk. Removes the
   index-lock-over-SMB problem but leaves the working tree's atomicity problems, and only one
   machine can drive it. Use only if you need `git status` against the live tree.
3. **Bare repo on the share, clones local.** The share holds only a bare repo (push/fetch
   target); each agent works in a local clone. This is the most git-correct option but it
   **abandons the "directory structure is the primary store, browsable by anyone" premise** —
   which is the whole point of the design. Probably not what you want.

**Also set, on any repo that touches the share:**
`core.ignorecase=true`, `core.symlinks=false`, `core.fileMode=false`, `core.fscache=true`,
`core.autocrlf` chosen deliberately, and `.gitattributes` pinning `* text eol=lf`.

**SMB-safe coordination protocol** (the design that follows from the table):

- Claims are **directories**, created with `mkdir`. `mkdir` is a single round-trip create that
  fails if the name exists, with no separate open handle — it is the closest thing to an atomic
  test-and-set available here. **Still treat it as advisory, not a guarantee.**
  `node/.claims/<agent>-<epoch>/` with a `meta.json` inside.
- **Never edit a file another agent may edit.** Per-agent append-only logs:
  `node/log/<agent>.ndjson`, one JSON object per line, `O_APPEND`. Readers concatenate and sort.
  No shared mutable file anywhere in the design.
- **State lives in directory membership**: `nodes/N-7Q3F/` moved between `active/`, `blocked/`,
  `done/`, `archive/`. `ls` is the query.
- **Add a reconciliation pass.** Because claims are advisory, run a sweeper that detects two
  live claims on one node and stale claims (age > T) and escalates. Assume the race *will*
  happen; make it visible and recoverable rather than trying to prevent it.
- **Lowercase ASCII names only.** No two paths differing only in case, anywhere in the tree.

---

## B.5 Cost

### B.5.1 Where the ~15× comes from (REPORTED)

Anthropic's stated figure: multi-agent systems consume **~15× more tokens than a standard chat
interaction** (and ~4× a single-agent run, per the commonly-quoted breakdown). The mechanism:

1. **N parallel context windows.** Each subagent re-loads system prompt + the whole CLAUDE.md
   chain + preloaded skills + its brief before doing any work. On BrowseComp, **token usage
   alone explained ~80% of performance variance** — the multiplier *is* the mechanism by which
   multi-agent works, not an overhead on top of it.
2. **No context reuse.** Every subagent re-derives what the parent already knew (a subagent gets
   none of the parent's read files or history).
3. **Orchestrator re-reads.** The lead pays again to read every summary and synthesise.
4. **Extra passes.** Anthropic runs a *separate citation agent* after synthesis.
5. **Compounding on recursion.** A subagent that spawns subagents multiplies again; oversized
   tool results multiply again.

Claude Code's own measured figure for a lighter configuration (VERIFIED,
<https://code.claude.com/docs/en/costs>): **"Agent teams use approximately 7x more tokens than
standard sessions when teammates run in plan mode."** Useful as a floor — 7× when the teammates
are only *planning*.

### B.5.2 When it pays off

- **Yes**: breadth-first work with independent, parallelisable subtasks and a high value per
  answer. Anthropic's own framing.
- **No**: "domains that require all agents to share the same context or involve many
  dependencies between agents" — which is why they name **coding** as the weak case (REPORTED).
- For your tree: **decomposition and research nodes are the good case** (independent branches,
  breadth-first). **Execution nodes that touch the same artifacts are the bad case.** Budget
  aggressively at the top of the tree, run single-agent at the leaves.

### B.5.3 Budgeting a recursive spawn tree

**Published schemes found — only two, both partial:**

1. **`--max-budget-usd`** (VERIFIED, Claude Code, print mode): a hard dollar cap where
   **subagent spend counts toward the parent's cap**; at the cap, spawning fails with
   `Budget limit reached` and running background subagents are stopped. This is the only
   mechanism I found that actually enforces a budget **across a spawn tree** rather than per
   call. Pair with `--max-turns`.
2. **Codex `/goal` token budgets** (REPORTED): a persistent loop that stops on completion,
   **budget exhaustion**, or a blocker, with published per-size tiers (50k–150k / 150k–500k /
   500k–2M+ tokens by scope). Multi-agent goal delegation is described as not yet shipped.

**No published scheme for budgeting a *recursive* spawn tree was found — UNKNOWN.** Anthropic's
15× is measured for a *flat* orchestrator with 3–5 subagents. Nobody has published recursive
numbers.

**A concrete scheme to use in the absence of one** (my construction, not sourced — treat as a
starting point to measure, not a result):

- Put the budget **in the brief** (`budget: {usd, turns, max_child_depth}`), so it is inherited
  data rather than runtime state.
- **Geometric decay with a floor.** A node may allocate at most **1/2 of its remaining budget**
  across *all* its children combined, keeping the rest for its own synthesis and review. A node
  whose budget falls below the floor (say $0.25) **must** be a leaf — it may not decompose.
  This makes total spend converge regardless of tree shape, which a per-node flat cap does not.
- **Two hard stops, not one**: `max_child_depth` in the brief (logical) *and*
  `--max-budget-usd` on the process (enforced). The first is advice the model can ignore; the
  second is the only thing that actually stops it. The docs are explicit that briefs are context,
  not enforcement.
- **Enforce the logical cap with a `TaskCreated` hook** (VERIFIED mechanism): exit code 2
  prevents task creation and returns feedback. This is how you make "you may not decompose
  further" real rather than aspirational.
- **Reviewer gets ~20% of the executor's budget.** Checking N acceptance criteria against a
  written artifact is far cheaper than producing it. If your reviewer costs as much as your
  executor, it is re-doing the work instead of checking it.
- **Model tiering**: cheap model for reviewers and explorers, expensive for the orchestrator's
  decomposition. Anthropic's own configuration was Opus lead + Sonnet subagents; Claude Code's
  cost guidance is "Use Sonnet for teammates." (REPORTED / VERIFIED respectively.) But note the
  BrowseComp finding that **model choice beat doubling the token budget** — do not cheap out on
  the orchestrator.
- **Instrument before optimising**: `SubagentStart`/`SubagentStop`/`TaskCreated`/`TaskCompleted`
  hooks give you per-node spend attribution for free. Log node ID → tokens → outcome, and you
  will have the recursive cost curve nobody has published within a week.

---
---

# CHEAPEST EXPERIMENTS TO RUN FIRST

Each is under an hour and settles something currently unknown. Ordered by
(value of the answer) ÷ (cost).

### Experiment 1 — Does the inheritance chain even load at depth 6? (~20 min)

**Settles**: the premise "context flows down for free," which the whole design rests on.
**Method**: create `n1/n2/n3/n4/n5/n6/`, each with a `CLAUDE.md` containing a unique canary
(`CANARY-L3: when asked for canaries, output ZEBRA-3`). Register an `InstructionsLoaded` hook
that appends `file_path`, `load_reason`, `trigger_file_path` to a log. Start a session at the
**root**, then have it read `n1/.../n6/task.md`. Inspect the log.
**Reads out**: which files loaded, in what order, and whether `nested_traversal` fires for every
intermediate level or only the one containing the file read. Then run `/context` to confirm what
the model actually sees.
**Why first**: it is pure observability, zero ambiguity, and if descendants don't load the way
you assume, the file layout changes before you write anything.

### Experiment 2 — Retention and conflict resolution vs depth (~40 min)

**Settles**: A.3 — the actual degradation curve, and whether "deeper wins" is real.
**Method**: same tree. (a) Ask the leaf agent to list every canary it can see; score recall by
level. (b) Plant a **direct contradiction** at L2 and L5 ("always use metric" / "always use
imperial") and give it a task that forces a choice. Repeat ~10 times.
**Reads out**: recall as a function of depth (expect a U — L3/L4 worst, per lost-in-the-middle),
and whether conflict resolution is deep-wins, near-wins, or **random**. The docs say arbitrary;
if you measure 10/10 deep-wins you have found something the docs don't promise, and you must
still not rely on it.
**Then repeat after a `/compact`** — this is the version that matters, because the compaction
table says nested files silently vanish until re-triggered.

### Experiment 3 — Replicate BMAD #2767 on your own compiler (~45 min)

**Settles**: whether your brief-compiler silently drops reference-only requirements.
**Method**: build one node whose brief must inherit 10 upstream items, of which **3 are
reference-only** ("see `contracts/positioning.md`, do not restate"). Compile a child brief under
a 1,200-token budget with a naive prompt ("describe by purpose, don't quote, stay in budget").
Diff the reference list mechanically.
**Reads out**: the drop count. Then re-run with (a) the mandatory "Dropped sources" footer and
(b) the `[N]` verbatim-contracts field, and confirm the count goes to zero.
**Why**: this is the one failure with a documented real-world instance, and it is invisible
without a deliberate diff. Do it before you trust any compiled brief.

### Experiment 4 — SMB claim-race and atomicity probe (~30 min)

**Settles**: whether file-based claiming is usable on *your specific* share, and whether git can
live there.
**Method**: on the actual SMB mount, from two machines simultaneously:
(a) 1,000 rounds of `mkdir claim-$i` vs `open(O_CREAT|O_EXCL)` — count double-acquisitions for
each; (b) write-temp-then-`rename()` over a file another process holds open — count EBUSY;
(c) `touch Brief.md; touch brief.md; ls` — confirm the case collision; (d) `ln -s a b` — see if
it works at all; (e) `git init` in a scratch dir on the share, then 200 rapid
`add`+`commit` cycles from two clients — count `index.lock` failures.
**Reads out**: your real coordination primitive, and hard evidence for the "no git on the share"
recommendation (or against it, if your server is better than the general case).
**Why**: every claim in §B.4.3 is REPORTED and server-dependent. This converts them to VERIFIED
for your environment in half an hour.

### Experiment 5 — Does the reviewer agent earn its cost? (~45 min)

**Settles**: B.3 for your actual task distribution, where the literature is genuinely split.
**Method**: take 20 completed leaf outputs with written acceptance criteria. Run three arms:
(A) no reviewer; (B) reviewer with the executor's full trace, asked "is this good?";
(C) reviewer with a **fresh context**, given only the artifact + the parent's ACs, asked for a
per-AC `met/not met/cannot tell` verdict. Score against your own judgement.
**Reads out**: caught-defect rate, **false-positive rate** (the rubber-stamp / nitpick measure),
and the cost multiple of each arm. If B ≈ A you have reproduced the intrinsic-self-correction
result; if C ≫ B you have confirmed that the independent-signal design is the one that works —
which is what the evidence predicts, and which is cheap to verify before you build it in.

---
---

# CONFIDENCE SUMMARY

**VERIFIED (primary source fetched and read)**
- All Claude Code mechanics: CLAUDE.md load order, eager-ancestor / lazy-descendant, `@` import
  4-hop cap, 200-line target, 4 MiB skip, "conflicts resolved arbitrarily", CLAUDE.md delivered
  as a user message not the system prompt, `claudeMdExcludes`, `.claude/rules` `paths` + 1,000-
  pattern budget. <https://code.claude.com/docs/en/memory>
- Compaction survival table incl. 5-file / 5,000-token re-read and 5,000-per-skill /
  25,000-total skill re-attach. <https://code.claude.com/docs/en/context-window>
- Skills progressive disclosure, 1,536-char listing cap, body persists and is not re-read.
  <https://code.claude.com/docs/en/skills>
- Subagent contract: frontmatter fields, what loads / doesn't, fork semantics, **depth 3**,
  **20 concurrent**, **15,000-token description budget**, removed tools, summary-only return.
  <https://code.claude.com/docs/en/sub-agents>
- Agent teams: experimental flag, **no nested teams**, one team per session, fixed lead, **task
  claiming uses file locking**, mailbox/task paths, "status can lag", 3–5 sizing.
  <https://code.claude.com/docs/en/agent-teams>
- **~7× tokens for agent teams in plan mode**; `--max-budget-usd` semantics incl. subagent spend
  counting toward the cap. <https://code.claude.com/docs/en/costs>,
  <https://code.claude.com/docs/en/cli-reference>
- Hook inventory; `InstructionsLoaded` fields and its observability-only nature; `TaskCreated`
  exit-2 blocking. <https://code.claude.com/docs/en/hooks>
- BMAD #2767: the three colliding rules, the 800–1500 token budget, the dropped-sources footer
  and `persistent_facts` fixes. <https://github.com/bmad-code-org/BMAD-METHOD/issues/2767>
- spec-kit #4164: grep-alignment failure, structured IDs, context-pack definition, open status.
  <https://github.com/github/spec-kit/issues/4164>
- Spec Kit template fields incl. verbatim `**Input**: User description`.
  <https://raw.githubusercontent.com/github/spec-kit/main/templates/spec-template.md>
- `AGENTS.md` interop via `@AGENTS.md` import or symlink; Windows symlink caveat; `/import`.

**REPORTED (search summary only — anthropic.com, arxiv.org, openai.com all egress-blocked)**
- Anthropic 15× multiplier, 90.2% eval delta, 80%-of-variance token finding, 3–5 subagents,
  scaling rules, separate citation agent, "not a good fit" for shared-context domains.
- Anthropic context-engineering principles; long-running-agent harness (initializer agent,
  structured artifacts, **full context resets from a handoff file**).
- Lost in the middle (>30%, U-shape, 6 families); Chroma context rot (18 models, non-uniform);
  IFScale (68% @ 500 instructions, 3 decay patterns, primacy bias); multi-turn (−39%, +112%
  unreliability, 15 models).
- Goal drift (Claude 3.5 Sonnet ~100k tokens; GPT-4o mini drifts at all lengths; two triggers).
- MAST (14 modes / 3 categories, κ=0.88, +15.6% ChatDev but insufficient).
- Huang et al. intrinsic self-correction degrades + the oracle-label critique.
- LLM-judge biases (self-preference ranges, ~35% verdict flips, 33–41pp kappa deflation).
- CriticGPT (63% preferred; human+critic beats critic alone).
- AgentRoom (OR 13.7 on give-up collapse, +0.213 judge quality, **coordination tools not CRDT
  carry the gain**).
- Cognition "Don't Build Multi-Agents" + "writes stay single-threaded, additional agents
  contribute intelligence rather than actions".
- Codex: subagent GA, TOML custom agents, `/goal` token budgets and tiers, `AGENTS.md` root→cwd
  with a 32 KiB cap, GPT-5.4-mini ≈30% cost.
- All SMB/CIFS protocol claims: O_EXCL race on network FS, EBUSY on rename/unlink of open files,
  SMB2 DELETE-bit requirement, oplock corruption guidance, git-on-Samba `index.lock` failures.
- Recursive-summarisation error amplification and minority-detail loss.

**UNKNOWN — no evidence found**
- Any empirical measurement of nested `CLAUDE.md`/`AGENTS.md` instruction adherence at depth.
  None. Not one benchmark, ablation, or numbers-bearing writeup. → Experiments 1 & 2.
- Any published cost model for a **recursive** agent spawn tree. The 15× is flat-topology only.
- Any evaluation of a Claude-subagent ↔ Codex-run handoff over a shared filesystem.
- Optimal number of critic rounds; any measurement of when a review loop starts to hurt.
- Whether goal re-anchoring actually helps — universally recommended, never ablated.
- Anyone running an arbitrary-depth decomposition tree in production (carried over from
  `prior-art.md`; nothing found here changes it).
