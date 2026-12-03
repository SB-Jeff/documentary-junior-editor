# Edit Agent reference — viewer operation and persistence

*Reference for the Edit Agent. `SKILL-edit.md` says when to open this file; the
Cardinal Rules and all editorial judgment live there.*

How the viewer is built, served and saved, what each view offers, and the exact
commands of the session persistence protocol. Read it at session setup.

---

## Session persistence protocol — edits and steps

Versioning follows the Final Cut model: **one main edit that is always saved,
an annotated step history, and named alternatives.** Jeff never presses a save
button for persistence — the viewer autosaves; **you write the history.**

- **The layout.** `handoffs/[project-slug]/edits/<edit>/` holds
  `current.json` (the always-saved working state — what you read and what you
  propose into), `edit.json` (name, `forked_from`) and
  `steps/NNN-<who>-<label>.json` (read-only snapshots, `who` = jeff | claude |
  pipeline). `main` is the Main edit; the viewer's **Save as** forks
  alternatives (`tighter-cut`, …), each with its own steps. **Work on the
  OPEN edit only** — `handoffs/[project-slug]/open-edit.json` (`{edit,
  edit_name, at}`) says which. The viewer writes it a few seconds after the
  page first loads and again whenever Jeff switches edits; **if the file is
  not there, Jeff has not opened the viewer since the build — work on `main`**.
  The viewer reopens that edit after a reload. Never write `editing-versions/`, `checkpoints/`, or
  `viewer-state.json` (retired in v5.15; the build migrates a legacy layout
  once). `scripts/edits_store.py list --root <ssd-root> --slug <slug>` prints
  every edit with its steps.
- **Top of every turn, before anything else:** confirm the app server is up
  (`curl -s http://127.0.0.1:8765/ping`); restart it if dead — background
  servers die with their host session, and a dead server means you are blind
  and the viewer can't save.
- **Never open the served viewer in your own browser (v5.16 — hard rule).**
  Every open tab is a full viewer instance that autosaves. On valley-outreach-
  2026 the agent's preview tab adopted its own proposal within a second and
  autosaved it back as `written_by: "viewer"` before Jeff's Chrome tab's
  4-second poll could see the agent write; the two tabs then alternated
  overwriting `current.json` and the proposal was invisible to Jeff. Jeff's
  Chrome tab is the ONE instance. Verify a proposal by reading the step file
  and `current.json`, never by rendering. (v5.16 adds step-sequence adoption
  and an "another viewer is open" warning as defence in depth — the rule
  still stands.)
- **Session health check (v5.16).** One session can run Steps 0–4 (see the
  guide). Three signals guard against a long session degrading: (a) if the
  harness summarizes older context, say so in chat and re-read the live
  file, the steps and the corrections log before proposing anything; (b) at
  every act hand-off, re-read `drafts/edit-session-corrections.md`, then
  restate the standing corrections to Jeff in two or three lines, so he can
  see they are still in force and correct any you have wrong; (c) Jeff can say "health check" at any time to trigger (a)+(b).
  After a summarization, recommend a fresh session at the next natural
  break (the export).
- **Log Jeff's corrections as they happen** in
  `handoffs/[project-slug]/drafts/edit-session-corrections.md` (timestamped,
  verbatim where possible, with the scope Jeff gave each lesson: universal /
  this film / not answered). It is the
  Skill Review's raw input and the first thing a fresh session reads.
- **Close Jeff's step when he hands off.** When Jeff says "let's move to Act
  2", "done with this act", or otherwise hands the act back — and always
  before you land a proposal on top of his work — snapshot his state FIRST:
  `python3 scripts/edits_store.py snapshot --root <ssd-root> --slug <slug>
  --edit <open edit> --who jeff --label "Act 1 revision"` (label = a few words
  in the shape "Act 1 assembly pass" / "Act 2 reduction"; the command skips
  itself when nothing changed since the latest step). No button for Jeff; you
  infer the step from the conversation.
- **Land every proposal as a step.** Beat 1 (the wide first pass with your
  cuts marked), any later cuts, every change one of Jeff's notes calls for, and any larger
  restructure go through
  `python3 scripts/edits_store.py read --root <ssd-root> --slug <slug> --edit
  <open edit> --out <proposal.json>` (the current entries plus a `base`
  fingerprint — **always build a proposal by editing this file**), then
  `python3 scripts/edits_store.py propose --root <ssd-root> --slug <slug>
  --edit <open edit> --entries <proposal.json> --label "Act 2 proposal"
  --note "<one line>"`. The entries file is a JSON list (or `{"entries":
  [...]}`) in `current.json.entries` shape — character-range `_editCuts`,
  `membership`, `notes`, `why`. That writes `steps/NNN-claude-<label>.json`
  AND replaces `current.json` (`written_by: "agent"`); the viewer polls every
  4 s, adopts it and **marks what you changed** (below). **No rebuild, no
  reload, no "please Open it."** Start from the current entries (read
  `current.json`) so Jeff's trims, splits and title cards survive your pass.
  `propose` also saves Jeff's state first: if `current.json` differs from the
  latest step it writes a `jeff` step ("before <label>") ahead of yours, so the
  step before a proposal is always exactly what he had. Still run `snapshot`
  with a proper label when he hands an act back.
- **`propose` refuses a proposal built on a stale cut.** It compares the
  file's `base` with the cut on disk; if Jeff has edited since your `read`
  (or the file has no `base`), it prints "proposal REFUSED", exits non-zero
  and writes nothing. Run `read` again, redo the proposal on top of his
  changes, and propose that. Never hand-build the entries list from an older
  copy to get round it; `--no-base-check` is for Jeff's use only.
- **The viewer protects what Jeff is doing.** If he has a trim or split open
  when your proposal arrives, the viewer holds it and tells him; it loads when
  he finishes. Any edit he made while the proposal was arriving is re-applied
  on top of it. So after a proposal, `current.json` may differ from your step:
  re-read it before you describe the cut.
- **Give a reason for every change.** The entries file may be an object:
  `{"entries": [...], "change_notes": {"<entry_id>": "<one plain sentence>"}}`.
  Write one `change_notes` line for each entry your proposal cut, trimmed,
  moved, added, removed or re-worded (for a removed entry, use the id it had).
  The viewer compares your step with the step before it, marks each changed
  card ("Claude cut this → Cuts", "Claude trimmed the start", "moved this up
  2"), shows your reason beside it as "Because …", shows newly trimmed words
  struck through, and keeps cut quotes visible in place as grey rows. `--note`
  is the one-line summary in the purple bar and in History. Without a
  `change_notes` line a cut falls back to the entry's `notes`; other changes
  show no reason. You still list every cut in chat.
- **Lessons and rubric on screen — `edit-guidance.json`.** You own
  `handoffs/[project-slug]/edit-guidance.json`; the viewer only reads it (every
  4 s) and shows it in the side panel's **Lessons** and **Rubric** tabs:

  ```json
  { "schema_version": 1,
    "lessons": [
      { "id": "L1", "text": "<one plain sentence>",
        "scope": "film" | "universal" | "unanswered",
        "source": "<what Jeff did or said that it came from>" } ],
    "rubric": {
      "label": "Act 2 tightening",
      "status": "shown before cutting; you answered 1 question",
      "rules": [
        { "id": "R1", "text": "<the rule>" },
        { "id": "R3", "text": "<a rule that protects>", "note": "Protected 1 quote." },
        { "id": "R4", "text": "<your least-sure call>", "unsure": true, "answer": "<what Jeff said>" } ] } }
  ```

  Keep lesson `id`s stable; a new or re-worded lesson shows as **New**. A
  `change_notes` value may be `{"reason": "…", "rule": "R2"}` instead of a
  plain string: the card then carries the rule number and Jeff can click the
  rule to light up everything it produced. Lessons Jeff marks **Not what I
  meant** arrive in `current.json` as `lessons_disputed` (`[{id, text}]`):
  stop applying them, ask him, then fix or remove them in this file.
- **Read what Jeff did with your changes.** Each change has **OK** and an undo
  ("Add back", "Undo this trim", "Move it back", "Cut it"). An undo
  reverses that one change and appears in `current.json` twice: as a
  `pending_ops` line ("Undid Claude's change to 6 (trimmed)") and under
  `proposal_review.undone` (`[{entry_id, kinds}]`, with `seen` beside it). An
  undone change is a correction: ask him what was behind it, and do not
  re-apply it. **Undoing a quote you added cuts it** — the entry stays in the
  list as `loose`, with the left-out reason it had as its `notes`.
- **A new proposal does not wipe his marks on the last one.** Changes from
  your earlier proposals that Jeff has not yet marked OK or undone stay
  highlighted (tagged "earlier: <label>") when a new proposal lands;
  `proposal_review.carried_from` lists the steps they came from. So
  `proposal_review.seen` is not proof he accepted a proposal — he may have
  answered in chat — and you may propose again while he is mid-review.
- **Cut quotes stay on screen, in place.** Every `loose` entry shows in the
  Timeline as a grey row where it sits in the list, with its `notes` as "Cut
  because …" and an **Add back** button, while **Show cut quotes in place**
  (Edit toolbar, on by default) is on. Each act header shows its cut count.
  This is what makes the wide first pass work: to cut a quote in a proposal,
  set `"membership": "loose"` and `"notes": "<why>"` on its entry **and leave
  the entry where it is in the list** — its position is where the grey row
  appears and where Add back returns it.
- **Running time.** `current.json` carries `counts.seconds` (what plays, as
  the header shows it) and `counts.acts` (`[{act, timeline, cuts, seconds}]`).
  After your own `propose` those two are absent until the viewer rewrites the
  file a few seconds later; `python3 scripts/edits_store.py runtime --root
  <ssd-root> --slug <slug>` gives the same figure at once. It is counted from
  the word timings of the words kept, one clip per kept segment, plus the
  widening the Final Cut build adds to each clip; a trim in the middle of a
  clip cannot be exported, so those words are still counted and the card is
  labelled **trim in Final Cut**. Never quote a running time worked out from
  word count.
- **What one entry looks like.** `current.json.entries` (and the file `read`
  gives you) is a flat list in playing order, cut entries included:

  ```json
  { "entry_id": "60", "_subLabel": null, "source_quote_id": 60,
    "type": "spoken", "speaker": "Jon", "part": "The Stakes",
    "membership": "tight",
    "_editCuts": [[0, 44], [94, 244]],
    "notes": "",
    "why": "Says what the company makes, in seven words, before the venue names." }
  ```

  `entry_id` is the quote number as a string (`"75a"`, `"75b"` for the parts
  of a split, with `_subLabel` `"a"` / `"b"`); `part` is the act;
  `membership` is `tight` (plays) or `loose` (cut); `notes` is the cut reason;
  `why` is why it sits where it does. A title card has `type: "title_card"`,
  `text` and `estimated_seconds` instead of a source quote.
  **`_editCuts` are character ranges that are CUT**, `[start, end)`, counted
  over the source quote's segment texts joined by single spaces. Above, the
  quote's first 44 characters and characters 94–244 are trimmed away, so
  characters 44–94 play. To trim, add a range that starts and ends on word
  boundaries; to restore words, remove or shrink a range; `[]` plays the whole
  quote. `verify_verbatim.py … --playback` prints what the ranges leave.
- **Run every script from the project folder with the skill's path in front.**
  Commands in these files are written `scripts/…`; on a project drive the
  skill is a subfolder, so the command is
  `python3 documentary-junior-editor/scripts/…`. `edits_store.py` always needs
  `--root <ssd-root> --slug <slug>`.
- **`propose` checks Cardinal Rule 1 before it writes.** It runs
  `scripts/verify_verbatim.py` on your entries against the newest
  `tagged-quotes-v*.json`; if any entry fails, it prints the failures, exits
  non-zero and writes nothing — no step, and `current.json` untouched. Fix the
  named entries and propose again. `--no-verify` exists for Jeff's use only.
- **Steps are append-only** — never rewrite or delete one. The viewer's
  History lists them newest-first; Jeff can View any step read-only and
  Restore it forward as a new step. Rename is his (hover ✎), not yours.
- **Seam-flags and left-out notes ride the proposal — no rebuild.** Put
  `seam_flags` and `by_num` in the proposal file (`read` hands you the current
  ones). They reach the viewer with the proposal: flags show in Review, as a
  count on the Review tab and as a small ⚑ mark on the card in Edit mode;
  `by_num` shows on not-used Library cards. **Every proposal replaces the
  flags**, so delete the ones your changes resolve and re-anchor any whose
  quote moved; a flag pointing at an entry not in the proposal is refused.
  `by_num` is kept as it was when you leave it out, and a note you drop from
  it is kept too — never delete a quote's note because you added the quote to
  the Timeline. Jeff can dismiss a flag;
  `current.json` lists those under `seam_flags_dismissed` — do not raise the
  same one again. The old sidecar file (`edit-agent-notes-v[N].json`, baked at
  build time) is only a fallback for a project with no live flags yet. A
  rebuild never loses work: the page prefers the on-disk `current.json` over
  its baked entries.

---

## Building and serving the viewer

**The viewer exists from session start, not session end.** It is the live
workspace from the moment you open the session — a persistent local app, not a
chat artifact.

### All quotes must be loaded

Every quote from `tagged-quotes-v[N].json` must be loaded into the viewer with
its full `segments[]`. Tier membership (Timeline / cut / not-used Library) is a
*placement*, never a data filter. Jeff must be able to see every catalogued
quote at any time, in the Quote Library. Nothing gets left out.

This includes orphan quotes — they load under an "Orphan" grouping so Jeff can
review and potentially reconsider them.

### Building the viewer

The viewer is built from a canonical React template
(`scripts/quotes_viewer_template.jsx`) wrapped into a self-contained HTML file by
`scripts/build_quotes_viewer.py`. **Do not hand-wrap the template at session
time.** Run the build script:

```
python3 scripts/build_quotes_viewer.py \
  --slug <project-slug> \
  --ssd-root <project-ssd-root> \
  --output <handoffs/[slug]/[slug]_quotes_view.html>
```

The script auto-discovers `tagged-quotes-v*.json`, `pipeline-state.json`, and
the project's edits (`handoffs/[slug]/edits/<edit>/current.json` — a legacy
`editing-versions/` + `viewer-state.json` layout is migrated into `edits/` once,
old files left in place; a project with nothing yet gets an empty Main edit);
reads the act titles, per-act narrative roadmaps, and premise from
`act-structure-v*.md` / `creative-brief-summary-v*.md` (for the act-scoped
Creative-context dropdown); migrates segment-based trims to the viewer's
character-range trim format; migrates legacy recommendation tiers (if present)
to the canonical `membership` model (must-keep / tight-candidate → tight,
everything else → loose; non-spoken structural entries always tight); drops the
retired `runtime_recommendation` legacy field; and produces the HTML.

### Serving it as a persistent app

Do not `create_artifact`. Serve the built file with the app server, which also
persists everything the viewer writes (edits, steps, the tweak log, and the
live `current.json` you read each turn):

```
python3 scripts/viewer_save_server.py \
  --serve <handoffs/[slug]/[slug]_quotes_view.html> \
  --root <project-ssd-root>
```

Jeff opens `http://127.0.0.1:8765/` in Chrome. This is the persistent shell:
same-origin saves (no CORS caveats), survives task-switching, and writes
`edits/<edit>/current.json` to disk for you. The HTML build is fully offline and
self-contained — vendored React 18 + ReactDOM inlined, JSX compiled to plain JS
at build time (Node + vendored `@babel/standalone` in `scripts/vendor/`); no CDN
fetches, no runtime Babel.

### Viewer capabilities

Top view tabs, in workflow order: **Quote Library → Timeline → Cuts** (the three
tiers; see "The Act-by-Act Loop"). The header carries the **edit chip** (names
the open edit; lists every edit), **History · Save as · Export to Final Cut**;
a left-aligned act-nav row (`All / Intro / Act 1 / …`) with a speaker filter;
and a sub-header showing the active act title inline with the act-scoped
**Creative context** dropdown. The strip's persistence indicator ("● Synced" /
"Offline") is the one save state — there is no dirty dot and no Save button.

- **Quote Library card** — compact clickable **act pill** (recategorize; Library
  only), speaker, quote text, the `agent_note` if the quote is not used, a status
  badge (In timeline / In cuts / Not used), and an **Add #N to timeline** action.
- **Timeline · Edit mode** — each entry is a card. Use these names when you
  tell Jeff where to click; they are what the screen says. Closed card: a
  **drag handle** and **↑ ↓** (reorder *within* an act only; to change a card's
  act, open it and use its act pill), then **Cut** (greys in place) and **Drop** (→ back
  to the Library), the speaker (no quote number on a closed card), and on the
  right **✎ Trim** and **✂ Split** (a title card has **✎ Edit** instead).
  **✎ Trim** opens the card: select text + **Delete** to cut or restore it
  (strikethrough; the text cannot be typed into, so quotes stay verbatim),
  **Save trim** / **Cancel** / **Reset cuts** (only when trimmed). **✂ Split**
  opens it for splitting: click between words to place markers, then **Split
  into N sub-quotes** (`#5a`/`#5b` as independent cards, re-lettered in source
  order if split again). Split parts carry a "Split of #N · part a" tag, a blue
  left edge and **⤳ Rejoin**, which stitches the verbatim words back into one.
  An opened card shows its `#N`, **Why here** and **Notes**; **✕ Done** closes
  it. The **Quotes: Open · Collapse** tray opens or closes every card. Jeff can
  undo his own last edits with Cmd-Z.
- **Timeline · Review mode** — a clean serif read of the cut (trimmed text
  hidden, no controls), grouped by titled act; your **seam-flags** appear inline.
  Change marks never show here; only the purple bar does.
- **Grey cut row** (there is no Cuts tab since v5.19) — **Add back** (plays
  again, same place) / **Drop** (→ not-used Library). A cut quote's Library
  card says **Cut** and its button reads **Add #N back to timeline**.
  The entry's `notes` shows as **Cut because …** on the row and on the quote's
  Library card; a cut with empty `notes` reads "no reason recorded", so write
  the cut reason into `notes` on every entry you cut (replace any
  earlier general note). Opened Timeline cards show **Why here** (`why`) above
  **Notes**.
- **All view** — the whole cut grouped by titled act headers; read it end-to-end
  in Review to catch act-seam flow.
- **History / Save as / Export** — see "Edits, History and Export" below.

### The shared-state channel — `edits/<edit>/current.json`

The viewer autosaves the open edit's full working state (debounced) to
`handoffs/[slug]/edits/<edit>/current.json` on every edit (`kind:
"edit-current"`, `edit`, `written_by: "viewer"`). This is your window into the
cut: **read it at the top of every turn.** It contains the open edit, the full
Timeline (all tiers, with trims and splits), the edits Jeff has made since the latest step (`pending_ops`; the session's
full list, with before/after, is in `edits/<edit>/tweak-log.json`), his Library
recategorizations, the act/view/mode he is on, and any quotes he
has tagged with "Point at this" (the viewer has no message box; he talks to you
in Claude Code). You never write into the viewer
silently: every write of yours — a proposal, a change one of Jeff's notes calls
for, a lesson carried through — is announced and lands as a step (below).

When you seed a cut yourself — the wide first pass (cadence Beat 1: every
plausible quote in playing order, the ones you would cut set to `loose` with
their reasons in `notes` and left at their place in the list), a later round
of cuts, or a larger restructure — first `edits_store.py snapshot` Jeff's step, then
`edits_store.py propose` yours (both in "Session persistence protocol"). The
proposal becomes a step and the viewer adopts it within one poll; nothing for
Jeff to save, open, or reload.

### Viewer persistence — persistFile()'s tiers

All viewer disk writes (edits, steps, exports, the tweak log, the live
`current.json` autosave) go through `persistFile()`, which has two writers and
reports which one wrote:

1. **App server** — the local server (`scripts/viewer_save_server.py`) on
   `127.0.0.1:8765`, which serves the viewer AND writes files to the correct
   project-relative path (each file is swapped in whole, so you never read a
   half-written one). When it serves the viewer, writes are same-origin.
2. **Browser download** — the never-lose-data fallback when the server is not
   reachable. Best-effort writes (the tweak log, the live-state autosave) skip
   this tier rather than spam downloads — so if the app server is down, the
   `current.json` channel simply goes quiet (indicator shows "Offline").

### Edits, History and Export

- **Edit chip** — names the edit Jeff is in and lists every edit of the project
  (Main edit + alternatives). Opening one never changes another; each autosaves
  its own `current.json`.
- **History** — the open edit's steps, newest first, each labelled "Who: what"
  ("Claude: Act 2 proposal", "Jeff: Act 1 revision"), with the step's note and
  its Timeline count. **What changed** shows a step with everything it changed
  marked (read-only). **View** shows a step
  read-only (banner; autosave paused); **Restore as new step** copies it
  forward; hover ✎ renames. You write the steps (persistence protocol above).
- **Save as** — forks the current state into a new named edit (a long cut plus
  social shorts drawn from the same pool). The edit branched from is untouched;
  the agent assists on whichever edit is open.
- **Export to Final Cut** is one click and exports the Timeline only — cut
  quotes are never exported (Jeff, 2026-12-02). It writes the cut JSON per edit
  (`trimmed-quotes-<edit>-tight.json`; the `round` field carries the edit's step
  count) and **queues an
  export request on disk** — `handoffs/[slug]/export-request.json` — for YOU to
  fulfil. No copy-paste and no separate session. The
  viewer does **not** generate XML itself; you launch the FCPXML Agent. See
  "Fulfilling an export request" below.

The `[project-slug]_quotes_view.html` build itself is the offline-accessible
record of the latest round; Jeff can open it in any browser at any time.

---

*Edit Agent reference — documentary-junior-editor. Opened from `SKILL-edit.md`.*
