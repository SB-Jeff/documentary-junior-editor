# Quote viewer review — design and performance

**Date:** 2026-11-30 · **Branch:** `skill-edit-consolidation` · **Reviewer:** Claude
**Scope:** `scripts/quotes_viewer_template.jsx` (read in full), `scripts/build_quotes_viewer.py`,
`scripts/viewer_save_server.py`, `scripts/edits_store.py`. The hosted copy in
`storyboard-ops-app` was not looked at. **No code was changed.**

The viewer was judged against how it is used since 2026-11-30: the Edit Agent
makes most changes, Jeff reads, reacts, and now and then shows what he means by
editing a card himself.

## The short version

- **Speed is not a problem.** On a data set several times bigger than a real
  project, every action answered in under a tenth of a second. Nothing here
  needs work for performance. Numbers are in section E.
- **The biggest gap is what Jeff sees when the agent changes the cut.** A blue
  bar names the step and fades after 12 seconds. Nothing on the page marks
  which cards moved, were cut or were trimmed, and the agent's one-line reason
  for the proposal is saved to disk but never shown (V1).
- **Three bugs were found by using it**: splitting a quote that is already
  split creates two cards with the same ID, after which buttons act on the
  wrong card (V6); dragging a card down onto the next card does nothing (V7);
  and the "another viewer is open" warning can never appear (V8).
- **A fair amount of the screen is built for a workflow that has ended**: the
  in-viewer chat, the tweak log, the Cowork save path (section C).

Sizes: **small** = under an hour, one place in the code. **medium** = a few
hours, several places. **large** = a redesign; the next step is a mockup for
Jeff's approval, not code.

Line numbers refer to `scripts/quotes_viewer_template.jsx` unless another file
is named.

---

## A. What Jeff needs to see and can't

### V1. A proposal lands with one line and no way to see what changed — large — **BUILT 2026-11-30 (`2e3ab18`, `726cf7a`), approved mockup `scripts/mockups/agent-changes-mockup-2026-11-30.html`; not yet run on a real project**

- **Where:** adoption `refreshEdits` 925–980; banner 4254–4260 (auto-hides
  after 12 s, 1013–1017); History list 2525–2545; `edits_store.py` `propose`
  272–281 and `list_steps` 119–142.
- **What Jeff notices:** "Claude updated this edit: Act 2 proposal" appears,
  and the Timeline is simply different. He has to find the differences by
  reading. In the test, the agent moved one quote to Cuts and trimmed another;
  neither card was marked. The agent's `--note` ("Cut #4 as a repeat; trimmed
  the head of #7") is written into the step file and into `current.json`, and
  the server even sends it to the viewer, but no part of the screen shows it.
  The skill tells the agent to list every cut in chat, so today the only
  record of what changed is the chat scroll-back.
- **Suggested fix:** a "what changed" view of a step: cards the agent moved,
  cut, restored or trimmed carry a mark until Jeff dismisses it, trimmed words
  show struck through, and the banner and each History row show the note. The
  same comparison answers the open roadmap item "What changed since export".
  Needs a mockup first.

### V2. A proposal can land on top of work in progress — medium — **BUILT 2026-11-30 (`aee2375` + viewer commit after it): stale proposals refused, proposals held during a trim or split, edits made while one arrives are kept; fixture-verified only**

- **Where:** 951–964 (adopts whenever a newer `claude` step exists); the trim
  draft state `editingEntryId` / `editCuts` 1066–1067 is not cleared;
  `edits_store.py` `propose` 272–281 has no check that `current.json` is
  unchanged since the agent read it.
- **What Jeff notices:** tested — with a trim half-made on a card (words
  selected and struck, not yet saved), a proposal arrived and the card
  vanished; the draft was thrown away with no message. Separately, anything
  Jeff changes between the moment the agent reads the cut and the moment it
  proposes is overwritten unless the agent re-read first. The banner says "the
  step before it is in History", which is only true when the agent remembered
  to snapshot.
- **Suggested fix:** (a) `propose` takes the `generated_at` the agent read and
  refuses when the file has moved on ("Jeff edited since you read — re-read");
  (b) `propose` snapshots Jeff's state itself, so the banner's promise is
  always true; (c) the viewer holds a proposal while a trim or split panel is
  open and offers "Claude has a new proposal — show it".

### V3. Seam flags and "why it was left out" notes go stale — medium — **BUILT 2026-11-30: flags and left-out notes ride the proposal, Review tab count, ⚑ mark on Edit cards, Dismiss; fixture-verified only**

- **Where:** `SEAM_FLAGS` is fixed when the page is built (151; build script
  806–826); shown only in Review mode (3505–3527, 3549).
- **What Jeff notices:** proposals arrive live, but the flags that go with
  them do not. Until the agent rebuilds the page and Jeff reloads, Review mode
  shows flags from the previous build, some pointing at cards that have since
  moved or gone. Flags never appear in Edit mode, where he spends most of his
  time, and nothing in the header says how many there are.
- **Suggested fix:** carry seam flags (and left-out notes) in the step the
  agent writes, so they arrive with the proposal; show a count on the Review
  tab; show a small flag mark on the card in Edit mode.

### V4. Reasons are shown unevenly — small to medium — **BUILT 2026-11-30: Why here on opened cards; one "Cut because" label in Cuts and Library, "no reason recorded" when empty. Not done: a lasting per-trim reason (the reason shows only while a proposal is under review)**

- **Where:** closed Timeline card shows `why` (3467–3471); the opened card
  shows `notes` and not `why` (3336–3340); Cuts card shows `notes` behind a
  robot icon (3662–3666); Library shows it as "Not selected —" (2855–2864).
- **What Jeff notices:** opening a card to work on it hides "Why here". A trim
  the agent made inside a quote has no reason anywhere; he sees shorter text
  and must open "show original & edit" to learn what was removed. The same
  cut reason is labelled three different ways in three views.
- **Suggested fix:** show both fields on both card states; one label ("Cut
  because …") in all three views; a per-trim reason line once V1 exists.

### V5. The lessons in force and the rubric are not on screen — medium to large — **BUILT 2026-11-30 (approved mockup `scripts/mockups/lessons-rubric-mockup-2026-11-30.html`): side panel tabs Context / Lessons / Rubric fed by `edit-guidance.json`; fixture-verified only**

- **Where:** nothing in the viewer; the lessons live in
  `drafts/edit-session-corrections.md`, the rubric in chat.
- **What Jeff notices:** the 2026-11-30 method rests on "Jeff teaches, the
  agent carries the lesson through" and "the agent shows its rubric before it
  tightens". Both exist only as chat text that scrolls away. The Creative
  context side panel is the natural home and already pins beside the cut.
- **Suggested fix:** a second section in the pinned side panel, "Lessons in
  force" and "Current rubric", read from a small file the agent keeps. Mockup
  first; could share one mockup with V1.

---

## B. Bugs and places work can be lost

### V6. Splitting an already-split quote creates duplicate IDs — small (confirmed) — **FIXED 2026-11-30 (`f62a7a2` + follow-up)**

- **Where:** `executeSplit` 1755–1801; new IDs are always source number +
  a, b, c (1773), whatever the card being split is called.
- **What Jeff notices:** split quote #1 into 1a and 1b, then split 1b again:
  the result is 1a, **1a**, 1b. In the test, pressing Cut on the second "1a"
  cut the first one. Every button finds its card by ID, so trim, move, cut and
  drop can all hit the wrong card, and the export carries two entries with one
  ID. The note also stacks: "(split b) (split b)".
- **Suggested fix:** letter the new parts from the letters already in use for
  that source quote, in source order.

### V7. Dragging a card down onto the next card does nothing — small (confirmed) — **FIXED 2026-11-30 (`1bd2240`)**

- **Where:** `finishPointerDrag` 1315–1343; the card is always inserted
  *before* the card it is dropped on (1329–1331).
- **What Jeff notices:** drag up works. Drag down one place: the card snaps
  back. A card can never be dragged to the bottom of an act. The ↓ button
  works, which is probably why this has gone unreported.
- **Suggested fix:** when moving down, insert after the target.

### V8. The "another viewer is open" warning can never appear — small (confirmed) — **warning FIXED 2026-11-30 (`ccce9f3`); the stronger "older tab goes read-only" idea is still open**

- **Where:** the viewer looks for `instance_id` in the poll result (942–947);
  `edits_store.py` `list_edits` 162–167 does not send it. Also, the code that
  would clear the warning after 60 s reads a value frozen at page load (945,
  with the timer set once at 1007), so it would never clear.
- **What Jeff notices:** two tabs on the same edit, both showing a green
  "Synced", each silently overwriting the other. In the test the two tabs held
  different cuts and neither warned. This is the collision filed from Valley
  Outreach; the safeguard added for it does not work.
- **Suggested fix:** send `instance_id` in `/edits`; fix the clear. Better, as
  a medium item: the server refuses a save from any tab but the most recently
  opened one, and the older tab goes read-only with "this edit is open in
  another tab".

### V9. Rejoin: one crash path, two wrong results — small — **FIXED 2026-11-30**

- **Where:** `rejoinSiblings` 1820–1904.
- **What Jeff notices:** (a) if the rejoined ID is already taken, the code
  calls `setSendStatus`, which no longer exists (1872–1873), and the page
  drops to the red error screen; (b) the rejoined card keeps "(split a)" in
  its notes, because the clean-up looks for "(split a of 2)" (1882) and Split
  writes "(split a)" (1782) — confirmed; (c) the rejoined card takes part
  "a"'s place, so if part "a" was in Cuts the whole quote goes to Cuts —
  confirmed.
- **Suggested fix:** use the existing status line; fix the pattern; keep the
  quote in the Timeline when any part was.

### V10. Export while looking at an old step exports the old step — small — **FIXED 2026-11-30** (Export is disabled while a step is being viewed)

- **Where:** the Export button is not disabled while a step is being viewed
  (2586–2590; Save as is, 2558); `exportToFCPXML` 1622 uses whatever is on
  screen.
- **What Jeff notices:** View step 3, press Export: the file is named for the
  current edit and holds step 3. Nothing says so.
- **Suggested fix:** disable Export while viewing, or name the step in the
  export dialog.

### V11. Reload always returns to the Main edit — small — **FIXED 2026-11-30** (remembered per browser; `open-edit.json` tells the agent)

- **Where:** 779, 989 (`INITIAL_EDIT_INDEX`).
- **What Jeff notices:** working in "Tighter cut", reload, and he is back in
  Main without being told. The agent is told to "work on the open edit" but
  has no file that says which one is open.
- **Suggested fix:** remember the open edit per project in the browser and
  write it where the agent can read it.

### V12. Files are written in place, not swapped in — small — **FIXED 2026-11-30** (temp file + rename in the server and the store; no backup copy is kept)

- **Where:** `viewer_save_server.py` 269; `edits_store.py` 87.
- **What Jeff notices:** nothing, until the rare moment the agent reads
  `current.json` half-written, or the drive is pulled mid-write and the file
  is cut short. No backup of the last good copy exists.
- **Suggested fix:** write to a temporary file, then rename over the real one.

### V13. History is described as never rewritten, but two paths rewrite or collide — small — **FIXED 2026-11-30** (Restore is numbered by the server under a lock; rename still rewrites the step file but keeps `original_label`; Save-as numbering unchanged (a new edit has no competing writer))

- **Where:** `renameStep` 1458–1471 rewrites the step file; `restoreStep`
  1437–1457 and `saveAsNewEdit` 1362–1407 pick the next step number in the
  browser (1441), so a restore and an agent step written at the same moment
  get the same number.
- **Suggested fix:** move "next number" and "rename" into the server so one
  place owns step files; keep the label change in a side field.

---

## C. Built for a workflow that no longer exists

### V14. The "Editing agent" panel and its chat — medium (decide, then small) — **DONE 2026-11-30 (Jeff: remove the chat).** Chat thread and Send removed; the panel keeps the up-to-date light, the edits-since-last-read list and the Point-at-this chips, which now go straight into `current.json`. The panel still floats bottom-right

- **Where:** state 1072–1100; polling 1944–1987; send 1996–2029; panel
  3773–3864.
- **What Jeff notices:** a floating panel with a chat box, an "agent is behind"
  light and a count badge (it read "22" during testing). Jeff talks to the
  agent in Claude Code. The local skill never tells the agent to read the chat
  file; only the latest message is mirrored into `current.json`, and the agent
  sees it only when Jeff messages it in Claude Code anyway. `SKILL-edit.md`
  says twice "there is no Send button" (282, 607); there is one. The panel
  also sits over the bottom-right of the page and covered an act's "Add title
  card" button in the test window.
- **What still earns its place:** "Point at this" (it gives the agent an exact
  handle on a quote) and the up-to-date light.
- **Suggested fix:** keep "Point at this" as a small tray of pointed-at
  quotes; drop the chat thread and Send; fold the light into the header beside
  "Synced". Jeff's call: whether he ever wants to type to the agent from the
  viewer.

### V15. The tweak log is rewritten on every autosave for a retired reader — small — **FIXED 2026-11-30** (written only when it grows; reloaded on page load; `pending_ops` now lists edits since the latest step)

- **Where:** `writeTweakLog` 2139–2170, called at 1574; comments naming the
  Editing Coach at 1026, 1572, 2134–2137, 2152.
- **What Jeff notices:** nothing. A second file is written every time the
  first is, for an agent that was retired. The same list is already inside
  `current.json` as `pending_ops`, and it is never cleared, so it grows all
  session.
- **Suggested fix:** stop writing the separate file, or write it only when the
  list changes; clear the list when the agent snapshots Jeff's step, so "what
  Jeff changed since the last step" is exactly what the agent draws lessons
  from. Update the comments.

### V16. The Cowork save path is dead code — small — **FIXED 2026-11-30** (removed)

- **Where:** 497–513, 583–591; comments 30–41, 519–527, 1238–1245; indicator
  text 1135.
- **Suggested fix:** remove the first save tier and its comments;
  `SKILL-edit-ref-viewer.md` 206 then loses its "leftover path" paragraph.

### V17. Out-of-date comments, unused state, unused styles — small — **FIXED 2026-11-30** (header rewritten, unused state removed, 47 unused style rules removed; internal names `roundIndex` / `cuts` / `workingByRound` left as they are and explained in the header)

- **Where:** the file header (17–41) describes rounds, "Save as new round" and
  "Send batch", all gone; unused state `batchByRound` 1021, `exportCopied`
  1112, `showChip` 3370; the internal names `roundIndex` / `workingByRound` /
  `cuts` now mean "edit"; unused styles in `build_quotes_viewer.py`
  (`.unsynced-pill` 1490, `.win-toggle` 1536–1544, `.export-prompt` 1569–1570
  and neighbours).
- **Why it matters:** the next person (or agent) to change this file reads the
  header first and is told the wrong design.
- **Suggested fix:** one tidy-up commit with no behaviour change.

---

## D. Working in it

### V18. Split cannot be reached on the first click, and split parts are unmarked when closed — small to medium — **BUILT 2026-11-30** (approved mockup `scripts/mockups/card-controls-mockup-2026-11-30.html`)

- **Where:** the only way to open a card is "✎ Trim", which starts a trim
  (3416–3423); Split is disabled during a trim (3230–3243). Closed cards show
  no "Split of #N" tag and no Rejoin (3367–3474).
- **What Jeff notices:** open a card, Split is greyed; he must press Cancel
  first (his own report, 2026-10-20, still open). After a split, the two closed
  cards look like two unrelated quotes.
- **Suggested fix:** the closed card gets two buttons, Trim and Split, each
  opening the card in that mode; closed split parts carry the tag.

### V19. Two different things are both called "edit" in the header — small — **FIXED 2026-11-30** ("Projects on this drive")

- **Where:** the large headline opens "Edits on this SSD" (2395–2433), which
  lists *projects*; the chip beside it opens "Edits of …" (2437–2477), which
  lists the real edits (Main, Tighter cut).
- **Suggested fix:** call the first one "Projects on this drive".

### V20. The viewer and the skill files use different words — small — **PARTLY DONE 2026-11-30**: scroll-to-quote is now real (`focus` in `agent-cursor.json`), the Send-button and message-box claims are true again, title cards say "✎ Edit"; the skill's description of the cards now uses the viewer's own button names; Drop / Discard naming left as is

| Skill file says | Viewer shows |
|---|---|
| "Reset trims" (`SKILL-edit-ref-viewer.md` 169) | **Reset cuts** |
| "Split here (at the cursor)" (169) | **split**, then click between words to place markers |
| header "Cut and Edit" (167) | **Cut · Drop · ✎ Trim** |
| "Open all / Collapse all" (172) | **Quotes: Open · Collapse** |
| "Add to Timeline" (164) | **Add #12 to timeline** |
| "no visible quote number" (166) | the opened card shows **#12** |
| "All view" (176) | the **All** act filter |
| "typing is blocked" (168) | true, but nothing on screen says so |
| "there is no Send button" (`SKILL-edit.md` 282, 607) | the agent panel has **Send** |
| "naming a quote makes the viewer auto-scroll to and highlight that card" (`SKILL-edit.md` 279, 610, 1013) | **not built**; the only scroll-to-card is a build-time setting that is always empty (141, 3870–3880) |

The last row is the one that matters: the agent is told it can point Jeff at a
card by naming it, and nothing happens. It is also the cheapest way to deliver
part of V1 (the agent writes a list of card IDs; the viewer scrolls to and
flashes them).

Also: the title-card button is labelled "✎ Trim" but opens a text box
(3426–3447); "Cut", "Drop" and "Discard" are three verbs for two outcomes
(Drop in the Timeline and Discard in Cuts do the same thing); Drop asks "are
you sure", Discard does not (2102 vs 3621), and both are undoable only by
finding the quote in the Library again.

### V21. Accessibility basics — medium as a batch — **PARTLY DONE 2026-11-30**: Escape closes menus; Cmd-Z / Ctrl-Z undoes Jeff's edits (50 deep). Faint controls and small text: built with V18 (controls at full strength, nothing under 12px, Cut · Drop aligned beside the arrows)

- **Faint controls.** Cut, Drop and Trim on closed cards are drawn at 60 %
  opacity until the mouse is over the card (`build_quotes_viewer.py` 1786).
  Measured contrast is about 2.2 to 1; the usual minimum for text is 4.5 to 1.
  The ↑ ↓ arrows are at 30 % when disabled and look the same as enabled at a
  glance.
- **Small text.** Measured sizes: act tallies on the filter pills 10 px at
  65 % opacity; "WHY HERE", "ACT", "SPEAKER" labels and the client line 10 px;
  timecodes and the Synced light 11 px; buttons 12 px. Quote text is 15 px and
  fine.
- **Keyboard.** Buttons can be reached with Tab. These cannot: trimming (mouse
  selection only, 617–655), split markers (724–730), the agent panel header
  (3778), drag (but ↑ ↓ cover it). No menu closes on Escape. There are no
  shortcuts at all — no undo, no next/previous card, no Review/Edit toggle.
- **Undo.** There is none. A wrong Cut is fixed by visiting Cuts; a wrong
  trim by reopening the card; a wrong drop by searching the Library.
- **Suggested fix:** full-strength controls, 12 px floor, Escape closes
  menus, and one-level undo (Cmd-Z) for the last change.

### V22. Layout at narrower widths — small — **FIXED 2026-11-30** (header drops to a second row instead of wrapping inside buttons; the side panel stays to 820px, see V5)

- At 800 px wide (a likely size beside the Claude window) the header buttons
  wrap to two lines ("Quote / Library", "Export to Final / Cut"). The pinned
  Creative context panel disappears below 1100 px (4236).
- **Suggested fix:** shorten labels at narrow widths; let the side panel
  become a drawer instead of vanishing.

### V23. History rows say little — small — **DONE with V1** (step note, Timeline count and its change). Runtime per row not done: the step list does not carry what is needed to compute it

- Each row shows "9 entries", which counts Timeline and Cuts together and was
  the same on every row in testing. Timeline count and runtime ("27 in
  Timeline · 4:10") would let Jeff see the cut shrinking step by step. The
  agent's note belongs here too (V1).

---

## E. Performance — measured

**Measured on:** this Mac (Apple silicon, 10 cores), the Claude app's built-in
browser (Chrome 156 engine), viewer served by `viewer_save_server.py` from the
internal drive. **Data:** synthetic project, 400 source quotes × 4 segments
each, 100 timeline entries (90 Timeline, 10 Cuts), 5 speakers, 3 acts, 20
history steps. Built file: 1.09 MB (the 12-quote fixture builds to 0.40 MB;
most of that is fixed: the React library, the viewer code and styles).

| What | Result |
|---|---|
| Page load to first paint | **232 ms** (page ready at 118 ms) |
| Switch to Quote Library (400 cards, 6,386 page elements) | **88 ms** |
| Switch to Timeline / Cuts / Review / Edit | 15–31 ms |
| Typing in Library search, per keystroke (12 keys) | **11 ms** typical, 20 ms worst |
| Mark words cut in the trim editor (5 times) | 12 ms typical, 16 ms worst |
| Save trim / Cut / Add from Library / ↓ move | 11–14 ms |
| Open all 90 cards / Collapse all | 49 ms / 31 ms |
| Drag, per mouse movement (40 moves) | under 1 ms typical, 17 ms worst |
| Each autosave | one 37–41 KB file plus one 4–8 KB tweak-log file; building the text takes under 0.1 ms |
| The 4-second check, all three requests | 8 ms + 1.4 ms + 1.4 ms on the server; 5.0 KB + 2 tiny "not found" replies; **no change to the page** when nothing is new |

Anything under 100 ms feels instant. The slowest action is one tenth of a
second, on a project four times the usual size.

**How it was measured:** time from the click or keystroke to the page being
updated and laid out. A first attempt that waited for the browser's next drawn
frame gave 400–1000 ms; that was the built-in browser pane drawing only about
once a second while in the background, not the viewer, and those numbers were
discarded.

**Not measured:** a project on an external exFAT/SSD volume (the 4-second
check re-reads every step file in full, `edits_store.py` 119–142, which will
be slower there and grows with history length); Jeff's Chrome rather than the
built-in browser; sessions with several hundred logged tweaks.

**Small things worth doing only if the code is open anyway:**

- The 4-second check reads and parses every step file to list them. Reading
  only the file names, or caching by modified time, keeps it flat as history
  grows. Small.
- Autosave fires on view, mode and filter changes and on page load, rewriting
  an unchanged cut (1555–1578; the "where is Jeff looking" field at 1517 is
  what triggers it). Harmless for speed, but it is why merely opening a second
  tab overwrites the file. Small, and it would reduce V8's damage.
- Three separate 4-second timers (1007, 1962, 1985) could be one request.
  Small; two of the three go away with V14.
- The whole page is one component, so any change redraws everything. At 10–20
  ms that is fine today. Not worth restructuring for speed alone.

---

## F. Roadmap items checked against the code

| Item in `quotes-viewer-roadmap.md` | Status |
|---|---|
| Always-on chat dialogue (hosted viewer) | **Obsolete here** — about the hosted copy; Jeff is Claude Code only. See V14. |
| Tight-candidate tier — open question | **Obsolete** — replaced by Timeline / Cuts membership. |
| Tight_priority ranking | **Obsolete** — reverted on Jeff's call; tiers are gone. |
| Cross-scope notes for the Editing Coach (1, 2) | **Obsolete** — Coach retired. |
| Cross-scope 3: Synthesis emits orphans in tagged-quotes | Not a viewer item; not checked. |
| Cross-scope 4: `source_quote_id` as integer in docs | Build coerces and tests it; doc side not checked. |
| Move Cut / Drop away from Trim | **Done** (3398–3413). Still faint, see V21. |
| Header tally does not follow the act filter | **Done as option (b)**: per-act tallies on the pills (2633–2644). Header stays whole-film. |
| Reset cuts then Split still strikes words | **Done** (Reset saves at once, 3313–3324; Split disabled mid-trim). |
| Two viewer instances clobber `current.json` | **Still open** — the warning added for it does not work (V8). |
| Title cards render in FCPXML | Not a viewer item; not checked. |
| Runtime 0s for HH:MM:SS:FF timecodes | **Done** in the repo (225). |
| "What changed since export" list | **Open** — same machinery as V1. |
| Read a Final Cut XML back in as a step | **Open** — large. |
| Warn at trim time when a cut won't export cleanly | **Done** — live notice in the trim editor (671) and a badge on the closed card (3463). Roadmap still says filed. |
| Runtime target optional | **Mostly moot in the viewer** — it no longer shows a target anywhere. The build still defaults to 120 s and stamps it into exports (`build_quotes_viewer.py` 712). |
| Split reachable without trim mode | **Open** (V18). |
| Start the save server automatically | **Open** — a session/skill item, not viewer code. |

The roadmap's footer still says "Coach writes here".

---

## G. Checked and found fine

- **Trim** — select words, Delete, strike-through, snap to whole words, Save:
  correct text and correct saved ranges. Text cannot be typed into.
- **First split** of a quote, and Rejoin of an unmodified pair.
- **Trims survive a split**; the interior-cut warning appears at the right
  moments.
- **Cuts view** — Restore returns the quote to its old place.
- **Review mode** — clean read, trimmed words hidden.
- **Library** — search, act and speaker filters, hide-in-cut, status badges,
  Add stays in place.
- **History** — View is read-only and pauses autosave; Back to now restores
  the working state; Save as creates the edit, its first step and switches.
- **Export** — writes the cut file and the request, counts interior cuts, and
  the two export kinds do not overwrite each other.
- **Live adoption** — a proposal written with `edits_store.py propose` showed
  up within one 4-second check, no reload.
- **Autosave** — every change reached disk within about a second; the
  "Offline" state and its retry read correctly in the code (not exercised).
- **Server sandbox** — only `.json` under `handoffs/`, no `..`, bound to this
  machine only.
- **Build** — self-contained, no network; a render error shows a red message
  box, not a blank page.

## H. How this was tested

Built from `scripts/test-fixtures/sample_viewer_data.json` and from a
generated 400-quote data set, both written to the session scratchpad and
served from scratch project folders on ports 8791 and 8792. No real project's
`current.json` was opened. Two temporary entries were added to the
machine-local, untracked `.claude/launch.json` to start the servers and
removed afterwards.
