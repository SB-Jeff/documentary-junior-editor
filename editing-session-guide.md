# Documentary Junior Editor — Editing Session Guide

## Overview

This guide walks through running the full documentary editing pipeline from start to finish in Claude Code. In Claude Code the agent has a shell on your Mac, so it runs the pipeline's scripts itself — the transcription, the viewer build, the viewer server and the FCPXML build.

Jeff drives every creative decision — the agents do the heavy lifting between decision points.

The pipeline has nine agents:
- **Step 0** Transcription · **Step 1** Creative Context · **Step 2** Orchestrator (launches FCPXML Params + Transcript ×N as sub-agents) · **Step 3** Synthesis · **Step 4** Edit ↔ FCPXML loop (multi-round) · **Step 5** Skill Review

---

## Session model

**One Claude Code session by default, from transcription through the edit and the first
FCPXML export.** You paste one opening prompt (see [Starting a project](#starting-a-project)).
After that the agent moves from step to step in the same conversation and stops wherever a
step needs your approval. Your corrections accumulate and shape every later act without
being repeated.

What makes one session safe: everything that matters is on disk — the handoff files,
`pipeline-state.json`, the live edit file, the step history, the notes sidecar, and
`handoffs/[project-slug]/drafts/edit-session-corrections.md` (the agent logs Jeff's
corrections as they happen). A fresh session rebuilds from those.

**Model.** Pick the model once, when you open the session: the most capable model
available (Opus class). You do not change it between steps. The Orchestrator's sub-agents
(the Transcript Agents and the FCPXML Params Agent) and the FCPXML Agent run on a faster
model (Sonnet class); the agent that launches them sets that.

**When to start a fresh session instead:**

1. **The agent says the context has been summarized.** Keep going to the next natural
   break — the export, which is mechanical and reads only from disk — and start a fresh
   session there.
2. **You come back to the project on another day, or the project is unusually large.**
   If the edit has begun or is next, start the Edit session from `EDIT-SESSION-KICKOFF.md`.
   If the project is still before the edit, use the resume prompt in
   [Starting a project](#starting-a-project).
3. **A later stage of the project.** Each has its own prompt in this guide: an edit round
   after watching a cut in Final Cut (Step 4a), a by-hand FCPXML build (Step 4b), and the
   Skill Review at project close (Step 5).

**Health check.** Three signals guard against a long session degrading (SKILL-edit,
"Session persistence protocol"): the agent announces a context summarization and re-reads
disk state before proposing; at every act hand-off it re-reads the corrections log and
restates the standing corrections; and Jeff can say "health check" at any time.

**Viewer: Jeff's Chrome tab is the ONE instance.** The agent never opens the served viewer
in its own browser (two instances clobber `current.json`). If Jeff wants the agent to see
the page, use the Claude-in-Chrome extension read-only on his tab, not the built-in
browser pane.

---

## Before You Start: Confirm the Skill Is Up to Date

The `documentary-junior-editor` skill evolves between projects. Before launching any new project (or any new session within an active project), confirm the local copy of `documentary-junior-editor/` matches the latest on GitHub. If it doesn't, pull first.

The repo lives at **github.com/SB-Jeff/documentary-junior-editor** and is normally cloned to two places on a working Mac:

- `~/Desktop/documentary-junior-editor/` — canonical machine-local copy (SSH remote)
- `[Project SSD]/documentary-junior-editor/` — project-folder copy that travels with the SSD

Whichever copy the new session will read from, make sure it's at the latest commit before launching the agent.

**Freshness check (run from the `documentary-junior-editor/` folder you're about to use):**

```bash
git fetch origin
git status                                     # expect "up to date with 'origin/main'"
git log --oneline origin/main..main            # commits you have that origin doesn't (should be empty)
git log --oneline main..origin/main            # commits origin has that you don't (should be empty)
```

If origin has commits you don't have locally, pull them:

```bash
git pull
```

If your local copy has uncommitted changes you want to keep first, see [After Session Review](#after-session-review-commit-skill-updates-back-to-github) at the end of this guide.

**Multi-project SSDs:** if a single SSD will host more than one video deliverable (e.g., a main testimonial and a tribute reel), each project's pipeline writes to its own `handoffs/[project-slug]/` subfolder rather than flat `handoffs/`. Name the slug in the opening prompt; every step reuses it.

---

## One-Time Per-Machine Setup

One setup step per Mac. After it is done, future projects just work.

### Create `documentary-junior-editor/.env`

The Transcription Agent reads `ASSEMBLYAI_API_KEY` from
`documentary-junior-editor/.env` via python-dotenv. The file is gitignored.

```bash
echo 'ASSEMBLYAI_API_KEY=<your-key-here>' \
  > ~/Desktop/documentary-junior-editor/.env
```

Substitute `<your-key-here>` with the AssemblyAI key from
https://www.assemblyai.com/app/account.

When you copy the skill folder onto a project SSD, the `.env` travels with it. If
you start fresh from a `git clone` (which does NOT include the gitignored `.env`),
you'll need to recreate the `.env` once on that copy.

**You only do this once per machine.** It's not part of the per-project setup.

---

## Project Folder Structure

Mount the project SSD and keep it mounted for the whole session.

Before starting, confirm the project SSD has this structure:

```
[Project Name]/
  cache/
  client media/
  documentary-junior-editor/     ← cloned from github.com/SB-Jeff/documentary-junior-editor (see "Before You Start" above)
  exports/
  graphics/
  handoffs/                      ← single project: write here directly
                                   multi-project SSD: use handoffs/[project-slug]/
                                   pipeline-state.json lives here
  media/                         ← all raw footage (flat, no camera subfolders)
  music/
  transcripts/
    audio/                       ← exported audio per interview subject (.mp3, .wav, .m4a, .mov, .mp4)
    text/                        ← transcripts land here (Transcription Agent fills this in)
    words/                       ← word-level timings, one .json per transcript (Transcription Agent fills this in)
  XML/
    exports/                     ← captioned source FCPXMLs (one per speaker) + sample XML
    imports/                     ← generated rough-cut FCPXMLs land here
  [Project Name].fcpbundle
```

### Pre-Pipeline Requirements

Before the editing pipeline can start, the Media Agent (or manual prep) must have completed:

1. **Footage ingested** to `media/` folder
2. **FCP library created** with Interview and B-roll events
3. **Multicams built** (one per interview subject, audio-synced) — *or single-clip interviews where multicams aren't needed; the pipeline handles both shapes*
4. **Audio exported** — one audio file per interview subject in `transcripts/audio/`
5. **Captioned FCPXMLs exported** — one .fcpxmld per interview subject, saved to `XML/exports/`
6. **Sample XML exported** — one per project, saved to `XML/exports/` (FCPXML Params Agent reads this for format/ID reference and clip_type detection)

---

## Starting a project

**Opening prompt — paste into a new Claude Code session, with the project SSD mounted:**

> Start a new documentary project. The project folder is `<ssd-root>` and the skill is in its `documentary-junior-editor/` folder. Project name: [PROJECT NAME]. Client domain: [CLIENT DOMAIN, if any]. Project slug: `[project-slug]` — write every handoff to `handoffs/[project-slug]/`.
>
> Read `documentary-junior-editor/SKILL.md` first. Then run the pipeline in this one session, one step at a time. Before each step, read that step's skill file in full and follow it exactly: Transcription (`SKILL-transcription.md`) if there is audio without transcripts; Creative Context (`SKILL-creative-context.md`), starting with Phase 0 Discovery; Orchestrator (`SKILL-orchestrator.md`); Synthesis (`SKILL-synthesis.md`); then the Edit (`SKILL-edit.md`) — build and serve the viewer as `EDIT-SESSION-KICKOFF.md` describes and tell me when to open it. Stop wherever a skill asks for my approval, and tell me when each step is done before you start the next. Ask me one question at a time.

After this prompt you do not paste anything else until the first export: the agent moves to the next step in the same conversation.

**Resume prompt — only when you come back in a fresh session before the edit has started:**

> Resume the documentary project in `<ssd-root>`, slug `[project-slug]`. Read `documentary-junior-editor/SKILL.md`, then `handoffs/[project-slug]/pipeline-state.json`, and tell me which steps are done and which is next. Wait for my go-ahead, then read that step's skill file in full and carry on from there in this session, one step at a time. Ask me one question at a time.

**Prompts for a fresh session at a later stage** (each is in its own step below):

| When | Prompt |
|------|--------|
| Coming back to the edit in a fresh session | `EDIT-SESSION-KICKOFF.md`, step 3 |
| A new edit round after watching a cut in Final Cut | Step 4a, "Loop-back prompt" |
| Building an FCPXML by hand, with no export request | Step 4b, "Starter prompt — by-hand build" |
| Project close | Step 5, Skill Review starter prompt |

---

## Pipeline Steps

### Step 0: Transcription Agent

**Skill file:** `SKILL-transcription.md`
**Runs in:** the main session — first, when there is audio in `transcripts/audio/` and no transcripts on disk

**What it does:**

1. Finds the audio files in `transcripts/audio/` and derives each speaker's name from the filename.
2. Confirms the speaker names and the list of files with you.
3. Runs the transcription itself (`scripts/transcribe.py`, which sends each file to AssemblyAI using the key in `documentary-junior-editor/.env`). Audio that already has a transcript is skipped.
4. Reads the new transcripts, validates each (non-empty, has timecodes, has speaker labels, plausible word count), writes `handoffs/[project-slug]/transcription-summary-v[N].md`, updates `pipeline-state.json`, and reports to you.

If `.env` is missing, the agent stops and tells you exactly what to put in it.

**Video files (`.mov`, `.mp4`).** If you drop a video file into `transcripts/audio/`, the agent extracts its audio track to `.mp3` with `ffmpeg` before transcribing. The original video file stays in place.

**If the run is blocked.** If the agent's own run cannot reach AssemblyAI, it gives you one Terminal command instead (the `start-editing` launcher in the skill folder). Run it in Terminal and tell the agent when it finishes; the agent then validates and reports as in step 4.

**What to check when it's done:**
- One .txt file per audio file in `transcripts/text/`
- One .json words file per transcript in `transcripts/words/` (word-level timings; the exact timecodes of every tagged quote are computed from these)
- `handoffs/[project-slug]/transcription-summary-v[N].md` reports speaker count and validation results per transcript
- Open each transcript and spot-check speaker labels and timestamps
- Flag any interviews with audio issues before proceeding

**If Step 0 was skipped:** the Creative Context Agent checks on launch for audio without transcripts. If it finds any, it stops until the transcription has run.

---

### Step 1: Creative Context Agent

**Skill file:** `SKILL-creative-context.md`
**Runs in:** the main session — collaborative with Jeff

**Phase 0 Discovery:** the agent searches Google Drive (project folder by path or by keyword) and Gmail (project name + client domain) for relevant context, surfaces candidates with one-line summaries, and lets you approve which to ingest. If the Drive/Gmail connectors aren't connected in Claude Code, you supply the documents yourself.

**Inputs needed in project folder:**
- Interview transcripts in `transcripts/text/` (the Transcription Agent produces these in Step 0)
- *Optional:* Creative Launch transcript or notes, interview guide, messaging framework — Discovery picks these up automatically if they're in your Drive project folder, or you can put them in the project folder yourself

**What happens:**
1. Audio-detection check: if audio is present without transcripts, the agent stops until the transcription (Step 0) has run
2. Phase 0 Discovery: search Drive + Gmail, surface candidates, you approve
3. Agent reads approved documents, transcripts, and reference examples
4. Agent confirms whether the SSD is single-project or multi-project, establishes the project slug if needed
5. Agent proposes a 3-act narrative structure
6. Jeff and agent iterate until the structure is approved
7. Agent emits versioned outputs and updates `pipeline-state.json`

**Outputs saved to `handoffs/[project-slug]/`:**
- `creative-brief-summary-v[N].md` — editorial context and priorities (framed as "starting points, not constraints")
- `act-structure-v[N].md` — Jeff-approved act labels and narrative roadmaps
- `pipeline-state.json` updated

**Done when:** Jeff has approved the act structure and both handoff files are saved.

---

### Step 2: Orchestrator Agent

**Skill file:** `SKILL-orchestrator.md`
**Runs in:** the main session. It launches the Transcript Agents and the FCPXML Params Agent as sub-agents on a faster model (Task tool)

**What it does:** The Orchestrator launches one Transcript Agent per speaker plus the FCPXML Params Agent as parallel sub-agents, waits for completion, validates outputs exist on disk, and hands off to Synthesis.

**How it runs:** The Orchestrator first reads `pipeline-state.json` and the Creative Context handoff version. It discovers speakers from `transcripts/text/`, plans which sub-agents need to launch (skipping any that are already current), then surfaces the plan to you for one-click confirmation before any sub-agents fire. After your approval, it launches all sub-agents in parallel via a single Task-tool message. Each sub-agent runs independently with its own context window, in **ORCHESTRATED (non-interactive) mode** per `SKILL-transcript.md`'s "Invocation Mode" section — sub-agents never pause for user input; stale-state issues are recorded in their summaries, speaker identity is taken as given, and the in-chat review is skipped. The Orchestrator waits for all returns, then independently verifies the expected output files exist on disk (don't trust sub-agent self-reports alone) and content-validates each `[speaker-slug]-tagged-quotes-v[N].json` — parses the JSON, asserts a non-empty quote list, asserts every quote has a non-empty `segments[]`, and spot-checks `part` labels against the approved act structure. When validation passes, it hands off to Synthesis.

**Single-writer rule for `pipeline-state.json`:** sub-agents do NOT write `pipeline-state.json` — concurrent writes would race and silently erase each other. They report their entry data back in their final reports, and the Orchestrator writes every entry itself (each sub-agent's entry plus its own orchestrator entry), only after Phase 3 validation has passed. No entries are written for sub-agents that failed validation.

**Outputs saved to `handoffs/[project-slug]/` (created by sub-agents, validated by Orchestrator):**
- Per speaker (×N speakers, 4 files each): `[speaker-slug]-tagged-quotes-v[N].json`, `[speaker-slug]-orphans-v[N].md`, `[speaker-slug]-discards-v[N].md`, `[speaker-slug]-summary-v[N].md`
- One project-wide: `fcpxml-params-v[N].md`
- Total expected: 4N + 1 files

**Done when:** Orchestrator reports all sub-agents completed AND validation passes (file count matches, every tagged-quotes JSON parses with non-empty `segments[]`, all `pipeline-state.json` entries written by the Orchestrator). Move to Step 3.

#### Re-run patterns

The Orchestrator is designed to be re-invoked for targeted scope without launching sub-agents you don't need:

- **Creative Context updated to v2 → re-run all Transcript Agents:** Ask the agent to run the Orchestrator again. It detects the version bump and re-runs all speakers at the new version. FCPXML Params is unaffected and stays at v1.
- **Single speaker needs re-tag:** Say the scope — "re-run only the Heather and Kevin Transcript Agents at the current Creative Context version."
- **FCPXML Params re-extraction:** Rare. Explicitly request — "re-run only the FCPXML Params Agent."

---

### Step 3: Synthesis Agent

**Skill file:** `SKILL-synthesis.md`
**Runs in:** the main session — mostly autonomous, surfaces cross-interview insights

**What it does:** Merges the per-speaker outputs with segments preserved, and runs a cross-speaker version-consistency check (warns if speakers are based on different Creative Context versions).

**Outputs saved to `handoffs/[project-slug]/`:**
- `tagged-quotes-v[N].json` — merged, renumbered across all speakers, segments preserved
- `orphan-quotes-v[N].md` — combined orphans
- `discard-summary-v[N].md` — combined discards
- `transcript-summary-v[N].md` — combined summary with narrative assessment

**Done when:** All merged files are saved. Jeff reviews the narrative assessment before proceeding.

---

### Step 4: Edit Agent ↔ FCPXML Agent (multi-round loop)

The Edit Agent and FCPXML Agent run as a multi-round loop until Jeff approves the cut. Each round emits versioned outputs; previous rounds stay on disk.

#### Step 4a: Edit Agent

**Skill file:** `SKILL-edit.md`
**Runs in:** the main session, or a fresh Edit session started from `EDIT-SESSION-KICKOFF.md`. The edit step runs as a **persistent app**. Two surfaces, same contract: the **local viewer** (served from the SSD, below) or the **hosted viewer in any browser** (Storyboard Ops — see "Variant: edit in the browser" below). Either way, one Claude Code session is the agent engine.

**When the viewer comes up (where this sits in the pipeline).** The viewer is the Edit surface — it is **not** used in Steps 0–3. It can be built once **Synthesis (Step 3)** has written the merged inputs to `handoffs/[project-slug]/`:
- `tagged-quotes-v[N].json` (merged, **with `segments[]`** — this is what the viewer loads)
- `act-structure-v[N].md`, `creative-brief-summary-v[N].md`, `transcript-summary-v[N].md`

Once those exist, the agent builds and serves the viewer (Session setup, below) and tells you to open it in Chrome. That hand-off — Synthesis done → viewer up — is the boundary between Steps 3 and 4a.

**How the edit step works — act by act, with the agent as a live partner:**
- **Quotes are clay; the timeline is the work product.** Data model is segments + timeline entries; splitting is implicit (in the viewer, Split breaks #N → #Na/#Nb and Rejoin merges them back verbatim).
- **Persistent local app, shared via disk.** The viewer is served by `viewer_save_server.py` and opened in Chrome; it autosaves the open edit's full working state to `handoffs/<slug>/edits/<edit>/current.json` on every edit. The Edit Agent reads that file at the top of each turn and writes `handoffs/<slug>/agent-cursor.json` as its read-acknowledgement (drives the staleness cue).
- **Versioning = one main edit + a step history + Save-as alternatives.** The Main edit is always saved. The agent writes the **History** as the work moves act to act ("Claude: Act 1 proposal", "Jeff: Act 1 revision" — Jeff's step closes when he says "move to Act 2"); every agent proposal lands as a step the viewer adopts live (no rebuild). **Save as** forks a named alternative with its own history; the agent assists on whichever edit is open. Files: `handoffs/<slug>/edits/<edit>/{edit,current}.json` + `steps/`; `scripts/edits_store.py` is the CLI.
- **Two tabs: Quote Library and Timeline.** Library = every catalogued quote (the categorize surface + rejected-quotes home; each not-used quote carries the agent's `agent_note`). Timeline = the working cut (membership `tight`). Cut quotes (membership `loose`) stay greyed in their place in the Timeline, each with **Add back** and **Drop**; there is no separate Cuts tab. Inside the Timeline view, a **Review | Edit** mode toggle — Review is a clean read with the agent's coherence **seam-flags** inline. Internal membership values stay tight/loose.
- **Act by act, agent goes first.** Per act the agent presents its categorization (flagging low-confidence tags), builds the act as one wide pass with its suggested cuts already marked in place (and a visible `agent_note` for every plausible quote it leaves out altogether), then refines with Jeff. No step indicator — the views drive it.
- **Full quote text inlined in chat on first reference.**
- **Title-card-as-shortener** and **context-beat suggestions.** Title cards are authored: add/edit use one inline card, and removal is **Delete** (not Drop — there's no Library to return an authored card to).

**Inputs:**
- `handoffs/tagged-quotes-v[N].json` (latest merged, with segments)
- `handoffs/act-structure-v[N].md`
- `handoffs/creative-brief-summary-v[N].md`
- `handoffs/transcript-summary-v[N].md`
- For round 2+: `handoffs/review-notes.md` (your notes from watching the previous FCPXML)
- `documentary-junior-editor/reference-examples/INDEX.md`, then in full only the reference examples of the same type as this film (`SKILL-edit.md`, "Reference Examples")

**Session setup — build + serve the viewer.** The agent builds the viewer with `build_quotes_viewer.py`, then starts the app server: `python3 scripts/viewer_save_server.py --serve <handoffs/<slug>/<slug>_quotes_view.html> --root <ssd-root>`. You open `http://127.0.0.1:8765/` in Chrome. The server serves the viewer AND persists everything it writes — edits, steps, the tweak log, and the live `edits/<edit>/current.json` the agent reads each turn. The strip's **● Synced** pill confirms the channel is live (Offline = the server isn't running). The exact commands, and the steps for a fresh Edit session, are in `EDIT-SESSION-KICKOFF.md`.

**Variant: edit in the browser (hosted viewer / Storyboard Ops).** Instead of the local viewer, edit at **`https://storyboard-ops-app.vercel.app/p/<slug>`** from any browser — same contract, cloud store, files travel via `djed sync` (note: the hosted viewer still speaks the legacy v5.13 file contract — `viewer-state.json` / `editing-versions/` — until the edit/step model is ported to the app, a flagged follow-up) (agent side: `SKILL-edit.md` §"The cloud loop"; app details: `~/Desktop/storyboard-ops-app/START-HERE.md`). Differences from the local flow:
1. **Seed instead of serve.** After Synthesis, skip the local build/serve; run `~/Desktop/storyboard-ops-app/scripts/djed sync --slug <slug> --ssd-root <ssd-root>` once (full mode — assembles `viewer-data.json` from the handoffs and pushes it, plus cuts and handoff JSONs; the token comes from the app repo's `.env.local`). The project auto-creates in the cloud on first save.
2. **Kickoff adds one clause:** tell the Edit Agent you're in the hosted viewer, so it runs the cloud loop — `djed sync --session-only` down at the top of every turn and up after writing its reply + `agent-cursor.json`, replying in `project-chat.json` (append-only) and reading `agent-feedback.json` 💬 comments as session input.
3. **Chat lives in the viewer.** The in-viewer panel shows "Connected · reading your live edits" while the local session is attached (the viewer polls every ~4s); "Agent offline — messages will queue" when it isn't — queued messages are answered when the session next syncs.
4. **Export is unchanged from Jeff's side:** queue it in the browser; it syncs down, the agent launches the FCPXML Agent locally (Step 4b), and the `.fcpxml` lands on the SSD as usual.
Keep the Mac session + SSD up for the whole edit — the browser is the surface, the local session is still the engine (until Phase A3 moves the agent server-side).

**How an edit session runs, start to finish:**

1. **Open the viewer** — once the agent has built and served it, open `http://127.0.0.1:8765/` in Chrome and confirm the **● Synced** pill. Keep the SSD mounted the whole session (if it unmounts, the server can't read its files — remount and restart the server).
2. **Name the first act to start on.** A separate Intro act is opt-in, so the first act is whichever one you name.
3. **Work through the cadence — the agent goes first** (SKILL-edit "The cadence"). You set two things, and can change them at any time: whether the agent assembles **one act** before handing back (default) or **the whole film**; and who cuts — **the agent, with its cuts marked in the first pass** (default), **you alone**, or **the agent asking about each cut**. The beats: quick categorize check → **Beat 1** the agent lands one wide pass of the act with its suggested cuts already marked: switch **Show cut quotes in place** off to read its cut, on to see everything else where it would sit, each grey row with **Add back**. Its rubric (how it judged) is in the side panel and every cut is listed in chat → **Beat 2** your notes: add back, cut, reorder, or say what is missing; ask "what else is there?" and the candidates arrive in the Timeline, in position → **Beat 3** once every act is arranged, a second look across the film → **Beat 4** your own pass. The agent does not trim fat inside quotes (that is yours in Final Cut) and does not cut to a running time unless you ask. Every sequenced proposal passes a **cold-read critic** first — a fresh-context subagent that reads the cut exactly as a viewer would (no transcripts, no rationale) and flags Rule-2 breaks; its note rides with the proposal and unresolved catches surface as seam-flags. **You direct; the agent edits.** Give a note in chat and the agent makes the change. Or change something yourself in the viewer to show it what you mean: it shows you the change, asks what you were thinking, and carries the lesson through the rest of its cut. At a pause it reads its lessons back to you one at a time. The session ends when you approve the agent's edit. In the viewer: drag to reorder within the act, **Cut → Cuts**, **Drop → Library**, **✎ Trim**, **Split/Rejoin**, **Point at this** to reference an exact quote. Beats are conversational turns, not UI gates.
4. **Queue an Export when you want to watch a cut.** The viewer's **Export to Final Cut** writes the cut JSON + `export-request.json`; the Edit Agent picks it up on its turn and **launches the FCPXML Agent itself** (Step 4b, via the Task tool), then tells you where the `.fcpxml` landed. Import it with **File → Import → XML**. Each import adds a new copy of the multicams to your library — Final Cut does that on every direct import, and it is expected. If the copies become a problem, `SKILL-fcpxml-params.md` ("Multicam clips on import") describes an optional routine that avoids them.
5. **Watch, then iterate.** Approve the cut, or append notes to `handoffs/review-notes.md` and start round N+1 (loop-back prompt below). Loop 4a ↔ 4b until you approve.
6. **At close** — the Edit Agent writes `edit-agent-lessons-v[N].md`; proceed to Step 5.

**Starting the edit in a fresh session:** follow `EDIT-SESSION-KICKOFF.md` — build the viewer, serve it, then paste the quoted prompt in its step 3 with `<slug>` and `<ssd-root>` filled in, and make its last line name the act you want to start on.

**Loop-back prompt — a fresh session for round 2+, after watching the FCPXML in Final Cut:**

> You are the Edit Agent. Read `documentary-junior-editor/SKILL-edit.md` and follow it exactly. The project folder is `<ssd-root>`, slug `[project-slug]`. This is round [N+1]. Read `handoffs/[project-slug]/edit-handoff-v[N].md`, `handoffs/review-notes.md` (my notes from the FCPXML cut), the latest `handoffs/[project-slug]/trimmed-quotes-v[N].json`, `handoffs/[project-slug]/drafts/edit-session-corrections.md`, and `handoffs/[project-slug]/pipeline-state.json`. Rebuild + re-serve the viewer (the Main edit and its History carry forward); read `handoffs/[project-slug]/edits/<open edit>/current.json` / write `handoffs/[project-slug]/agent-cursor.json` each turn as in round 1. Work the revisions act by act. Save `handoffs/[project-slug]/edit-handoff-v[N+1].md`, `handoffs/[project-slug]/trimmed-quotes-v[N+1].json`, and update `pipeline-state.json`.

**Outputs saved to `handoffs/[project-slug]/` per round:**
- `edit-handoff-v[N].md` — structured handoff for the FCPXML Agent (paper cut state, notes, key files)
- `trimmed-quotes-v[N].json` — the round's timeline of entries with `segments[]` and `membership`, saved by the Edit Agent at round close. (The viewer's **Export to Final Cut** writes its own per-edit file, `trimmed-quotes-<edit>-tight.json`; that is what an export is built from.)
- `[project-slug]_quotes_view.html` — the built viewer served as the app (rebuilt per round; same name across rounds).
- `edits/<edit>/current.json` / `agent-cursor.json` — the live-partner channel (working state ↔ read-acknowledgement). `edits/<edit>/steps/NNN-<who>-<label>.json` — the step history; `edits/<edit>/edit.json` — the edit's name + `forked_from`.

**Viewer Export behavior:** **Export to Final Cut** is one click and exports the Timeline only (cut quotes are never included). It writes the cut JSON per edit (`trimmed-quotes-<edit>-tight.json`) and **queues** `handoffs/<slug>/export-request.json`. The **Edit Agent fulfils it** — on its turn it reads the request and launches the FCPXML Agent itself via the Task tool, then marks the request `built`. No copy-paste, no new session; the viewer does **not** build FCPXML itself.

**At project close (once, not per round):**
- `edit-agent-lessons-v[N].md` — the Edit Agent's own capture of editorial lessons, structural patterns, and schema/tooling gaps from the session (SKILL-edit.md Phase 7, item 5). This is the Edit Agent's own account of the session; Skill Review reads it together with the corrections log, and it stands on its own if Skill Review never runs.

#### Step 4b: FCPXML Agent

**Skill file:** `SKILL-fcpxml.md` (+ `SKILL-fcpxml-params.md` for reference IDs)
**Runs as:** a sub-agent launched by the Edit Agent on a faster model (Task tool, via `export-request.json`) — mostly autonomous. A by-hand run in its own session is for surgical re-runs only

**How generation works:**
- **Branched generation by `clip_type`.** Multicam → `<mc-clip>` references with angle selection (existing). Single-clip → `<asset-clip>` references directly with format, tcFormat, audioRole. Captions match against direct children of `<asset-clip>` in the single-clip case. Mixed projects handled per-interview.
- **Segment-aware clip generation.** Each timeline entry's `segments[]` produces one clip per source segment in entry order. Internal drops within an entry produce gaps in the source-clip play but stay within the entry's clip cluster.
- **Caption-matcher TC-window optimization** is standard practice (±15s buffer per quote).
- **No cut-selection question on an export.** An export is always the Timeline, and the build uses every entry in the file it is given. Only a by-hand run on a round file asks which file to build.
- **Reference FCPXML required for all projects.** The Params Agent must set the reference FCPXML (`Project Sample.fcpxmld`) even on all-multicam projects — `build_fcpxml.py` needs it for the project skeleton. (See Step 2 / SKILL-fcpxml-params.md.)
- **Speaker keys must match the timeline.** Params speaker names come from the Synthesis `speaker` field, not FCPXML media metadata. (See Troubleshooting — a mismatch fails loudly instead of silently dropping clips.)
- **Loud failure exits.** `build_fcpxml.py` exits non-zero on verbatim truncation (a quote sentence fails caption matching — exit 4) or on speaker misses / zero-clip output (exit 6), with a prominent warning block. The output FCPXML is still written either way — non-zero means "written but incomplete," not "no file." `--allow-partial` downgrades these to warnings with exit 0; use it only when Jeff has explicitly said a partial cut is acceptable.
- **`--verify` report (always pass it).** Emits `<output_basename>.verify.json` next to the output: per-speaker clip counts vs. expected, per-entry segment clip counts, clip_type sanity checks, truncated sentences, and act-divider count. The agent reads this report instead of hand-counting clips in the output XML.
- **Title cards, interstitials and context beats are rendered.** Each becomes a titled gap in the timeline for its estimated duration; a context beat reads `[CONTEXT BEAT: <intent>]` until you replace it. Act-boundary divider cards are added automatically as well.

**Starter prompt — by-hand build, only when you run this step in its own session:**

> You are the FCPXML Agent, run by hand with no export request. Read `documentary-junior-editor/SKILL-fcpxml-params.md` and `documentary-junior-editor/SKILL-fcpxml.md` and follow them exactly (the "When run by hand" case). The project folder is `<ssd-root>`, slug `[project-slug]`. Per `handoffs/[project-slug]/pipeline-state.json`, read the latest `handoffs/[project-slug]/fcpxml-params-v[N].md`, `handoffs/[project-slug]/trimmed-quotes-v[N].json`, `handoffs/[project-slug]/act-structure-v[N].md`, and `handoffs/[project-slug]/edit-handoff-v[N].md` if it exists. Run `build_fcpxml.py` with `--verify` and read the `.verify.json` report rather than hand-counting clips. If the script exits non-zero (truncation = exit 4, speaker miss / zero clips = exit 6 — the file is still written), report exactly what failed; do not pass `--allow-partial` without my explicit say-so. Save the output to `XML/imports/[project-slug]_rough_cut_v[N].fcpxml`. Update `handoffs/[project-slug]/pipeline-state.json`.

**Output:**
- On an export: the request's output path, `XML/imports/[slug]_<edit>_<window>_cut.fcpxml`. On a by-hand run: `XML/imports/[project-slug]_rough_cut_v[N].fcpxml`. Either is ready to import into Final Cut Pro.
- `<output_basename>.verify.json` alongside it — the `--verify` report the agent reads to confirm per-speaker/per-entry clip counts, clip_type sanity, and act-divider count

**Done when:** Jeff imports the FCPXML into FCP, watches it, and either approves (proceed to Step 5) or appends notes to `handoffs/review-notes.md` and starts the next edit round (Step 4a, loop-back prompt).

---

### Step 5: Skill Review Agent (post-project)

**Skill file:** `SKILL-review.md`
**Runs in:** a fresh session on the most capable model, after Jeff approves the final cut

**Scope:** everything the project taught. *Editorial:* it reads the session record (the corrections log, the step history, the Edit Agent's lessons), asks you about any lesson whose scope you never gave, proposes each lesson you marked **universal** as an edit to the Edit Agent's instructions — one at a time, for your approval — writes the editing and viewer sections of the project's lessons, and files viewer problems in the roadmap. *Pipeline:* technical issues, system design observations, a Capability Audit, your forward-looking ideas, and the reference-example contribution.

**How the review runs:**
- **Review Legibility:** the agent opens with a "What I'm reviewing" summary (inputs read, inputs absent, checks about to run) and closes by restating what it looked at — the review is not a black box.
- **MANDATORY approval gate (Phase 6):** no SKILL file is written before Jeff approves the specific change. The agent presents the proposed edits in chat one at a time, each as a diff-style before/after, waits for approval or rejection of each before showing the next, and applies only approved edits.
- **Drift linter:** `python3 scripts/lint_skill_drift.py` runs before proposing edits and again after applying them — agent counts, dead file references, retired symbols. All findings must be clean or explicitly acknowledged by Jeff.

**Starter prompt — paste into a fresh session:**

> You are the Skill Review Agent. Read `documentary-junior-editor/SKILL-review.md` and follow it exactly. This project is complete and I've approved the final cut. Start with the Review Legibility summary — tell me what you're reading and which checks you'll run. The project folder is `<ssd-root>`, slug `[project-slug]`. Read the session record: `handoffs/[project-slug]/drafts/edit-session-corrections.md`, the step history under `handoffs/[project-slug]/edits/`, and `handoffs/[project-slug]/edit-agent-lessons-v[N].md`. Review `handoffs/[project-slug]/pipeline-state.json` for the round-by-round trajectory plus the handoff files (the highest version of each, and prior versions only where `pipeline-state.json` shows meaningful re-runs). Editorial lessons first: ask me about any lesson whose scope I never gave, propose each lesson I marked universal as an edit to the Edit Agent's instructions, and file viewer problems in the roadmap. Then the pipeline review — technical issues, system design, the Capability Audit, my forward-looking ideas. One question or proposed edit at a time throughout. Write every section of `lessons-learned.md`. Create `Final_Edit.txt` under `documentary-junior-editor/reference-examples/[project-name]/`, copy the raw transcripts there, move the finished `lessons-learned.md` there, and add the project's row to `reference-examples/INDEX.md`. For skill-file updates: run `python3 scripts/lint_skill_drift.py` first, propose the edits to me one at a time, each as a diff-style before/after, wait for my approval or rejection of each before showing the next, apply only approved edits, then re-run the linter until clean. End with the Push to GitHub block.

**This is the self-learning loop** — every completed project makes the skill smarter for the next one. **Don't skip the commit step that follows** (see [After Session Review](#after-session-review-commit-skill-updates-back-to-github) below) — without it, the lessons stay trapped on whichever machine ran the review.

---

## Quick Reference

| Step | Agent | Runs as | Collaborative? | Key Output |
|------|-------|---------|----------------|------------|
| 0 | Transcription | Main session | Light (speaker confirmation) | .txt transcripts + words .json files + summary |
| 1 | Creative Context | Main session | Yes | act-structure-v[N].md (with Phase 0 Discovery) |
| 2 | Orchestrator | Main session; FCPXML Params + Transcript Agent (×N) run as its sub-agents on a faster model | Light (plan confirmation only) | launches the sub-agents in parallel; validates 4N+1 output files |
| 3 | Synthesis | Main session | Light | merged tagged-quotes-v[N].json |
| 4a | Edit (round N) — viewer served locally or hosted | Main session, or a fresh Edit session | Yes — heavy (live viewer app) | trimmed-quotes-v[N].json + edit-handoff-v[N].md at round close; trimmed-quotes-<edit>[-tight].json on each Export |
| 4b | FCPXML (round N) | Sub-agent of the Edit Agent, on a faster model | None on an export (launched by the Edit Agent) | [slug]_<edit>_<window>_cut.fcpxml + .verify.json report |
| ↺ | (Jeff watches; loops 4a → 4b until approved) |  |  |  |
| 5 | Skill Review | Fresh session | Yes (one question or proposed edit at a time) | lessons-learned.md; approved skill edits; viewer roadmap entries; reference-examples/[project]/ + INDEX row |

The main session runs on the most capable model available (Opus class); the sub-agents run on a faster model (Sonnet class).

`pipeline-state.json` in `handoffs/[project-slug]/` tracks current versions and dependency edges throughout. Stale-state warnings surface when an agent starts its step.

---

## After Session Review: Commit Skill Updates Back to GitHub

The Skill Review Agent (Step 5) often produces changes to skill files, reference examples, or `CHANGELOG.md` — Jeff-approved per the Phase 6 gate, drift-linted before and after. **These changes need to be committed back to GitHub** so the next project — and any other machine you run on — picks them up automatically via the freshness check at the start of the next session.

If you skip this step, the lessons learned from this project stay trapped on whichever machine ran the review. The next project's agent will read stale skill files and make the same mistakes again.

From the `documentary-junior-editor/` folder where the review ran:

```bash
git status                                      # see what changed
git diff CHANGELOG.md SKILL*.md editing-session-guide.md   # review the edits
git add CHANGELOG.md SKILL*.md editing-session-guide.md \
        reference-examples/INDEX.md reference-examples/[project-name]/
git add <any other file the review changed: quotes-viewer-roadmap.md, a script, …>
git commit -m "vX.Y: brief description of what changed"
git push
```

Compare `git status` with what you added: every file the review changed must be in the commit. List files explicitly; never `git add -A`.

The `commit-skill-changes` helper at the repo root is not this path: it only works after its `SSD_DIR` line is pointed at the current project's `documentary-junior-editor/` folder, and it does not copy `reference-examples/`.

If you're committing from the SSD copy and `git fetch` errors with `bad object refs/Icon?`, the SSD's `.git/` has macOS Finder icon artifacts in it. Clean them up first:

```bash
find .git -name 'Icon?' -delete
```

(If `find` complains about permissions, prefix with `chflags -R nouchg .git/`.)

After pushing, on the **other** machine where this repo is cloned, pull to bring it in sync:

```bash
cd ~/Desktop/documentary-junior-editor   # or whichever copy didn't run the review
git pull
```

---

## Troubleshooting

**Transcription Agent fails with "AssemblyAI API key file is missing":** Create `documentary-junior-editor/.env` on this Mac with one line: `ASSEMBLYAI_API_KEY=<your-key>`. Get the key from https://www.assemblyai.com/app/account. The `.env` file is gitignored, so it doesn't travel via `git clone` — but it does travel via `cp -R` from your Desktop clone to a new project SSD.

**Claude cannot read the project drive:** grant the Claude app Full Disk Access in System Settings → Privacy & Security, then quit Claude entirely (Cmd+Q) and relaunch.

**Transcription returns 403 Forbidden from AssemblyAI:** The key in `.env` is invalid, revoked, or has hit a quota. Rotate the key in the AssemblyAI dashboard, update `.env`, re-run.

**SSD disconnect / reconnect mid-session — agents keep asking for folder access:** The session's permission grant to the project folder is tied to the mount. If you unmount and remount the SSD partway through the pipeline, every subsequent agent session will need you to re-select the workspace folder, and any in-flight tool calls may fail. **Keep the SSD continuously mounted across the pipeline.** If a remount is unavoidable, expect to re-grant folder access on each agent's first turn, and verify the project's `pipeline-state.json` is intact before continuing.

**Transcription Agent skips files unexpectedly:** It skips audio files that already have a matching .txt in `transcripts/text/`. To force re-transcription, delete or rename the existing .txt first.

**Creative Context Agent says "audio detected without transcripts":** Tell the agent to run the transcription (Step 0) now, then carry on with Creative Context.

**Creative Context Discovery doesn't find Drive/Gmail content:** Check that the Google Drive and Gmail MCP connectors are connected in Claude Code. If not, connect them or paste the relevant docs manually — Discovery falls back gracefully.

**Transcript Agent or Synthesis Agent surfaces a stale-state warning:** An upstream agent has run since this agent last did. Either re-run from the upstream version (the warning's recommendation), or proceed with the mismatch acknowledged. The warning includes both options.

**Synthesis Agent flags missing files:** Each speaker needs four `-v[N]` files in `handoffs/[project-slug]/`. Ask the agent to re-run the Orchestrator for only the flagged speaker (Step 2, "Re-run patterns"), then run Synthesis again.

**Edit Agent's first pass shows no cut quotes, or nothing but cut quotes:** each act should arrive as one wide pass with the agent's cuts marked. If **Show cut quotes in place** reveals nothing more, the agent built only a tight cut and you cannot see what else there was; if almost nothing is cut, it has not done the cutting. Tell it which.

**Edit Agent abbreviates quotes in chat:** full quote text should be inlined on first reference. If the agent is consistently abbreviating, remind it of the first-reference-inlined contract in `SKILL-edit.md`.

**Agent seems out of sync with the viewer:** the agent should read `handoffs/<slug>/edits/<open edit>/current.json` at the top of every turn and write `agent-cursor.json` (which clears the staleness pill). If the pill stays amber after you message it, the agent skipped the read — remind it of the live-partner contract in `SKILL-edit.md`. If the top-bar pill shows **Offline**, the app server isn't running, so the agent can't see edits at all.

**Viewer shows "Offline" or Chrome says "This site can't be reached":** `viewer_save_server.py` serves the viewer AND the data from the project SSD, so it only runs while that SSD is mounted. If the drive unmounts mid-session the server dies and the live channel goes dark. Keep the SSD mounted for the whole Edit session; if it drops, remount it and restart the server (`python3 scripts/viewer_save_server.py --serve <…_quotes_view.html> --root <ssd-root>`), then reopen `http://127.0.0.1:8765/`. Edits, steps and `current.json` are on disk, so a restart re-serves them — nothing is lost. A rebuild or refresh never drops work either: the page loads the on-disk `current.json` over its baked entries.

**An edit or step is missing from the chip / History:** the viewer reads them live from `handoffs/<slug>/edits/` via the server's `/edits`. Run `python3 scripts/edits_store.py list --root <ssd-root> --slug <slug>` to see what is on disk. Legacy `editing-versions/` rounds, checkpoints and named cuts are migrated into `edits/` the first time the build runs on the project (rounds + checkpoints → steps of the Main edit; named cuts → alternative edits); the old files stay where they were.

**"Claude updated this edit" banner appeared:** the agent landed a proposal (`edits_store.py propose`); it is now the working state and the step before it is in History — View it there if you want to compare, Restore it if you prefer it.

**FCPXML Agent generates wrong clip references for a single-clip interview:** Check that `fcpxml-params-v[N].md` has `clip_type: single_clip` for that interview (FCPXML Params Agent should detect this automatically; if it didn't, re-run with explicit instruction). The FCPXML Agent branches on `clip_type` per interview.

**FCPXML caption matcher times out on long interviews:** The matcher narrows its search to a TC window (`_narrow_caption_search_window` in `generate_fcpxml.py`, ±15s buffer around each segment's `startTC`/`endTC`), so no manual caption pre-trimming is needed on any project. If a timeout happens, either that narrowing has regressed or the TCs in `tagged-quotes-v[N].json` are missing/unparseable — open the JSON and verify the source pool has populated `startTC`/`endTC` per segment. If TCs are absent, the matcher falls back to a full-range scan and is slow accordingly; flag it to Jeff rather than hand-narrowing.

**Multi-speaker output FCPXML has missing or wrong-speaker clips:** Each speaker's captioned FCPXML has its own resources block, and they typically all start at `r2`. `build_fcpxml.py` resolves the collision automatically by merging per-speaker resources with dynamic ID remap (first speaker alphabetical keeps its IDs; subsequent speakers shift above the high-water mark). If you see a warning like "speaker 'X' source has no `<resources>`; skipping in merge", that speaker's source FCPXML is malformed — re-export from FCP. If clips reference the wrong speaker after import, check the FCPXML Params handoff for matching `Media Ref IDs` / `Asset Ref IDs` against the speaker filenames in `XML/exports/`.

**Output FCPXML has very few clips, or zero:** The most common cause is a speaker-name mismatch between `fcpxml-params-v[N].md` and the timeline — `build_spine()` does an exact dict lookup on speaker name, so wrong/short/legacy names (e.g. params `Isiah` / `Mike & Janna Stern` vs. timeline `Isaiah Allen` / `Jana Stern` / `Mike Stern`) drop those speakers' clips. The script exits non-zero (exit 6) with a prominent warning block naming the zero-clip speakers, and the `--verify` report lists per-speaker clip counts — if speakers ever drop *silently*, that is a regression to report. Relatedly, an ambiguous speaker-source-file match (`find_speaker_fcpxml`'s fuzzy fallback hitting multiple files) errors listing the candidates instead of silently binding the first sorted hit. The fix: the Params Agent must use the canonical `speaker` values from `tagged-quotes-v[N].json`, not FCPXML `<media name=...>` metadata (SKILL-fcpxml-params.md). Re-run FCPXML Params with corrected keys, or normalize names before generating.

**Act-boundary title cards stack at the start of the timeline instead of at act positions:** Divider offsets track cumulative spine duration, and `parse_act_structure()` recognizes non-"Act"-prefixed headings (Intro/Opening/Epilogue etc.), so dividers land at their act boundaries; confirm the act-divider count in the `--verify` report. If you see stacking, it is a regression — report it, don't strip dividers by hand.

**Duplicate multicams appear in the FCP library after importing an FCPXML:** expected. Final Cut creates a new copy of each multicam on every direct XML import, whatever the file says; it is not a build fault. What matters is that the copies arrive with your corrections: if you have changed a multicam (audio, angles) since the per-interview XMLs were exported, re-export them and re-run FCPXML Params before the next build. To import with no duplicates at all, use the optional Wash routine in `SKILL-fcpxml-params.md` ("Multicam clips on import").

**`build_fcpxml.py` won't run / "no reference FCPXML":** The `## Reference FCPXML` field in `fcpxml-params-v[N].md` is blank or says "no single_clip interviews." The reference (`Project Sample.fcpxmld` in `XML/`) is required for *every* project — it supplies the project skeleton regardless of clip type. Re-run the Params Agent so it sets the field, or fill it in by hand from the sample XML in `XML/`.

**FCPXML won't import into FCP:** `library_location`, `event_name`, and `event_uid` in `fcpxml-params-v[N].md` must match the destination FCP library — the FCPXML Params Agent extracts these from each speaker's source FCPXML, so a mismatch usually means the source FCPXMLs were exported from a different library than the one you're importing into. Re-export the captioned interviews from the destination library and re-run the FCPXML Params Agent. Multicam recognition on re-import relies on the `<media uid=...>` attribute being stable across exports (FCP keeps these stable on the source multicams).

**`git fetch` fails on the SSD with `bad object refs/Icon?`:** Finder icon artifacts in `.git/`. See the cleanup snippet in [After Session Review](#after-session-review-commit-skill-updates-back-to-github).

---

*Editing Session Guide — documentary-junior-editor. Version history is in `CHANGELOG.md`.*
