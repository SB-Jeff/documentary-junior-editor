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
│  FCPXML Agent          →  XML/imports/[slug]_<edit>_<window>_cut.fcpxml │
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
├── SKILL-edit-pipeline.md          ← FROZEN at the v5.0 model; do not run or port from it
├── SKILL-fcpxml.md                 ← FCPXML Agent instructions
├── SKILL-editing-coach.md          ← Editing Coach Agent instructions (v5.4; optional as of v5.7)
├── SKILL-review.md                 ← Skill Review Agent instructions
├── editing-session-guide.md         ← step-by-step session run guide (all agents; Claude Code default)
├── EDIT-SESSION-KICKOFF.md         ← paste-ready prompt for starting an Edit session
├── START-HERE.md                   ← where things stand and the one next action
├── quotes-viewer-roadmap.md        ← viewer change queue (Coach writes; viewer dev consumes)
├── CHANGELOG.md                    ← version history
├── .env                            ← ASSEMBLYAI_API_KEY=... (gitignored, per-Mac)
├── start-editing                   ← one-command host-side launcher (no extension)
├── design-samples/                 ← reference fixtures for skill implementation
│   └── single-clip/                ← Ben + Sample (Nanos 2026 Boston) — single-clip FCPXML reference
├── reference-examples/             ← knowledge base of completed projects
│   ├── INDEX.md                    ← every project by type, with one line on what it teaches
│   └── [project-slug]/             ← one folder per completed project
│       ├── Final_Edit.txt
│       ├── lessons-learned.md
│       └── transcripts/            ← present for most projects
└── scripts/
    ├── transcribe.py               ← audio → transcripts + word timings (AssemblyAI; run on the host via start-editing)
    ├── fill_timecodes.py           ← writes segment + quote timecodes from the word timings
    ├── validate_timecodes.py       ← timecode-sanity gate on tagged quotes
    ├── generate_quotes.py
    ├── build_quotes_viewer.py      ← builds the self-contained viewer HTML
    ├── quotes_viewer_template.jsx  ← the viewer source
    ├── compile_jsx.js              ← build-time JSX compile (uses vendor/)
    ├── add_edit_tab.py
    ├── viewer_save_server.py       ← serves the viewer and persists what it writes
    ├── edits_store.py              ← edits + step history; the agent's snapshot / propose commands
    ├── verify_verbatim.py          ← Cardinal Rule 1 gate (runs inside `edits_store.py propose`)
    ├── editcuts_to_segments.py     ← converts a viewer export for the FCPXML build
    ├── extract_fcpxml.py
    ├── generate_fcpxml.py
    ├── build_fcpxml.py             ← FCPXML build + --verify
    ├── lint_skill_drift.py         ← drift linter for the skill files
    ├── test_*.py                   ← regression tests for the scripts above
    ├── test-fixtures/              ← fixtures for the tests and the viewer
    ├── mockups/                    ← approved viewer mockups
    └── vendor/                     ← vendored React + Babel for the offline viewer build
```

### Project Folder
The project folder on the SSD is where agent handoff documents are saved. Each agent
reads from and writes to this folder.

```
[Project Name]/
├── documentary-junior-editor/      ← copy of skill folder for this project
├── transcripts/text/               ← raw interview transcripts (one per interview)
├── transcripts/words/              ← word-level timings for each transcript (segment timecodes are computed from these)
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
- **Creative Context Agent** — reads the act structures and lessons of same-type past
  projects when proposing narrative structure
- **Transcript Agent** — in manual mode only, reads same-type examples to calibrate tagging
  granularity and segment boundaries; not as a guide to selection, which belongs to the
  Edit Agent. Skipped when launched by the Orchestrator.
- **Edit Agent** — reads same-type `Final_Edit.txt` and `lessons-learned.md` files when
  deciding which quotes to select, how to order them, and how to trim
- **Skill Review Agent** — reads the System and Forward-Looking sections of recent,
  relevant projects' `lessons-learned.md` before writing new lessons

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

The full version history is in `CHANGELOG.md`. This file describes the skill as it is now.

---

*This file is the entry point for the documentary-junior-editor skill. Always read it
first. Then read the specific agent SKILL file for the session you are starting.*
