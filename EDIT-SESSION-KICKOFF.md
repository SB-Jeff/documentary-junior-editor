# Edit-stage kickoff

How to start the **Edit Agent + live viewer** in a fresh Claude Code session, on a
project whose earlier steps are already done. See `SKILL-edit.md` for how the edit
itself runs.

## When to use
When the edit starts in its own session: coming back to a project on another day,
or after an earlier session's context was summarized. (When the whole pipeline has
run in one session, the agent builds and serves the viewer itself and carries
straight on; you do not need this file.) The Transcript, Synthesis, Creative Context
and FCPXML Params steps must have written their handoffs to the project folder.

## Prereqs
- Upstream handoffs are on the mounted SSD under `<ssd-root>/handoffs/` (slugged
  subdir `<ssd-root>/handoffs/<slug>/` or flat — the build handles both):
  `tagged-quotes-v*.json`, `act-structure-v*.md`, `creative-brief-summary-v*.md`,
  `transcript-summary-v*.md`, `orphan-quotes-v*.md`.
- This repo checked out on **`main`**, pulled current.
- Python 3 and Node available (the build inlines vendored React + compiles the
  JSX via `scripts/vendor/@babel/standalone`).

## 1 — Build the viewer
```
python3 scripts/build_quotes_viewer.py \
  --slug <slug> \
  --ssd-root <ssd-root> \
  --output <ssd-root>/handoffs/<slug>/<slug>_quotes_view.html \
  [--client "Client Name"] [--project "Project Name"]
```
Reads `<ssd-root>/handoffs/<slug>/` and falls back to flat `<ssd-root>/handoffs/`.
`--client` / `--project` set the header eyebrow ("Client · Project" over the edit
name); omit to fall back to the derived title.

## 2 — Serve it as the persistent app
```
python3 scripts/viewer_save_server.py \
  --serve <ssd-root>/handoffs/<slug>/<slug>_quotes_view.html \
  --root <ssd-root>
```
Open **http://127.0.0.1:8765/** in Chrome. The strip's pill reads **● Synced**
when the viewer is autosaving `handoffs/<slug>/edits/main/current.json` — the
channel the agent reads each turn. Leave this running for the whole session.

## 3 — Start the Edit Agent (a fresh Claude Code session, on the branch)
Paste this to a new session:

> You are the Edit Agent for the documentary-junior-editor pipeline. Read
> `SKILL-edit.md` end-to-end and follow it
> exactly — the act-by-act live-partner flow. Open its `SKILL-edit-ref-*.md`
> reference files at the points it names.
>
> Project slug: `<slug>`. Handoffs are on the mounted SSD at
> `<ssd-root>/handoffs/`. The viewer is already built and served at
> http://127.0.0.1:8765/ (app server running, `--root <ssd-root>`).
>
> Each turn: first read `handoffs/<slug>/edits/<open edit>/current.json` (main
> unless my edit chip says otherwise) to see my current cut, then write your
> read-acknowledgement to `handoffs/<slug>/agent-cursor.json`
> (`{ "read_at": "<ISO now>", "message": "<one line>" }`) so my staleness pill
> clears. Versioning is yours to write: when I say "move to Act N" snapshot my
> step (`scripts/edits_store.py snapshot --who jeff --label "..."`), and land
> every proposal with `scripts/edits_store.py propose` — it becomes a step and my
> viewer adopts it live (no rebuild, no reload). Work one act at a time (unless
> I ask for a rough pass through the whole film), you
> first: present your categorization and flag low-confidence tags; then build
> the act as one wide pass with your suggested cuts already marked in place
> (each cut `loose` with its reason, left where it sits), a visible
> `agent_note` for every plausible quote you leave out altogether (`by_num`
> and `seam_flags` ride in the proposal file — no rebuild), and your rubric in
> `edit-guidance.json`; list every cut you make; refine with me until I call
> the act done. Do not trim fat inside quotes (that is mine in Final Cut) and
> do not cut to a running time unless I ask. When I give you a note, make
> the change yourself. When I change something in the viewer, show me the
> change and ask what I was thinking before you draw a lesson from it, then
> apply it to the rest of your cut — the goal is an edit of yours that I
> approve.
> When I queue an export (`handoffs/<slug>/export-request.json`, status
> "requested"), launch the FCPXML Agent yourself via the Task tool per
> `SKILL-fcpxml.md`, save the `.fcpxml`, set the request status to "built", and
> tell me where it landed. Preserve both Cardinal Rules.
>
> Start with [the act I name — a separate Intro exists only if we agreed one].

## Standing rules (v5.16)
- **Never open the served viewer in the agent's own browser.** Jeff's Chrome tab is the
  one instance; the agent verifies proposals by reading `edits/<edit>/current.json` and
  the step files. (Two instances alternated overwriting the live file on Valley Outreach.)
- **Log Jeff's corrections as they happen** to `handoffs/<slug>/drafts/edit-session-
  corrections.md`; re-read it and restate them at every act hand-off (health check).
- **One session** from transcription through the edit is the default; fresh session at the
  export if the harness has summarized.

## Notes / known frictions
- **Live loop:** you edit in the viewer → it autosaves `edits/<edit>/current.json`
  → you message the agent in chat → it reads state + writes `agent-cursor.json`
  (pill flips green) → it responds. Its proposals land as steps you see within
  seconds (banner + History). No copy-paste, no new session.
- **Versions (v5.15):** one Main edit, always saved. **History** = the steps the
  agent writes as you move act to act ("Claude: Act 1 proposal", "Jeff: Act 1
  revision") — View any step read-only, Restore it as a new step. **Save as**
  forks an alternative edit; the agent assists on whichever edit is open.
- **Everything the agent sends is live — no rebuild, no reload.** Its
  left-out notes and seam flags ride in each proposal (`by_num`, `seam_flags`
  in the proposal file), like cuts, trims, splits and steps.
- **Cut quotes stay in the Timeline** as grey rows where they were, each with
  **Add back**, while **Show cut quotes in place** is on; each act header
  shows how many are cut.
- **Export** never leaves the session: the viewer queues `export-request.json`;
  the Edit Agent fulfils it by launching the FCPXML Agent (Task tool).
- The live loop is validated (H+S IBEW 2026-06-30; hosted §7 test 2026-07-17)
  and merged to `main` — this doc is now the standing kickoff, not a test plan.
