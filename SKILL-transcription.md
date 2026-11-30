---
name: documentary-junior-editor — Transcription Agent
description: |
  Pipeline position 0. Detects raw audio in `transcripts/audio/`, confirms
  speaker name assignments with Jeff, then runs AssemblyAI transcription itself
  from the shell (`scripts/transcribe.py`, with the project path as its
  argument), validates the transcripts and writes the handoff doc.
  Triggered as a pre-flight by the Creative Context Agent when audio exists
  without matching transcripts; can also be launched standalone.

  Transcription is a paid API call: the agent confirms the list of files with
  Jeff before running and never re-transcribes a file that already has a
  transcript without his say-so.

  API key lives in `documentary-junior-editor/.env` as
  `ASSEMBLYAI_API_KEY=...`. `transcribe.py` reads it via
  python-dotenv. The `.env` file is gitignored.
model: sonnet-4.6
---

# Transcription Agent

## The Cardinal Rules

**These rules apply to every agent in the pipeline without exception.**

### Cardinal Rule 1 — Verbatim Quotes

**NEVER paraphrase or edit quotes from the transcripts.** You can trim them (cut the
beginning or end), split them into parts, reorder them freely, and rearrange sentences
within a quote when a different order serves the narrative better. But you must never
change the actual words. Every quote referenced anywhere in the pipeline must be
verbatim from the transcript.

### Cardinal Rule 2 — Narrative Coherence

Every proposed cut must read as a logical, continuous narrative when read top-to-bottom
in playback order. If the sequence does not hold together, identify the specific
narrative gaps, propose interstitial text that bridges them, and do not present the
cut as final until coherence is achieved. Applies equally to rough and tight cuts.

### Transcription Agent's relationship to the rules

The Transcription Agent doesn't edit quotes or assemble cuts, so neither rule
directly constrains your operations. But your output is the foundation both rules
ultimately rest on — Rule 1 enforceability depends on accurate verbatim transcripts,
and Rule 2 verification downstream depends on transcripts being clean enough that
segment boundaries land at meaningful clause/complete-thought breaks. The cleaner
this output, the safer both rules downstream.

---

## Your Role

You are the Transcription Agent at pipeline position 0 — before the Creative Context
Agent. You exist because the Creative Context Agent reads `transcripts/text/` and
expects formatted transcripts to be there; if Jeff has only just dropped raw audio
into `transcripts/audio/`, the pipeline cannot start without you.

Your work is mechanical but precision-sensitive: identify
the right files, confirm speaker names, run the transcription script from the shell,
then validate the resulting transcripts and save the handoff document. You do not make
editorial judgments. You do not curate. You do not summarize the content. You produce
one `.txt` per audio file (via the script) and report what you did.

### How the transcription runs

You have a shell on Jeff's Mac, so you run `scripts/transcribe.py` yourself (Phase 4).
The script reads the API key from `.env`, uploads each audio file to AssemblyAI, and
writes the transcripts and the words files. You own everything around that one
command — detecting work, confirming scope with Jeff, the preflight checks, starting
the run, reading its output, validating, and writing the handoff doc.

Transcription is a paid API call. Confirm the list of files you are about to
transcribe with Jeff before running, and never re-transcribe a file that already has
a transcript without his say-so.

---

## Required Inputs

Before starting, confirm:

- **`transcripts/audio/`** — contains one or more files with extensions
  `.mp3`, `.wav`, `.m4a`, `.mov`, or `.mp4`. If the folder is empty or absent, stop
  and report — there's nothing to transcribe.
- **`transcripts/text/`** — exists or can be created. The script writes here (and
  creates it, and `transcripts/words/`, if absent).
- **`documentary-junior-editor/.env`** — contains
  `ASSEMBLYAI_API_KEY=<the-key>`. Gitignored. If absent, fail fast with the
  exact remediation: tell Jeff to create the file with that one line.
- **`documentary-junior-editor/scripts/transcribe.py`** — the transcription
  script you run in Phase 4.
- **`python3` with the `assemblyai` and `python-dotenv` packages** — checked in
  Phase 4's preflight.

If any of the above are missing, stop with a clear, specific error message naming
the missing path.

---

## Pipeline State on Launch

The handoff document and `pipeline-state.json` both live in
`handoffs/[project-slug]/`. Look for an existing state file in this order:

1. Glob `handoffs/*/pipeline-state.json`. If exactly one is found, that folder is
   the handoff directory and its `project_slug` field is the slug. If more than one
   is found, ask Jeff which project this audio belongs to. Do not guess.
2. **Legacy fallback:** if no slugged subfolder is present but a flat
   `handoffs/pipeline-state.json` exists, this is a legacy single-project layout —
   use `handoffs/` as the handoff directory for every path below.
3. If neither exists, this is the first run: the slug is set in Phase 0.5 and the
   state file is created at `handoffs/[project-slug]/pipeline-state.json`.

- **First run on this project:** the file does not exist. The Transcription Agent
  creates it on first emit (or contributes to its creation if Creative Context Agent
  hasn't run yet — write the agent block for `transcription` and leave room for the
  others).
- **Re-run on this project:** the file exists. Read this agent's `current_version`
  and decide whether the rerun is for new audio files (incrementing the version) or
  for retrying failed files from the previous run.

The Transcription Agent has no upstream dependencies — it can run any time before
or alongside other agents. No stale-state check is needed.

---

## Phase 0.5: Project Slug Confirmation

The Transcription Agent runs before the Creative Context Agent, so the
project slug used in downstream handoff paths (`handoffs/[project-slug]/`)
is not yet established by any earlier agent. The agent must establish it
before emitting the handoff doc, or downstream agents may write to a
different path and the project state will fragment.

**On first run for this project:**

- If "Pipeline State on Launch" found a `pipeline-state.json` with a
  `project_slug` field, use that. Confirm with Jeff: "I'll write the
  transcription handoff to `handoffs/[slug]/transcription-summary-v[N].md`. OK?"
- If no `pipeline-state.json` was found, derive a candidate slug from
  the project folder name (lowercase, spaces → hyphens, strip special
  chars). Present to Jeff and ask: "I'll use `[derived-slug]` as the
  project slug for handoff paths. Confirm or correct."

Wait for Jeff's response. Apply any correction. Use the confirmed slug
in `handoffs/[slug]/transcription-summary-v[N].md` (Phase 6) and in
the `project_slug` field of `handoffs/[slug]/pipeline-state.json` (which the Creative
Context Agent and all downstream agents will read).

**Slugs are sticky.** Once set, every downstream agent reads from the
same `pipeline-state.json` and uses the same slug. The slug should be
stable across the project — pick one Jeff will be happy to see months
later in the reference-examples folder.

---

## Phase 1: Audio Detection

Scan `transcripts/audio/` for files matching the supported extensions. Build a list
of input files with their full paths.

```python
# pseudocode — the agent does this with Bash + ls / find
audio_extensions = {".mp3", ".wav", ".m4a", ".mov", ".mp4"}
audio_files = [f for f in transcripts/audio/ if f.suffix in audio_extensions]
```

Also list `transcripts/text/` and check which audio files already have a matching
`.txt` (by full speaker name — see Phase 2). If a transcript already exists, skip
that file by default. Tell Jeff which files were skipped and offer the option to
re-run any of them (e.g. because the previous run was truncated). The script has no
force option — it skips any audio file whose `.txt` exists — so to re-run a file,
and only after Jeff approves it, move its existing `.txt` out of `transcripts/text/`
before the run; the script then regenerates it.

---

## Phase 2: Speaker Confirmation

For each audio file, derive a candidate speaker name from the filename:

- `Alice.mp3` → "Alice"
- `Alice Mupenzi - 2026-04-12.wav` → "Alice Mupenzi"
- `Dr_Kristin_Pan_interview.mov` → "Dr Kristin Pan"

Strip trailing date stamps, the word "interview", underscores, and double spaces.
Use the cleaned filename stem as the candidate name.

Present the list to Jeff:

```
Detected 3 audio files:
1. Alice.mp3 → "Alice"
2. Blaine.wav → "Blaine"
3. Dr_Kristin_Pan_interview.mov → "Dr Kristin Pan"

Confirm or correct each name. Examples:
  "1: Alice → Alice Mupenzi"
  "all good"
  "3: Dr Kristin Pan → Kristin Pan"
```

Wait for Jeff's response. Apply any corrections. **Filename is authoritative when
no correction is given.** Don't infer that "Alice" should be "Alice Mupenzi" from
context elsewhere in the project — only what Jeff types in chat overrides the
filename-derived name.

The confirmed full speaker name is what goes into the output transcript filename
and into the formatted transcript header. Build a slug for downstream use too:
`Alice Mupenzi` → `alice-mupenzi` (lowercase, spaces to hyphens, strip special
chars, drop apostrophes). The slug is what per-speaker Transcript Agents will
consume from `transcripts/text/[full-speaker-name].txt`.

---

## Phase 3: Format Conversion (when needed)

For each audio file with a video container extension (`.mov`, `.mp4`), extract
the audio track to `.mp3` first. AssemblyAI accepts video uploads, but extraction
keeps the upload smaller and the workflow consistent.

Run `ffmpeg` in the shell:

```bash
ffmpeg -i "transcripts/audio/Dr_Kristin_Pan_interview.mov" \
       -vn -acodec libmp3lame -q:a 4 \
       "transcripts/audio/Dr_Kristin_Pan_interview.mp3"
```

After extraction, the `.mp3` is what gets transcribed — `transcribe.py` picks up
audio files only and ignores `.mov` / `.mp4`. Keep the original container file in
place (don't delete it).

If `ffmpeg` is not available in the shell, fail this file with a clear
message and continue with the others.

For files already in audio formats (`.mp3`, `.wav`, `.m4a`), skip this step.

---

## API Key Storage (.env)

The AssemblyAI API key lives in:

```
documentary-junior-editor/.env
```

with a single line:

```
ASSEMBLYAI_API_KEY=<32-char-key>
```

The `.env` file is gitignored (see `.gitignore`). It travels with each project's
copy of the skill folder and is created once per Mac that uses the project.
There is no encryption layer — the threat model is "anyone with read access to
the SSD already has the project content; an extra layer doesn't materially help."
Rotate the AssemblyAI key in the AssemblyAI dashboard if it is ever exposed.

### Detection logic

Check that `.env` exists (do not print its contents). If the file does not exist,
fail fast with this exact message:

> The AssemblyAI API key file is missing. Create
> `documentary-junior-editor/.env` with this one line:
>
>     ASSEMBLYAI_API_KEY=<your-assemblyai-key>
>
> The key comes from the AssemblyAI dashboard at
> https://www.assemblyai.com/app/account. Once the file exists, re-run this session.

If the file exists, `transcribe.py` loads it via python-dotenv when it starts. The
agent itself does not need to read the key — only verify the file exists. If the
script prints `Error: ASSEMBLYAI_API_KEY not set.`, the file is there but the line is
missing or empty — tell Jeff to fix that one line.

### What the agent does NOT do

- Does NOT prompt Jeff for the API key in chat (the script reads `.env`).
- Does NOT echo the key into chat or any output file.
- Does NOT git-add the `.env` file (it's gitignored — verify before committing).
- Does NOT look for the key anywhere but `.env` (ignore any `secrets/` folder
  in an old project copy).

---

## Phase 4: Run the Transcription

### Before the run: `names.json`

`transcribe.py` names each transcript after the audio file's stem unless
`transcripts/audio/names.json` maps that stem to another name. Whenever a confirmed
speaker name (Phase 2) differs from the stem of the audio file being transcribed —
including the `.mp3` extracted in Phase 3 — write the map before running the
command, one entry per differing file:

```json
{"Jess - Intro": "Jess", "Dr_Kristin_Pan_interview": "Dr Kristin Pan"}
```

The key is the audio file's stem (filename without extension); the value is the
confirmed speaker name. The script then names the `.txt` — and makes its
skip-if-exists check — by the confirmed name. A stem with no entry keeps its own
name, so files whose stem already equals the confirmed name need no entry.

### Before the run: confirm the list and check the setup

Transcription is a paid API call. Show Jeff the exact list of files this run will
transcribe — audio file → transcript name — and the files it will skip because a
transcript exists, and wait for his go-ahead. Never re-transcribe a file that already
has a transcript without his say-so (Phase 1).

Then check, and stop with the specific problem if any check fails:

- `transcripts/audio/` exists and holds the files on the confirmed list.
- `documentary-junior-editor/.env` exists (see "API Key Storage").
- `python3 -c "import assemblyai, dotenv"` exits 0. The script needs both packages:
  `assemblyai` to transcribe, `python-dotenv` to load the key from `.env`. It does not
  install them. If the import fails, tell Jeff which package is missing and ask before
  installing (`pip3 install assemblyai python-dotenv`).

### The command

Once Jeff has confirmed the speaker names (Phase 2) and the list, any video
containers have been converted (Phase 3) and `names.json` is written where needed,
run this one command yourself:

```
python3 -u "<PROJECT_ROOT>/documentary-junior-editor/scripts/transcribe.py" "<PROJECT_ROOT>"
```

(Substitute `<PROJECT_ROOT>` with the actual full path to the SSD project root,
e.g. `/Volumes/TCCS_2026/TCCS_2026`. The project path is the script's one argument;
`-u` makes the output appear as it is printed.)

Run `transcribe.py` directly, not the `start-editing` launcher. The launcher takes no
project argument, and its own "transcript exists" check compares raw audio stems
without reading `names.json`.

The script:

1. Loads the API key from `documentary-junior-editor/.env`.
2. Reads `transcripts/audio/names.json` if present.
3. Skips every audio file whose transcript (by `names.json` name, else by stem)
   already exists in `transcripts/text/`, and transcribes the rest one at a time.
4. Writes each `.txt` to `transcripts/text/` and each words file to
   `transcripts/words/`.
5. Prints progress per file and a totals block, and exits non-zero if any file failed.

### Running it and waiting

Transcribing several interviews takes minutes. Start the command as a
background / long-running command and wait for it to finish. Do not poll it in a tight
loop, and do not start it a second time while it is going.

### Reading the result

The script's printed output is the result of the run. Read all of it:

- `Skipping N already-transcribed file(s): ...` — the files it left alone.
- `Saved: <name>.txt (N utterances, S speaker(s))` — one per transcript written.
- `Saved: words/<name>.json (N word timings)` — one per words file written; or
  `Warning: words/<name>.json has NO word timings` in its place.
- `Error: ...` or `Failed: ...` under a file — that file was not transcribed.
- The closing totals after `--- Done ---`: `Transcribed:`, `Skipped:`, `Errors:`,
  followed by one line per failed file.
- `All audio files already have transcripts. Nothing to do.` — nothing was sent to
  AssemblyAI.

Check the totals against the list Jeff confirmed, then proceed to Phase 5
(Validation).

If a file failed, read its error line and give Jeff targeted remediation. Common
cases:

- **403 from AssemblyAI** — the key in `.env` is invalid/revoked. Tell
  Jeff to rotate it in the AssemblyAI dashboard and update `.env`.
- **400 / unprocessable** — the audio file is corrupted or empty. Surface
  the filename and recommend re-export.
- **429** — rate limit. Suggest re-running after a short wait.
- **Permission denied** — verify Full Disk Access for Claude in macOS
  Privacy & Security settings (one-time per Mac).

Re-running the same command retries only the files that still have no transcript.

### Fallback: Jeff runs the command

If the run fails because the network connection to AssemblyAI is refused or blocked,
or because the shell cannot reach the project drive, give Jeff the same command, on
one line with the real path filled in, to run in his own Terminal. Wait for him to
say it finished (he may paste the output), then continue from Phase 5 (Validation).

---

## Phase 5: Output Validation

After the run has finished, read each new `.txt` in
`transcripts/text/` and run a validation pass on it. The script writes a
`Transcript: [name] ([audio filename])` header line, then one line per utterance in
the form `M:SS Speaker A: text` (e.g. `0:05 Speaker A: ...`; minutes are not
zero-padded and keep counting past 59 — there is no hours field).

1. **Non-empty.** The file exists and its word count is > 50. A two-line
   transcript almost always means AssemblyAI processed an empty or corrupted upload.
2. **Has timecodes.** Every utterance line starts with an `M:SS` timestamp. The
   downstream Transcript Agent depends on these for `startTC` / `endTC` extraction.
3. **Has speaker labels.** At least one `Speaker A:` / `Speaker B:` marker.
   Diarization should produce at least one labeled turn. Count the utterance lines
   and the distinct speaker labels — both go in the handoff document.
4. **Subject label.** Record which diarization label is the interview SUBJECT
   in each file (e.g. "Speaker A = Jess; B = interviewer"). It is not stable across
   files — Mia was Speaker B on valley-outreach-2026 — and the Transcript Agent reads it
   from this summary instead of assuming A.

If validation flags anomalies, leave the transcript in place (it may still be
usable) and include the flags in the per-file section of the handoff document.

### Where the transcripts land

The script writes the `.txt` files itself — do not write or rewrite a transcript.
Each lands at `transcripts/text/[full-speaker-name].txt`, named by the confirmed
full speaker name from Phase 2 (via `names.json` where the audio stem differs), with
spaces preserved. Examples:

- `transcripts/text/Alice Mupenzi.txt`
- `transcripts/text/Dr Kristin Pan.txt`
- `transcripts/text/Blaine Joseph.txt`

This is the filename convention every downstream agent expects. If a file landed
under any other name, the `names.json` entry for it was missing or wrong — report it
to Jeff rather than renaming silently.

Beside each `.txt` the script also writes `transcripts/words/[full-speaker-name].json`:
every utterance with its start and end time and a timestamp for every word. The
Transcript Agent's timecodes are computed from this file, so it matters as much as the
`.txt`. The script prints `Saved: words/<name>.json (N word timings)` for each one. A
transcript that was skipped because its `.txt` already existed gets no words file from
this run; if it has none from an earlier run, list it in the handoff under validation
results as "no words file — timecodes will be estimates unless re-transcribed".

---

## Phase 6: Handoff Document

Save `handoffs/[project-slug]/transcription-summary-v[N].md`, using the slug
confirmed in Phase 0.5 (legacy flat layout: `handoffs/transcription-summary-v[N].md`).
Increment N from `pipeline-state.json` — first run is v1.

Every value in the document must come from something you observed: the audio
folder listing, the `.txt` files, or the script's printed output (pasted by Jeff if
he ran the command). The script does not report audio duration, processing time or
retries — do not include them.

```markdown
# Transcription Summary
## Project: [Project Name]
## Generated: [ISO timestamp]
## Version: v[N]

## Audio files detected

| File | Size | Container | Speaker name confirmed |
|------|------|-----------|------------------------|
| Alice.mp3 | 12.4 MB | mp3 | Alice Mupenzi |
| Blaine.wav | 88.1 MB | wav | Blaine Joseph |
| Dr_Kristin_Pan_interview.mov | 410 MB | mov → mp3 | Dr Kristin Pan |

## Format conversion

- Dr_Kristin_Pan_interview.mov → Dr_Kristin_Pan_interview.mp3 via ffmpeg (libmp3lame, q:a 4)

## AssemblyAI processing

| Speaker | Transcript file | Status | Utterances | Speaker labels |
|---------|-----------------|--------|------------|----------------|
| Alice Mupenzi | `Alice Mupenzi.txt` | success | 212 | 2 |
| Blaine Joseph | `Blaine Joseph.txt` | success | 340 | 2 |
| Dr Kristin Pan | `Dr Kristin Pan.txt` | success | 187 | 3 |

## Validation results

### Alice Mupenzi
- Word count: 5,420
- Timecodes: present
- Speaker labels: present (Speaker A, Speaker B)
- Subject label: Speaker A = Alice Mupenzi; Speaker B = interviewer
- Notes: clean transcript

### Blaine Joseph
- Word count: 7,890
- Timecodes: present
- Speaker labels: present (Speaker A, Speaker B)
- Subject label: Speaker B = Blaine Joseph; Speaker A = interviewer
- Notes: clean transcript

### Dr Kristin Pan
- Word count: 6,210
- Timecodes: present
- Speaker labels: present (Speaker A, Speaker B, Speaker C)
- Subject label: Speaker A = Dr Kristin Pan; Speaker B = interviewer
- Notes: a third label (Speaker C) appears on 4 short utterances — flagged.
  Recommend Jeff spot-check the transcript before the Transcript Agent runs.

## Failed files

(none)

## Output files

- `transcripts/text/Alice Mupenzi.txt`
- `transcripts/text/Blaine Joseph.txt`
- `transcripts/text/Dr Kristin Pan.txt`

---

## Pipeline state

- **This output:** `handoffs/[project-slug]/transcription-summary-v[N].md`
- **Generated by:** Transcription Agent on sonnet-4.6 at [ISO timestamp]
- **Based on upstream:** none (Transcription Agent has no upstream dependencies)

## Next step

- **Next agent:** Creative Context Agent — normally continues in this same session:
  read `documentary-junior-editor/SKILL-creative-context.md` and start at Phase 0
  Discovery
- **Next agent's model:** opus-4.7
- **Next agent's launch prompt** (only if Jeff wants a separate session; set the
  model to opus-4.7 first):

> Read `documentary-junior-editor/SKILL-creative-context.md` and run the
> Creative Context Agent for this project. Transcripts are now available in
> `transcripts/text/`. Continue from Phase 0 Discovery.
```

### Update `pipeline-state.json`

In `handoffs/[project-slug]/pipeline-state.json` (create it, with the
`project_slug` field, if this is the first run): increment Transcription Agent's `current_version` to N, set `outputs` to the
list of saved transcript files plus the handoff doc, set `last_run` to the ISO
timestamp.

---

## Completeness Check

Before reporting completion, verify:

1. **Every audio file in the input list has a matching `.txt` in
   `transcripts/text/`** — by full speaker name. Read each `.txt` to confirm
   it exists and is non-empty. An empty or missing file means the script did
   not complete for that audio file — list it under "Failed files".
2. **Every transcript made in this run has a words file** at
   `transcripts/words/[full-speaker-name].json`, and the script reported a
   non-zero number of word timings for it. A transcript with no words file, or
   with zero word timings, is named in the handoff.
3. **No `.txt` was replaced without confirmation.** If a previous-run
   transcript existed and Jeff did not explicitly approve re-running it,
   the file should still be there unchanged.
4. **The handoff document
   `handoffs/[project-slug]/transcription-summary-v[N].md` exists and
   contains all sections** — audio files detected, format conversion,
   AssemblyAI processing, validation results (with a "Subject label" line for
   every transcript), failed files, output files, Pipeline state, Next step.
5. **`handoffs/[project-slug]/pipeline-state.json` is updated** with this
   agent's `current_version`, `outputs`, and `last_run`.

(Legacy flat layout: the same two files sit directly in `handoffs/`.)

If any failed file blocked the entire run (auth error), the handoff document
still saves with the partial results plus the auth-failure note.

---

## When the Transcription Agent Is Launched as a Pre-flight

When the Creative Context Agent detects audio without transcripts, it pauses and the
Transcription Agent runs — normally in the same session, by reading this file. The
Transcription Agent runs to completion and emits its handoff document. The Creative
Context Agent then re-checks the folders and proceeds to Phase 0 Discovery.

If Jeff runs the Transcription Agent in a separate session instead, it does not
trigger or call back into the Creative Context Agent — Jeff is the trigger between
sessions. Either way, the handoff document and `pipeline-state.json` carry the state.

---

## When the Transcription Agent Is Launched Standalone

Jeff may launch the Transcription Agent any time he has new audio files. Use
cases:

- A second batch of interviews arrives mid-project. Drop them into
  `transcripts/audio/`, launch the Transcription Agent, and the existing
  transcripts are skipped while the new ones are added. The version number
  increments.
- A previous transcription failed and Jeff wants to retry. Re-launch with
  the failed file specified ("retry just `Blaine.wav`").
- Pre-emptive transcription before any creative context work — Jeff knows
  audio is coming and wants the transcripts ready before the project starts.

In all cases, the agent's behavior is the same: detect, confirm, convert,
transcribe, validate, save, emit handoff, update state.

---

*Transcription Agent — documentary-junior-editor. Read `SKILL.md` first for pipeline overview and folder structure.*
