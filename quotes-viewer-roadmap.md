# Quote Viewer Roadmap

Single source of truth for quote viewer change requests, consumed by the separate
Claude Code project that owns viewer development (`scripts/quotes_viewer_template.jsx`
and supporting scripts).

The Skill Review Agent files entries here at project close, when the session record
or Jeff's notes show friction that points at the viewer rather than the Edit Agent.
(Older entries below were filed by the Editing Coach, an agent retired on 2026-11-30.)
A project may also keep a
project-scoped copy in `handoffs/[project-slug]/quotes-viewer-roadmap.md`; those
entries migrate to this master file at project close (during the Skill Review
Agent's sync phase).

Each entry follows this micro-structure:

```markdown
### [Short descriptive title]
**Source project:** [project-name(s)]
**Problem:** [The friction in Jeff's words]
**Proposed change:** [What the viewer should do differently]
**Priority:** [P0 blocking / P1 high-friction / P2 nice-to-have]
**Status:** [Filed / In progress / Shipped]
```

The Claude Code viewer project reads this file as its work queue. As items ship,
update the Status field to `Shipped` and reference the commit / PR.

---

## Open items (filed)

### Always-on chat dialogue — every message gets a response
**Source project:** epicor-rf-fager (2026-07-15, first live session in the hosted
viewer during the M1 increment-6 shakeout).
**Problem:** In Jeff's words: "The chat should operate much like it does here
[a Claude conversation]. There should always be a response and an ongoing
dialogue." In Phase A the responder is a local Edit Agent session bridged over
`djed sync` — when no session is attached, messages queue silently against the
"Agent offline" badge, and even when one is attached, responsiveness depends on
its sync cadence. The dialogue expectation is conversational-grade, not
queue-grade.
**Proposed change:** Two horizons. (a) Phase A mitigation: a standing local
watcher (the djed sync poll loop proven 2026-07-15) whenever a working session is
open, so replies land inside a minute; possibly a launchd-style always-on local
responder. (b) The real fix is the A3 milestone (saas-readiness review §5c):
agent moves server-side, always-on, one unified project chat — this entry is
field evidence for pulling A3's priority forward.
**Priority:** P1 high-friction (it shapes whether the hosted viewer feels alive)
**Status:** Filed

### Tweak-log persistence — dump override log on session end
**Source project:** 2026 Nanos Boston brand-video (May 2026), and surfaced during
v5.4 architecture work.
**Problem:** When the Edit Agent's quote viewer session ends, the pending-tweaks
panel (the "Talk to agent" log of overrides Jeff made against the Edit Agent's
proposed cut) lives only in browser state. Jeff hits "Send" and the tweaks flow into
the Edit Agent's chat as a one-shot batch, after which the structured log is gone.
This means the Editing Coach Agent has no persisted input to analyze post-session;
Coach has to fall back to the visible viewer state, Jeff's memory, and the
rough/tight diff in `trimmed-quotes-v[N].json`. Fallback works for Nanos but loses
the iteration pattern data (e.g., promote-then-demote pairs on the same entry, which
indicate uncertainty).
**Proposed change:** At session end (or on every Send), the viewer writes the
pending-tweaks list as `handoffs/[project-slug]/tweak-log-v[N].json` directly to
disk via `window.cowork.callMcpTool('mcp__workspace__bash', ...)`. Schema: each
entry is a structured object with `entry_id`, `change_type` (status_flip / trim /
reorder / drop / split / comment), `before` state, `after` state, `timestamp`, and
optional `note` (if Jeff added free-text via the Comment-on-this button). Preserves
iteration order so reversal pairs are reconstructible.
**Priority:** P0 blocking — without this, the Editing Coach Agent operates in
degraded fallback mode on every project.
**Status:** Shipped — viewer writes `handoffs/[slug]/tweak-log-v[N].json` on Send
and Export via `callBash` (no-op outside Cowork). `applyLocalEdit` now records
structured `{seq, entry_id, change_type, before, after, timestamp, note,
description}` ops; log carries top-level `commentary`/`baseline`/`generated_at`.
Schema matches SKILL-editing-coach.md's documented input. Verified end-to-end in a
browser build (status_flip + reorder captured with before/after).

### Tight-candidate state distinct from must-keep
**Source project:** 2026 Nanos Boston brand-video (May 2026).
**Problem:** Jeff is currently using `must-keep` as a workspace toggle, not as a
conviction signal. Because the Tight Cut view filters to `must-keep` only, Jeff
promotes `probable-keep` quotes to `must-keep` so they appear in the Tight view,
then re-evaluates the expanded Tight cut and demotes the ones that didn't earn the
promotion. This contaminates the override log (many promotions are workspace
toggles, not editorial conviction) and produces the promote-then-demote reversal
pattern that's hard for Coach to interpret correctly.
**Proposed change:** Add a third recommendation state — `tight-candidate` — distinct
from `must-keep`. Edit Agent populates it during the rough cut for quotes it judges
borderline-essential. Tight Cut view filters to `must-keep + tight-candidate`. Jeff
promotes/demotes between `probable-keep`, `tight-candidate`, and `must-keep` as
three meaningful states rather than two-with-a-workaround. Keeps the must-keep
signal clean.
**Priority:** P1 high-friction — works around an active editorial pain point; ships
alongside the SKILL-edit.md `tight_priority` change below for full benefit.
**Status:** Shipped (viewer + build-script halves) — the rec badge now cycles three
states (must-keep → tight-candidate → probable-keep); the Tight cut filters to
must-keep + tight-candidate via a shared `inTightCut` predicate (used by Tight view,
export, runtime totals, and the Library hide-in-cut filter). New teal badge + card
styling. `build_quotes_viewer.py` no longer collapses `tight-candidate` to
probable-keep. Verified in a browser build (3-state cycle + Tight cut composition).
⚑ DEPENDENCY (out of viewer scope): the Edit Agent populating `tight-candidate`
during the rough cut requires a SKILL-edit.md change — that file is owned by the
Editing Coach. Until that lands, Jeff sets tight-candidate manually (which is exactly
the clean workspace state this item asked for). Flagged in skill-review-notes; NOT
editing SKILL-edit.md unilaterally.
❓ OPEN QUESTION (Jeff, 2026-05-21): suspects three tiers may be unnecessary — that
two (must-keep / probable-keep) might suffice. Will try the three-tier version in a
real session. **For the Editing Coach to evaluate after real use:** does the
tight-candidate tier measurably reduce the must-keep-as-workspace pattern (promote-
then-demote reversals in the tweak log)? If not, revert to two-tier — it's a clean
one-commit backout (2-state badge cycle + `inTightCut` = must-keep only).

### Tight_priority ranking inside probable-keeps (skill-side + viewer-side)
**Source project:** 2026 Nanos Boston brand-video (May 2026).
**Problem:** The Edit Agent hands Jeff a flat pile of `probable-keep` quotes with
no ranking inside the pile. Jeff has to figure out which ones earn promotion to
Tight, which manifests as the must-keep-as-workspace workaround above.
**Proposed change:** Two-part. (1) SKILL-edit.md change: Edit Agent populates a
`tight_priority` field on each `probable-keep` entry (high / medium / low), ranking
which ones it judges most likely to earn promotion to Tight. (2) Viewer change:
expose `tight_priority` as a visible badge on each probable-keep card; allow
sorting by tight_priority within an act. Combined with the tight-candidate state
above, this lets Jeff scan ranked candidates rather than discover them by
experimentation.
**Priority:** P1 high-friction — the viewer half is paired with the tight-candidate
state.
**Status:** Filed — viewer half was built (badge + view-only sort) then **reverted on
Jeff's call (2026-05-21)**. ✋ DESIGN OBJECTION (Jeff): the cut is meant to be read
top-to-bottom as a narrative (Cardinal Rule 2). **Any sort by confidence pulls quotes
out of their intended playback order** — even a "view-only" sort is misleading and
fights the read-through. The HIGH/MED/LOW *sort* is rejected on these grounds.
Re-attempt only with a NON-reordering design (e.g. a passive ranking badge that never
changes card order, if it's wanted at all — Jeff did not request this; it was
Coach-filed off Nanos). The skill-side half (Edit Agent populating `tight_priority`)
was never built. Reverted commit removed the badge, the sort toggle, the build-script
passthrough, and the demo fixture values.

### Drag-to-reorder in Edit view is broken (regression)
**Source project:** Surfaced during v5.5 work session (2026-05-21), reflecting on
the post-Nanos Editing Coach design conversation. Confirmed by Jeff.
**Problem:** The drag-to-reorder affordance in the Edit view is not working. The
CHANGELOG v5.3 entry explicitly describes drag-and-drop reorder via the left-edge
drag handle as working ("not the whole card — fixes the text-selection-hijack
failure mode"). Current state diverges from documented state. Without working
drag-to-reorder, Jeff has to use the ↑/↓ move buttons exclusively, which is slow
for any non-trivial reordering and discourages exploration of alternative
sequences.
**Proposed change:** Diagnose and fix. Likely candidates: event-handler regression
during a recent template rebuild, drag-and-drop library version mismatch, or
the left-edge drag handle's event binding was lost. Verify against the v5.3
CHANGELOG description of the intended behavior.
**Priority:** P0 blocking — core editing affordance broken; degrades the entire
Edit view experience.
**Status:** Shipped — root cause: native HTML5 drag-and-drop is unreliable inside
Cowork's sandboxed artifact iframe. Reimplemented drag using pointer events
(`onPointerDown` + `setPointerCapture` + `onPointerMove`/`onPointerUp`), which work
in every context and are synthetically testable. **The whole card is the drag source**
(not just the small left-edge grip — grabbing the quote was the natural gesture and
the handle-only design made the feature undiscoverable), excluding buttons and the
trim/text editors; a 5px move threshold distinguishes a drag from a click and text
selection is suppressed mid-drag. Verified with real mouse drags in a browser
(body-drag reorders, buttons/trim still work, no text-selection hijack).
NOTE for Coach/SKILL-edit.md: SKILL-edit.md:1080
says drag reorders "within or across acts," but the implementation (both before and
after this fix) constrains drag to within an act; cross-act moves go through the
act-reassign dropdown. Flagging the doc/behavior discrepancy — not changing
SKILL-edit.md unilaterally.

### Interstitials between quotes — regression
**Source project:** Surfaced during v5.5 work session (2026-05-21). Per Jeff:
"Add back the ability to add interstitials between quotes."
**Problem:** The ability to add interstitials (title cards, context beats,
B-roll cues) between quotes in the Edit view is no longer present. This was
working in a prior version. Without this, Jeff cannot satisfy Cardinal Rule 2
(Narrative Coherence) directly in the viewer — the rule explicitly requires
proposing interstitial text when transitions break, and the viewer is supposed
to be where editorial changes happen ("the Viewer Is the Source of Truth" per
SKILL-edit.md). Currently interstitial work has to happen by chatting with the
Edit Agent and asking it to bake them back into the viewer.
**Proposed change:** Restore the interstitial affordance — likely an "+
interstitial" button between adjacent entries in the Edit view, opening a
small editor for the interstitial text + duration estimate. The interstitial
should persist as a distinct entry type in `trimmed-quotes-v[N].json` (entry
type field: "quote" | "title_card" | "interstitial" | "context_beat"). The
underlying data model already supports this per SKILL-edit.md's title-card
and context-beat references; the viewer just needs the UI.
**Priority:** P0 blocking — blocks the viewer from being a complete surface for
Cardinal Rule 2 compliance; forces work-arounds through chat.
**Status:** Shipped — restored the "+ interstitial" affordance (matches the button
SKILL-edit.md:932 documents) as slim insertion controls between every Edit-view
entry and at each act head. Opens an inline editor with a type selector
(interstitial / title_card / context_beat), text field, and duration estimate.
Non-spoken entries now have a dedicated amber card with editable text/intent +
duration (text editing is allowed — not a verbatim quote; Cardinal Rule 1 governs
spoken quotes only), reorder, act-reassign, rec badge, drop, comment. Review view
renders them inline in the narrative flow — attributed as their type (e.g.
"— TITLE CARD") with italic text to set them apart from verbatim quotes. Persists
via existing round serialization.
Verified end-to-end in a browser build (render, add, Review). No SKILL-edit.md change
needed — the data model already supported these entry types.

### Quote Library — filter out quotes already in the timeline
**Source project:** Surfaced during v5.5 work session (2026-05-21). Per Jeff:
"In the quote library be able to filter out quotes that already appear in the
timeline."
**Problem:** The Quote Library currently shows every catalogued quote without
distinguishing which are already pulled into the active cut and which remain
unused. When the cut is forming and Jeff is looking for material that hasn't
landed yet (orphans worth considering, missing beats), he has to mentally
cross-reference the Edit view against the Library. High friction at exactly
the moment Jeff is doing the "what am I missing" pass.
**Proposed change:** Add a filter toggle to the Quote Library view: "Hide
quotes in current cut." When enabled, hides any quote whose `source_quote_id`
appears as a `source_quote_id` on any timeline entry in the active round +
sub-cut (Rough or Tight, whichever is currently selected). Default: off
(show all). Toggle state persists across sessions via localStorage in the
viewer.
**Priority:** P1 high-friction — meaningfully improves the "find unused
material" workflow during reduction passes.
**Status:** Shipped — added a "Hide quotes in current cut" toggle to the Library
toolbar. Hides any source quote whose `num` appears as a `source_quote_id` on a
timeline entry in the active round, respecting the Rough/Tight cut (Tight uses the
shared `inTightCut` predicate). Default off; persisted per project in localStorage.
Verified in a browser build (8 in-cut quotes hidden, choice survives reload).

### Quote Library — re-tag act assignment
**Source project:** Surfaced during v5.5 work session (2026-05-21). Per Jeff:
"In the quote library add the ability to change how the quote was tagged,
i.e. change from Act 1 to Act 2 and so on."
**Problem:** Act reassignment is currently available only from the Edit view
(per SKILL-edit.md: "act-reassign dropdown" on each quote card). When Jeff
is browsing the Quote Library and spots a mis-tag, he has to switch to the
Edit view, find the quote there (only possible if it's currently in the
cut), reassign it, then switch back. For quotes not currently in the cut,
the reassign isn't even possible without first pulling the quote into the
cut.
**Proposed change:** Add the same act-reassign dropdown to each quote card
in the Quote Library view. Behavior identical to the Edit view's dropdown
— change persists to the quote's act tag in the source pool. Update is
visible immediately in both views.
**Priority:** P1 high-friction — closes a parity gap that forces unnecessary
view-switching.
**Status:** Shipped — added the act-reassign dropdown to each (non-orphan) Library
card, reusing the `.reassign-pop` pattern. Source-quote act is lifted into viewer
working state (`sourceActOverrides` + `quoteActOf`) so the Library regroups
immediately. The change is logged as a `reassign_source_act` tweak so the Edit Agent
persists it canonically to the source pool — the viewer does NOT overwrite the
upstream `tagged-quotes` file. Timeline entries keep their own `part` (no silent
moves). Verified in a browser build (#3 re-tagged Act 1 → Act 2, regrouped, op
logged).

### Quote Library — search
**Source project:** Surfaced during v5.5 work session (2026-05-21). Per Jeff:
"In the quote library view, add a search function."
**Problem:** Quote Libraries at project scale (Nanos had 373 quotes across
10 speakers) are hard to navigate without text search. Currently Jeff can
filter by speaker and act, but finding a specific remembered phrase or
keyword requires scrolling.
**Proposed change:** Add a search input at the top of the Quote Library
view. Real-time filter that matches against quote verbatim text (the
primary field) and optionally rationale text. Case-insensitive, no regex
required. Search applies AFTER existing speaker/act filters (composable).
Empty search = no filter. Search state does NOT persist across sessions
(it's transient by nature).
**Priority:** P1 high-friction — the value scales with project size; Nanos
(373 quotes) and beyond will feel this more than smaller projects.
**Status:** Shipped — added a search input to the Library toolbar. Real-time,
case-insensitive substring match on verbatim quote text + rationale, composed
AFTER the speaker/act filters and the hide-in-cut filter. Shows a live match count;
transient (not persisted). Verified in a browser build (quote-text match, rationale
match, and composition with the speaker filter).

---

## Open items — hammer-ner-2026 batch (filed 2026-05-29)

> **Provenance note:** These six entries were reconstructed on 2026-05-29 in the viewer
> dev session from the launcher brief; the original Coach filing was not recovered on
> disk (no project-scoped roadmap, tweak-log, or lessons-learned survived in
> `handoffs/hammer-ner-2026/`). Open specifics that the brief deferred "to the entry"
> were settled directly with Jeff on 2026-05-29 and are recorded inline below.
> Entries 1–3 are one coherent redesign of how the viewer represents cut membership —
> built together. Items 4 and 5 are more separable.

### AUTHORITATIVE membership model — Tight / Loose / Library
**Source project:** hammer-ner-2026 (May 2026)
**Problem:** The viewer's current model — one timeline with a per-entry conviction tier
(`must-keep` / `tight-candidate` / `probable-keep`) plus a Rough/Tight *view* filter —
conflates "how convinced am I" with "is it in the cut." It produced the
must-keep-as-workspace contamination and the promote/demote churn. The mental model an
editor actually works in is membership, not conviction.
**Proposed change:** Replace conviction tiers + the Rough/Tight toggle with an
authoritative two-window membership model over three strata. **Tight** = the active
default working cut. **Loose** = a fuller reference cut, kept **LIVE** (re-derived from
current state, never frozen). **Library** = the full source pool. Three verbs move
entries between strata (see "Three persistent strata" below). Retire
`runtime_recommendation`, `REC_CYCLE`, the rec badge, `cutFilter`, and `inTightCut`
entirely. This supersedes and obviates the earlier `tight-candidate` work and its
cross-scope dependency (Edit Agent populating `tight-candidate`) — flag for Coach.
**Priority:** P0 — foundational; everything else builds on it.
**Status:** Shipped (with "Three persistent strata" below — one commit). Every timeline
entry now carries `membership: "tight" | "loose"`; `membershipOf(entry)` migrates legacy
data on load (must-keep + tight-candidate → tight; probable-keep → loose; non-spoken
structural entries → tight). Retired `runtime_recommendation`, `REC_CYCLE`, the clickable
rec badge, `cutFilter`, and `inTightCut` from the JSX; the build script's
`migrate_recommendations_two_tier` became `migrate_membership` (assigns membership, drops
`runtime_recommendation` from emitted entries). Verified in a browser build: migration
maps legacy recs, no console errors, build-script migration unit-tested.
⚑ Cross-scope flag for Coach (NOT edited here): the `tight-candidate` SKILL-edit.md
dependency is now obsolete — see the existing cross-scope section below.

### Three persistent strata an editor dances between
**Source project:** hammer-ner-2026 (May 2026)
**Problem:** Membership needs an unambiguous containment rule and unambiguous verbs, or
"drop" becomes destructive-by-accident and the windows drift out of sync.
**Proposed change:** Enforce **Library ⊇ Loose ⊇ Tight**. Tight is the hub. Verbs
(settled with Jeff 2026-05-29):
- **Cut** — Tight → Loose. The only one-level demotion; lives in the Tight window.
- **Add** — Loose → Tight, *and* Library → Tight (pulling a quote from the Library lands
  it straight in Tight). Upward movement always targets Tight.
- **Drop** — Tight or Loose → Library, all the way back (a one-level drop would just
  duplicate Cut, so there is no intermediate stop and no separate "banish" verb).

This gives Loose a clean meaning: *entries cut from Tight but not dropped.* The only way
into Loose is by cutting from Tight. Naming: strata Tight / Loose / Library (avoid
"archive" — collides with version history); verbs Cut / Add / Drop. Dropping from tight
demotes to **Library**, not Loose (resolves the brief's internal contradiction).
**Priority:** P0 — the data/containment detail behind the membership model.
**Status:** Shipped (with the membership model above — one commit). Verbs implemented in
each card's action row: **Cut → Loose** (tight cards, blue `btn-cut`), **Add Back → Tight**
(loose cards, green `btn-add`), **Drop → Library** (red `btn-drop`, relabeled from the old
"Drop entry"). Quote Library **Add** lands a quote straight in Tight (`membership:"tight"`).
Each membership move records a `set_membership` tweak-log op (before/after). Per Jeff
(2026-05-31), interstitials/title-cards/context-beats get the Cut/Add Back verbs too (not
pinned to Tight). Window toggle replaces Rough/Tight: **Tight** (default, green) shows
`membership==tight`; **Loose** (blue) shows tight ∪ loose; metric + Export sit in this
block; `inActiveWindow(e)` rewired through sourceIdsInCut, passesTimelineFilters, runtime
totals, the header toggle, export, and renderReview. Verified in a browser build: Tight
shows 6 / Loose shows 9 on the fixture, Cut/Add Back/Add move membership and log ops,
palette matches the approved mockup (green=Tight, blue=Loose, red=destructive).

### Unify Edit + Review into one page with per-card reveal
**Source project:** hammer-ner-2026 (May 2026)
**Problem:** Edit and Review are separate tabs; you can't read the cut clean and tweak
one quote in place without tab-switching and losing your place.
**Proposed change:** Collapse Edit and Review into one surface. Default = clean read
(Review styling). Any card flips to edit-in-place ("uncover the stone for that one
quote") while surrounding cards stay clean; multiple cards open at once; a global
all-on / all-off control.
**Priority:** P1.
**Status:** Shipped. Collapsed the Edit and Review tabs into one "Edit" surface (Quote
Library stays separate). Default per-card state is a clean read (`renderCleanCard` —
Review-style speaker/type + timecode + quote, membership chip and colored edge shown only
in the Loose window). Each clean card exposes ONLY a ✎ Edit button (`.rc-tool.edit`);
Cut / Add Back / Drop / Trim / Split all live inside the revealed edit card, per the
settled decision. ✎ Edit flips that one card to edit-in-place (`revealedIds` Set), a ✕ Done
button collapses it back, neighbors stay clean, and multiple can be open at once. Header
gains a global **Reveal all / Collapse all** block (acts on the active window). Retired
`renderReview` and `reviewScope`. Verified in a browser build (node transpile OK; clean↔
revealed toggle, reveal-all/collapse-all, Loose-only chips all present).

### "Talk to agent" should send iteratively (send-and-keep-working)
**Source project:** hammer-ner-2026 (May 2026)
**Problem:** The "Talk to agent" panel is a single cumulative catalog sent once. You
can't fire off a scoped batch mid-session and keep working — the model is one-shot.
**Proposed change:** Per-send queue: accumulate tweaks → Send a scoped batch at any time
(no viewer rebuild, Jeff keeps working) → panel **clears** and accumulates fresh for the
next batch. **Send-and-keep-working only — NOT live in-place rebuild.** Decisions
settled with Jeff 2026-05-29:
- **Persistence:** keep one cumulative `handoffs/[slug]/tweak-log-v[N].json` (Option A),
  appending every batch into it with a `batch` number + timestamp on each op so batch
  boundaries are preserved. Coach reads one file (matches `SKILL-editing-coach.md`).
- **Per-batch intent note:** one free-text reasoning note per batch, entered at Send
  time and stored on the batch, so the reasoning travels with the ops it explains.
- **Retire "Comment on this":** the per-op comment button (and its `comment` op) is
  removed; per-batch notes replace it. ⚑ Cross-scope flag for Coach: this drops the
  per-entry "Comment on this" annotations that `SKILL-editing-coach.md` lists as a named
  pattern category — Coach's documented input changes. Not editing the Coach skill file
  from the viewer project.
**Priority:** P1.
**Status:** Shipped. The panel is now per-batch: a per-round `batchByRound` counter tags
every op with the batch it was made in (`currentBatchOps()` scopes the panel + each Send to
the current batch). **Send batch** copies that batch's message to the clipboard, appends the
batch to the cumulative `handoffs/[slug]/tweak-log-v[N].json` (schema_version 2: per-op
`batch` field + a top-level `batches[]` of `{batch, note, sent_at}`), advances the counter,
and clears the panel for the next batch — no viewer rebuild, Jeff keeps working. The
"Editorial commentary" textarea is replaced by a per-batch **"Why this batch?"** intent note
stored on the batch. Discard-all was dropped (not in the approved mockup). Verified in a
browser build (node transpile OK; schema-v2 + batches[] + per-op batch tag + Send-batch flow
all present; zero `commentary`/`Comment on this` remnants).
⚑ Cross-scope flag for Coach (NOT edited here): `SKILL-editing-coach.md` lists per-entry
"Comment on this" annotations as a named pattern category and documents the tweak-log
schema — both change (button retired; log is now schema_version 2 with batch markers +
per-batch intent notes). Surface to the Coach skill owner.

### BUG: split function duplicates the quote instead of splitting it
**Source project:** hammer-ner-2026 (May 2026)
**Problem:** Splitting an entry clones the full `segments[]` onto both halves instead of
partitioning the segment range — you get two copies of the whole quote, not a head and a
tail.
**Proposed change:** Split should partition the segment range across the two entries
(head → A, tail → B) with the boundary trims set on each side, preserving verbatim
integrity. Self-contained; can ship independently of the membership rework.
**Priority:** P1.
**Status:** Shipped. `executeSplit` previously gave every sub-entry `_editCuts: []`, so
each half rendered the full quote (the clone). Now each sub-entry keeps only its character
span `[boundaries[i], boundaries[i+1]]` of `fullQuoteText(entry)` by setting `_editCuts`
to the complement of that span (`[0, keepStart]` when not the head, `[keepEnd, len]` when
not the tail). No quote text is altered — only the per-half trim ranges differ, so verbatim
integrity holds (Cardinal Rule 1). Verified with a node unit test against the real
`buildKeptText`: a 2-way split yields the head and tail, a 3-way split yields three
non-overlapping pieces whose join reconstructs the original, and no half equals the whole.

### Export → "Send to FCPXML Agent" (handoff, not in-viewer build)
**Source project:** hammer-ner-2026 (May 2026) — design tie-in to the membership rework.
**Problem:** The viewer built the FCPXML itself (writing `trimmed-quotes-v[N].json` then
shelling `build_fcpxml.py`). That in-viewer build is failure-prone without the FCPXML
Agent's caption-matching, clip-type branching, and FCP-import handling around it; it also
spoke the retired rough/tight vocabulary.
**Proposed change:** Rename the "Export XML" button to **"→ Send to FCPXML Agent"** and turn
export into a handoff. On click the viewer writes `trimmed-quotes-v[N].json` for **whichever
window is selected** (Tight or Loose) and opens a modal with a pre-filled FCPXML Agent launch
prompt to paste into a new Cowork task.
**Priority:** P1 (ships with the batch).
**Status:** Shipped. `exportToFCPXML` now branches on `hasCallMcpTool()`: in Cowork it writes
the cut file to disk (and best-effort persists the tweak log); in a plain browser it degrades
to a file **download**. Either way the modal shows step 1 (what was written, with the live
entry/▸time count for the selected window) and step 2 (the ready-to-paste agent prompt with a
Copy button). The prompt references `SKILL-fcpxml-params.md` / `SKILL-fcpxml.md`, names the
selected window + output path, and sets the model to Sonnet 4.6. The payload carries
`window` + the window-filtered `entries`. Verified in a browser build (node transpile OK;
button renamed, modal CSS present, download-degrade path present, no `build_fcpxml.py` /
"Export XML" remnants).
⚑ Cross-scope flag (NOT edited here): `editing-session-guide.md` documents the old direct-build
export and the stale rough/tight viewer vocabulary — both are superseded (Tight/Loose windows
+ the FCPXML-Agent handoff). Surface to that guide's owner.

### [SUPERSEDED] Replace rough/tight toggle + conviction tiers with subtractive refinement in place
**Source project:** earlier entry, pre-2026-05-29 (original text not recovered)
**Status:** Superseded in terminology by the AUTHORITATIVE membership model above
(rough → Loose, tight → Tight). Implement to the membership model where they differ.
Retained as a pointer only; no separate build item.

---

## Open items — 2026-06-09 kickoff brief (TC Pain Clinic organic)

> **Provenance:** `Downloads/quote-viewer-kickoff-brief.md`, prepared 2026-06-09 from
> the TC Pain Clinic 2026 (organic variant) editing session + Skill Review pass.
> Carries the data contract that prevents the blank-page crashes, plus a P1–P5 punch
> list. Worked as one batch on 2026-06-09 (commits local, not pushed).

### Browser-first persistence — local save-helper + download fallback
**Source project:** TC Pain Clinic 2026 organic (kickoff brief P1).
**Problem:** The viewer runs browser-first, but the working-round Save (and the tweak
log) wrote only via Cowork's `callMcpTool` disk path — dead in a plain browser tab, so
Tight selections silently evaporated. Highest-leverage gap.
**Proposed change:** A browser-viable persistence path so selections actually persist.
**Priority:** P1.
**Status:** Shipped (`622e95b`). Added `scripts/viewer_save_server.py` — a tiny
localhost helper (sandboxed to `<root>/handoffs/**.json`, 127.0.0.1-only, CORS) the
viewer POSTs `{path, content}` to. New `persistFile()` picks the most robust available
tier: **Cowork callMcpTool → local helper → browser download** (never-lose-data
fallback). `saveAsNewRound` (previously a no-op outside Cowork) now persists; export
gains the helper tier; the tweak log writes via Cowork-or-helper but never forces a
download. **Jeff chose helper+fallback** (2026-06-09) for max robustness. Verified:
helper endpoints + path sandbox via curl; a real cross-origin browser POST
(localhost:8772 → 127.0.0.1:8765) wrote the file with the page rendering clean.
▶ Usage: run `python3 scripts/viewer_save_server.py` from the project/SSD root while
working in the viewer; without it, saves degrade to downloads.

### Fail the build loud on input-contract violations
**Source project:** TC Pain Clinic 2026 organic (kickoff brief P2).
**Problem:** The silent `["Act 1","Act 2","Act 3"]` act_labels fallback and the bare
`speakers: []` default each produced a blank page with no error.
**Proposed change:** Replace silent fallbacks with a hard, descriptive failure;
schema-check speakers as `{name, slug}` before build.
**Priority:** P2.
**Status:** Shipped (`387a1f4`). Dropped the act_labels default; `validate_project_metadata()`
now aborts the build (`BuildContractError`, non-zero exit) on empty/missing act_labels
or non-`{name,slug}` speakers, on **both** build paths (`--data` fixture and `--slug`
handoffs), naming what's wrong and where. Verified: good fixture builds (exit 0); empty
act_labels and string speakers each abort with exit 1 + a clear message.

### Guard the speaker-color lookup (already shipped 2026-06-01)
**Source project:** TC Pain Clinic 2026 organic (kickoff brief P3).
**Problem:** A quote whose `speakerSlug` had no matching speaker (or string-form
speakers) threw and blanked the whole page.
**Priority:** P3.
**Status:** Shipped earlier (`67b1082`, blank-page fix batch). Every color lookup
(`quotes_viewer_template.jsx` clean/entry/review cards) degrades to a default color via
`speakerColors[slug] || {bg,fg}`, so a single bad record can't throw. P2 now also blocks
string-form speakers at build time. ❓ Minor open sub-point (not built; not requested):
the brief also suggested a *visible warning* on degrade — currently the fallback is
silent. Left out per simplicity bias; re-file if it's actually wanted.

### Pre-handoff QA gate — committed render/regression harness
**Source project:** TC Pain Clinic 2026 organic (kickoff brief P4).
**Problem:** Last session's verify harness lived in `/tmp` and was never committed, so
the historical blank-page bugs had no standing regression test.
**Proposed change:** Commit the harness as a runnable gate; add fixtures for each known
failure mode; make it a required build/QA step.
**Priority:** P4.
**Status:** Shipped (`08dbb19`). `scripts/test_viewer_build.py` runs 6 checks and exits
non-zero on any regression (drop into the build/QA flow). Four committed negative
fixtures in `scripts/test-fixtures/`: missing act_labels, string speakers, empty orphan
pool, string `source_quote_id`. Verified the gate has teeth (a regressed fixture flips
it to exit 1). **Implementation note:** built as a zero-dependency build-level gate
rather than Babel+jsdom — this repo is deliberately npm-install-free (vendored
Babel/React), and all four brief failure modes are assertable at the build/migration
layer. Full runtime render smoke-tests run via the Claude Preview MCP (used for P1+P5).

### Surface orphan-pool emptiness
**Source project:** TC Pain Clinic 2026 organic (kickoff brief P5).
**Problem:** The Quote Library's orphan section rendered only when orphans existed, so
an empty orphan pool (a silent upstream merge gap) looked identical to a healthy one.
**Proposed change:** Show an explicit "no orphans found in pool" state instead of
nothing.
**Priority:** P5.
**Status:** Shipped (`b266437`). The Orphans section is now always rendered, with three
states: list / "none match the current filters" / an amber warning that orphans were
likely not merged upstream (`is_orphan:true` inside `tagged-quotes-v*.json`). Verified
in a browser build: good fixture (1 orphan) lists it; zero-orphan pool shows the amber
merge-gap warning.

### [DECISION] Canonical home for viewer feedback — this roadmap
**Source project:** TC Pain Clinic 2026 organic (kickoff brief §4).
**Decision:** This file (`quotes-viewer-roadmap.md`, in the Claude Code viewer repo) is
the single source of truth for viewer feedback — already true on the viewer side.
⚑ Cross-scope (Coach territory, NOT edited here): the brief's other half is pointing the
Editing Coach SKILL at this file instead of a skill-repo copy. That instruction lives in
`SKILL-editing-coach.md` — update on the next Coach pass.

---

## Cross-scope dependencies — for Editing Coach / Skill Review

The viewer batch (v5.6, 2026-05-21) shipped the **viewer + build-script halves** of
two items that also need a **`SKILL-edit.md`** change. `SKILL-edit.md` is owned by the
Editing Coach, so the viewer project did NOT edit it. These are the open coordination
items:

1. **Edit Agent should populate `tight-candidate`** during the rough cut for
   borderline-essential quotes. The viewer now supports the state (badge cycle + Tight
   cut filter); until the Edit Agent emits it, Jeff sets it manually. Needs a
   `SKILL-edit.md` rule change (the documented system is currently two-tier:
   must-keep / probable-keep only).

(The `tight_priority` ranking item was built then reverted on Jeff's call — its sort
violates narrative reading order. See that roadmap entry above; no SKILL-edit.md work
is pending for it.)

Also flagged (doc/behavior discrepancy, no code change made): `SKILL-edit.md:1080`
says drag-to-reorder works "within or across acts," but the viewer constrains drag to
within an act (cross-act moves use the act-reassign dropdown). Reconcile the doc or
the behavior — surfaced for the skill owners to decide.

**Added from the 2026-06-09 kickoff-brief batch (NOT edited here):**

2. **`SKILL-editing-coach.md` should point at this roadmap** as the single feedback
   sink (kickoff brief §4). Done on the viewer side; the Coach SKILL still references a
   skill-repo copy. Coach territory — update on the next Coach pass.

3. **Synthesis should emit orphans as `is_orphan:true` entries inside
   `tagged-quotes-v*.json`** (durable fix). The build best-effort-parses standalone
   `*-orphans-v*.md`, and the viewer now surfaces an empty orphan pool (P5) — but the
   real fix is upstream emission so orphans arrive reliably. Synthesis/Transcript
   territory.

4. **Standardize `source_quote_id` as an integer** in the documented `trimmed-quotes` /
   `editing-versions` schema (the build coerces string→int, now regression-tested, but
   the SKILL examples should pick one type). Edit/skill-doc territory.


## Open items — valley-outreach-2026 session (filed 2026-09-28)

### Timeline card header — move Cut / Drop away from Trim (mis-click)
**Filed by:** Edit Agent, on Jeff's request (2026-09-28, valley-outreach-2026 Act 1/Act 2 passes).
**Problem:** the Timeline card header groups **Cut · Drop · ✎ Trim** as three adjacent
buttons. Trim is the most-used control and Cut is destructive-feeling (sends the entry
to the Cuts bin); Jeff repeatedly hits Cut when reaching for Trim.
**Ask:** separate the affordances — e.g. keep Trim (and Split) on the right where it is
and move Cut / Drop to the left of the header or into an overflow "···" menu; or put
visible spacing + a different visual weight between the destructive pair and the edit
pair. Keep keyboard/hover behavior unchanged.
**Priority:** small, high-frequency friction — do with the next viewer pass.

### Header entry-count / runtime tally does not follow the act filter
**Filed by:** Edit Agent on Jeff's observation, 2026-09-28. The strip's "N entries · M:SS" is
by design the whole working (tight) cut across all acts (`activeEntries = tightEntries`),
so it doesn't change when Jeff clicks Act 1 vs Act 2; the per-act figure lives in the act
heading ("What It Takes · 7 entries · ~1:46"). Jeff expected the header to follow the act
nav. Options: (a) header follows the act filter and a separate "Film: N · M:SS" chip keeps
the total; (b) put per-act tallies on the act-nav pills (already requested in the CLC 2026
notes, D2). Jeff to pick.

### BUG: after "Reset cuts", the Split panel still strikes through the trimmed words
**Filed by:** Edit Agent on Jeff's report, 2026-09-28. Jeff reset the cuts on a quote, then
opened Split, and the split selector still showed the previously trimmed words as cut.
**Likely cause (from the template):** the trim panel's **Reset cuts** button only clears the
panel's local draft (`setEditCuts([])`); the entry's `_editCuts` is not written until
**Save trim** is clicked. `SplitPanel` reads `entry._editCuts` directly, so if Split is opened
without saving the trim first (or from a card whose draft was never committed), it strikes
through the stale cuts. Either a UX trap (Reset needs an explicit Save) or a stale-entry read.
**Fix options:** make Reset cuts commit immediately (it's already a destructive-styled
button); or have SplitPanel read the trim panel's live draft when one is open; and disable
Split while a trim draft is unsaved with a hint ("save or cancel the trim first").
**Priority:** correctness bug in the two most-used controls — next viewer pass.

### Two viewer instances clobber `edits/<edit>/current.json` (see session notes)
**Filed by:** Edit Agent, 2026-09-28. Full write-up + brainstorm candidates in the
project's `handoffs/valley-outreach-2026/drafts/edit-session-corrections.md`. Jeff wants
a design brainstorm after the session; not to be solved unilaterally by the viewer project.

### Content title cards / interstitials now render in FCPXML (FIXED in-session, needs commit)
`build_fcpxml.py` keeps non-spoken v5 entries in playback order as card placeholders (speaker
"TEXT", `card` payload) and `generate_fcpxml.build_spine()` renders each as a gap-with-title via
`create_section_divider()` with the entry's `estimated_seconds` (frame-quantized). The verifier
skips placeholders and counts cards as expected title gaps. Backups: `*.py.bak-cards`. Closes the
W2/C6 item that bit CLC (4 cards), Keystone (4) and Valley Outreach (6). Needs a regression test.

### Viewer runtime estimate returned 0s for HH:MM:SS:FF timecodes (FIXED in-session)
`tcToSeconds()` in `quotes_viewer_template.jsx` only parsed 2- and 3-part timecodes; the
pipeline's transcript TCs are 4-part with frames. Patched 2026-09-28 on the SSD copy
(frames / 23.976); backup at `quotes_viewer_template.jsx.bak-tc`. Needs commit to the repo.

## Open items — valley-community-response session (filed 2026-10-26)

### "What changed since export" list
**Filed by:** Edit Agent at Jeff's direction, 2026-10-26. After the first export Jeff trims in
Final Cut, so the viewer and FCP drift. A one-click list of Timeline changes since the last
export (cuts, trims, card text, order), in timeline order, lets him carry viewer changes into
FCP by hand. The agent produced this list manually on 2026-10-22 by diffing the export step
against `current.json`.

### Read a Final Cut XML back in as a step
So a later viewer export doesn't undo Jeff's FCP trims: import an FCP-exported XML, map clips
back to entries and `_editCuts`, land it as a `jeff` step. `extract_fcpxml.py` is the starting
point. Largest item in this batch.

### Warn at trim time when a cut won't export cleanly
An interior (mid-segment) cut plays wider in the FCPXML; today that only surfaces in the
converter's fidelity report at export. Flag it on the card when the trim is saved.

### Runtime target optional
`target_runtime_seconds` was still 120 after Jeff dropped the target ("as tight as possible
without losing important details"). Allow "no target"; the header tally should then show
runtime without a goal.

### Split reachable without trim mode
Opening a card enters trim mode, so Split always shows disabled on first look (filed by Jeff
2026-10-20: "it doesn't look like the split function for quotes is working"). Make Split
reachable directly (card-level mode toggle, or auto-cancel an untouched trim draft).

### Start the save server automatically
The server dies with every Claude session, so each session starts with a manual restart.
Have the session start it (or ship a one-line launcher).

---

---

*Maintained as part of the `documentary-junior-editor` skill set. Coach writes here;
the Claude Code viewer project reads here.*
*Current as of: 2026-10-26*
