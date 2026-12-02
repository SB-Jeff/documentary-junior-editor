#!/usr/bin/env python3
"""Fill segment and quote timecodes from word-level transcript timings.

WHY THIS EXISTS
---------------
The readable transcript (`transcripts/text/<name>.txt`) carries one start time
per utterance, in whole seconds. Segment timecodes were therefore estimated by
the Transcript Agent from word counts, by hand — the origin of the collapsed
`startTC == endTC` runs that reached FCPXML export on epicor-rf-fager.

`scripts/transcribe.py` now also saves `transcripts/words/<name>.json`: every
utterance with a start and end time and a timestamp for every word. This
script finds each tagged segment's words in that file and writes the segment's
exact `startTC` / `endTC`, then sets each quote's `startTC` / `endTC` to span
its segments. The agent decides what the segments are; the script supplies the
times.

Because it locates every segment's words in the transcript, it is also a
verbatim check of the tagged quotes against the source: a segment whose words
are not in the transcript, in order, is reported and left untouched.

HOW A SEGMENT IS FOUND
----------------------
Text is compared word by word, ignoring case and punctuation (so "couldn't"
matches "couldn’t" and "it." matches "it"). A quote's first segment is looked
up everywhere it occurs; from each occurrence the remaining segments are
matched forward in order. The occurrence that fits the whole quote in the
smallest span wins; ties go to the one nearest the quote's existing `startTC`
(if it has one), then to the earliest, with a warning that the text occurs in
more than one place.

TIMECODES
---------
Written as `HH:MM:SS:FF` at 23.976 fps, measured from the start of the audio
file — the same clock the transcript's `M:SS` times use. The frames field uses
the convention every other script in this folder parses
(seconds + frames × 1001/24000). Starts round down to the frame and ends round
up, and an end is always at least one frame after its start. Segments that follow
one another directly abut: one never ends after the next begins.

USAGE
-----
    # write timecodes into a per-speaker tagged-quotes file
    python3 scripts/fill_timecodes.py handoffs/<slug>/<speaker>-tagged-quotes-v<N>.json \\
        --words transcripts/words/<Speaker Name>.json --in-place

    # only the interview subject's words (the label is in the transcription summary)
    ... --speaker-label A

    # report what would change, write nothing
    ... --check

    # look up one passage (for an orphan quote's timecodes)
    python3 scripts/fill_timecodes.py --words transcripts/words/<Speaker Name>.json \\
        --find "the exact words of the passage"

Exit codes: 0 = every segment found; 1 = at least one segment not found (the
others are still written unless --check); 2 = could not run.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
import unicodedata
from pathlib import Path

FPS_NUM, FPS_DEN = 24000, 1001            # 23.976 fps
FRAME_SECONDS = FPS_DEN / FPS_NUM
FAR_APART_WORDS = 40                      # gap between consecutive segments worth a warning


# ---------------------------------------------------------------------------
# Timecodes — the inverse of tc_to_seconds in validate_timecodes.py /
# _tc_string_to_seconds in generate_fcpxml.py (seconds + frames * 1001/24000).
# ---------------------------------------------------------------------------

def _frames_to_tc(whole_seconds: int, frames: int) -> str:
    if frames >= 24:
        whole_seconds, frames = whole_seconds + 1, 0
    h, rem = divmod(whole_seconds, 3600)
    m, s = divmod(rem, 60)
    return f"{h:02d}:{m:02d}:{s:02d}:{frames:02d}"


def ms_to_tc(ms: int, round_up: bool = False) -> str:
    whole, frac_ms = divmod(max(0, int(ms)), 1000)
    exact = (frac_ms / 1000.0) / FRAME_SECONDS
    frames = math.ceil(exact - 1e-9) if round_up else math.floor(exact + 1e-9)
    return _frames_to_tc(whole, frames)


def tc_to_seconds(tc):
    """Lenient parse for the optional hint (any form the pipeline has used)."""
    if not tc:
        return None
    parts = str(tc).strip().replace(";", ":").split(":")
    try:
        nums = [float(p) for p in parts]
    except ValueError:
        return None
    if len(nums) == 4:
        return nums[0] * 3600 + nums[1] * 60 + nums[2] + nums[3] * FRAME_SECONDS
    if len(nums) == 3:
        return nums[0] * 3600 + nums[1] * 60 + nums[2]
    if len(nums) == 2:
        return nums[0] * 60 + nums[1]
    if len(nums) == 1:
        return nums[0]
    return None


def span_to_tcs(start_ms: int, end_ms: int):
    start, end = ms_to_tc(start_ms), ms_to_tc(end_ms, round_up=True)
    if tc_to_seconds(end) <= tc_to_seconds(start):          # never zero-length
        whole = int(tc_to_seconds(start))
        frames = int(start.rsplit(":", 1)[1]) + 1
        end = _frames_to_tc(whole, frames)
    return start, end


# ---------------------------------------------------------------------------
# Words
# ---------------------------------------------------------------------------

def norm(token: str) -> str:
    """Lowercase, strip accents-insensitive punctuation: letters and digits only."""
    t = unicodedata.normalize("NFKC", str(token)).lower()
    return "".join(ch for ch in t if ch.isalnum())


def tokens(text: str) -> list:
    return [n for n in (norm(w) for w in str(text).split()) if n]


def _label(v) -> str:
    """A diarization label as written anywhere: "B", "b", "Speaker B", "speaker_b"."""
    t = re.sub(r"[\s_\-]+", " ", str(v)).strip().lower()
    return t[len("speaker "):] if t.startswith("speaker ") else t


class Words:
    """The transcript's words in order, with a first-token index."""

    def __init__(self, payload: dict, speaker_label=None):
        self.norm, self.start, self.end = [], [], []
        for u in payload.get("utterances") or []:
            if speaker_label is not None and _label(u.get("speaker")) != _label(speaker_label):
                continue
            for w in u.get("words") or []:
                # one transcript "word" can hold several tokens ("twenty-two") — keep
                # them together by splitting on whitespace only, as tokens() does
                for n in tokens(w.get("text", "")):
                    self.norm.append(n)
                    self.start.append(int(w.get("start", 0)))
                    self.end.append(int(w.get("end", 0)))
        self.index: dict = {}
        for i, n in enumerate(self.norm):
            self.index.setdefault(n, []).append(i)

    def __len__(self):
        return len(self.norm)

    def find_all(self, toks: list, at_or_after: int = 0) -> list:
        """Every position where `toks` occurs as a contiguous run."""
        if not toks:
            return []
        n = len(toks)
        return [p for p in self.index.get(toks[0], [])
                if p >= at_or_after and self.norm[p:p + n] == toks]


def load_words(path, speaker_label=None) -> Words:
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(payload, dict) or not isinstance(payload.get("utterances"), list):
        raise ValueError(f"{path} is not a transcript words file (no `utterances` list)")
    words = Words(payload, speaker_label)
    if not len(words):
        label = f" for speaker label {speaker_label!r}" if speaker_label is not None else ""
        raise ValueError(f"{path} holds no word timings{label} — re-run the transcription for this "
                         "speaker so the words file is written")
    return words


# ---------------------------------------------------------------------------
# Matching
# ---------------------------------------------------------------------------

def locate_quote(words: Words, seg_texts: list, hint_seconds=None):
    """Find a quote's segments. Returns (spans, problem, note).

    spans   — [(first_word_pos, last_word_pos), ...] per segment, or None
    problem — None, or a string saying which segment could not be found
    note    — None, or a warning (ambiguous place, segments far apart)
    """
    seg_toks = [tokens(t) for t in seg_texts]
    for j, toks in enumerate(seg_toks):
        if not toks:
            return None, f"segment {j} has no words", None

    best, best_fail = [], (-1, None)
    for cand in words.find_all(seg_toks[0]):
        spans = [(cand, cand + len(seg_toks[0]) - 1)]
        cursor, ok = cand + len(seg_toks[0]), True
        for j, toks in enumerate(seg_toks[1:], start=1):
            hits = words.find_all(toks, at_or_after=cursor)
            if not hits:
                if j > best_fail[0]:
                    best_fail = (j, seg_texts[j])
                ok = False
                break
            spans.append((hits[0], hits[0] + len(toks) - 1))
            cursor = hits[0] + len(toks)
        if ok:
            best.append(spans)

    if not best:
        if best_fail[0] < 0:
            return None, f"segment 0 not found in the transcript: “{_clip(seg_texts[0])}”", None
        return None, (f"segment {best_fail[0]} not found after the segment before it: "
                      f"“{_clip(best_fail[1])}”"), None

    def key(spans):
        span = spans[-1][1] - spans[0][0]
        start_s = words.start[spans[0][0]] / 1000.0
        dist = abs(start_s - hint_seconds) if hint_seconds is not None else 0.0
        return (span, dist, spans[0][0])

    best.sort(key=key)
    chosen, note = best[0], None
    ties = [b for b in best if (b[-1][1] - b[0][0]) == (chosen[-1][1] - chosen[0][0])]
    if len(ties) > 1 and hint_seconds is None:
        note = (f"this text occurs in {len(ties)} places in the transcript; used the earliest "
                f"(at {ms_to_tc(words.start[chosen[0][0]])}) — check it is the right one")
    else:
        gaps = [chosen[i + 1][0] - chosen[i][1] - 1 for i in range(len(chosen) - 1)]
        if gaps and max(gaps) > FAR_APART_WORDS:
            note = (f"its segments are {max(gaps)} words apart in the transcript — "
                    "check this is one quote, not two")
    return chosen, None, note


def _clip(text, n=70):
    t = re.sub(r"\s+", " ", str(text)).strip()
    return t if len(t) <= n else t[:n] + "…"


def fill(quotes: list, words: Words):
    """Fill timecodes in place. Returns a report dict."""
    rep = {"quotes": 0, "segments": 0, "filled": 0, "changed": 0, "problems": [], "notes": []}
    for q in quotes:
        if not isinstance(q, dict):
            continue
        segs = q.get("segments")
        if not isinstance(segs, list) or not segs:
            rep["problems"].append((q.get("num"), "has no segments[]"))
            continue
        rep["quotes"] += 1
        rep["segments"] += len(segs)
        spans, problem, note = locate_quote(words, [s.get("text", "") for s in segs],
                                            tc_to_seconds(q.get("startTC")))
        if problem:
            rep["problems"].append((q.get("num"), problem))
            continue
        if note:
            rep["notes"].append((q.get("num"), note))
        tcs = [list(span_to_tcs(words.start[a], words.end[b])) for a, b in spans]
        # Starts round down and ends round up, so back-to-back segments could
        # overlap by a frame. Make them abut: an end never passes the next start.
        for i in range(len(tcs) - 1):
            if tc_to_seconds(tcs[i][1]) > tc_to_seconds(tcs[i + 1][0]) > tc_to_seconds(tcs[i][0]):
                tcs[i][1] = tcs[i + 1][0]
        for seg, (start, end) in zip(segs, tcs):
            if seg.get("startTC") != start or seg.get("endTC") != end:
                rep["changed"] += 1
            seg["startTC"], seg["endTC"] = start, end
            rep["filled"] += 1
        q["startTC"], q["endTC"] = segs[0]["startTC"], segs[-1]["endTC"]
    return rep


def print_report(rep, wrote, out=sys.stdout) -> int:
    for num, msg in rep["problems"]:
        print(f"FAIL  quote {num}: {msg}", file=out)
    for num, msg in rep["notes"]:
        print(f"WARN  quote {num}: {msg}", file=out)
    status = "FAIL" if rep["problems"] else "OK"
    print(f"FILL TIMECODES: {status} — {rep['filled']}/{rep['segments']} segments in "
          f"{rep['quotes']} quotes timed ({rep['changed']} changed), "
          f"{len(rep['problems'])} quote(s) not found, {len(rep['notes'])} warning(s); {wrote}",
          file=out)
    if rep["problems"]:
        print("A quote that is not found is either not verbatim (its words differ from the "
              "transcript), tagged from the wrong speaker's lines, or split across the wrong "
              "segments. Fix the text from the transcript and run again; its timecodes were "
              "left as they were.", file=out)
    return 1 if rep["problems"] else 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("tagged", nargs="?", help="per-speaker tagged-quotes JSON (list, or object with `quotes`)")
    ap.add_argument("--words", required=True, help="transcripts/words/<Speaker Name>.json")
    ap.add_argument("--speaker-label", help="use only this diarization label's words (e.g. A)")
    ap.add_argument("--in-place", action="store_true", help="write the timecodes back into the tagged file")
    ap.add_argument("-o", "--output", help="write the result to this file instead")
    ap.add_argument("--check", action="store_true", help="report only; write nothing")
    ap.add_argument("--find", help="print the timecodes of one passage and exit")
    args = ap.parse_args(argv)

    try:
        words = load_words(args.words, args.speaker_label)
        if args.find is not None:
            toks = tokens(args.find)
            hits = words.find_all(toks)
            if not hits:
                print(f"not found: “{_clip(args.find)}”")
                return 1
            for p in hits:
                start, end = span_to_tcs(words.start[p], words.end[p + len(toks) - 1])
                print(f"{start}  {end}")
            if len(hits) > 1:
                print(f"({len(hits)} places — choose by context)")
            return 0
        if not args.tagged:
            print("fill_timecodes: give a tagged-quotes file, or --find \"text\"", file=sys.stderr)
            return 2
        if not (args.check or args.in_place or args.output):
            print("fill_timecodes: choose --in-place, -o FILE, or --check", file=sys.stderr)
            return 2
        tagged_path = Path(args.tagged)
        data = json.loads(tagged_path.read_text(encoding="utf-8"))
        quotes = data.get("quotes") if isinstance(data, dict) else data
        if not isinstance(quotes, list):
            raise ValueError(f"{tagged_path} must be a JSON list or an object with a `quotes` list")
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"fill_timecodes: could not run — {exc}", file=sys.stderr)
        return 2

    rep = fill(quotes, words)
    if args.check:
        wrote = "nothing written (--check)"
    else:
        out_path = Path(args.output) if args.output else tagged_path
        out_path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        wrote = f"written to {out_path}"
    return print_report(rep, wrote)


if __name__ == "__main__":
    sys.exit(main())
