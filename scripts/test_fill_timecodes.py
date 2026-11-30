#!/usr/bin/env python3
"""Regression gate for fill_timecodes.py and the words file transcribe.py writes.

Covers: the timecode arithmetic (agrees with the parser every other script
uses), locating segments across utterances and around interviewer lines,
choosing between repeated passages, punctuation-insensitive matching, the
not-verbatim failure, the CLI's modes and exit codes, that the result passes
the strict timecode gate, and the shape of transcribe.py's words payload.

    python3 scripts/test_fill_timecodes.py

The data here is synthetic. The words-file shape follows the AssemblyAI SDK's
Utterance / UtteranceWord fields (text, start, end in ms; speaker), but it has
not been exercised against a live API response in this test.
"""

import importlib.util
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent


def _load(name):
    spec = importlib.util.spec_from_file_location(name, HERE / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


ft = _load("fill_timecodes")
vtc = _load("validate_timecodes")
tr = _load("transcribe")          # must import without the AssemblyAI SDK being used


def make_words(utterances, word_ms=400, gap_ms=600, start_ms=5000):
    """[(speaker, text), ...] → words payload with evenly spaced synthetic times."""
    out, t = [], start_ms
    for speaker, text in utterances:
        words, u_start = [], t
        for w in text.split():
            words.append({"text": w, "start": t, "end": t + word_ms - 50})
            t += word_ms
        out.append({"speaker": speaker, "start": u_start, "end": t - 50, "text": text, "words": words})
        t += gap_ms
    return {"schema_version": 1, "kind": "transcript-words", "time_unit": "ms", "utterances": out}


TRANSCRIPT = [
    ("B", "So tell me about the early days."),
    ("A", "It was — I mean, I couldn’t believe it. We had never seen numbers like that."),
    ("B", "Mm-hmm."),
    ("A", "Every month we were flying blind. Every month."),
    ("B", "And now?"),
    ("A", "Now we know. Every month we close the books in two days."),
]
PAYLOAD = make_words(TRANSCRIPT)


def q(num, *segs, **kw):
    d = {"num": num, "quote": " ".join(segs),
         "segments": [{"idx": i, "text": s} for i, s in enumerate(segs)]}
    d.update(kw)
    return d


def secs(tc):
    return vtc.tc_to_seconds(tc)


def check_timecode_math():
    for ms in (0, 1, 41, 42, 999, 1000, 12345, 59_999, 3_600_000 + 61_500):
        start, end = ft.ms_to_tc(ms), ft.ms_to_tc(ms, round_up=True)
        assert len(start.split(":")) == 4 and int(start.split(":")[3]) < 24, start
        assert secs(start) <= ms / 1000 + 1e-6 < secs(start) + ft.FRAME_SECONDS + 1e-6, (ms, start)
        assert secs(end) + 1e-6 >= ms / 1000 > secs(end) - ft.FRAME_SECONDS - 1e-6, (ms, end)
    assert ft.ms_to_tc(999, round_up=True) == "00:00:01:00"          # carries into the next second
    s, e = ft.span_to_tcs(2000, 2000)
    assert secs(e) > secs(s), (s, e)                                   # never zero-length
    assert ft.ms_to_tc(3_600_000 + 61_500) == "01:01:01:11"


def check_basic_fill_and_interviewer_gap():
    words = ft.Words(PAYLOAD)
    quotes = [
        q(1, "It was — I mean, I couldn't believe it.", "We had never seen numbers like that."),
        q(2, "We had never seen numbers like that.", "Every month we were flying blind."),  # spans the "Mm-hmm."
    ]
    rep = ft.fill(quotes, words)
    assert not rep["problems"] and rep["filled"] == 4, rep
    s0, s1 = quotes[0]["segments"]
    a_start = PAYLOAD["utterances"][1]["words"][0]["start"]
    assert s0["startTC"] == ft.ms_to_tc(a_start), s0
    assert secs(s0["endTC"]) <= secs(s1["startTC"]) + ft.FRAME_SECONDS, (s0, s1)
    assert quotes[0]["startTC"] == s0["startTC"] and quotes[0]["endTC"] == s1["endTC"]
    for quote in quotes:
        for seg in quote["segments"]:
            assert secs(seg["endTC"]) > secs(seg["startTC"]), seg
    assert secs(quotes[1]["segments"][1]["startTC"]) > secs(quotes[1]["segments"][0]["endTC"])
    # back-to-back words at awkward millisecond values: segments abut, never overlap
    tight, t0, text = [], 7013, "It was the hardest year we ever had. And then it turned. Nobody expected that."
    for w in text.split():
        tight.append({"text": w, "start": t0, "end": t0 + 337})
        t0 += 337
    payload = {"utterances": [{"speaker": "A", "start": 7013, "end": t0, "text": text, "words": tight}]}
    quotes = [q(9, "It was the hardest year we ever had.", "And then it turned.", "Nobody expected that.")]
    assert not ft.fill(quotes, ft.Words(payload))["problems"]
    segs = quotes[0]["segments"]
    for a, b in zip(segs, segs[1:]):
        assert secs(a["endTC"]) <= secs(b["startTC"]), (a, b)
        assert secs(a["endTC"]) > secs(a["startTC"]), a


def check_repeated_passage():
    words = ft.Words(PAYLOAD)
    # "Every month" occurs three times. As part of a longer quote, contiguity decides.
    quotes = [q(1, "Every month", "we close the books in two days.")]
    rep = ft.fill(quotes, words)
    third = PAYLOAD["utterances"][5]["words"][3]["start"]            # "Every" in the last utterance
    assert quotes[0]["segments"][0]["startTC"] == ft.ms_to_tc(third), (quotes, rep)
    # Alone, with no hint: earliest, with a warning.
    quotes = [q(2, "Every month")]
    rep = ft.fill(quotes, words)
    first = PAYLOAD["utterances"][3]["words"][0]["start"]
    assert quotes[0]["startTC"] == ft.ms_to_tc(first) and rep["notes"], rep
    # Alone, with an existing startTC near the third occurrence: the hint decides, no warning.
    quotes = [q(3, "Every month", startTC=ft.ms_to_tc(third + 300))]
    rep = ft.fill(quotes, words)
    assert quotes[0]["startTC"] == ft.ms_to_tc(third) and not rep["notes"], (quotes, rep)


def check_not_verbatim_is_reported_and_untouched():
    words = ft.Words(PAYLOAD)
    quotes = [
        q(1, "We had never seen figures like that.", startTC="00:00:09:00", endTC="00:00:12:00"),
        q(2, "Now we know.", "We had never seen numbers like that."),   # second segment is EARLIER
        q(3, "Now we know."),
    ]
    quotes[0]["segments"][0].update(startTC="00:00:09:00", endTC="00:00:12:00")
    rep = ft.fill(quotes, words)
    assert [n for n, _ in rep["problems"]] == [1, 2], rep["problems"]
    assert quotes[0]["segments"][0]["startTC"] == "00:00:09:00", "a failed quote must be left untouched"
    assert "startTC" not in quotes[1]["segments"][0]
    assert quotes[2]["startTC"]                                        # the good one is still filled


def check_speaker_label_filter():
    all_words, subject = ft.Words(PAYLOAD), ft.Words(PAYLOAD, "A")
    assert len(subject) < len(all_words)
    rep = ft.fill([q(1, "So tell me about the early days.")], subject)
    assert rep["problems"], "interviewer lines must not match when restricted to the subject"
    rep = ft.fill([q(1, "So tell me about the early days.")], all_words)
    assert not rep["problems"]


def run(*args):
    return subprocess.run([sys.executable, str(HERE / "fill_timecodes.py"), *args], capture_output=True, text=True)


def check_cli_and_strict_gate():
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        wpath, tpath = tmp / "Dana Reyes.json", tmp / "dana-reyes-tagged-quotes-v1.json"
        wpath.write_text(json.dumps(PAYLOAD))
        good = [dict(q(1, "It was — I mean, I couldn't believe it.", "We had never seen numbers like that."),
                     speaker="Dana Reyes", part="Act 1"),
                dict(q(2, "Now we know.", "Every month we close the books in two days."),
                     speaker="Dana Reyes", part="Act 3")]
        tpath.write_text(json.dumps(good))

        r = run(str(tpath), "--words", str(wpath))
        assert r.returncode == 2, "must refuse to run without --in-place / -o / --check"
        r = run(str(tpath), "--words", str(wpath), "--check")
        assert r.returncode == 0 and "nothing written" in r.stdout, r.stdout + r.stderr
        assert "startTC" not in json.loads(tpath.read_text())[0], "--check must not write"
        r = run(str(tpath), "--words", str(wpath), "--speaker-label", "A", "--in-place")
        assert r.returncode == 0 and "FILL TIMECODES: OK" in r.stdout, r.stdout + r.stderr
        filled = json.loads(tpath.read_text())
        assert all(s.get("startTC") and s.get("endTC") for quote in filled for s in quote["segments"])

        gate = subprocess.run([sys.executable, str(HERE / "validate_timecodes.py"), "--strict", str(tpath)],
                              capture_output=True, text=True)
        assert gate.returncode == 0, "filled file must pass the strict timecode gate:\n" + gate.stdout + gate.stderr

        bad = tmp / "bad.json"
        bad.write_text(json.dumps({"quotes": [q(1, "We had never seen figures like that.")]}))
        out = tmp / "out.json"
        r = run(str(bad), "--words", str(wpath), "-o", str(out))
        assert r.returncode == 1 and "FAIL  quote 1" in r.stdout and out.exists(), r.stdout + r.stderr
        assert isinstance(json.loads(out.read_text()), dict), "container shape must be preserved"

        r = run("--words", str(wpath), "--find", "flying blind")
        assert r.returncode == 0 and r.stdout.count(":") >= 6, r.stdout
        r = run("--words", str(wpath), "--find", "nothing like this was said")
        assert r.returncode == 1
        r = run(str(tpath), "--words", str(tmp / "missing.json"), "--check")
        assert r.returncode == 2
        empty = tmp / "empty.json"
        empty.write_text(json.dumps({"utterances": [{"speaker": "A", "start": 0, "end": 10, "text": "Hi", "words": []}]}))
        r = run(str(tpath), "--words", str(empty), "--check")
        assert r.returncode == 2 and "no word timings" in r.stderr, r.stderr


def check_transcribe_words_payload():
    utt = [SimpleNamespace(speaker="A", start=1000, end=2500, text="Hello there.",
                           words=[SimpleNamespace(text="Hello", start=1000, end=1400, confidence=0.9, speaker="A"),
                                  SimpleNamespace(text="there.", start=1500, end=2500, confidence=0.9, speaker="A")]),
           SimpleNamespace(speaker="B", start=3000, end=3200, text="Mm.", words=None)]
    payload = tr.words_payload("Dana Reyes", "dana.mp3", utt)
    assert payload["kind"] == "transcript-words" and payload["transcript"] == "Dana Reyes"
    assert payload["utterances"][0]["end"] == 2500
    assert payload["utterances"][0]["words"][1] == {"text": "there.", "start": 1500, "end": 2500}
    assert payload["utterances"][1]["words"] == []
    json.dumps(payload)                                              # serialisable as-is
    words = ft.Words(payload, "A")                                   # and readable by the filler
    rep = ft.fill([q(1, "Hello there.")], words)
    assert not rep["problems"]


def main():
    checks = [check_timecode_math, check_basic_fill_and_interviewer_gap, check_repeated_passage,
              check_not_verbatim_is_reported_and_untouched, check_speaker_label_filter,
              check_cli_and_strict_gate, check_transcribe_words_payload]
    failed = 0
    for c in checks:
        try:
            c()
            print(f"ok   {c.__name__}")
        except AssertionError as exc:
            failed += 1
            print(f"FAIL {c.__name__}: {exc}")
    print(f"{'OK — all' if not failed else 'FAILED —'} {len(checks) - failed}/{len(checks)} checks passed.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
