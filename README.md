# documentary-junior-editor

## What this is

This is the editing skill for Storyboard Films: a set of instruction files and
scripts that Claude follows to turn documentary interview audio into an edited
paper cut and an import-ready Final Cut Pro timeline. The work is split across
nine agents, each with its own instruction file, and Jeff makes every creative
decision along the way. Every step runs in Claude Code; by default one Claude
Code session runs the whole pipeline. An automated version (n8n + the Claude
API) is planned and would use the same files.

## Start here

1. `START-HERE.md` — where things stand right now and the one next action.
   Read this first when coming back after a break.
2. `editing-session-guide.md` — how to run a project from start to finish.
3. `SKILL.md` — the master index: the two Cardinal Rules, the pipeline, the
   folder layout. Claude reads it at the start of every session.

## Setting up on a Mac

The working copy of this repo lives at `~/Desktop/documentary-junior-editor`.

**Once per Mac**

1. Install the Python packages. Transcription needs the first two
   (`start-editing` installs them if they are missing); the spreadsheet
   scripts need `openpyxl`.

   ```bash
   pip3 install assemblyai python-dotenv openpyxl
   ```

2. Make sure Node is installed (`node --version` prints a version). The quote
   viewer build uses it; nothing needs installing with npm.

3. Create the `.env` file with your AssemblyAI key. The key comes from
   https://www.assemblyai.com/app/account. The file is gitignored, so it stays
   on this Mac.

   ```bash
   echo 'ASSEMBLYAI_API_KEY=<your-key-here>' > ~/Desktop/documentary-junior-editor/.env
   ```

4. If Claude cannot list or read a project folder on an external drive, give
   the Claude app Full Disk Access: *System Settings → Privacy & Security →
   Full Disk Access*, add Claude, switch it on, then quit and relaunch Claude.

5. Have Chrome installed. The quote viewer is a local web app that opens there.

**For each new project**

1. Pull the latest skill (see the last section), then copy the whole
   `~/Desktop/documentary-junior-editor` folder into the project folder on the
   project drive as `documentary-junior-editor/`. Always copy from this repo,
   never from an older project folder.
2. Put the project's files in place: interview audio in `transcripts/audio/`
   (or finished transcripts in `transcripts/text/`), and in `XML/exports/` one
   captioned `.fcpxml` per interview plus one sample narrative XML.
3. Open a Claude Code session on the project folder and start.
   `editing-session-guide.md` has the opening prompt.

`SKILL.md`, "Setting Up a New Project", is the full version of these steps.

## What's in this folder

### Agent instruction files

| File | What it is |
|---|---|
| `SKILL.md` | Master index. Read first. |
| `SKILL-transcription.md` | Transcription Agent: audio to transcripts. |
| `SKILL-creative-context.md` | Creative Context Agent: gathers project context, proposes the act structure for Jeff's approval. |
| `SKILL-orchestrator.md` | Orchestrator Agent: launches the two agents below in parallel and checks what they write. |
| `SKILL-transcript.md` | Transcript Agent: one per interview; tags every quote against the act structure. |
| `SKILL-fcpxml-params.md` | FCPXML Params Agent: pulls the technical settings out of the source Final Cut XMLs. |
| `SKILL-synthesis.md` | Synthesis Agent: merges the per-interview results into one set of tagged quotes. |
| `SKILL-edit.md` | Edit Agent: works with Jeff act by act in the quote viewer to select, trim and order the cut. |
| `SKILL-edit-ref-viewer.md`, `SKILL-edit-ref-data-model.md`, `SKILL-edit-ref-export-handoff.md`, `SKILL-edit-ref-cloud-loop.md` | Edit Agent reference files: running the viewer, the data format, export and round-close documents, hosted-viewer sessions. |
| `SKILL-fcpxml.md` | FCPXML Agent: builds the Final Cut Pro timeline file from the cut. |
| `SKILL-review.md` | Skill Review Agent: at project close, carries lessons into the skill and adds the project to the reference examples. |
| `SKILL-edit-pipeline.md` | Frozen. Do not run it or copy from it. |

### Guides and status

| File | What it is |
|---|---|
| `START-HERE.md` | Current state and the next action. |
| `editing-session-guide.md` | Step-by-step guide to running a project. |
| `EDIT-SESSION-KICKOFF.md` | How to start the Edit step in a fresh Claude Code session. |
| `CHANGELOG.md` | The history of changes to the skill. |
| `quotes-viewer-roadmap.md` | The queue of change requests for the quote viewer. |
| `viewer-development-prompt.md` | Launch prompt for a Claude Code session that works on the quote viewer itself. |
| `start-editing` | One-command launcher: checks the project folder and the key, then transcribes any audio that has no transcript. |
| `commit-skill-changes` | Helper script for copying skill changes from a project drive. Not the standard way to commit; see `SKILL-review.md`, "Push to GitHub". |
| `.claude/settings.json` | Shared Claude Code setting that points each new session at `START-HERE.md`. |

### Reviews and planning documents

| File | What it is |
|---|---|
| `skill-review-2026-06-10.md` | Review of the whole skill system, with a checklist of findings. |
| `skill-review-2026-11-30.md` | Design review of the agent files other than the Edit Agent's, with a fixed/open checklist. |
| `session-hardening-2026-07-02.md` | Register of the issues raised in one edit session and the fix for each. |
| `session-issues-2026-04-07.md` | Issues log from building the transcription script. |
| `edit-session-notes-clc-2026-08-10.md` | Skill and tooling adjustments proposed after one project's first edit session. |
| `saas-readiness-review-2026-07-02.md` | Assessment and plan for moving the system to an online application. |
| `SPEC-viewer-edit-redesign.md` | Design spec for the persistent quote viewer and the act-by-act Edit Agent. |
| `SPEC-pipeline-v4.md` | Draft pipeline architecture spec. Background reading only. |

### `scripts/`

| Script | What it does |
|---|---|
| `transcribe.py` | Sends audio in `transcripts/audio/` to AssemblyAI; saves transcripts to `transcripts/text/` and word timings to `transcripts/words/`. Skips files already done. |
| `fill_timecodes.py` | Fills in segment and quote timecodes from the word timings. |
| `validate_timecodes.py` | Checks tagged quotes for broken timecodes. |
| `build_quotes_viewer.py` | Builds the quote viewer: one self-contained HTML file with the project's data inside. |
| `quotes_viewer_template.jsx` | The viewer's source code. |
| `compile_jsx.js` | Compiles the viewer source during the build (needs Node; uses `vendor/`). |
| `viewer_save_server.py` | Serves the built viewer in Chrome and saves what it writes to the project folder. |
| `edits_store.py` | The viewer's on-disk edits and step history; also the commands the Edit Agent uses to snapshot and propose. |
| `verify_verbatim.py` | Checks that every word in a cut is verbatim from its source quote (Cardinal Rule 1). |
| `editcuts_to_segments.py` | Converts a viewer export into the form the FCPXML build reads. |
| `build_fcpxml.py` | Builds the Final Cut Pro timeline file from the cut, the params file and the act structure. |
| `generate_fcpxml.py` | The FCPXML functions `build_fcpxml.py` calls; can also build from a spreadsheet's Paper Cut tab. |
| `extract_fcpxml.py` | Pulls plain `.fcpxml` files out of Final Cut's `.fcpxmld` packages. |
| `generate_quotes.py` | Template script for an All Quotes spreadsheet tab. |
| `add_edit_tab.py` | Adds a Paper Cut tab to a quotes spreadsheet. |
| `lint_skill_drift.py` | Checks the skill files for drift: wrong agent counts, references to missing files, retired instructions. |
| `test_*.py` | Regression tests for the scripts above (eight files). |
| `_gen_ibew_act1.py`, `_gen_ibew_act2.py` | One-off generators written for a single project; see the files. |
| `test-fixtures/`, `mockups/`, `vendor/` | Sample data for the tests and the viewer; approved viewer mockups; copies of React and Babel so the viewer builds and runs offline. |

### Other folders

| Folder | What it is |
|---|---|
| `reference-examples/` | Finished past projects the agents learn from. `INDEX.md` lists them by type; each folder holds `Final_Edit.txt` and `lessons-learned.md`, and most hold `transcripts/`. |
| `design-samples/` | Sample Final Cut XMLs used as fixtures (`single-clip/`). |
| `archive/` | Retired agent files, kept for reference. Do not run them. |

## Checking your changes

After changing any skill file or script, run the drift linter and then the
tests from the repo root. The linter should print `DRIFT LINT: clean`; any test
that fails says what failed.

```bash
cd ~/Desktop/documentary-junior-editor
python3 scripts/lint_skill_drift.py
for t in scripts/test_*.py; do python3 "$t" || echo "FAILED: $t"; done
```

## Keeping the skill up to date across Macs and project drives

**Before copying the skill to a project drive,** run `git pull` in
`~/Desktop/documentary-junior-editor`.

**After a project's Skill Review, commit and push** so the changes reach every
Mac before the next project. Add each changed file by name; never `git add -A`.

```bash
cd ~/Desktop/documentary-junior-editor
git status
git add <each changed file, listed by name> reference-examples/[project-slug]/ reference-examples/INDEX.md
git commit -m "brief description of what changed"
git push
```

Then run `git pull` on each other Mac. The full steps are in `SKILL-review.md` ("Push to GitHub") and the section
"After Session Review" in `editing-session-guide.md`.
