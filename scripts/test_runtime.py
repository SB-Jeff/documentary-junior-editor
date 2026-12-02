#!/usr/bin/env python3
"""Tests for runtime.py — the running time counted as the build cuts it."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fill_timecodes as ft   # noqa: E402
import runtime as rt          # noqa: E402

SRC = {"num": 1, "speaker": "Dana", "part": "Act 1", "segments": [
    {"text": "We were flying blind,", "startTC": "00:00:10:00", "endTC": "00:00:12:00"},
    {"text": "and nobody, you know, said so.", "startTC": "00:00:12:00", "endTC": "00:00:15:00"}]}
WORDS = ft.Words({"utterances": [{"speaker": "A", "words": [
    {"text": t, "start": s, "end": e} for t, s, e in [
        ("We", 10000, 10200), ("were", 10200, 10500), ("flying", 10500, 11000), ("blind,", 11000, 11800),
        ("and", 12100, 12300), ("nobody,", 12300, 12900), ("you", 13000, 13100), ("know,", 13100, 13400),
        ("said", 13500, 13900), ("so.", 13900, 14600)]]}]}, None)


def close(a, b, tol=0.18):   # each clip rounds out to whole frames
    assert abs(a - b) <= tol, (a, b)


def check_attach_and_whole_quote():
    q = {**SRC, "segments": [dict(s) for s in SRC["segments"]]}
    rep = rt.attach_word_times([q], [("Dana", WORDS)])
    assert rep == {"quotes": 1, "timed": 1}, rep
    assert len(q["segments"][0]["wt"]) == 4 and len(q["segments"][1]["wt"]) == 6
    s, est, mid = rt.entry_seconds({"source_quote_id": 1}, q)
    close(s, (11.8 - 10.0) + (14.6 - 12.1) + 2 * rt.CLIP_ALLOWANCE)
    assert (est, mid) == (0, 0)
    return q


def check_tail_trim_shortens(q):
    full = " ".join(s["text"] for s in q["segments"])
    cut = [full.index("said"), len(full)]
    s, _est, mid = rt.entry_seconds({"source_quote_id": 1, "_editCuts": [cut]}, q)
    close(s, 1.8 + (13.4 - 12.1) + 2 * rt.CLIP_ALLOWANCE)
    assert mid == 0


def check_mid_clip_trim_still_counted(q):
    full = " ".join(s["text"] for s in q["segments"])
    a = full.index("you know,")
    s, _est, mid = rt.entry_seconds({"source_quote_id": 1, "_editCuts": [[a, a + len("you know,")]]}, q)
    close(s, 1.8 + 2.5 + 2 * rt.CLIP_ALLOWANCE)   # same as untrimmed: the words still play
    assert mid == 1


def check_fallback_without_word_times():
    s, est, _mid = rt.entry_seconds({"source_quote_id": 1}, SRC)
    close(s, 2.0 + 3.0 + 2 * rt.CLIP_ALLOWANCE)
    assert est == 2


def check_speaker_label_forms():
    payload = {"utterances": [{"speaker": "B", "words": [{"text": "hello", "start": 0, "end": 500}]}]}
    for label in ("B", "b", "Speaker B", "speaker_b"):
        assert len(ft.Words(payload, label)) == 1, label
    assert len(ft.Words(payload, "A")) == 0


def check_totals_cuts_and_act_titles(q):
    r = rt.edit_runtime([{"source_quote_id": 1, "entry_id": "1"},
                         {"source_quote_id": 1, "entry_id": "1x", "membership": "loose"}], {"1": q})
    assert (r["timeline"], r["cuts"]) == (1, 1)
    close(r["seconds"], 1.8 + 2.5 + 2 * rt.CLIP_ALLOWANCE + rt.ACT_TITLE_SECONDS)


def main():
    q = check_attach_and_whole_quote()
    checks = [lambda: check_tail_trim_shortens(q), lambda: check_mid_clip_trim_still_counted(q),
              check_fallback_without_word_times, check_speaker_label_forms,
              lambda: check_totals_cuts_and_act_titles(q)]
    for c in checks:
        c()
    print(f"OK — all {len(checks) + 1} checks passed.")


if __name__ == "__main__":
    main()
