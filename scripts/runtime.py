#!/usr/bin/env python3
"""Running time of an edit, counted the way the Final Cut build cuts it.

    python3 runtime.py --root <project root> --slug <slug> [--edit main]

Each kept segment of a quote becomes one clip that runs from its first kept
word to its last kept word, plus the widening the build adds to every clip (a word trimmed out of the MIDDLE cannot be
exported, so it still plays and is still counted). Word start and end times
come from `transcripts/words/<Speaker>.json`. Where a segment has no word
timings, its length is estimated from its timecodes in proportion to the
words kept, and the report says how many were estimated.

The viewer shows the same number: `build_quotes_viewer.py` attaches the word
times to every segment (`wt`) with `attach_word_times` below, and the viewer's
`entrySeconds` does this same sum.
"""
import argparse
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import fill_timecodes as ft          # noqa: E402

FRAME = 1001 / 24000.0
# Keep these two equal to CLIP_ALLOWANCE / ACT_TITLE_SECONDS in
# quotes_viewer_template.jsx. The build widens every clip to whole caption lines
# plus two frames each side; 0.64 s a clip is that widening measured on a built
# timeline (Epicor Sightline, 41 clips). 0.67 s is the title gap heading each act.
CLIP_ALLOWANCE = 0.64
ACT_TITLE_SECONDS = 0.67
CARD_TYPES = ("title_card", "interstitial", "context_beat")


def load_word_files(root) -> list:
    """Every transcripts/words/*.json under the project root, as Words."""
    out = []
    d = Path(root) / "transcripts" / "words"
    if not d.is_dir():
        return out
    for p in sorted(d.glob("*.json")):
        if p.name.startswith("."):
            continue
        try:
            payload = json.loads(p.read_text(encoding="utf-8"))
            w = ft.Words(payload, None)
        except (OSError, ValueError):
            continue
        if len(w):
            out.append((p.stem, w))
    return out


def _word_times_for_segment(words, span, text):
    """[[start_s, end_s], ...] — one pair per whitespace-separated word of
    `text`. A word with no letters or digits takes the end of the word before."""
    pos, last = span[0], None
    out = []
    for raw in str(text).split():
        n = len(ft.tokens(raw))
        if n == 0:
            t = last if last is not None else words.start[min(pos, len(words) - 1)] / 1000.0
            out.append([round(t, 3), round(t, 3)])
            continue
        a, b = pos, pos + n - 1
        if b > span[1]:
            return None
        s, e = words.start[a] / 1000.0, words.end[b] / 1000.0
        out.append([round(s, 3), round(e, 3)])
        pos, last = b + 1, e
    return out if pos == span[1] + 1 else None


def attach_word_times(quotes, word_files) -> dict:
    """Set seg["wt"] on every segment that can be found in a words file.
    Returns {"quotes": n, "timed": n} for the build log."""
    rep = {"quotes": 0, "timed": 0}
    for q in quotes or []:
        segs = q.get("segments") if isinstance(q, dict) else None
        if not isinstance(segs, list) or not segs:
            continue
        rep["quotes"] += 1
        hint = ft.tc_to_seconds(q.get("startTC") or segs[0].get("startTC"))
        best = None
        speaker = str(q.get("speaker") or "").lower()
        ordered = sorted(word_files, key=lambda nw: 0 if nw[0].lower() and nw[0].lower() in speaker else 1)
        for _name, words in ordered:
            spans, problem, _note = ft.locate_quote(words, [s.get("text", "") for s in segs], hint)
            if problem or not spans:
                continue
            start_s = words.start[spans[0][0]] / 1000.0
            dist = abs(start_s - hint) if hint is not None else 0.0
            if best is None or dist < best[0]:
                best = (dist, words, spans)
            if dist < 1.0:
                break
        if not best:
            continue
        _d, words, spans = best
        wts = [_word_times_for_segment(words, sp, s.get("text", "")) for sp, s in zip(spans, segs)]
        if any(w is None for w in wts):
            continue
        for s, w in zip(segs, wts):
            s["wt"] = w
        rep["timed"] += 1
    return rep


def _kept_ranges(cuts, n):
    cuts = sorted([max(0, int(a)), min(n, int(b))] for a, b in (cuts or []) if b > a)
    kept, pos = [], 0
    for a, b in cuts:
        if a > pos:
            kept.append((pos, a))
        pos = max(pos, b)
    if pos < n:
        kept.append((pos, n))
    return kept


def _frames(start_s, end_s):
    """Clip length with the start rounded down and the end up to a frame."""
    a = math.floor(start_s / FRAME + 1e-9)
    b = math.ceil(end_s / FRAME - 1e-9)
    return max(1, b - a) * FRAME


def entry_seconds(entry, src):
    """(seconds, estimated_segments, mid_clip_trims) for one timeline entry."""
    if entry.get("type") in CARD_TYPES:
        return float(entry.get("estimated_seconds") or 0), 0, 0
    if not src or not src.get("segments"):
        return 0.0, 0, 0
    segs = src["segments"]
    full = " ".join(s.get("text", "") or "" for s in segs)
    kept = _kept_ranges(entry.get("_editCuts"), len(full))
    total, est, mid = 0.0, 0, 0
    pos = 0
    for seg in segs:
        text = seg.get("text", "") or ""
        seg_start = pos
        pos += len(text) + 1
        spans, i = [], 0
        for w in text.split():
            j = text.index(w, i)
            spans.append((seg_start + j, seg_start + j + len(w)))
            i = j + len(w)
        flags = [any(max(ks, a) < min(ke, b) for ks, ke in kept) for a, b in spans]
        idx = [k for k, f in enumerate(flags) if f]
        if not idx:
            continue
        first, last = idx[0], idx[-1]
        if any(not flags[k] for k in range(first, last + 1)):
            mid += 1
        wt = seg.get("wt")
        if isinstance(wt, list) and len(wt) == len(spans):
            total += _frames(wt[first][0], wt[last][1]) + CLIP_ALLOWANCE
        else:
            a, b = ft.tc_to_seconds(seg.get("startTC")), ft.tc_to_seconds(seg.get("endTC"))
            dur = max(0.0, (b or 0) - (a or 0))
            total += dur * ((last - first + 1) / max(1, len(spans))) + CLIP_ALLOWANCE
            est += 1
    return total, est, mid


def edit_runtime(entries, pool_by_num) -> dict:
    acts, order = {}, []
    tot = {"seconds": 0.0, "timeline": 0, "cuts": 0, "estimated_segments": 0, "trim_in_final_cut": 0}
    for e in entries:
        src = pool_by_num.get(str(e.get("source_quote_id")))
        act = e.get("part") or (src or {}).get("part") or "—"
        if act not in acts:
            acts[act] = {"seconds": 0.0, "timeline": 0, "cuts": 0}
            order.append(act)
        if (e.get("membership") or "tight") != "tight":
            acts[act]["cuts"] += 1
            tot["cuts"] += 1
            continue
        s, est, mid = entry_seconds(e, src)
        acts[act]["seconds"] += s
        acts[act]["timeline"] += 1
        tot["seconds"] += s
        tot["timeline"] += 1
        tot["estimated_segments"] += est
        tot["trim_in_final_cut"] += 1 if mid else 0
    tot["acts"] = [{"act": a, **{k: (round(v, 1) if k == "seconds" else v) for k, v in acts[a].items()}} for a in order]
    tot["seconds"] = round(tot["seconds"] + ACT_TITLE_SECONDS * sum(1 for a in order if acts[a]["timeline"]), 1)
    return tot


def fmt(sec) -> str:
    sec = int(round(sec))
    return f"{sec // 60}:{sec % 60:02d}"


def project_runtime(root, slug, edit="main") -> dict:
    import verify_verbatim as vv
    pool_path = vv.find_pool(root, slug)
    raw = json.loads(Path(pool_path).read_text(encoding="utf-8"))
    quotes = raw.get("quotes") if isinstance(raw, dict) else raw
    attach_word_times(quotes, load_word_files(root))
    by_num = {str(q.get("num")): q for q in quotes if isinstance(q, dict)}
    cur = json.loads((Path(root) / "handoffs" / slug / "edits" / edit / "current.json").read_text(encoding="utf-8"))
    return edit_runtime(cur.get("entries") or [], by_num)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", required=True, help="project root (the folder that holds handoffs/)")
    ap.add_argument("--slug", required=True)
    ap.add_argument("--edit", default="main")
    ap.add_argument("--json", action="store_true", help="print the numbers as JSON")
    a = ap.parse_args(argv)
    try:
        r = project_runtime(a.root, a.slug, a.edit)
    except (OSError, ValueError) as ex:
        print(f"RUNTIME: could not read the edit — {ex}", file=sys.stderr)
        return 1
    if a.json:
        print(json.dumps(r, indent=2))
        return 0
    for x in r["acts"]:
        print(f"{x['act']}: {x['timeline']} playing, {fmt(x['seconds'])}; {x['cuts']} cut")
    print(f"RUNTIME: {fmt(r['seconds'])} ({r['seconds']} s) — {r['timeline']} playing, {r['cuts']} cut")
    if r["trim_in_final_cut"]:
        print(f"  {r['trim_in_final_cut']} quote(s) have a trim in the middle of a clip; those words "
              "still play until trimmed in Final Cut, and are counted.")
    if r["estimated_segments"]:
        print(f"  {r['estimated_segments']} segment(s) had no word timings and were estimated.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
