#!/usr/bin/env python3
"""Verbatim gate (Cardinal Rule 1) for a cut — deterministic, not a self-read.

WHY THIS EXISTS
---------------
Cardinal Rule 1 says every word that plays must be verbatim from its source
quote. Until now the Edit Agent verified that by reading word spans itself at
emit time — a mechanical comparison across dozens of entries, which is exactly
the kind of check a model skims. The by-hand procedure also walked
`segments[]` + word trims, while the trims the viewer and the agent actually
write are character ranges (`_editCuts`). This script checks the representation
that is really in the cut, and fails loudly with the entry named.

A spoken entry never stores its own words. It stores a `source_quote_id` and
either `_editCuts` (character ranges cut out of the source quote's full text)
or `segments[]` refs with head/tail word trims. So the kept text is always a
subset of the source by construction — *unless* the reference or the ranges
are wrong. Those are the failures this gate catches:

  FAIL  missing-source     spoken entry whose source quote is not in the pool
  FAIL  no-segments        source quote has no segments[] to cut against
  FAIL  bad-cut            an `_editCuts` range that is malformed, inverted or
                           outside the source text
  FAIL  mid-word           a cut that splits a word, leaving a fragment that
                           was never spoken ("hap" of "happy")
  FAIL  nothing-kept       every word of the entry is cut
  FAIL  bad-segment-ref    a `segments[]` ref to a segment that does not exist,
                           out of source order, or trimmed to nothing
  FAIL  text-mismatch      a spoken entry carries its own text (quote / text /
                           kept_text…) that is neither its kept text nor its
                           full source text — i.e. words were written by hand
  WARN  duplicate-words    two entries from one source quote keep overlapping
                           words (they would play twice)
  WARN  pool-quote-drift   a source quote's `quote` field does not match its
                           own joined segments
  WARN  unknown-entry      an entry with no source quote and no recognised
                           non-spoken type — not checked

Non-spoken entries (title_card, interstitial, context_beat) are agent- or
editor-written by design and are skipped.

USAGE
-----
    # the live edit (resolves current.json and the newest tagged-quotes-v*.json)
    python3 scripts/verify_verbatim.py --root <ssd-root> --slug <slug> [--edit main]

    # any cut file: current.json, a step, an export, trimmed-quotes-v[N].json
    python3 scripts/verify_verbatim.py <cut.json> --source-pool <tagged-quotes-v[N].json>

    # also write the cut as a viewer would hear it (speaker + kept words, in
    # order, Timeline tier only) — the input for the cold-read critic
    python3 scripts/verify_verbatim.py --root R --slug S --playback playback.txt [--act "Act 2"]

Exit codes: 0 = pass (warnings allowed), 1 = at least one FAIL, 2 = could not run.

`scripts/edits_store.py propose` runs this gate before it writes anything, so a
proposal that fails Rule 1 never reaches the viewer.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path

NON_SPOKEN = {"title_card", "interstitial", "context_beat"}
# Fields that, on a SPOKEN entry, would hold hand-written words if they differ
# from the source. (`text` is legitimate on non-spoken entries only.)
OWN_TEXT_FIELDS = ("quote", "text", "kept_text", "trimmed_text", "trimmedText", "keptText")


@dataclass
class Issue:
    severity: str   # "FAIL" | "WARN"
    kind: str
    entry_id: str
    message: str

    def line(self) -> str:
        return f"{self.severity}  {self.kind:<16} entry {self.entry_id}: {self.message}"


# ---------------------------------------------------------------------------
# Text helpers — byte-compatible with build_quotes_viewer.migrate_entry_trims,
# editcuts_to_segments.py and the viewer's fullQuoteText(): the full text is the
# segments' text joined with a SINGLE space; a word is a maximal non-space run.
# ---------------------------------------------------------------------------

def full_text_and_spans(segments: list):
    texts = [str(seg.get("text", "")) for seg in segments]
    spans, pos = [], 0
    for i, t in enumerate(texts):
        spans.append((pos, pos + len(t)))
        pos += len(t) + (1 if i < len(texts) - 1 else 0)
    return " ".join(texts), spans


def _norm_ws(s: str) -> str:
    return re.sub(r"\s+", " ", str(s)).strip()


def _lookup(pool: dict, sid):
    if sid is None:
        return None
    if sid in pool:
        return pool[sid]
    if str(sid) in pool:
        return pool[str(sid)]
    try:
        return pool.get(int(sid))
    except (TypeError, ValueError):
        return None


def load_pool(path) -> dict:
    """tagged-quotes-v[N].json → {num (int and str): source quote}. Accepts a
    top-level list or an object with `quotes` (same tolerance as build_fcpxml)."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    items = data.get("quotes") if isinstance(data, dict) else data
    if not isinstance(items, list):
        raise ValueError(f"{path} must be a JSON list or an object with a 'quotes' key")
    pool = {}
    for q in items:
        if isinstance(q, dict) and q.get("num") is not None:
            pool[q["num"]] = q
            pool[str(q["num"])] = q
    return pool


def load_entries(path) -> list:
    """Entries from any cut-shaped file: a list, or an object with `entries`
    (current.json, steps, exports, trimmed-quotes) or `timeline`."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        for key in ("entries", "timeline"):
            if isinstance(data.get(key), list):
                return data[key]
    raise ValueError(f"{path} has no 'entries' list — not a cut file?")


# ---------------------------------------------------------------------------
# Per-entry verification
# ---------------------------------------------------------------------------

def _kept_mask_from_cuts(entry, full: str, eid: str, issues: list):
    """Boolean per character: kept (True) or cut. Reports bad ranges."""
    kept = [True] * len(full)
    cuts = entry.get("_editCuts") or []
    if not isinstance(cuts, list):
        issues.append(Issue("FAIL", "bad-cut", eid, f"_editCuts is not a list: {cuts!r}"))
        return kept
    for c in cuts:
        ok = (isinstance(c, (list, tuple)) and len(c) == 2
              and all(isinstance(x, int) and not isinstance(x, bool) for x in c))
        if not ok:
            issues.append(Issue("FAIL", "bad-cut", eid, f"malformed cut range {c!r} (want [start, end] integers)"))
            continue
        s, e = c
        if s < 0 or e > len(full) or s >= e:
            issues.append(Issue("FAIL", "bad-cut", eid,
                                f"cut range {[s, e]} is outside the source text (length {len(full)}) or empty/inverted"))
            continue
        for i in range(s, e):
            kept[i] = False
    return kept


def _kept_mask_from_segment_refs(entry, segments, spans, full, eid, issues):
    """Boolean per character from `segments[]` refs + head/tail word trims."""
    kept = [False] * len(full)
    by_idx = {seg.get("idx"): n for n, seg in enumerate(segments)}
    last = None
    for ref in entry.get("segments") or []:
        if not isinstance(ref, dict) or "source_segment_idx" not in ref:
            issues.append(Issue("FAIL", "bad-segment-ref", eid, f"malformed segment ref {ref!r}"))
            continue
        idx = ref["source_segment_idx"]
        if idx not in by_idx:
            issues.append(Issue("FAIL", "bad-segment-ref", eid, f"segment idx {idx!r} does not exist in the source quote"))
            continue
        if last is not None and not (by_idx[idx] > last):
            issues.append(Issue("FAIL", "bad-segment-ref", eid,
                                f"segment idx {idx!r} is out of source order — a reorder must be separate entries"))
        last = by_idx[idx]
        s0, s1 = spans[by_idx[idx]]
        words = [(m.start(), m.end()) for m in re.finditer(r"\S+", full[s0:s1])]
        head, tail = ref.get("head_trim_words", 0) or 0, ref.get("tail_trim_words", 0) or 0
        if not all(isinstance(x, int) and not isinstance(x, bool) and x >= 0 for x in (head, tail)):
            issues.append(Issue("FAIL", "bad-segment-ref", eid, f"segment idx {idx!r}: word trims must be non-negative integers"))
            continue
        if head + tail >= len(words):
            issues.append(Issue("FAIL", "bad-segment-ref", eid,
                                f"segment idx {idx!r}: trims ({head} head + {tail} tail) remove all {len(words)} words"))
            continue
        a = s0 + words[head][0]
        b = s0 + words[len(words) - 1 - tail][1]
        for i in range(a, b):
            kept[i] = True
    return kept


def kept_text(full: str, kept: list) -> str:
    """The words that play: every word with at least one kept character."""
    out = []
    for m in re.finditer(r"\S+", full):
        if any(kept[m.start():m.end()]):
            out.append(full[m.start():m.end()])
    return " ".join(out)


def verify_entry(entry: dict, pool: dict):
    """Return (issues, info). info = None for skipped entries, else
    {"sid", "kept_chars": set, "text": kept text, "speaker"}."""
    issues: list = []
    eid = str(entry.get("entry_id", "?"))
    sid = entry.get("source_quote_id")
    etype = entry.get("type")

    if sid is None:
        if etype in NON_SPOKEN:
            return issues, None
        issues.append(Issue("WARN", "unknown-entry", eid,
                            f"no source_quote_id and type {etype!r} is not a recognised non-spoken type — not checked"))
        return issues, None

    src = _lookup(pool, sid)
    if src is None:
        issues.append(Issue("FAIL", "missing-source", eid,
                            f"source_quote_id {sid!r} is not in the source pool — these words cannot be traced to a transcript"))
        return issues, None
    segments = src.get("segments") or []
    if not segments:
        issues.append(Issue("FAIL", "no-segments", eid, f"source quote {sid!r} has no segments[] to verify against"))
        return issues, None

    full, spans = full_text_and_spans(segments)
    if src.get("quote") is not None and _norm_ws(src["quote"]) != _norm_ws(full):
        issues.append(Issue("WARN", "pool-quote-drift", eid,
                            f"source quote {sid!r}: its `quote` field does not match its own joined segments"))

    has_cuts = "_editCuts" in entry and entry.get("_editCuts") not in (None, [])
    has_refs = isinstance(entry.get("segments"), list) and any(
        isinstance(r, dict) and "source_segment_idx" in r for r in entry["segments"])

    # `_editCuts` is authoritative for what the viewer shows; verify it when
    # present. Segment refs are verified too (the FCPXML build reads them).
    kept = None
    if has_refs:
        kept_refs = _kept_mask_from_segment_refs(entry, segments, spans, full, eid, issues)
        kept = kept_refs
    if has_cuts or not has_refs:
        kept = _kept_mask_from_cuts(entry, full, eid, issues)

    # A word must be wholly kept or wholly cut.
    for m in re.finditer(r"\S+", full):
        chars = kept[m.start():m.end()]
        if any(chars) and not all(chars):
            frag = "".join(ch for ch, k in zip(full[m.start():m.end()], chars) if k)
            issues.append(Issue("FAIL", "mid-word", eid,
                                f"a cut splits the word “{full[m.start():m.end()]}”, leaving “{frag}” — cuts must fall on word boundaries"))

    text = kept_text(full, kept)
    if not text:
        issues.append(Issue("FAIL", "nothing-kept", eid, "every word is cut — the entry plays nothing"))

    for field in OWN_TEXT_FIELDS:
        val = entry.get(field)
        if isinstance(val, str) and val.strip():
            if _norm_ws(val) not in (_norm_ws(text), _norm_ws(full)):
                issues.append(Issue("FAIL", "text-mismatch", eid,
                                    f"the entry's own `{field}` (“{_norm_ws(val)[:70]}…”) is neither its kept text nor its "
                                    f"source quote — spoken words must come from the source, never be written into the entry"))

    info = {
        "sid": str(sid),
        "kept_chars": {i for i, k in enumerate(kept) if k and not full[i].isspace()},
        "text": text,
        "speaker": src.get("speaker") or entry.get("speaker") or "?",
    }
    return issues, info


def verify(entries: list, pool: dict):
    """Return (issues, stats, playback). playback = [(membership, speaker, text,
    act)] in timeline order, cards included."""
    issues, playback = [], []
    stats = {"spoken": 0, "non_spoken": 0}
    seen: dict = {}
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        ent_issues, info = verify_entry(entry, pool)
        issues.extend(ent_issues)
        membership = entry.get("membership") or "tight"
        if info is None:
            if entry.get("source_quote_id") is None and entry.get("type") in NON_SPOKEN:
                stats["non_spoken"] += 1
                label = {"title_card": "TITLE CARD", "interstitial": "TEXT", "context_beat": "CONTEXT BEAT"}[entry["type"]]
                playback.append((membership, label, entry.get("text") or entry.get("intent") or "", entry.get("part")))
            continue
        stats["spoken"] += 1
        playback.append((membership, info["speaker"], info["text"], entry.get("part")))
        # Overlap between entries drawn from the same source quote.
        eid = str(entry.get("entry_id", "?"))
        for other_id, other_chars, other_mem in seen.get(info["sid"], []):
            if membership == "tight" and other_mem == "tight" and info["kept_chars"] & other_chars:
                issues.append(Issue("WARN", "duplicate-words", eid,
                                    f"keeps words that entry {other_id} (same source quote {info['sid']}) also keeps — they would play twice"))
        seen.setdefault(info["sid"], []).append((eid, info["kept_chars"], membership))
    return issues, stats, playback


def format_playback(playback, tiers=("tight",), act=None) -> str:
    """The cut as a viewer hears it: speaker + kept words, numbered in playback
    order, with a header line wherever the act changes. `act` limits the output
    to entries whose act label contains that text (case-insensitive)."""
    lines, n, current = [], 0, None
    for membership, speaker, text, part in playback:
        if membership not in tiers:
            continue
        if act and (not part or act.lower() not in str(part).lower()):
            continue
        if part and part != current:
            lines.append(f"== {part} ==")
            current = part
        n += 1
        lines.append(f"[{n}] {speaker}: {text}")
    return "\n\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# Path resolution + CLI
# ---------------------------------------------------------------------------

_POOL_RE = re.compile(r"^tagged-quotes-v(\d+)\.json$")


def find_pool(root, slug):
    """Newest merged tagged-quotes-v[N].json for a project (slugged layout
    first, then the flat single-project layout). None when absent."""
    for d in (Path(root) / "handoffs" / slug, Path(root) / "handoffs"):
        best = None
        if d.is_dir():
            for p in d.iterdir():
                m = _POOL_RE.match(p.name)
                if m and (best is None or int(m.group(1)) > best[0]):
                    best = (int(m.group(1)), p)
        if best:
            return best[1]
    return None


def report(issues, stats, out=sys.stdout) -> int:
    fails = [i for i in issues if i.severity == "FAIL"]
    warns = [i for i in issues if i.severity == "WARN"]
    for i in fails + warns:
        print(i.line(), file=out)
    summary = (f"{stats['spoken']} spoken entr{'y' if stats['spoken'] == 1 else 'ies'} checked, "
               f"{stats['non_spoken']} non-spoken skipped")
    if fails:
        print(f"VERBATIM CHECK: FAIL — {len(fails)} failure(s), {len(warns)} warning(s) ({summary})", file=out)
        return 1
    print(f"VERBATIM CHECK: PASS — {len(warns)} warning(s) ({summary})", file=out)
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cut", nargs="?", help="a cut file (current.json, step, export, trimmed-quotes)")
    ap.add_argument("--source-pool", help="tagged-quotes-v[N].json")
    ap.add_argument("--root", help="project/SSD root containing handoffs/ (with --slug: check the live edit)")
    ap.add_argument("--slug", help="project slug")
    ap.add_argument("--edit", default="main", help="edit to check with --root/--slug (default: main)")
    ap.add_argument("--playback", help="also write the Timeline-tier cut as heard (speaker + kept words) to this file")
    ap.add_argument("--act", help="with --playback: only entries whose act label contains this text")
    args = ap.parse_args(argv)

    try:
        cut_path = Path(args.cut) if args.cut else None
        pool_path = Path(args.source_pool) if args.source_pool else None
        if args.root and args.slug:
            if cut_path is None:
                cut_path = Path(args.root) / "handoffs" / args.slug / "edits" / args.edit / "current.json"
            if pool_path is None:
                pool_path = find_pool(args.root, args.slug)
        if cut_path is None or pool_path is None:
            print("verify_verbatim: need a cut file and a source pool "
                  "(pass both, or --root and --slug to resolve them)", file=sys.stderr)
            return 2
        entries = load_entries(cut_path)
        pool = load_pool(pool_path)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"verify_verbatim: could not run — {exc}", file=sys.stderr)
        return 2

    issues, stats, playback = verify(entries, pool)
    print(f"cut: {cut_path}\nsource pool: {pool_path}")
    code = report(issues, stats)
    if args.playback:
        Path(args.playback).write_text(format_playback(playback, act=args.act), encoding="utf-8")
        print(f"playback text: {args.playback}")
    return code


if __name__ == "__main__":
    sys.exit(main())
