# Edit Agent reference — export and handoff documents

*Reference for the Edit Agent. `SKILL-edit.md` says when to open this file; the
Cardinal Rules and all editorial judgment live there.*

The procedure for fulfilling an export request, and the contents and schema of
the documents saved at the end of a round. Open it when an export request
appears or a round closes.

---

## Fulfilling an export request (you launch the FCPXML Agent)

When Jeff clicks **Export to Final Cut**, the viewer writes
`handoffs/[slug]/export-request.json` and mirrors it in `current.json`
(`pending_export`). On your turn — when Jeff says "build the export" or you
notice the request while reading state — **you run the FCPXML build yourself**,
the same way the Orchestrator launches downstream agents:

1. Read `handoffs/[slug]/export-request.json`. Shape:
   `{ status, window, label, round, edit, cut_name, cut_file, out_fcpxml, entry_count }`
   (`out_fcpxml` = `<xml folder>/imports/[slug]_<edit>_tight_cut.fcpxml`, with the
   XML folder spelled as it is on the drive — `xml` or `XML`; `window` is always
   `tight`: the button exports the Timeline in one click, and cut quotes are
   never exported).
   Act **only when `status == "requested"`** — if it's already `"built"`, do
   nothing (this is what prevents rebuilding the same export every turn).
2. **Verify the export is verbatim before anything else:**
   `python3 scripts/verify_verbatim.py <cut_file> --source-pool handoffs/[slug]/tagged-quotes-v[N].json`.
   It must print `VERBATIM CHECK: PASS`. On a failure, stop, fix the named
   entry in the edit, and have Jeff export again.
3. **Convert `cut_file` before building — it is char-range data, not the shape
   the FCPXML build reads.** `cut_file` (named `trimmed-quotes-<edit>-tight.json`
   or `trimmed-quotes-<edit>.json` — take the path from the request) is the
   viewer's export: each entry carries character-range `_editCuts` and **no**
   `segments[]`. `build_fcpxml.py` builds clips from `segments[]` + word trims,
   so it cannot read the raw export (it now fails with a message pointing here).
   Run the canonical, tested converter — **never hand-convert** `_editCuts`:

   ```bash
   python3 scripts/editcuts_to_segments.py \
       <cut_file> \
       --source-pool handoffs/[slug]/tagged-quotes-v[N].json \
       -o <cut_file without .json>.segments.json \
       --report handoffs/[slug]/export-fidelity-<edit>.md
   ```

   It writes a `segments[]`-shaped JSON (the file you hand the FCPXML Agent) and
   prints a **fidelity report**. **Read the report and do a per-entry verbatim
   (Cardinal Rule 1) re-check before handoff.** Entries under "FIDELITY NOTES"
   have **mid-segment interior cuts** that head/tail word-trims cannot represent
   (the v5.7 limitation): the converter keeps the widest contiguous span, so at
   those points the FCPXML retains the interior words the editor cut (e.g.
   epicor #68/#130). The viewer already labels those cards **trim in Final
   Cut** and counts the words in its running time, so the header and the
   built timeline agree. Confirm the
   retained words don't change meaning, note them in the edit-handoff so the
   editor refines the in/out in Final Cut Pro, and only then proceed. This is
   accepted behavior, not a build failure. (The converter is the exact inverse
   of `build_quotes_viewer.migrate_entry_trims`; regression-tested in
   `scripts/test_editcuts_to_segments.py`.)
4. **Launch the FCPXML Agent via the Task tool** (subagent), instructing it to
   read `SKILL-fcpxml-params.md` + `SKILL-fcpxml.md` and follow them exactly:
   build the `{window}` cut for `[slug]` from the **converted**
   `.segments.json` file (not the raw `cut_file`) plus the
   project's handoff context (fcpxml-params and act-structure per
   `pipeline-state.json`; edit-handoff if one exists), and save to
   `out_fcpxml`. Tell it not to write `export-request.json` or
   `pipeline-state.json` — you do, in step 5, after checking its result.
   (Set its model to Sonnet.)
5. When it finishes, confirm the file exists at `out_fcpxml` and that its
   result reports the verify check passed. If either is not true, leave the
   request as `"requested"` and tell Jeff what failed. Otherwise
   **rewrite `export-request.json` with `status: "built"`**
   (add `built_at` and the final `out_fcpxml`), update `pipeline-state.json`,
   and tell Jeff in chat where the `.fcpxml` landed so he can import it — and
   surface any fidelity-note entries so he knows which points to refine in FCP.

This keeps the FCPXML Agent's specialised skill intact while removing the
copy-paste / new-session step — Export now rides the same disk channel as the
rest of the live-partner loop.

---

## Handoff documents

When Jeff confirms a round is complete and verification passes, save:

#### 1. `edit-handoff-v[N].md` (in the resolved handoff directory)

A structured summary for the FCPXML Agent containing:

- Project name and speakers
- Round number (this is round N)
- Status — e.g., "Round 2 timeline locked: 18 entries across 3 acts,
  estimated 5:20 against 4-minute target."
- What changed since the previous round (for N > 1) — entries added,
  removed, restructured, recommendations updated, Discussion outcomes
  applied
- Key files (paper cut JSON path, source FCPXMLs, FCPXML params, viewer
  artifacts, the HTML viewer path:
  `[resolved handoff dir]/[project-slug]_quotes_view.html`)
- Notes for the FCPXML Agent (e.g., "Entries 21a and 21b are an
  intercut — quote #21 wraps around quote #14. Generate clips per source
  segment per entry, in the order specified in `trimmed-quotes-v[N].json`."
  The Edit Agent's role is to communicate intent so the FCPXML Agent
  generates the right clip structure; it is NOT to instruct the FCPXML
  Agent or downstream finishing about ordering — order is authoritative
  in the JSON and the editor may reorder in FCP regardless.)
- Title card and interstitial counts and positions
- **Suggested context beats** — the section described in Phase 3 above,
  with location, intent, and `(research needed)` tag
- **Viewer fidelity notes** — any points where the viewer's display and
  the generated FCPXML will differ, chiefly entries carrying mid-segment
  `_editCuts` (the FCPXML approximates those with the nearest contiguous
  span and may play slightly wider; list them so the editor knows where
  to refine the in/out in Final Cut Pro)

End with the standard handoff footer:

```markdown
---

## Pipeline state

- **This output:** `handoffs/edit-handoff-v[N].md`
- **Generated by:** Edit Agent on opus-4.7 at [ISO timestamp]
- **Based on upstream:** `tagged-quotes-v[X].json`,
  `transcript-summary-v[X].md`, `act-structure-v[Y].md`,
  `creative-brief-summary-v[Y].md`, and (for N > 1)
  `trimmed-quotes-v[N-1].json`, `review-notes.md`

## Next step

- **Next agent:** FCPXML Agent
- **Next agent's model:** sonnet-4.6
- **Next agent's launch prompt** (for a manual run in a separate session on
  sonnet-4.6; in the live loop you launch it yourself, above):

> Read `documentary-junior-editor/SKILL-fcpxml.md` and run the FCPXML Agent
> for this project, by hand, with no export request. The Edit Agent has
> emitted round [N] with timeline
> `handoffs/[project-slug]/trimmed-quotes-v[N].json` and handoff
> `handoffs/[project-slug]/edit-handoff-v[N].md` (flat `handoffs/` on
> single-project folders). Generate
> `[project-slug]_rough_cut_v[N].fcpxml` and report back when complete.
```

#### 2. `trimmed-quotes-v[N].json` (in the resolved handoff directory)

The finalized timeline for this round (the Loose-window / full-timeline
file; a viewer Tight-window export of the same round is the separate
`trimmed-quotes-v[N]-tight.json`):

```json
{
  "schema_version": 5,
  "round": 2,
  "project_slug": "international-institute",
  "target_runtime_seconds": 240,
  "estimated_runtime_seconds": 320,
  "entries": [
    {
      "entry_id": "23",
      "source_quote_id": "23",
      "speaker": "Full Name",
      "part": "Act label",
      "membership": "tight",
      "segments": [
        {"source_segment_idx": 0, "head_trim_words": 3},
        {"source_segment_idx": 1},
        {"source_segment_idx": 3}
      ],
      "notes": ""
    },
    {
      "entry_id": "T1",
      "type": "title_card",
      "text": "Twenty-two years at Mayo Clinic.",
      "membership": "tight",
      "estimated_seconds": 2
    },
    {
      "entry_id": "T2",
      "type": "interstitial",
      "text": "The program launched in 2018 with thirty families.",
      "membership": "tight",
      "estimated_seconds": 5
    },
    {
      "entry_id": "T3",
      "type": "context_beat",
      "intent": "A stat about how many families face similar circumstances —
                 would raise the stakes before the protagonist's experience.",
      "research_needed": true,
      "membership": "tight",
      "estimated_seconds": 4
    },
    {
      "entry_id": "21a",
      "source_quote_id": "21",
      "_subLabel": "a",
      "speaker": "Other Name",
      "part": "Act 2 label",
      "membership": "tight",
      "segments": [{"source_segment_idx": 0}, {"source_segment_idx": 1}]
    },
    {
      "entry_id": "14",
      "source_quote_id": "14",
      "speaker": "Third Name",
      "part": "Act 2 label",
      "membership": "tight",
      "segments": [{"source_segment_idx": 0}, {"source_segment_idx": 1},
                   {"source_segment_idx": 2}]
    },
    {
      "entry_id": "21b",
      "source_quote_id": "21",
      "_subLabel": "b",
      "speaker": "Other Name",
      "part": "Act 2 label",
      "membership": "loose",
      "segments": [{"source_segment_idx": 3}, {"source_segment_idx": 4}]
    }
  ]
}
```

Notes on the schema:

- `entries[]` are in playback order. `entry_id` is unique within this
  timeline, derived from the source quote num (`"23"`; `"21a"` / `"21b"`
  with `_subLabel` for split sets). Non-spoken entries use a `T`-prefixed
  id. The legacy `e_NNN` namespace is retired.
- `membership` is `"tight"` or `"loose"`. Non-spoken structural entries
  (title cards, interstitials, context beats) are always `"tight"`.
- An entry with `source_quote_id` is a spoken-quote entry. It must have
  `segments[]`. The FCPXML Agent generates one clip per segment per entry.
- An entry with `type: "title_card"` has `text` and `estimated_seconds`,
  no source quote.
- An entry with `type: "interstitial"` has `text` and `estimated_seconds`,
  no source quote.
- An entry with `type: "context_beat"` is a placeholder for content Jeff
  will research; the FCPXML build renders it as a titled gap of
  `estimated_seconds` reading `[CONTEXT BEAT: <intent>]`.
- Entries 21a, 14, 21b are an intercut — quote #21 wraps around
  quote #14. The FCPXML Agent generates separate clips for each entry.
- `target_runtime_seconds` and `estimated_runtime_seconds` set the gap
  between "what we have" and "what we need to get to."

For entries with no trims, omit `head_trim_words` / `tail_trim_words`
(default = 0). The verbatim text of an entry is reconstructed by the FCPXML
Agent from the source segments + trims; it is not duplicated in the
timeline JSON.

#### 3. `[project-slug]_quotes_view.html` (in the resolved handoff directory)

A self-contained HTML viewer file capturing the final state of this
round's edit session. Same naming convention as v4.x — file is overwritten
each round (the JSON timeline is the versioned record; the HTML is the
latest snapshot).

Requirements:

- File must be named `[project-slug]_quotes_view.html` (e.g.,
  `international-institute_quotes_view.html`)
- Must contain the final state for this round — all source quotes
  (selected and unselected), all timeline entries, all trims, all title
  cards, all interstitials, all context beats — baked into the data block
- Must be genuinely self-contained and offline: vendored React 18 +
  ReactDOM UMD bundles inlined, JSX compiled to plain JS at build time —
  no CDN fetches, no runtime Babel, Tailwind-free. This is exactly what
  `build_quotes_viewer.py` produces; never hand-wrap the template.
- Must be fully interactive when opened in a browser, with no network

Document the viewer path in `edit-handoff-v[N].md` under Key Files so the
FCPXML Agent and Jeff always know where to find it.

#### 4. Update `pipeline-state.json`

Increment Edit Agent's `current_version` to N, set `based_on` to the
upstream versions consumed for this round, set `last_run` to the ISO
timestamp.

#### 5. `handoffs/[project-slug]/edit-agent-lessons-v[N].md` (at project close)

**This is the Edit Agent's own feedback-capture handoff.** Write it once, at
the close of the project (after Jeff approves the final cut), not every round.
Together with the corrections log it is how editorial lessons get from the
Edit session into the skill: the Skill Review Agent reads both at project
close. If Skill Review never runs, it still stands on its own as the record of
what this session taught.

Capture, in your own structure, whatever the session surfaced:

- **Editorial-philosophy lessons** — corrections Jeff made to your defaults,
  each worded so it would hold on an unrelated film, with Jeff's own words
  quoted and its scope: **universal**, **this film**, or **not answered**. For a universal lesson,
  suggest where it belongs (which `SKILL-*.md` section). Do not upgrade a
  lesson's scope yourself; a reviewer asks Jeff about the unanswered ones.
- **Structural patterns worth naming** for cross-project reuse, with the
  prior projects they also appear in.
- **Schema / tooling gaps** you hit, with options and a recommendation, for
  Jeff's call.
- **Per-project notes** for the eventual reference example.

There is no required template — a clear, sectioned markdown doc that a
reviewer (or Jeff) can act on is the whole requirement. The uploaded
`edit-agent-lessons-v1.md` from Hammer NER 2026 is the working model.

---

*Edit Agent reference — documentary-junior-editor. Opened from `SKILL-edit.md`.*
