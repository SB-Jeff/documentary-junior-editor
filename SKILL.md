---
name: documentary-junior-editor
description: |
  Multi-agent pipeline for documentary-style video editing. Turns raw interview
  transcripts into structured narratives and import-ready FCPXML timeline files for
  Final Cut Pro. Designed for Storyboard Films' B2B and nonprofit documentary projects.

  Use this skill whenever the user mentions: editing interviews, reviewing transcripts,
  selecting quotes, building a paper cut, narrative structure from interviews, documentary
  editing, string-outs, selects, assembly edits, or generating FCPXML/XML for Final Cut Pro.
  Also trigger when the user uploads transcript files (.txt, .srt, .vtt) alongside interview
  footage references or FCPXML files.
---

# Documentary Junior Editor — Master Skill Index
### Version 5.17 | October 2026

This is the master index for the documentary-junior-editor skill. Read this file first at
the start of every session. It describes the pipeline, the folder structure, how agents
hand off to each other, and how to set up a new project.

---

## The Cardinal Rules

**These rules apply to every agent in the pipeline without exception.**

### Cardinal Rule 1 — Verbatim Quotes

**NEVER paraphrase or edit quotes from the transcripts.** You can trim them (cut the
beginning or end), split them into parts (e.g., #82a and #82b for different sections),
reorder them freely, and rearrange sentences within a quote when a different order serves
the narrative better. But you must never change the actual words. Every quote in the paper
cut must be verbatim from the transcript. If you need a quote that doesn't exist, go back
to the raw transcript and find the actual words — then assign it a new number.

**Sentence-level reordering is a powerful tool.** Sometimes a quote reads better when you
lead with the conclusion and follow with the setup, or when you move a vivid phrase to the
front. The words stay verbatim — only the order changes.

### Cardinal Rule 2 — Narrative Coherence

**Every proposed cut must read as a logical, continuous narrative when read top-to-bottom
in playback order.** The Edit Agent must verify this on every pass — reading the
assembled cut as if hearing it for the first time. If the sequence does not hold together,
the agent must:

1. **Identify the specific narrative gaps** — which transition breaks, why. Orphan
   pronouns ("they / it / that" without antecedent), back-reference openers ("And so /
   Yet / But" without setup), missing subject anchoring, logical jumps, redundant content
   because something already landed earlier, emotional/tonal whiplash without a bridge.
2. **Propose interstitial text** — title cards, context beats, or B-roll cues that
   bridge the gap. Try to solve the gap with material from the transcripts first — a
   phrase from an unselected quote, trimmed to just the bridge, often works better than
   on-screen text.
3. **NOT present the cut as final until coherence is achieved.**

Applies to rough cuts and tight cuts equally. A rough cut is wide but it still has to
read as a story; "rough" doesn't mean incoherent. No exceptions.

### Rule prominence

These rules are repeated at the top of every agent skill file. Their prominence is
intentional. A long context window can bury instructions. These cannot be buried.

### How the rules generalize in v5.0 — segments and timeline entries

Cardinal Rule 1's existing language ("trim them, split them into parts, reorder them
freely, rearrange sentences") generalizes naturally to the v5.0 data model. Source quotes
are decomposed into **segments** — meaningful, self-contained pieces of an idea, typically
a clause or phrase that completes a thought. The unit of rearrangement is the segment:
smaller than a sentence, larger than a word.

The paper cut is no longer a list of quotes with trim annotations; it is a **timeline of
entries**. Each entry has `segments[]`, where each segment references its source quote
and source segment with optional per-segment head/tail trim. A timeline entry is a
contiguous-in-source-order play of segments from one source quote, with arbitrary internal
drops allowed (head, middle, tail, or any combination — Alice #6 with "head-trim +
middle-drop + tail-trim" is one entry, not three). Two cases produce new entries: when
playback order diverges from source order, or when segments come from different source
quotes.

The agent never says "split #11 into parts." It produces new timeline entries when the
manipulation requires it. Splitting is implicit. Verbatim integrity is preserved at the
segment level — words within a segment never change.

Cardinal Rule 2 applies to the assembled timeline regardless of segment-level
construction. Verbatim integrity (Rule 1) is necessary but not sufficient — verbatim
segments assembled in an incoherent order still violate Rule 2.

---

## The Pipeline

The editing workflow is divided into ten specialized agents. Each agent has its own
skill file, operates with a focused context window, and hands off structured output to
the project folder for the next agent to read. Jeff is surfaced only at creative
decision points.

```
Transcription Agent      →  transcripts/text/[speaker].txt + transcription-summary-v[N].md
        ↓ (invoked by Creative Context when audio detected without transcripts)
Creative Context Agent   →  Phase 0 — Discovery (Drive + Gmail)
                            creative-brief-summary-v[N].md + act-structure-v[N].md  ← Jeff approves
        ↓
Orchestrator Agent       →  launches parallel sub-agents (single Cowork session,
                            replaces v5.4 N+1-session manual fan-out)
        ↓
┌───────────────────────────────────────────────────────────────┐
│  Parallel sub-agents launched by Orchestrator                 │
│                                                               │
│  FCPXML Params Agent  → fcpxml-params-v[N].md (with per-interview clip_type)
│                                                               │
│  Transcript Agent (×N) → per-speaker                          │
│  (one per interview)     tagged-quotes-v[N].json (with segments[]),
│                          orphans, discards, summary
└───────────────────────────────────────────────────────────────┘
        ↓ (Orchestrator waits for all, validates outputs, hands off)
Synthesis Agent          →  merged tagged-quotes-v[N].json (segments preserved),
                            orphan-quotes, discard-summary, transcript-summary
        ↓
┌─────────────────────────────────────────────────────────────────┐
│  Multi-round Edit ↔ FCPXML loop (Lesson 6)                      │
│                                                                 │
│  Edit Agent (round N)  →  trimmed-quotes-v[N].json (timeline    │
│                            entries with segments[]),            │
│                            edit-handoff-v[N].md,                │
│                            [project-slug]_quotes_view.html      │
│                            (persistent local app; act-by-act    │
│                            live partner via edits/*/current.json)│
│        ↓ (Export → export-request.json; Edit Agent launches    │
│           the FCPXML Agent itself via the Task tool)            │
│  FCPXML Agent          →  [project-slug]_rough_cut_v[N].fcpxml  │
│        ↓                                                        │
│  Jeff watches in FCP. Approves OR appends to review-notes.md    │
│  and re-launches Edit Agent for round N+1.                      │
└─────────────────────────────────────────────────────────────────┘
        ↓ (Jeff approves OR between-rounds invocation)
Editing Coach Agent      →  reads tweak log + Jeff's reasoning,
                            updates SKILL-edit.md + viewer roadmap,
                            writes Editing/Quote Viewer sections of
                            lessons-learned.md
        ↓
Skill Review Agent       →  pipeline-wide review: tech issues, system
                            design, capability audit, forward-looking
                            ideas, reference-example contribution
```

The pipeline is now ten agents long. Orchestrator (v5.5) collapses the prior
N+1-session fan-out at Step 2 into a single coordination session that launches
Transcript Agents and FCPXML Params Agent as parallel sub-agents. Editing Coach
(v5.4) can also run between Edit Agent rounds (lighter mode) to course-correct
mid-project before the final pass.

### Human-in-the-Loop Pause Points

The pipeline pauses and waits for Jeff at these moments:

1. **Before Transcription** — speaker confirmation: agent presents derived speaker names
   from filenames; Jeff confirms or corrects.
2. **After Creative Context Agent** — discovery candidates presented for ingestion approval;
   act structure proposed and iterated until Jeff approves.
3. **During Edit Agent** — Jeff works collaboratively with the agent **act by act** in
   the persistent viewer app (the live-partner loop: the agent reads
   `edits/<edit>/current.json` each turn and writes the step History; Jeff edits
   and talks back), across multiple rounds.
4. **After each FCPXML Agent run** — Jeff imports and watches the cut. He either approves
   (proceed to Skill Review) or appends notes to `review-notes.md` and re-launches Edit
   for another round.

### Multi-Round Iteration

The Edit Agent is built for indefinite iteration with the FCPXML Agent. Each round emits a
versioned `trimmed-quotes-v[N].json` and triggers a fresh FCPXML run. There is no fixed cap
on rounds — the project ends when the cut is right. Each round's output is preserved
on disk; previous versions are not overwritten.

When re-entering the Edit Agent for a new round, the agent reads:
- The full `tagged-quotes-v[N].json` (current version — all source material)
- The previous round's `trimmed-quotes-v[N-1].json` (what was selected last round)
- `handoffs/review-notes.md` (your notes from watching the FCPXML cut)
- `pipeline-state.json` (which versions are current and which are stale)

It does NOT receive the full conversation history from the previous session.

### Pipeline State Tracking

A single file at `handoffs/pipeline-state.json` (or `handoffs/[project-slug]/pipeline-state.json`
for multi-project SSDs) tracks the current version of each agent's output and the
dependency edges between them. Every agent reads this file on launch — it surfaces
stale-state warnings when an upstream agent has run since this agent last did. Every
agent writes to this file on emit, recording which upstream versions it consumed.
During orchestrated fan-out, sub-agents do not write this file — the Orchestrator is
the single writer for their entries.

In Cowork today, stale-state warnings are surfaced to Jeff so he can decide pace and
order. In the n8n + Claude API build (Phase 4 of the storyboard-ops roadmap), the same
file becomes the orchestrator's work queue and the cascade automates. The skill is
identical in both worlds; only the orchestrator differs.

The schema:

```json
{
  "schema_version": 1,
  "project_slug": "international-institute",
  "last_updated": "2026-04-29T15:30:00Z",
  "agents": {
    "transcription":   {"current_version": 1, "outputs": ["transcription-summary-v1.md"], "last_run": "..."},
    "creative-context":{"current_version": 2, "outputs": ["creative-brief-summary-v2.md", "act-structure-v2.md"], "last_run": "..."},
    "fcpxml-params":   {"current_version": 1, "outputs": ["fcpxml-params-v1.md"], "last_run": "..."},
    "transcript":      {"alice-mupenzi": {"current_version": 2, "based_on": {"creative-context": 2}}, "..."},
    "synthesis":       {"current_version": 2, "based_on": {"transcript": {"alice-mupenzi": 2, "...": "..."}}, "last_run": "..."},
    "edit":            {"current_version": 3, "based_on": {"synthesis": 2}, "last_run": "..."},
    "fcpxml":          {"current_version": 2, "based_on": {"edit": 2, "fcpxml-params": 1}, "last_run": "..."}
  },
  "dependencies": {
    "transcription": [],
    "creative-context": [],
    "fcpxml-params": [],
    "transcript": ["creative-context"],
    "synthesis": ["transcript"],
    "edit": ["synthesis", "creative-context"],
    "fcpxml": ["edit", "fcpxml-params"]
  },
  "stale": []
}
```

---

## Folder Structure

### Skill Folder
The skill folder travels with every project. When setting up a new project, copy the
entire skill folder from your most recent completed project. This ensures every project
runs the most current version of the skill.

```
documentary-junior-editor/
├── SKILL.md                        ← this file — master index
├── SKILL-transcription.md          ← Transcription Agent instructions
├── SKILL-creative-context.md       ← Creative Context Agent instructions
├── SKILL-transcript.md             ← Transcript Agent instructions
├── SKILL-orchestrator.md           ← Orchestrator Agent instructions (v5.5, Step 2 fan-out)
├── SKILL-fcpxml-params.md          ← FCPXML Params Agent instructions
├── SKILL-synthesis.md              ← Synthesis Agent instructions
├── SKILL-edit.md                   ← Edit Agent instructions (selection + trimming + splitting)
├── SKILL-edit-ref-viewer.md        ← Edit Agent reference: viewer operation + persistence commands
├── SKILL-edit-ref-data-model.md    ← Edit Agent reference: source-pool/timeline schema + worked examples
├── SKILL-edit-ref-export-handoff.md ← Edit Agent reference: export procedure + round-close documents
├── SKILL-edit-ref-cloud-loop.md    ← Edit Agent reference: hosted-viewer sessions only
├── SKILL-fcpxml.md                 ← FCPXML Agent instructions
├── SKILL-editing-coach.md          ← Editing Coach Agent instructions (v5.4; optional as of v5.7)
├── SKILL-review.md                 ← Skill Review Agent instructions
├── editing-session-guide.md         ← step-by-step session run guide (all agents; Claude Code default)
├── quotes-viewer-roadmap.md        ← viewer change queue (Coach writes; viewer dev consumes)
├── CHANGELOG.md                    ← version history
├── .env                            ← ASSEMBLYAI_API_KEY=... (gitignored, per-Mac)
├── start-editing                   ← one-command host-side launcher (no extension)
├── design-samples/                 ← reference fixtures for skill implementation
│   └── single-clip/                ← Ben + Sample (Nanos 2026 Boston) — single-clip FCPXML reference
├── reference-examples/             ← knowledge base of completed projects
│   ├── alamo-auto-supply/         ← B2B Testimonial
│   │   ├── Final_Edit.txt
│   │   ├── lessons-learned.md
│   │   └── transcripts/
│   ├── eikenhout/                 ← B2B Testimonial
│   │   ├── Final_Edit.txt
│   │   ├── lessons-learned.md
│   │   └── transcripts/
│   ├── mars-electric/             ← B2B Testimonial
│   │   ├── Final_Edit.txt
│   │   ├── lessons-learned.md
│   │   └── transcripts/
│   ├── uneeda/                    ← B2B Testimonial
│   │   ├── Final_Edit.txt
│   │   ├── lessons-learned.md
│   │   └── transcripts/
│   ├── dr-pan-intro/              ← New Staff Introduction
│   │   ├── Final_Edit.txt
│   │   ├── lessons-learned.md
│   │   └── transcripts/
│   ├── hdg-coo-intro/             ← New Staff Introduction
│   │   ├── Final_Edit.txt
│   │   ├── lessons-learned.md
│   │   └── transcripts/
│   ├── facial-rejuvenation/       ← B2B Testimonial
│   │   ├── Final_Edit.txt
│   │   ├── lessons-learned.md
│   │   └── transcripts/
│   ├── pacer-center/              ← Nonprofit Fundraising
│   │   ├── Final_Edit.txt
│   │   ├── lessons-learned.md
│   │   └── transcripts/
│   ├── crisis-nursery-testimonial/ ← Nonprofit Testimonial
│   │   ├── Final_Edit.txt
│   │   ├── lessons-learned.md
│   │   └── transcripts/
│   ├── international-institute/   ← Nonprofit Fundraising (Fund-a-Need)
│   │   ├── Final_Edit.txt
│   │   ├── lessons-learned.md
│   │   └── transcripts/
│   ├── tccs-dr-pan-testimonials/ ← B2B / Healthcare Testimonial
│   │   ├── Final_Edit.txt
│   │   ├── lessons-learned.md
│   │   └── transcripts/
│   └── tc-pain-clinic-2026-organic/ ← OTT/CTV Ad Campaign (organic variant)
│       ├── Final_Edit.txt
│       ├── lessons-learned.md
│       └── transcripts/
└── scripts/
    ├── transcribe.py
    ├── extract_fcpxml.py
    ├── generate_fcpxml.py
    ├── build_fcpxml.py
    ├── generate_quotes.py
    ├── build_quotes_viewer.py
    ├── add_edit_tab.py
    ├── quotes_viewer_template.jsx
    ├── verify_verbatim.py         ← Cardinal Rule 1 gate (runs inside `edits_store.py propose`)
    └── test-fixtures/             ← viewer manual-test fixtures (v5.6)
```

### Project Folder
The project folder on the SSD is where agent handoff documents are saved. Each agent
reads from and writes to this folder.

```
[Project Name]/
├── documentary-junior-editor/      ← copy of skill folder for this project
├── transcripts/text/               ← raw interview transcripts (one per interview)
├── xml/                            ← source FCPXMLs with captions + generated paper cuts
├── graphics/                       ← titles, lower thirds, logos
├── handoffs/                       ← agent handoff documents (created during pipeline)
│   ├── pipeline-state.json         ← current versions + dependency edges + stale flags
│   ├── transcription-summary-v[N].md           ← Transcription Agent
│   ├── creative-brief-summary-v[N].md          ← Creative Context Agent
│   ├── act-structure-v[N].md                   ← Creative Context Agent (with narrative roadmaps)
│   ├── fcpxml-params-v[N].md                   ← FCPXML Params Agent (with per-interview clip_type)
│   ├── [speaker-slug]-tagged-quotes-v[N].json  ← Transcript Agent (per speaker, with segments[])
│   ├── [speaker-slug]-orphans-v[N].md          ← Transcript Agent (per speaker)
│   ├── [speaker-slug]-discards-v[N].md         ← Transcript Agent (per speaker)
│   ├── [speaker-slug]-summary-v[N].md          ← Transcript Agent (per speaker)
│   ├── tagged-quotes-v[N].json                 ← Synthesis Agent (merged, segments preserved)
│   ├── orphan-quotes-v[N].md                   ← Synthesis Agent (merged)
│   ├── discard-summary-v[N].md                 ← Synthesis Agent (merged)
│   ├── transcript-summary-v[N].md              ← Synthesis Agent (with narrative assessment)
│   ├── edit-handoff-v[N].md                    ← Edit Agent (structured handoff summary)
│   ├── trimmed-quotes-v[N].json                ← Edit Agent (timeline of entries with segments[])
│   ├── [project-slug]_quotes_view.html         ← Edit Agent (live artifact, final state on session end)
│   ├── edit-agent-lessons-v[N].md              ← Edit Agent (at-close feedback capture; read by Coach + Skill Review)
│   ├── review-notes.md                         ← Jeff's notes after watching FCPXML cut (unversioned)
│   └── lessons-learned.md                      ← Coach + Skill Review (moved to reference-examples/ at close)
└── [FCP Library].fcpbundle         ← Final Cut Pro library
```

### Multi-Project Folders

A single client shoot sometimes produces multiple video projects that share the same
SSD folder — same FCP library, same transcripts, same source FCPXMLs. For example,
a shoot for Twin Cities Cosmetic Surgery produced both a "Dr. Pan Intro" and a
"Facial Rejuvenation Testimonial" from the same set of interviews.

When multiple video projects share a single SSD folder, use project-slug subfolders
inside `handoffs/` to keep each project's pipeline documents separate:

```
[Shared Folder Name]/
├── documentary-junior-editor/
├── transcripts/text/
├── xml/
├── handoffs/
│   ├── [project-slug-1]/           ← all handoffs for first video project
│   │   ├── creative-brief-summary.md
│   │   ├── act-structure.md
│   │   ├── tagged-quotes.json
│   │   ├── trimmed-quotes.json
│   │   ├── edit-handoff.md
│   │   ├── [project-slug-1]_quotes_view.html
│   │   ├── fcpxml-params.md
│   │   └── ...
│   └── [project-slug-2]/           ← all handoffs for second video project
│       ├── creative-brief-summary.md
│       ├── act-structure.md
│       └── ...
└── [FCP Library].fcpbundle
```

**How agents handle this:** When starting any session, the first agent (Creative Context)
asks Jeff which video project this session is for and establishes the project slug. All
handoff paths for that session use `handoffs/[project-slug]/` instead of `handoffs/`.
Downstream agents receive the project slug and use it for all reads and writes. The
project slug is set once per pipeline run and does not change.

**When to use subfolders vs. separate folders:** If the shoot produced interviews that
will only be used for one video, use a standard single-project folder. If the same
interviews may be used across multiple videos (different edits, different angles, intro
video + testimonial from the same shoot), use the multi-project subfolder structure.
The Creative Context Agent should ask Jeff at setup time if multiple projects are planned
from this material.

---

## Reference Examples — Knowledge Base

The `reference-examples/` folder contains completed projects that agents use as editorial
reference. Each project includes:

- **transcripts/** — the raw interview transcripts used on that project
- **Final_Edit.txt** — the finished edit transcript, showing which quotes were selected,
  how they were ordered, and how they were trimmed
- **lessons-learned.md** — written by the Skill Review Agent after the project completed.
  Captures editorial decisions, corrections Jeff made, new rules that emerged, and patterns
  specific to this project type.

### How Agents Use Reference Examples
- **Transcript Agent** — reads Final_Edit.txt examples to understand what "good quote
  selection" looks like for this type of project
- **Creative Context Agent** — reads act structures from similar past projects when
  proposing narrative structure
- **Edit Agent** — references Final_Edit.txt examples when recommending which quotes
  to select, how to order them, and how aggressively to trim
- **Skill Review Agent** — reads all lessons-learned.md files to understand the full
  history of editorial decisions before writing new lessons

Reference examples are tagged by project type and listed in
`reference-examples/INDEX.md` (type, speaker count, one line on what each teaches).
The Edit Agent reads the index, then reads in full only the projects of the same type
as the current one.

### Growing the Knowledge Base
After every completed project, the Skill Review Agent automatically:
1. Adds a new folder to `reference-examples/` in the skill directory containing
   the transcripts, Final_Edit.txt, and lessons-learned.md for that project
2. Updates any SKILL files that need to change based on lessons learned
3. Updates CHANGELOG.md with a summary of what changed

The GitHub repo (storyboard-ops/skills/) is the single source of truth for the knowledge base.
After updates, commit and push to GitHub. When you copy the skill folder to a new project,
run `git pull` first to ensure you have the full knowledge base including all past projects —
regardless of which computer you are working on.

---

## Setting Up a New Project

Before starting a new editing session:

1. **Pull the skill from GitHub.** Run `git pull` in `~/Desktop/documentary-junior-editor`
   to ensure the latest skill files and knowledge base. Then copy the skill folder
   into the new project folder on your SSD:
   `~/Desktop/documentary-junior-editor` → `[Project SSD]/documentary-junior-editor/`.

   Always pull from the repo — never from a previous project folder. This ensures you
   always have the latest skill files regardless of which Mac you're on.

2. **One-time per Mac: grant Claude Full Disk Access.** macOS otherwise blocks the
   Cowork sandbox from reading external SSDs (the Read tool works through Cowork's
   broker, but the Bash sandbox bind-mount fails with "Could not open source
   directory" until Full Disk Access is granted). Open *System Settings → Privacy
   & Security → Full Disk Access*, add Claude, toggle it ON, then quit and relaunch
   Claude. Verify by running `ls /sessions/.../mnt/` from the Bash tool — the SSD
   project folder should appear.

3. **One-time per Mac: create `documentary-junior-editor/.env`.** A single line:
   `ASSEMBLYAI_API_KEY=<your-key>`. The key comes from the AssemblyAI dashboard
   at https://www.assemblyai.com/app/account. The `.env` file is gitignored and
   read by `scripts/transcribe.py` via python-dotenv. There is no git-crypt
   step in v5.1+.

4. **Confirm required files are present** in the project folder. The Transcription Agent
   handles the audio-to-text path; the rest you provide:
   - `transcripts/audio/` — one audio file per interview subject (`.mp3`, `.wav`, `.m4a`,
     `.mov`, `.mp4`); the Transcription Agent will produce the matching .txt files.
     If you already have transcripts, drop them in `transcripts/text/` and the
     Transcription Agent skips files with matching .txt.
   - `XML/exports/` — one captioned `.fcpxml` per interview subject (full interview
     captions) plus one sample narrative XML (one clip per interview on its timeline).
   - **Optional but recommended:** Creative Launch meeting transcript or notes,
     interview guide, messaging framework. The Creative Context Agent's Phase 0
     Discovery searches Google Drive and Gmail for these automatically — you can also
     drop them into the project folder if discovery isn't connected.

5. **Start a Creative Context Agent session** in Cowork.
   - Point Cowork at the project folder on your SSD.
   - On launch, the Creative Context Agent checks for audio without transcripts.
     If found, it pauses and gives you the launch prompt for the Transcription Agent.
     Run that in a separate Cowork session, then return.
   - With transcripts present, Creative Context runs Phase 0 — Discovery (Drive + Gmail
     search for project context), then iterates with you on the act structure until
     approved.
   - All outputs are versioned (`creative-brief-summary-v[N].md`, `act-structure-v[N].md`)
     and tracked in `pipeline-state.json`.

6. **The pipeline cascades from there.** FCPXML Params Agent and one Transcript Agent per
   interview run in parallel. Synthesis Agent merges. Edit Agent and FCPXML Agent run as
   a multi-round loop until the cut is right. Skill Review Agent runs at the end to
   capture lessons and update the knowledge base.

   In Cowork today, each agent is a separate session — handoff documents and
   `pipeline-state.json` are the shared memory. In n8n + Claude API (Phase 4 of the
   storyboard-ops roadmap), the same `pipeline-state.json` becomes the orchestrator's
   work queue and the cascade automates.

---

## Running in Cowork vs n8n

This skill is designed to work in both environments:

**Cowork (current):** Each agent in the pipeline is a separate Cowork session (the
Orchestrator at Step 2 is the exception — it launches the Transcript and FCPXML Params
Agents as parallel sub-agents within one session). The
Transcription Agent runs first when audio is present. The Creative Context Agent then
runs Discovery + brief construction. After Creative Context, the FCPXML Params Agent and
each Transcript Agent (one per interview) run in parallel — these can be run in any
order since they're independent. Then Synthesis Agent merges. Edit Agent and FCPXML
Agent run as a multi-round loop until the cut is approved. Skill Review Agent runs at
the end. The project folder (with `pipeline-state.json` as the spine) is the shared
memory between sessions.

Every agent declares its required model in its SKILL frontmatter. Every handoff document
closes with a "Next agent + model + launch prompt" footer so you copy-paste the next
session's prompt and pick the right model from muscle memory.

**n8n + Claude API (Phase 4 build):** The pipeline runs automatically. n8n reads
`pipeline-state.json` as the work queue, calls agents via the Claude API with the model
declared in each SKILL frontmatter, runs Transcript Agents and the FCPXML Params Agent in
parallel, fans in at the Synthesis Agent, pauses at human-in-the-loop points, and
notifies Jeff via the dashboard. The SKILL files, handoff document structure, and
`pipeline-state.json` schema are identical — only the orchestration mechanism changes.

The v5.0 skills are backward-compatible with Cowork. The Cowork workflow serves as a
fallback if n8n has issues.

---

## Version History

See `CHANGELOG.md` for full version history.

Current version: 5.10 — June 2026

### v5.10 highlights (doc/code reconciliation pass from skill-review-2026-06-10.md)

- **FCPXML skills reconciled with implemented code** — single-clip support, caption
  TC-window narrowing, and the params parser are implemented; docs no longer describe
  them as pending.
- **Generation bugs fixed** — project UID, act-divider offset stacking, Intro parsing
  in `parse_act_structure`, slug→label canonicalization.
- **`build_fcpxml.py` --verify + loud-failure exits** — the script exits non-zero on
  quote truncation or speaker drops; `--allow-partial` opts back into partial output.
- **Viewer tight-export filename fix** — tight cuts export as
  `trimmed-quotes-v[N]-tight.json`.
- **Orchestrator single-writer state rule + JSON validation** — sub-agents no longer
  write `pipeline-state.json` during fan-out; the Orchestrator owns those entries.
- **Transcript Agent invocation modes** — new "Invocation mode" section (manual vs
  orchestrated) in `SKILL-transcript.md`.
- **Skill Review approval gate + drift lint** — Skill Review must present each proposed
  skill-file edit to Jeff for approval before writing; `scripts/lint_skill_drift.py`
  runs before and after.
- **README git-crypt removal** — setup docs now match the v5.1 `.env` reality.

### v5.9 highlights (quote viewer Tight/Loose/Library rework + TC Pain Clinic reference examples)

- **Quote viewer membership model.** Replaced the conviction-tier + Rough/Tight-view model
  with an authoritative two-window membership model (`membership: "tight" | "loose"`),
  unified the Edit + Review surfaces, made the agent handoff iterative, fixed the split
  bug, and turned Export into an FCPXML-Agent handoff. Viewer/build-script only; no agent
  skill semantics changed. See `CHANGELOG.md` v5.8.
- **TC Pain Clinic 2026 reference examples (first ad-format projects).** The OTT/CTV :30
  ad campaign and its `-organic` variant cut are the first ad-format examples in the
  knowledge base. The `-organic` example documents the **shared-upstream variant pattern**
  (one shoot → common Creative-Context/Synthesis trunk → multiple Edit/FCPXML branches
  under sibling slugs).
- **`build_fcpxml.py` act-divider offset bug — second confirmed reproduction.** The
  title-card offset-stacking bug (all act dividers emitted at the sequence-start sentinel
  instead of their act positions) reproduced on all three TC Pain Clinic FCPXMLs after
  Hammer NER 2026. Escalated from OPEN to high-priority IN PROGRESS in SKILL-review.md
  Phase 3 follow-ups.
- **SKILL.md version + reference-tree drift cleanup.** Header/footer version bumped to 5.9
  (cleared the prior 5.7 lag); reference-examples tree updated to list
  `international-institute`, `tccs-dr-pan-testimonials`, and `tc-pain-clinic-2026-organic`
  (previously missing from the tree).

### v5.7 highlights (feedback capture + Edit Agent lessons from Hammer NER 2026)

- **Lightweight feedback capture.** The Edit Agent now writes its own
  `edit-agent-lessons-v[N].md` at project close (SKILL-edit.md Phase 7, item 5).
  This becomes the primary, reliable path for editorial lessons to reach the
  skill — more dependable than the viewer tweak-log → Coach → Review chain,
  which silently no-ops when tweak-log persistence is absent. The Editing
  Coach is now **optional**: Skill Review reads the lessons doc directly when
  Coach didn't run (SKILL-review.md), and `editing-session-guide.md` reflects
  the optional Coach step.
- **SKILL-edit.md editorial promotions (Hammer NER 2026 Round 1).**
  *Reference examples are not runtime templates* — runtime is a downstream
  property of a well-organized story, not a budget to cut toward (Phase 3).
  *Segment selection is structural* — a new subsection names three failure
  modes to cut firmly even in the Rough Cut: forward-references, tangents,
  and material-covered-better-elsewhere, with the broad-vs-light-hand
  reconciliation (Phase 3). *Wrapper-body-wrapper* — the five-point
  single-protagonist + institutional-thesis structure named as an ordering
  pattern (Phase 3).
- **Cardinal Rule 2 relocated to proposal time.** Narrative-coherence
  verification now runs in-session, the moment the Edit Agent proposes a
  sequence to Jeff (Phase 3, step 5), not as an emit-time re-read. Rule 1
  (verbatim integrity) stays at emit. The rule is unchanged and un-weakened —
  only the verification moment moved, to where it does the most good.
- **Mid-segment cuts documented (accepted limitation).** The viewer's
  character-range trim editor produces mid-segment cuts the `segments[]` +
  word-trim model can only approximate; FCPXML may play slightly wider at
  those points and the editor refines in FCP. `_editCuts` is authoritative
  for the viewer. A disjoint-`kept_ranges` schema extension is parked as a
  forward-looking item.
- **FCPXML doc fixes (from the FCPXML Agent's Round 1 review).** Reference
  FCPXML is required for all projects, not single-clip only (SKILL-fcpxml-
  params.md). Params speaker keys must match the Synthesis `speaker` field,
  not media metadata — exact-match lookup silently drops mismatches
  (SKILL-fcpxml-params.md). New Phase 1 cut-selection confirmation step —
  state must-keep/probable-keep counts and ask rough/tight/both before
  generating (SKILL-fcpxml.md). Three `build_fcpxml.py` / `generate_fcpxml.py`
  script bugs (title-card offset stacking, `parse_act_structure` missing
  "Intro", slug→label canonicalization) logged as OPEN high-priority code
  follow-ups in CHANGELOG.
- **SKILL.md drift cleanup.** Version header, agent-count wording, folder-tree
  listing (added SKILL-orchestrator.md, SKILL-editing-coach.md,
  editing-session-guide.md, quotes-viewer-roadmap.md, current scripts), and
  the handoffs listing (added edit-agent-lessons + lessons-learned).

### v5.6 highlights (quote viewer batch)

- **Quote viewer roadmap cleared.** All open `quotes-viewer-roadmap.md` items shipped
  in the viewer dev project: tweak-log persistence to disk (unblocks the Editing Coach),
  drag-to-reorder fixed (pointer events, robust in Cowork's sandboxed iframe),
  interstitials restored between timeline entries, plus Quote Library hide-in-cut filter,
  search, and act-reassign, and the tight-candidate recommendation state.
- **One cross-scope item flagged, not applied.** `tight-candidate` shipped its viewer +
  build-script halves; the `SKILL-edit.md` half (Edit Agent populating it) is flagged for
  the Editing Coach in the roadmap's "Cross-scope dependencies" section. `SKILL-edit.md`
  was not edited by the viewer project. (A `tight_priority` ranking was also built but
  reverted — its sort fought narrative reading order; see CHANGELOG/roadmap.)
- **Viewer test harness.** A committed fixture (`scripts/test-fixtures/`) gives the
  viewer a repeatable `build_quotes_viewer.py --data` manual-test loop.
- Viewer/build-script only; no agent skill semantics changed. See `CHANGELOG.md` v5.6.

### v5.5 highlights (Orchestrator Agent)

- **New Orchestrator Agent** (`SKILL-orchestrator.md`). Tenth agent in the pipeline,
  inserted at Step 2 between Creative Context and Synthesis. Replaces the manual
  N+1-session fan-out pattern (one Cowork session for FCPXML Params + one per
  Transcript Agent) with a single coordination session that launches all of those
  as parallel sub-agents, waits for completion, validates outputs exist on disk,
  hands off to Synthesis. Formalizes the orchestration pilot that ran organically
  on the 2026 Nanos Boston project (41 output files on first attempt).
- **`editing-session-guide.md` Step 2 collapsed** from "Step 2a (FCPXML Params) +
  Step 2b (one Transcript Agent per speaker)" to single "Step 2: Orchestrator
  Agent." Down from 11+ session launches to 1 for a 10-speaker project.
- **Re-run patterns documented** in `SKILL-orchestrator.md`. Orchestrator can be
  re-invoked for targeted scope (re-run after Creative Context update, re-run
  specific speakers, re-run FCPXML Params only).
- **Sub-agent invocation pattern formalized.** Standard prompt templates for
  Transcript Agent and FCPXML Params Agent sub-agents are in
  `SKILL-orchestrator.md`. Sub-agents launch in parallel via a single Task-tool
  message with multiple invocations.

### v5.4.1 highlights (XML scripting fixes from Nanos)

Patch release. Three Nanos technical findings documented in SKILL-fcpxml-params.md
and SKILL-fcpxml.md: project UID intentional omission (prevents duplicate-multicam-
on-second-import), camera-file-code angle naming pattern (P1008xxx tele, P1SBxxx
wide), source path auto-detection (XML/exports/ vs xml/outputs/), Phase 0
upgraded from suggested to REQUIRED with precondition check. See CHANGELOG.md for
detail.

### v5.4 highlights (Cardinal Rule 2 + Editing Coach Agent)

- **Narrative coherence promoted to Cardinal Rule 2.** Formalized alongside the verbatim
  rule (now Cardinal Rule 1). Both rules apply to every agent in the pipeline without
  exception. Operationalized in `SKILL-edit.md` Phase 7 as a required pre-presentation
  check; a cut cannot be presented as ready until coherence verification passes.
- **New Editing Coach Agent** (`SKILL-editing-coach.md`). Companion to the Edit Agent.
  Reads the quote viewer's override log plus Jeff's reasoning, identifies patterns where
  the Edit Agent's defaults diverged from Jeff's judgment, and turns those patterns into
  targeted updates to `SKILL-edit.md` and a quote-viewer roadmap. Runs between rounds
  (course-correct mid-project) and at project close (consolidate, codify, hand off to
  Skill Review).
- **Skill Review Agent redesigned.** Narrower scope: pipeline-wide concerns only —
  technical issues, system design, capability/state-of-the-art audit, Jeff's forward-
  looking ideas, reference-example contribution. Edit-Agent-specific analysis moves to
  the Editing Coach. New phase: capability audit (web search for new Claude capabilities,
  new MCPs, new orchestration patterns since last project; surface candidates for
  pipeline redesign).
- **Shared lessons-learned.md structure.** Coach and Skill Review write to one file per
  project with categorized sections: Session Feedback: Editing, Session Feedback: Quote
  Viewer, Session Feedback: System (sub-sections Technical / Architecture / Capability
  Audit), Forward-Looking, Reference Value. Authorship implicit by section.
- **Quote viewer roadmap formalized.** New file `quotes-viewer-roadmap.md` at the master
  skill folder root. Coach files entries from Cowork sessions; the viewer development
  workflow (separate Claude Code project) consumes the roadmap as its work queue.
- **Three-occurrence rule for rule promotion.** Coach observes patterns once
  (lessons-learned only), confirms on second occurrence, proposes a SKILL-edit.md rule
  change on third+ occurrence. Prevents premature codification of project-shaped
  insights.

### v5.3 highlights (viewer rewrite)

See `CHANGELOG.md` v5.3 entry for full detail. Major: quote viewer rewritten in React
against the v5.0 data model, with v4.0.1-style editorial affordances restored plus new
capabilities (Rough/Tight sub-toggle, round dropdown with Save-as-new, unified
Send-to-agent panel, direct-write Export).

### v5.1 highlights (workflow reliability)

- **Host-side launcher pattern for Transcription Agent.** Cowork's sandbox has an
  outbound network allowlist that does not include AssemblyAI; sandbox-side
  transcription returns 403 from the proxy. The Transcription Agent now presents
  Jeff with a single bash command (`bash <project>/documentary-junior-editor/start-editing`),
  which runs preflight + transcription on the host. Path has no extension to
  avoid chat-client auto-linking. The agent owns everything around that one
  invocation — detection, scope confirmation, post-run validation, handoff doc.
- **Replaced git-crypt with `.env`.** AssemblyAI key now lives in
  `documentary-junior-editor/.env` as `ASSEMBLYAI_API_KEY=...` (gitignored).
  Removes the one-time-per-Mac unlock dance, the master-key-storage problem,
  and the SSD-copy-not-decrypted edge case. Legacy `secrets/assembly_ai.key`
  file is deprecated; remove on next Skill Review pass.
- **Full Disk Access required.** Documented in Setting Up a New Project as a
  one-time per-Mac prerequisite. Without it, Cowork's Bash sandbox cannot
  bind-mount external SSDs and every agent fails on shell calls. Read tool
  works (different broker), but no agent can actually run scripts. Granting
  Full Disk Access to Claude in macOS Privacy & Security removes the
  blocker entirely.
- **Repo URL standardized.** Canonical clone is
  `github.com/SB-Jeff/documentary-junior-editor` at
  `~/Desktop/documentary-junior-editor/`. Older `storyboard-ops` references
  removed.

### v5.0 highlights (major)

- **Quotes are clay.** Source quotes decompose into segments; the paper cut is a timeline
  of entries, each composed of one or more source segments. New entries form when
  playback order diverges from source order or when segments come from multiple source
  quotes. Splitting is implicit. Cardinal Rule preserved verbatim; framing expanded.
- **New Transcription Agent at pipeline position 0.** Replaces the prompt-driven Step 0
  script invocation. Owns audio detection, speaker confirmation, format conversion,
  AssemblyAI calls with retry logic, output validation.
  *(Note: as of v5.1, transcription itself runs via host-side launcher, not in
  the sandbox — see v5.1 highlights above.)*
- **Universal pipeline versioning.** Every handoff is `-v[N]` suffixed; no agent ever
  overwrites. `pipeline-state.json` tracks current versions and dependency edges across
  all agents. Stale-state warnings surface in Cowork; n8n consumes the same file
  as a work queue.
- **Edit Agent built for multi-round iteration.** Indefinite refine → FCPXML round →
  review → next round, with all rounds preserved on disk. *(v5.0 framed this as
  Rough Cut → Discussion → Reduction and kept Edit/FCPXML as separate sessions; the
  later viewer/edit redesign makes it act-by-act and has the Edit Agent launch the
  FCPXML Agent itself, still on Sonnet — see SKILL-edit.md.)*
- **Edit Agent work surface (v5.0 model, since superseded).** The old in-Cowork live artifact — pushed via `update_artifact` after every decision and two-way via `sendPrompt()` — is retired; the redesigned viewer is a persistent local app the agent reads from `viewer-state.json` on disk each turn. Full quote text is still inlined in chat on first reference.
- **Wide rough cut + membership tiers.** Rough cut stays wide for visibility; entries carry
  `tight`/`loose` membership (surfaced as the Timeline / Cuts tiers) toward ~2× target.
  *(The v5.0 four-tier `must-keep / probable-keep / probable-cut / optional` vocabulary is retired.)*
- **Title-card-as-shortener pattern.** Promoted from incidental to a named editorial
  move in `SKILL-edit.md`. Trigger: content reads cleaner on screen than spoken.
- **Context-beat suggestions.** Edit Agent flags narrative gaps where external context
  (stat, date, framing) would land harder than spoken material. Agent doesn't research;
  Jeff fills in. Surfaces in `edit-handoff.md` with `(research needed)` tag.
- **Brief is starting points, not constraints.** Replaced "must stay / immovable / locked
  in" language with "currently planned to stay / load-bearing in current structure /
  tentatively committed" throughout the creative-brief-summary.
- **Creative Context Agent Phase 0 — Discovery.** Drive + Gmail searched at session
  start; candidates surfaced for Jeff's approval before ingestion. Falls back to manual
  upload if connectors aren't connected.
- **FCPXML Agent handles both multicam and single-clip footage.** Per-interview
  `clip_type` detection in Params Agent; branched generation logic in FCPXML Agent.
  Validation samples at `design-samples/single-clip/` (Ben + Sample from Nanos 2026
  Boston).
- **Every agent declares model in SKILL frontmatter; every handoff closes with a "Next
  agent + model + launch prompt" footer.** Single source of truth — Jeff reads it in
  Cowork today, n8n consumes it tomorrow.

### Reference example
- **International Institute of Minnesota** (Fund a Need 2026) — second `Nonprofit
  Fundraising` example after Pacer Center. Three speakers; final edit hand-refined in
  FCP from 20:47 rough cut to 5:12 fund-a-need pitch. Validates the runtime-recommendation
  layer, the title-card-as-shortener pattern, and the "brief is starting points" framing
  (three brief-locked beats were dropped in FCP).

### Known issues carried into v5.0

- **`scripts/transcribe.py` legacy key path** — RESOLVED in v5.1. The script's
  `.env` chain (skill folder, repo, `~/Desktop/storyboard-ops/file-api/.env`)
  now correctly finds the key at `documentary-junior-editor/.env`. The
  legacy `storyboard-ops` lookup is harmless (just unused) and can be
  pruned on next Skill Review.
- **`scripts/build_fcpxml.py` clip_type branching** — RESOLVED in v5.10. The script
  now implements both the multicam and single_clip code paths documented in
  `SKILL-fcpxml.md`. *(Historical note: at v5.0 the script supported only multicam;
  this was a Phase 3 follow-up.)*
- **`scripts/quotes_viewer_template.jsx` v5.0 features** — RESOLVED: the viewer was
  rewritten in React in v5.3 and reworked to the Tight/Loose membership model in
  v5.8/v5.9. *(Historical note: at v5.0 the template was still v4.0.1.)*
- **FCPXML Params parser-format mismatch** — RESOLVED in v5.10: `parse_params_md`
  reads the single canonical handoff format documented in `SKILL-fcpxml-params.md`;
  the redundant dual-format instruction is removed. *(Carried from v4.0 until then.)*
- **FCPXML caption-matcher performance** — RESOLVED in v5.10. The TC-window
  narrowing fix is implemented in the caption matcher. *(Historical note: the
  per-quote `startTC`/`endTC` narrowing started as a manual workaround promoted to
  standard practice in `SKILL-fcpxml.md` while a permanent fix was pending.)*

## v4.0 — April 2026

### Edit Agent workflow reframe (major)
- **First pass is a rough cut, not a draft.** The Edit Agent's first pass
  prioritizes narrative integrity and logical progression over runtime. Whether
  the rough cut lands at 5 minutes or 12 minutes does not matter for this
  pass — the question is "is the story compelling?" Reduction to target runtime
  happens later, after review.
- **Three-phase Edit Agent workflow: Rough Cut → Discussion → Reduction.** The
  Discussion phase is now an explicit collaborative step in the Edit Agent's
  job, not an afterthought. The agent brings a proposal for what could come
  out and why, giving Jeff a reactable surface rather than cold pruning.

### Dual-mode viewer spec (SKILL-edit.md)
- The JSX/HTML viewer now renders with a **Review / Edit** toggle. Review mode
  shows the quotes as continuous narrative (speaker labels, act dividers, no
  trim controls) for reading the story. Edit mode retains the full interactive
  interface (trims, reorders, splits, interstitials). Default landing is
  Review mode — reading the narrative comes before cutting words.

### Rules promoted from practice (SKILL-edit.md)
- **Limited-entry supporting voice pattern** — single-protagonist + close-
  relation second voice that enters sparingly at deliberate beats, not
  evenly distributed.
- **Lead-with-vulnerability, close-with-authority placement** — when a
  subject has both personal vulnerability and earned present-day authority,
  open with vulnerability and save authority for the close rather than
  front-loading credentials.
- **Runtime-estimation calibration** — long-form emotional testimonials run
  roughly 25–30% longer than word-count math predicts. Estimate rough-cut
  length and target length as two separate numbers.

### Reference example
- **Crisis Nursery Testimonial** (Tyanna + TJ Bryant) — first `Nonprofit
  Testimonial` in the knowledge base; validates the single-protagonist +
  limited-entry supporting-voice pattern (TJ enters exactly three times).

### Known issues carried into v4.0
- **FCPXML Params parser-format mismatch** (SKILL-fcpxml-params.md) — OPEN.
  The documented handoff format and what `build_fcpxml.py` actually parses
  disagree; interim guidance instructs the Params Agent to produce both
  forms. Awaiting Jeff's call on which side to reconcile.
- **FCPXML caption-match performance on long interviews** (SKILL-fcpxml.md) —
  the fuzzy matcher can exceed the 45s shell timeout on interviews with
  ~700+ captions; narrowing per-quote using `startTC`/`endTC` (±15s) is a
  validated workaround.

## v3.5 — April 2026

Consolidated into v4.0 before release (version label superseded). See
`CHANGELOG.md` v4.0 entry for the full set of v3.5 material plus the workflow
reframe that tipped the release into a major version bump.

## v3.4 — April 2026
- Narrative Coherence Rule: paper cut must read as a coherent story; read-through
  required after every change; quote fragments evaluated in assembled context
- Viewer is the single source of truth: every editorial suggestion reflected in viewer
  before moving on; no chat/viewer drift
- Selection and trimming are simultaneous: first pass should be trimmed selects, not
  wide net followed by tightening
- Version management: versioned saves (v1, v2), viewer dropdown, matching FCPXML filenames
- Long interview handling: transcripts over ~45 min processed in segments
- Transcription as Step 0: documented in SKILL.md setup and editing-session-guide
- Reference example: Pacer Center (first Nonprofit Fundraising project)

---

*This file is the entry point for the documentary-junior-editor skill. Always read it
first. Then read the specific agent SKILL file for the session you are starting.*
*v5.13 (St. Andrews close): checkpoint versioning, canonical editing-versions location, viewer restore-on-load + creative-context side panel, AppleDouble filtering, structured orphans, two-clocks FCPXML guard. See CHANGELOG.*
*v5.16 (Valley Outreach 2026 close, 2026-09-28): one-session default + health check; cut-signal rule; whole-film / roadmap-as-hypothesis; personal stories must be about the organization; Intro opt-in; HH:MM:SS:FF canonical; content cards render in FCPXML; viewer fixes (TC parser, Cut/Drop placement, Reset+Split, act tallies, step-seq adoption + second-instance warning). See CHANGELOG.*
*v5.15 (viewer versioning redesign, 2026-09-17): one main edit + agent-written step History + Save-as alternatives (`handoffs/<slug>/edits/`, `scripts/edits_store.py`); retires viewer-state.json / editing-versions / checkpoints. See CHANGELOG.*
*v5.17 (Valley Community Response, 2026-10-26): Jeff's editing method (arrange the whole film, then prune by asking, runtime last); recurring-ideas check across Creative Context, Synthesis and Edit; two rules promoted on 2nd sighting; per-speaker TC offset in the FCPXML build. See CHANGELOG.*
