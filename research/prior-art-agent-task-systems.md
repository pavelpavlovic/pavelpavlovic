# Prior art for a git-versioned, recursive, Markdown goal tree

Research date: 2026-08-30. Star counts are as reported by the repo pages on that date and are
deliberately given little weight — see "Star counts are not adoption" below.

---

## 1. The summary table

| System | Core idea | Hierarchy model | Format | Verdict |
|---|---|---|---|---|
| **BMAD-METHOD** | Agile ceremony as agent roles (Analyst/PM/Architect/SM/Dev) | Fixed pipeline: brief → PRD → architecture → epics → stories. v6 adds a "Clarify→Plan→Build→Learn" loop but the artifact chain is still fixed-depth | Markdown under `docs/`, `bmad-modules.yaml` | Closest thing to a working decomposition engine; the *only* one with an explicit context-compilation step — and its bug tracker documents exactly how that step fails. Steal the mechanism, not the ceremony. |
| **GitHub Spec Kit** | Spec is the source of truth; code is generated output | Fixed 6-step pipeline per *feature*: constitution → specify → plan → tasks → implement → converge. Explicitly flat: one numbered dir per feature, no nesting | `.specify/`, `specs/NNN-feature/{spec,plan,tasks}.md` | Biggest mindshare, hit v1.0. Recursive decomposition is a *closed-as-documented* feature request, not a capability. Its open issues are a free list of the bugs you are about to write. |
| **OpenSpec** | Separate the durable spec from the in-flight change | Two-plane, not a tree: `specs/` (current truth) vs `changes/` (proposals) vs `archive/` | `openspec/{specs,changes,archive}/`, per-change `proposal.md`/`design.md`/`tasks.md`/`specs/` | **The single best structural idea in the survey** for "options active vs abandoned." Archive-don't-delete, and a proposal is a first-class reviewable object. Depth is still 1. |
| **Agent OS (buildermethods)** | Inject house standards into whatever agent you use | v3 (Jan 2026) **deleted its own spec pipeline** and defers to the agent's plan mode | `agent-os/specs/YYYY-MM-DD-HHMM-slug/`, `config.yml`, profiles | The most honest data point here: the author of a spec framework concluded the framework's spec-writing layer was worse than the model's own planning. Keep standards, drop ceremony. |
| **claude-task-master** | Parse a PRD into a machine-readable task graph | **Exactly two levels.** Tasks contain subtasks; subtasks cannot contain subtasks | `tasks.json` (single JSON blob) + generated per-task files | Wrong data model for you. A single JSON file is a merge-conflict magnet and fights git. Its `expand`/`analyze-complexity` idea is worth stealing; its storage is not. |
| **Backlog.md** | Turn any git repo into a Kanban board of Markdown files | Flat task list with status; `docs/` and `decisions/` as sibling planes. No real parent/child | `backlog/{tasks,drafts,docs,decisions,archive}/`, YAML frontmatter, `backlog.config.yml` | Closest existing *storage layer* to what you want, and it already co-locates tasks + docs + decisions + archive. Fatal caveat: it forbids direct file editing (CLI-only), which breaks "any agent edits the tree." |
| **GSD (get-shit-done)** | Meta-prompting to defeat context rot | Phase pipeline (discuss/plan/execute/verify), fresh context window per task | Slash commands + XML-formatted plans, atomic commits | Not a hierarchy system. It is a *context-hygiene* system. Its one transferable claim — one task, one fresh context, one commit — is the correct leaf-execution contract. |
| **Git worktrees / Conductor** | One agent, one working dir, one branch | No hierarchy; parallelism only | git | The only multi-agent coordination that demonstrably works. Native in Claude Code since v2.1.49 (Feb 2026). Cost is deferred to merge time. |
| **Cline/Roo "Memory Bank"** | Fixed set of context .md files the agent re-reads | Fixed 6-file set, dependency-ordered (brief → context → active → progress) | `projectbrief.md`, `productContext.md`, `systemPatterns.md`, `activeContext.md`, `progress.md` | **Roo deprecated theirs in favour of AGENTS.md.** The layered brief→active split is right; the "maintain a parallel prose copy of state git already knows" part is the documented failure. |
| **OKF (Open Knowledge Format)** | Vendor-neutral Markdown+frontmatter knowledge bundles | Deliberately **no** imposed hierarchy — directory layout is free, links are untyped | Dir of `.md`, only required frontmatter field is `type`; `index.md`, `log.md` reserved | Real, and new (Google Cloud, v0.1 June 2026, spec now v0.2). This is your "wiki of how-to knowledge" plane, already standardised. Adopt it rather than inventing one. |
| **Obsidian TaskNotes** | One task = one note, queryable frontmatter | No parent/subtask field. Grouping via `projects: ["[[Note]]"]` wikilinks | YAML frontmatter, all property names remappable | Confirms "one node = one file" scales. Note it deliberately declined to add a parent/child field and used links instead. |
| **Dendron** | Dot-delimited path-as-filename hierarchy | Arbitrary depth via `a.b.c.md` filenames | Markdown, VSCode | **Maintenance-only, active development ceased.** Do not build on it. Steal the naming idea, not the tool. |
| **MADR / Nygard ADR** | One immutable file per decision, with rejected options recorded | Flat, linked by supersession | Markdown, `status:` + "Considered Options" | The proven answer to "we chose Y, X is dormant." 15 years of practice. Steal wholesale. |
| **A2A protocol** | Agent-to-agent RPC | N/A | JSON-RPC, Agent Cards | Real governance (Linux Foundation, 150+ orgs, Apr 2026) but wrong layer for you. You have one repo and one filesystem; you do not need an inter-agent wire protocol. Skip. |
| **MCP** | Agent-to-tool | N/A | JSON-RPC | Relevant only if you later want a query API over the tree. Not needed for v1 — the filesystem *is* the API. |

---

## 2. Per-area findings

### Area 1 — Spec/workflow frameworks: who actually recurses?

**Answer: essentially nobody.** Every production framework is a fixed-depth pipeline. This is the
most important negative result in the survey.

- **Spec Kit** is `constitution → specify → plan → tasks → implement → converge`, one numbered
  directory per feature, no nesting. Someone asked for exactly your feature — "specs of specs" for
  hierarchical feature breakdown — in issue #3423; it was closed with a *documentation* PR, not an
  implementation. The docs' answer to "large feature" remains "break it into smaller specs" without
  saying how. <https://github.com/github/spec-kit/issues/3423>, <https://github.com/github/spec-kit>
- **BMAD** is `brief → PRD → architecture → epics → stories`. v6 wraps it in a
  Clarify→Plan→Build→Learn loop, but the loop re-runs the pipeline; it does not nest it. Its sizing
  heuristic is a *depth stop*, not a depth rule: keep splitting until a story fits one agent session
  (they target 2–8h of work). <https://docs.bmad-method.org/reference/workflow-map/>
- **claude-task-master** is hard-capped at two levels: tasks contain subtasks, subtasks do not
  contain subtasks. <https://github.com/eyaltoledano/claude-task-master/blob/main/docs/task-structure.md>
- **OpenSpec** is one level, but splits the *plane* rather than the depth: `specs/` = what is true
  now, `changes/` = what is proposed, `archive/` = what was done.
  <https://github.com/Fission-AI/OpenSpec>
- **Agent OS v3** (Jan 2026) removed its own spec-authoring commands and now defers spec writing to
  the coding agent's native plan mode, keeping only standards injection and a `/shape-spec`
  question-asker. <https://buildermethods.com/agent-os/migration>,
  <https://github.com/buildermethods/agent-os/discussions/310>
- **Backlog.md** stores tasks/docs/decisions/archive as Markdown+frontmatter in `backlog/` — the
  right shape — but mandates CLI-only mutation: direct file edits are documented as breaking
  metadata sync and task relationships. That is disqualifying for a "many heterogeneous agents edit
  the tree" design unless you accept the CLI as the only writer.
  <https://github.com/MrLesk/Backlog.md>
- **GSD** is a context-rot mitigation, not a hierarchy: phases with a fresh context window each,
  XML-formatted plans, atomic commits. <https://github.com/gsd-build/get-shit-done>

The only arbitrary-depth decomposition in the literature is academic — HTN planners, ReCAP, STEP
Planner — and the practitioner literature flags the exact hazard: recursive decomposition without
budgeting collapses into millions of micro-tasks, so you must cap depth, step count, and token
spend per node. <https://zeroentropy.dev/concepts/planning-decomposition/>,
<https://arxiv.org/html/2510.23822v1>

**Design consequence:** your recursive-to-arbitrary-depth requirement is genuinely novel among
shipped tools. Nobody has solved it, which means nobody has a schema you can copy — but it also
means the fixed pipelines are not evidence that recursion is wrong, only that it is unbuilt. Budget
for the depth-explosion problem from day one.

### Area 2 — AGENTS.md, and the CLAUDE.md/AGENTS.md asymmetry

Both are real, both nest, and **they resolve in opposite directions.** This matters a lot for you.

**Claude Code (CLAUDE.md)** — <https://code.claude.com/docs/en/memory>:
- Load order broadest→narrowest: managed policy → `~/.claude/CLAUDE.md` → `./CLAUDE.md` or
  `./.claude/CLAUDE.md` → `./CLAUDE.local.md`.
- Ancestors: walks **up** from cwd; every `CLAUDE.md` from filesystem root down to cwd is
  concatenated (not overridden), root-first so the nearest file is read last.
- **Descendants: subdirectory `CLAUDE.md` files are discovered but load lazily — only when Claude
  reads a file in that subdirectory.** This is the single most useful primitive in the whole survey
  for your design (see "Worth stealing" #1).
- `@path/to/file` imports, max depth 4 hops, expanded at launch (so imports do *not* save context).
- Path-scoped rules in `.claude/rules/*.md` with `paths:` glob frontmatter — load only when Claude
  touches matching files.
- Target <200 lines per file; files >4 MiB are skipped entirely.
- Claude Code **does not read AGENTS.md.** Official workaround: a `CLAUDE.md` whose first line is
  `@AGENTS.md`, or a symlink.

**Codex (AGENTS.md)** — <https://www.codegateway.dev/en/blog/agents-md-playbook-2026>,
<https://codex.danielvaughan.com/2026/03/26/agents-md-advanced-patterns/>:
- Starts at the **git root** and walks **down** to cwd, concatenating; deeper files appear later and
  therefore win.
- Per level it checks `AGENTS.override.md`, then `AGENTS.md`, then `project_doc_fallback_filenames`.
- Global layer first from `~/.codex/AGENTS.override.md` or `~/.codex/AGENTS.md`.
- **Hard cap: `project_doc_max_bytes`, 32 KiB by default** — it stops adding files once the combined
  size hits the limit.

**Can one file serve both? Yes, with one caveat.** Write `AGENTS.md` as the real content at every
node; add a one-line `CLAUDE.md` containing `@AGENTS.md` (symlink also works, but not on Windows
without admin/Developer Mode). Both tools then read the same text. The caveat is the *loading
semantics still differ*: Codex eagerly concatenates root→cwd under a 32 KiB budget; Claude Code
eagerly loads ancestors and lazily loads descendants with no comparable hard cap. A deep tree with
a fat AGENTS.md at every level will silently truncate under Codex long before it bothers Claude.
Budget ~2–4 KB per node's AGENTS.md if you want both agents to see the same thing.

Corroborating convergence: Roo Code deprecated its bespoke Memory Bank in favour of AGENTS.md
precisely for cross-tool portability. <https://kilo.ai/articles/roo-to-kilo-migration-guide>

### Area 3 — Markdown-in-git task formats, and the OKF question

**"OKF / Open Knowledge Format" is real — the user remembered correctly.** It is Google Cloud's
Open Knowledge Format, announced v0.1 in June 2026 by the Data Cloud team; the spec is now v0.2 in
the public Knowledge Catalog repo.
<https://github.com/GoogleCloudPlatform/knowledge-catalog/blob/main/okf/SPEC.md>,
<https://cloud.google.com/blog/products/data-analytics/how-the-open-knowledge-format-can-improve-data-sharing>,
<https://okf.md/>

What it actually specifies, and why it is a near-perfect fit for your "wiki" plane:
- A *bundle* is just a directory tree of Markdown files. No enforced organisation scheme.
- A *concept* is one `.md` file. **The only required frontmatter field is `type`** — a free-string
  kind like "Playbook" or "Runbook". Everything else (`title`, `description`, `tags`,
  trust/provenance/lifecycle) is optional.
- `index.md` and `log.md` are reserved filenames (directory listing; update history).
- Links are plain Markdown links, preferably bundle-relative paths starting with `/` so they survive
  moves. Links are **untyped** — relationship meaning lives in prose.
- **No parent/child in frontmatter.** Hierarchy is whatever the directory tree says.
- No schema registry, no central authority, no required tooling. Consumers must tolerate unknown
  `type` values.

Two design lessons from OKF worth internalising: (a) a one-field required schema is enough to make a
directory machine-readable; (b) they deliberately refused to put hierarchy in frontmatter, letting
the filesystem carry it. Both point the same way for you.

**Obsidian TaskNotes** — schema confirmed. One task = one note.
<https://github.com/callumalpass/tasknotes>, <https://tasknotes.dev/settings/task-properties/>
Default frontmatter properties: `title`, `status`, `due`, `scheduled`, `priority`,
`contexts` (array of strings), `projects` (array of **wikilinks**, e.g. `["[[Website Redesign]]"]`),
`timeEstimate`, `timeEntries` (array of `startTime`/`endTime`), `recurrence` (RRULE),
`complete_instances`, plus `recurrence_parent`/`occurrence_date` on materialised occurrences.
Nine customisable statuses. **Every property name is remappable**, and a `userFields` array adds
custom fields that immediately become filterable. Notably: **there is no parent/subtask field** —
hierarchy is expressed by linking to a project note.

Others, briefly:
- **Obsidian Tasks**: inline `- [ ]` checkboxes with emoji-encoded metadata inside a note. Great for
  a node carrying its own task list; useless as a cross-file graph.
- **Dendron**: `project1.designs.md`, `project1.tasks.task1.md` — arbitrary depth encoded in the
  filename. The idea survives; **the project does not** ("currently in maintenance only, active
  development has ceased"). <https://github.com/dendronhq/dendron>
- **Johnny Decimal / PARA**: human navigation schemes. I found **no evidence** anyone has shown they
  help an agent navigate a repo. JD's 10×10 cap is actively hostile to arbitrary-depth recursion.
  Treat as non-prior-art.
- **todo.txt / Taskwarrior**: single-file / SQLite-ish stores with tag-based pseudo-hierarchy
  (`+project`, `project:a.b`). Line-oriented single files conflict badly under parallel agents.
- **git-bug**: stores issues as native git *objects*, not files — distributed, offline-first, still
  maintained (updated June 2026). <https://github.com/git-bug/git-bug> Elegant, but the data is
  invisible to `grep`, to your editor, and to any agent without the tool. That is disqualifying when
  the whole point is that heterogeneous agents read the tree with `cat` and `grep`.
- **Backlog.md**: `backlog/{tasks,drafts,docs,decisions,archive}/`, YAML frontmatter, config in
  `backlog.config.yml` (with `autoCommit`, `definition_of_done` options). The
  drafts/active/archive triad and the tasks+docs+decisions co-location are both directly reusable.

### Area 4 — Recording alternatives, and "dormant but not deleted"

This problem is solved. It has been solved since 2011 and the solution is boring.

**MADR** (<https://adr.github.io/madr/>) is the mature form of Nygard's ADR. Status vocabulary:
`proposed`, `rejected`, `accepted`, `deprecated`, `superseded by <link>`. The full template's
sections are the actually-useful part: **Decision Drivers, Considered Options, per-option Pros and
Cons, Decision Outcome, Consequences, Confirmation.** As of March 2026 there is also a YAML variant
("YADR"). MADR is a *template family, not a standard* — pin the version you adopt.
<https://www.ozimmer.ch/practices/2022/11/22/MADRTemplatePrimer.html>

The four-state minimum in practice is Proposed → Accepted → Deprecated/Superseded, and **Accepted is
treated as immutable**: you supersede a decision with a new file, you do not edit the old one. That
immutability is what makes the collection trustworthy, and it is exactly the property you need for
"which options are active vs abandoned."

How teams actually represent "considered X, chose Y, X dormant":
1. **Considered Options section** in one ADR — cheapest, and the default. Records X as a rejected
   sibling with its pros/cons intact.
2. **Supersession chain** — new ADR, `status: accepted`, `superseded by` link on the old one. Never
   delete. This is how you revive a dormant branch later: the file with the reasoning is still there.
3. **OpenSpec's archive/** — a whole change proposal moves to `archive/` rather than being deleted.
   Directory membership *is* the status. Fewer moving parts than a status field, and it makes the
   active set visible with `ls`.

**Tooling that renders a decision tree from files: essentially none.** Log4brains
(<https://github.com/thomvaill/log4brains>) is the best of a thin field — hot-reload local preview,
templated CLI creation, static site publish — but it renders a *list/timeline* with links, not a
graph. `adr-tools` (Nygard bash scripts) is long unmaintained. The ADR community's own tooling page
confirms the gap: <https://adr.github.io/adr-tooling/>

**Design consequence:** if you want a rendered decision tree, you are building it. The good news is
that it is a trivial build if — and only if — the status and parent links live in frontmatter rather
than prose. This is the one place where you should deviate from OKF's untyped-links stance.

### Area 5 — Decomposition methods that survive an agent doing the decomposing

- **WBS + the 100% rule** ("the sum of work at the child level equals 100% of the parent"). This is
  the strongest idea to steal because it is *checkable*: it converts "did the agent decompose well?"
  into a review question a human can answer in seconds. Note the honest 2026 framing — AI drafts a
  breakdown in seconds, so the value has moved entirely to the judgment: checking the breakdown is
  right and stopping scope creep. That is precisely your "human approves each decomposition."
  <https://www.workbreakdownstructure.com/100-percent-rule-work-breakdown-structure>,
  <https://www.pmi.org/learning/library/practice-standard-work-breakdown-structures-8063>
- **Impact Mapping** (Adzic): Goal → Actors → Impacts → Deliverables = Why/Who/How/What. **It is
  already a four-level tree with typed levels, and every branch is an explicit assumption** — the
  paths *are* the hypotheses, and the map exists to be pruned. That maps onto "options active vs
  abandoned" better than anything from software-spec land, and it works at your top abstraction
  levels where PRD/epic/story is meaningless. <https://www.impactmapping.org/about.html>
- **OKRs**: survives contact poorly. The Key Result's job is to be a *measurable* leaf, and an agent
  will happily invent plausible unmeasurable ones. Useful only as a constraint on *leaf* nodes
  ("a node with no children must have a verifiable done-condition"), not as a decomposition method.
- **Hypothesis/lean experiment trees**: the useful transferable bit is that a branch carries a
  falsifiable claim and an experiment that kills it. That gives an abandoned branch a *reason*
  ("hypothesis disproved by X") rather than a bare status flag.
- **Amazon working-backwards / PRFAQ**: strong at the very top (forces a customer-visible outcome
  before any structure) and useless below it. It is a one-shot artifact, not a recursive method.
  Worth exactly one file at the root of a tree.

Empirical caution from the agent literature: given freedom over how to decompose, **agents
decompose into too few sub-tasks** — they under-split, not over-split. Combine that with the
"recursive decomposition without budgeting collapses into millions of micro-tasks" warning and you
get the real picture: agents produce *shallow, lumpy* trees by default, and only explode when you
tell them to keep going. Your human-approval gate should therefore mostly be pushing for *more*
splitting at the top and *less* at the bottom. <https://arxiv.org/pdf/2505.02709>

### Area 6 — Multi-agent over a shared repo: what works vs demo-ware

**Works:**
- **Git worktrees, one per agent.** Each agent gets its own working directory and index over a
  shared object store. Native Claude Code support shipped v2.1.49 (Feb 2026); JetBrains added
  first-class worktree support in 2026.1 (March 2026). Practitioners report 4–8 concurrent worktrees
  per developer as reliable. The honest cost: **isolation defers conflict to merge time, and those
  conflicts compound** — two agents that made incompatible design choices produce a merge that no
  amount of git skill fixes.
  <https://www.augmentcode.com/guides/git-worktrees-parallel-ai-agent-execution>
- **Orchestrator-worker with isolated subagent context.** Anthropic's research system: a lead agent
  plans, spawns 3–5 subagents in parallel, synthesises, then runs a separate citation pass. Beat
  single-agent Opus 4 by 90.2% on their internal eval — at **~15× the tokens of a normal chat**, with
  ~80% of performance variance explained by token usage. Explicitly *not* recommended for tasks
  requiring shared context between workers, which is why coding was the stated weak case.
  <https://blog.bytebytego.com/p/how-anthropic-built-a-multi-agent>,
  <https://www.zenml.io/llmops-database/building-a-multi-agent-research-system-for-complex-information-tasks>
- **Claude Code's subagent context contract** (<https://code.claude.com/docs/en/sub-agents>). A
  non-fork subagent starts fresh: its own system prompt, the delegation message the parent wrote,
  **every level of CLAUDE.md the parent loaded**, a git-status snapshot, and any preloaded skills.
  It does *not* get conversation history, previously read files, or the parent's auto memory. Verbose
  output stays in the subagent; only the summary returns. A `fork` inherits the full conversation
  instead. **This is a working, shipped answer to your context-propagation question** — the CLAUDE.md
  chain is the inherited context, the delegation message is the task brief.

**Demo-ware or wrong layer:**
- **A2A.** Genuinely governed (Linux Foundation since June 2025; 150+ orgs, 22k stars, five SDKs at
  its April 2026 anniversary) and genuinely in enterprise production — but the fair criticism stands
  that many demos show three agents doing what three function calls would do. For a single-repo,
  single-filesystem system it adds a wire protocol you do not need.
  <https://www.linuxfoundation.org/press/a2a-protocol-surpasses-150-organizations-lands-in-major-cloud-platforms-and-sees-enterprise-production-use-in-first-year>,
  <https://www.glukhov.org/ai-systems/comparisons/a2a-protocol-2026-adoption/>
- **File-based locks/claims.** People keep building them (`tick-md` and similar) and they keep
  breaking the same way: an agent that aborts mid-write leaves inconsistent state, and the moment one
  agent modifies a resource without taking the lock the whole scheme's operating assumption dies
  silently. The mitigations that actually help are unglamorous: write-temp-then-rename, append rather
  than overwrite, and one file per node so two agents rarely need the same file.
  <https://purplehorizons.io/blog/tick-md-multi-agent-coordination-markdown>,
  <https://medium.com/skillstuff/why-multi-agent-systems-fail-at-handoffs-18f9dbf48be8>
- **MCP for shared state.** MCP is agent→tool. For a git repo, the filesystem already is the shared
  state and every agent already has tools for it. Adding an MCP server in v1 buys you a query API and
  a new failure mode.

### Area 7 — Context propagation to deep leaves

Concrete techniques found, ranked by how much evidence there is that they work:

1. **Lazy, path-scoped loading (shipped, strongest).** Claude Code loads ancestor CLAUDE.md at
   launch and subdirectory CLAUDE.md **only when it reads a file in that subdirectory**; `.claude/rules/*.md`
   with `paths:` globs load only on matching reads. Codex concatenates root→cwd. Either way, *depth
   in the filesystem is the context selector*. You get inheritance for free by making nodes
   directories.
2. **Progressive disclosure / just-in-time retrieval.** Keep a short *catalog* permanently in context
   (name + one sentence per node/skill) and let the agent fetch the body on demand. This is exactly
   how Skills work — a `SKILL.md` root with descriptions always in context, bodies loaded on use —
   and it is Anthropic's stated context-engineering principle: retrieve at runtime over preload.
   <https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents>,
   <https://arxiv.org/html/2607.17598v1>
3. **Per-node compiled context ("brief") — powerful and dangerous.** BMAD's `compile-epic-context`
   condenses upstream docs into an 800–1500 token pack for the implementing agent. See the failure
   analysis below; it is the most instructive bug in this entire report.
4. **Goal re-anchoring.** Periodically re-inject the original high-level objective into context,
   independent of the accumulated trajectory. This is the field's standard mitigation for goal drift,
   and it is cheap: one line, re-read from the root node's brief, at each leaf.
   <https://zylos.ai/research/2026-04-03-goal-persistence-drift-long-horizon-ai-agents/>
5. **Fresh context per leaf + summary-only return.** GSD's core claim and Claude Code's subagent
   contract agree: the leaf gets a written brief, not a transcript, and returns a summary, not its
   working set.
6. **Compaction.** Summarise-and-reinitialise near the limit, preserving decisions and open
   questions. Necessary, but it is a *lossy* operation and the loss is silent — which is the theme of
   the next section.

---

## 3. What everyone gets wrong

**1. Compaction silently drops the thing the leaf needed most.** BMAD issue #2767 (Aug 2026) is the
canonical case and worth reading in full. Three individually-sensible compilation rules —
"describe by purpose, not by source", "no full copies", and an 800–1500 token budget — combined to
delete every *reference-only* requirement ("see DESIGN.md for visual tokens") from the compiled epic
context. An agent built UI chrome having never seen the design spec. The output *looked complete*.
The gap was only visible on manual comparison. The proposed fixes are the lesson: **a "dropped
sources" footer listing what was excluded**, and a `persistent_facts` escape hatch that loads
contract files verbatim past the compiler.
<https://github.com/bmad-code-org/BMAD-METHOD/issues/2767>
→ *Any* summarisation step between your root goal and your leaf task will do this to you. The fix is
not better summarisation; it is making the omission visible and providing a never-compact channel.

**2. Cross-artifact consistency is done with grep, and grep does not work.** Spec Kit's open issues
are a confession: #4164 "Stop grep-based spec alignment, structured IDs + context packs"; #4106
`/speckit.analyze` should flag closed vocabularies enumerated differently in different artifacts;
#620 "How to keep specs consistent and up-to-date with spec-kit?" — open since Sept 2025 with 13
comments and no answer. When the same concept is restated in prose in four files, it drifts. Always.
<https://github.com/github/spec-kit/issues/4164>, <https://github.com/github/spec-kit/issues/620>

**3. Unstable IDs make the tree unrefactorable.** Spec Kit #4065 (15 comments) asks for "stable,
block-allocated identifiers (FR/SC/T/CHK) so edits never force a renumber." Sequential numbering
means inserting a node renumbers its siblings, which invalidates every cross-reference and produces
enormous meaningless diffs. This is a schema decision you cannot fix later.
<https://github.com/github/spec-kit/issues/4065>

**4. Regeneration destroys edits.** BMAD #2527: create-epics-and-stories *overwrote* an existing
`epics.md` rather than appending, with no incremental/brownfield mode. Spec Kit #4156 requests
`/speckit.revise` — update the spec without rewriting artifacts. Every generate-from-parent step is
a data-loss event unless it is explicitly a merge.
<https://github.com/bmad-code-org/BMAD-METHOD/issues/2527>, <https://github.com/github/spec-kit/issues/4156>

**5. Decisions and rationale die at the level they were made.** BMAD #1638: "Create Epics and
Stories workflow should capture upstream decisions." The *why* stays in the PRD; the story gets the
*what*; the implementing agent re-litigates or contradicts a settled choice. This is the single
recurring complaint across every pipeline framework.
<https://github.com/bmad-code-org/BMAD-METHOD/issues/1638>

**6. Maintaining a prose mirror of state that git already knows.** The Memory Bank critique:
task state drifts from reality within a day, and the memory then hands that stale snapshot to the
next session *with full confidence*. It is a silent failure — the agent keeps answering, the answers
just get quietly worse. The stated rule is the right one: **anything recoverable from code, git, or
files should not be stored; a direct read is always current.** Roo Code retired its Memory Bank
entirely. <https://dev.to/johnonlee/coding-agent-memory-why-storing-everything-fails-3eho>

**7. Ceremony is mistaken for rigour.** Agent OS v3 deleted its own spec-writing layer after
concluding plan mode did it better. Spec Kit's own 1.0.0 framing emphasises adaptability over
stability because agents make change cheap. BMAD #2538 complains the dev agent injects epic/story
comments as noise into generated code. The artifacts multiply, the thinking does not.

**8. Recursion without a budget explodes; agents without pressure under-split.** Both are true
simultaneously. Uncapped recursive decomposition collapses into micro-tasks; left to themselves,
agents decompose into *too few* sub-tasks. You need a depth/step/token cap **and** a human pushing
for more splitting near the root.

**9. Isolation just moves the conflict to merge time.** Worktrees genuinely prevent file-level
collisions and genuinely do not prevent two agents making incompatible design decisions. Semantic
conflicts compound and surface late.

**10. Multi-agent is 15× the tokens and only pays for high-value work.** Anthropic's own number.
And the multiplier compounds: a subagent that recursively spawns subagents, or a tool returning
oversized results, multiplies a single query by another 10×. In a system whose *premise* is
recursive spawning, this is a first-order design constraint, not a footnote.

---

## 4. Worth stealing

1. **Make every node a directory with its own `AGENTS.md` (+ a one-line `CLAUDE.md` importing it).**
   You then get context inheritance from the tooling for free: Codex concatenates root→cwd, Claude
   Code loads ancestors eagerly and descendants lazily on read. No custom context engine needed.
   *Keep each node's file ~2–4 KB — Codex silently truncates the chain at 32 KiB.*

2. **OpenSpec's plane split: `active/` vs `archive/` as directories, not status fields.**
   "Which options are live" becomes `ls`. Moving a directory is an atomic, reviewable, revertible git
   operation, and the abandoned branch keeps all its files and reasoning for later revival.

3. **MADR's "Considered Options + per-option pros/cons + supersedes/superseded-by" on every
   decomposition.** The decomposition *is* a decision: record the branches you did not take, in the
   node where you did not take them. Immutable-once-accepted; supersede with a new file rather than
   editing. This is your versioned-brief requirement and your active/abandoned requirement solved by
   one 15-year-old convention.

4. **The WBS 100% rule as the human approval question.** Do these children sum to the parent, with
   nothing missing and nothing extra? It turns an unbounded "is this a good plan?" review into a
   bounded, fast, repeatable check — which is the whole point of the human gate.

5. **A "dropped sources" footer on every compiled/summarised context, plus a `persistent_facts`
   never-compact channel.** Straight from BMAD #2767. Any node brief that omits upstream material
   must say what it omitted and where to find it. This converts the single most dangerous silent
   failure into a visible one.

6. **Stable, non-positional IDs allocated in blocks, decoupled from tree position.** A node keeps its
   ID when it moves, and inserting a sibling renumbers nothing. Spec Kit is retrofitting this under
   duress; you can have it for free on day one.

7. **Goal re-anchoring at every leaf.** Each leaf brief opens by restating the root goal and the
   chain of node titles between them — one line each. Cheap, and it is the field's standard
   mitigation for goal drift over long horizons.

8. **One task = one file, projects/parents expressed as links, not nesting fields** (TaskNotes; OKF).
   One-file-per-node also minimises the write contention that kills file-lock schemes, and gives you
   clean per-node git history — which is your versioning requirement, satisfied by git rather than by
   a schema.

9. **Adopt OKF for the how-to wiki plane rather than inventing a format.** One required frontmatter
   field (`type`), free directory layout, `index.md`/`log.md` reserved, relative links from bundle
   root. It is new but vendor-neutral and costs you nothing to conform to.

10. **Fresh context per leaf; brief in, summary out; one node, one commit.** The one claim GSD,
    Claude Code's subagent contract, and Anthropic's research system all independently agree on.

11. **Impact Mapping's typed levels for the abstract tiers.** Above the "project" level, where
    PRD/epic/story is meaningless, Goal → Actor → Impact → Deliverable gives you a *typed*
    decomposition where each branch is an explicit, prunable assumption. It is the only method
    surveyed that natively models "we bet on this branch and it did not pay off."

12. **Store nothing git can tell you.** No `progress.md` mirroring commit state, no status field
    duplicating directory membership. Every derived fact is a future silent lie.

---

## 5. Open questions the research could not settle

1. **Does anyone run an arbitrary-depth decomposition tree in anger?** I found no shipped tool and no
   credible practitioner writeup. Every framework is fixed-depth; the recursive work is academic
   (HTN, ReCAP, STEP) and not on real repos. You may be first, which means no schema to copy and no
   war stories to learn from.

2. **What depth actually helps before it hurts?** The two data points contradict in direction — the
   budgeting literature says cap depth or explode; the goal-drift work says agents under-split. No
   source gives an empirical sweet spot for depth, branching factor, or a stopping rule beyond
   BMAD's "fits one agent session (2–8h)".

3. **Does the AGENTS.md ancestor chain actually degrade gracefully at depth 5–6?** Codex's 32 KiB cap
   is documented; what is *not* documented anywhere is instruction-following quality when 6 levels of
   nested guidance are concatenated. Claude Code's own docs warn that contradictory instructions
   across CLAUDE.md files get resolved arbitrarily. Untested at the depths you want. **Test this
   early — if it fails, the whole "context flows down for free" premise fails with it.**

4. **Backlog.md's CLI-only mutation rule: how hard is it really?** Its docs say direct file editing
   breaks metadata sync and task relationships, but I could not determine which operations actually
   break vs which are merely unsupported. If direct edits are tolerable, Backlog.md is very close to
   a ready-made storage layer; if not, it is unusable for your multi-agent premise.

5. **How stable is OKF?** v0.1 in June 2026, already v0.2 by August. Two months old with one major
   backer. Real spec, real repo — but conforming to something this young is a bet.

6. **Cost.** The 15× multiplier is measured for a *flat* orchestrator with 3–5 subagents. Nobody has
   published what a *recursive* spawn tree costs, and the compounding warning (a subagent spawning
   subagents multiplies by another 10×) suggests the honest answer is "unbounded without a hard
   budget." No source gives a model for budgeting recursion.

7. **Whether a human can actually keep up with approving every decomposition.** Every framework
   surveyed assumes approval gates; none reports what happens when the tree gets wide. The WBS
   literature's own admission — that AI made drafting free and moved all the value to judgment —
   implies the human review is now the bottleneck, and nobody has measured that bottleneck.
