# Edit Agent reference — data model

*Reference for the Edit Agent. `SKILL-edit.md` says when to open this file; the
Cardinal Rules and all editorial judgment live there.*

The schema of the source pool and the timeline, with worked examples. Read it
before writing your first entries file.

---

## Source quotes, segments, timeline entries

This is the structural backbone of the Edit Agent in v5.0. Read it carefully.
Most editorial reasoning depends on understanding the distinction between the
**source pool** (verbatim raw material) and the **timeline** (the playable
work product).

### The source pool

`tagged-quotes-v[N].json` is the **source pool**. It is verbatim, immutable
raw material. Each source quote is decomposed by the Transcript Agent (and
preserved through Synthesis) into an ordered list of `segments[]`:

```json
{
  "source_quote_id": "23",
  "speaker": "Full Name",
  "part": "Act label",
  "startTC": "00:12:34",
  "endTC": "00:13:21",
  "segments": [
    {"idx": 0, "text": "When a patient first comes for a consultation,",
     "startTC": "00:12:34", "endTC": "00:12:37"},
    {"idx": 1, "text": "I want to understand what they actually want.",
     "startTC": "00:12:37", "endTC": "00:12:41"},
    {"idx": 2, "text": "Most surgeons skip that step.",
     "startTC": "00:12:41", "endTC": "00:12:44"},
    {"idx": 3, "text": "I never have.",
     "startTC": "00:12:44", "endTC": "00:12:46"}
  ]
}
```

Segments are atomic from the Edit Agent's point of view. You don't subdivide
them further at the segment level — within a segment, you can apply
`head_trim` and `tail_trim` to shave words off the edges, but you cannot
split a segment in two. If a segment needs to be cut into pieces because the
middle drops out, that is two segments at the source level — request the
Transcript/Synthesis agent re-run with finer segmentation.

In practice, the Transcript Agent segments at sentence boundaries (and at
clear within-sentence pause/topic breaks for long sentences). That granularity
is the right unit for almost all editorial work.

### The timeline

`trimmed-quotes-v[N].json` is the **timeline**. It is a list of
**timeline entries**, in playback order. Each entry is one playable beat in
the cut.

A timeline entry has:

- `entry_id` — unique within this timeline. Derived from the source quote
  num (e.g. `"1"`, or `"1a"` / `"1b"` for split sub-quotes) — not the legacy
  `e_NNN` namespace, which is retired.
- `source_quote_id` — references exactly one source quote
- `segments[]` — ordered references to segments from that source quote, with
  optional per-segment trims. Used by the FCPXML Agent for clip generation;
  the viewer derives a character-range trim representation on top of this.
- `_editCuts` — character-range cuts on the entry's concatenated full-quote
  text, populated by the viewer's character-range trim editor. Used by the
  viewer for the editing UI; the FCPXML Agent reads `segments[]`. **The viewer's
  Export writes `_editCuts` only (no `segments[]`)**, so before an FCPXML build
  the export is passed through `scripts/editcuts_to_segments.py`, which
  reconstructs `segments[]` from `_editCuts` against the source pool (see
  "Fulfilling an export request"). When an entry carries `_editCuts`, they are
  **authoritative** for the viewer's display (the build script honors them rather
  than recomputing from `segments[]` + trims). For mid-segment cuts, `_editCuts`
  can be finer than `segments[]` + word trims can represent — see "Known
  limitation — mid-segment cuts" under Per-segment trims.
- `_subLabel` — `"a"`, `"b"`, etc. when this entry is one of a split set
  from a single source quote; `null` otherwise.
- `membership` — `"tight"` or `"loose"` (see "Membership on every entry"
  in Phase 3). The retired `runtime_recommendation` field is dropped at
  build time — `build_quotes_viewer.py` migrates legacy values
  (must-keep / tight-candidate → tight, everything else → loose;
  non-spoken structural entries are always tight).
- `notes` — optional editorial notes

**Crucially:** a timeline entry is a **contiguous-in-source-order play of
segments from one source quote, with arbitrary internal drops.**

That definition is the heart of the model. Unpack it:

- "From one source quote" — every timeline entry maps to exactly one
  `source_quote_id`. If you want material from quote #23 and quote #41 next
  to each other, that's two timeline entries side by side, not one entry with
  mixed segments.
- "Contiguous-in-source-order" — the segments inside an entry play in their
  original `idx` order. You cannot reorder segments within an entry.
- "Arbitrary internal drops" — you can include any subset of the source
  quote's segments. `[0, 1, 3]` is fine, `[2]` alone is fine, `[0, 2, 4]`
  is fine. Whatever you include plays in source order.

### When does a new timeline entry start?

Two cases force a new timeline entry:

1. **Playback order ≠ source order.** Sentence-level or segment-level
   reorder of a single source quote is expressed as multiple timeline
   entries. If you want to play segment 2 first and then segment 0, that's
   entry A (segments=[2]) and entry B (segments=[0]) in playback order. Each
   entry is contiguous-in-source-order internally; the reorder lives at the
   timeline level.

2. **Segments from multiple source quotes.** Any time you want to intercut
   material from quote #23 with material from quote #41, the timeline has at
   least two entries. Three-way intercuts (#23 → #41 → #23) are three
   entries, in that playback order.

These two cases cover everything you'll ever do. Any time you find yourself
wanting to put two ideas into one entry that violate either rule, **split
into two entries**. Splitting is implicit — there is no separate "split
operation" to invoke. You just write the timeline with more entries.

### Per-segment trims

Each segment reference inside a timeline entry can carry optional trims:

```json
{
  "entry_id": "23",
  "source_quote_id": "23",
  "membership": "tight",
  "segments": [
    {"source_segment_idx": 0,
     "head_trim_words": 3,
     "tail_trim_words": 0},
    {"source_segment_idx": 1},
    {"source_segment_idx": 3,
     "head_trim_words": 0,
     "tail_trim_words": 0}
  ]
}
```

- `head_trim_words` — drop N words from the start of the segment's verbatim
  text. Snaps to word boundaries. The kept span is the segment's text from
  word N+1 to the end (subject to tail trim).
- `tail_trim_words` — drop N words from the end of the segment's verbatim
  text.
- Both default to `0` if absent.

The kept span of a trimmed segment must always be a **contiguous** substring
of the segment's verbatim text. You cannot skip words in the middle of a
segment via `head_trim_words` / `tail_trim_words` — for that, drop the
segment and rely on adjacent segments, or request finer source segmentation.

**Known limitation — mid-segment cuts (documented, accepted as of v5.7).**
The viewer's character-range trim editor *does* let the editor cut words from
the middle of a segment, and editors use it freely (Hammer NER 2026 Round 1:
14 entries had mid-segment cuts). Those cuts are stored as authoritative
`_editCuts` on the entry; the build script honors them for the viewer. But
the FCPXML Agent generates clips from `segments[]` + word trims, which can
only approximate a mid-segment cut with the nearest contiguous span — so at
those specific points the exported FCPXML may **play slightly wider than the
viewer shows**, and the editor refines the in/out in Final Cut Pro. This is
the accepted behavior, not a bug. **`scripts/editcuts_to_segments.py` is where
that approximation happens on export**: it keeps the widest contiguous span for
such a segment and emits a per-entry fidelity note naming the interior words
FCPXML will retain, so you can re-check verbatim before handoff (see "Fulfilling
an export request"). A cleaner long-term fix — extending the
schema to allow multiple disjoint kept ranges per segment (e.g.
`kept_ranges: [[start_word, end_word], ...]`), or segmenting more finely
upstream so cut points fall on segment boundaries — is parked as a
forward-looking item for a dedicated schema pass; it touches the Transcript,
Synthesis, and FCPXML Agents and is out of scope for an in-session edit.

### Worked example: sentence-level reorder

Source quote #23 has four segments: `[0, 1, 2, 3]`.

The editor wants the segments to play in the order `[3, 0, 1]` (lead with the
punch, then context, drop segment 2 entirely):

```json
[
  {"entry_id": "23a", "source_quote_id": "23", "_subLabel": "a",
   "segments": [{"source_segment_idx": 3}]},
  {"entry_id": "23b", "source_quote_id": "23", "_subLabel": "b",
   "segments": [{"source_segment_idx": 0},
                {"source_segment_idx": 1}]}
]
```

Two entries because playback order ≠ source order. Each entry is contiguous
in source order internally.

### Worked example: composite intercut (replaces v3.x split notation)

The editor wants to interleave material from quote #21 and quote #14:
`#21 segments [0,1] → #14 → #21 segments [3,4]`. Three timeline entries:

```json
[
  {"entry_id": "21a", "source_quote_id": "21", "_subLabel": "a",
   "segments": [{"source_segment_idx": 0},
                {"source_segment_idx": 1}]},
  {"entry_id": "14", "source_quote_id": "14",
   "segments": [{"source_segment_idx": 0},
                {"source_segment_idx": 1},
                {"source_segment_idx": 2}]},
  {"entry_id": "21b", "source_quote_id": "21", "_subLabel": "b",
   "segments": [{"source_segment_idx": 3},
                {"source_segment_idx": 4}]}
]
```

This replaces the v3.x split notation. **There is no separate "split"
operation** — splitting is implicit in writing two entries that reference
the same `source_quote_id`. The sub-letter lives in the data model: each
entry of a split set takes an `entry_id` derived from the source quote num
plus a letter (`"21a"`, `"21b"`) and carries the letter in `_subLabel`.

### Why this matters

The v3.x model treated each quote as a roughly-monolithic chunk with optional
splits and a single trim. That worked for simple cuts but broke down whenever
the editing got real — composite intercuts, sentence-level reorder,
mid-quote drops, and partial-segment trims were all kludged into the model
and routinely misrepresented in the viewer and the FCPXML.

The v5.0 model says: **source quotes are clay, decomposed into segments. The
timeline is a list of plays, each play a contiguous-in-source-order subset
of one source quote's segments.** This is the operation set the editor
actually performs. The Cardinal Rule maps onto it cleanly. The FCPXML Agent
generates one clip per source segment per timeline entry, which gives Final
Cut a frame-accurate set of cuts to land on.

---

*Edit Agent reference — documentary-junior-editor v5.17. Opened from `SKILL-edit.md`.*
