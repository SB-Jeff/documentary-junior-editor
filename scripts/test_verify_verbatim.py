#!/usr/bin/env python3
"""Regression gate for the verbatim check (verify_verbatim.py) and its wiring
into `edits_store.py propose`.

Pins each failure class the gate exists to catch, the pass cases it must not
trip on (word-boundary trims, splits, segment refs, cards), the CLI's exit
codes and path resolution, and that a failing proposal is refused before
anything is written. Run it before trusting the gate:

    python3 scripts/test_verify_verbatim.py
"""

import importlib.util
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
FIX = HERE / "test-fixtures"

_spec = importlib.util.spec_from_file_location("verify_verbatim", HERE / "verify_verbatim.py")
vv = importlib.util.module_from_spec(_spec)
sys.modules["verify_verbatim"] = vv
_spec.loader.exec_module(vv)

Q1 = "It was — I mean, I couldn't believe it. We had never seen numbers like that."
POOL_LIST = [
    {"num": 1, "speaker": "Dana Reyes", "quote": Q1, "segments": [
        {"idx": 0, "text": "It was — I mean, I couldn't believe it."},
        {"idx": 1, "text": "We had never seen numbers like that."}]},
    {"num": 2, "speaker": "Sam Ortiz", "quote": "We were flying blind. Every month.", "segments": [
        {"idx": 0, "text": "We were flying blind."},
        {"idx": 1, "text": "Every month."}]},
]
POOL = {}
for q in POOL_LIST:
    POOL[q["num"]] = q
    POOL[str(q["num"])] = q
SEG0_END = len("It was — I mean, I couldn't believe it.")  # 39


def spoken(eid, sid, cuts=None, **kw):
    e = {"entry_id": eid, "source_quote_id": sid, "type": "spoken", "membership": "tight",
         "_editCuts": cuts or []}
    e.update(kw)
    return e


def kinds(issues, sev=None):
    return {i.kind for i in issues if sev is None or i.severity == sev}


def check_clean_cut():
    entries = [
        spoken("1", 1, [[0, SEG0_END + 1]]),                       # keep segment 1 only
        {"entry_id": "T1", "type": "title_card", "text": "Twelve locations.", "membership": "tight"},
        spoken("2a", 2, [[len("We were flying blind."), len("We were flying blind. Every month.")]], _subLabel="a"),
        spoken("2b", 2, [[0, len("We were flying blind. ")]], _subLabel="b"),
        spoken("9", 2, [], membership="loose"),                     # in Cuts: checked, not in playback
    ]
    issues, stats, playback = vv.verify(entries, POOL)
    assert not issues, [i.line() for i in issues]
    assert stats == {"spoken": 4, "non_spoken": 1}, stats
    text = vv.format_playback(playback)
    assert "[1] Dana Reyes: We had never seen numbers like that." in text, text
    assert "[2] TITLE CARD: Twelve locations." in text
    assert "[3] Sam Ortiz: We were flying blind." in text and "[4] Sam Ortiz: Every month." in text
    assert "[5]" not in text, "loose entries must not appear in the playback text"


def check_failures():
    cases = {
        "missing-source": spoken("77", 77),
        "mid-word": spoken("1", 1, [[0, 2]]),                       # cuts "It", leaves nothing odd … then:
        "bad-cut": spoken("1", 1, [[10, 9999]]),
        "nothing-kept": spoken("2", 2, [[0, len("We were flying blind. Every month.")]]),
        "text-mismatch": spoken("2", 2, [], quote="We were operating without visibility."),
    }
    # a real mid-word cut: remove "bel" out of "believe"
    b = Q1.index("believe")
    cases["mid-word"] = spoken("1", 1, [[b, b + 3]])
    for kind, entry in cases.items():
        issues, _, _ = vv.verify([entry], POOL)
        assert kind in kinds(issues, "FAIL"), (kind, [i.line() for i in issues])
    # malformed ranges
    for bad in ([[5]], [["0", "4"]], [[8, 3]], "nope"):
        issues, _, _ = vv.verify([spoken("1", 1, bad)], POOL)
        assert "bad-cut" in kinds(issues, "FAIL"), bad
    # an entry's own text equal to its kept text is fine
    issues, _, _ = vv.verify([spoken("2", 2, [], text="We were flying blind.  Every month.")], POOL)
    assert not issues, [i.line() for i in issues]


def check_segment_refs():
    ok = {"entry_id": "1", "source_quote_id": 1,
          "segments": [{"source_segment_idx": 0, "head_trim_words": 2}, {"source_segment_idx": 1, "tail_trim_words": 2}]}
    issues, _, playback = vv.verify([ok], POOL)
    assert not issues, [i.line() for i in issues]
    assert playback[0][2] == "— I mean, I couldn't believe it. We had never seen numbers", playback
    acts = [dict(spoken("1", 1), part="Act 1 — Need"), dict(spoken("2", 2), part="Act 2 — Answer")]
    _, _, pb = vv.verify(acts, POOL)
    whole = vv.format_playback(pb)
    assert whole.index("== Act 1 — Need ==") < whole.index("[1] Dana") < whole.index("== Act 2 — Answer ==") < whole.index("[2] Sam"), whole
    only = vv.format_playback(pb, act="act 2")
    assert "Dana" not in only and "[1] Sam Ortiz: We were flying blind. Every month." in only, only
    for bad_refs in (
        [{"source_segment_idx": 1}, {"source_segment_idx": 0}],      # out of source order
        [{"source_segment_idx": 5}],                                 # no such segment
        [{"source_segment_idx": 1, "head_trim_words": 4, "tail_trim_words": 3}],  # trims eat all 7 words
        [{"source_segment_idx": 0, "head_trim_words": -1}],
    ):
        issues, _, _ = vv.verify([{"entry_id": "1", "source_quote_id": 1, "segments": bad_refs}], POOL)
        assert "bad-segment-ref" in kinds(issues, "FAIL"), bad_refs


def check_warnings_do_not_fail():
    overlap = [spoken("2a", 2, [], _subLabel="a"), spoken("2b", 2, [[0, len("We were flying blind. ")]], _subLabel="b")]
    issues, stats, _ = vv.verify(overlap, POOL)
    assert kinds(issues) == {"duplicate-words"} and not kinds(issues, "FAIL")
    assert vv.report(issues, stats, out=open("/dev/null", "w")) == 0
    unknown = [{"entry_id": "X", "type": "mystery"}]
    issues, _, _ = vv.verify(unknown, POOL)
    assert kinds(issues) == {"unknown-entry"}
    drift = {1: dict(POOL_LIST[0], quote="Something else entirely.")}
    issues, _, _ = vv.verify([spoken("1", 1)], drift)
    assert kinds(issues) == {"pool-quote-drift"}


def check_real_viewer_fixture():
    """The committed viewer fixture (real viewer-shaped data) must pass."""
    d = json.loads((FIX / "sample_viewer_data.json").read_text(encoding="utf-8"))
    pool = {}
    for q in d["SOURCE_QUOTES"]:
        pool[q["num"]] = q
        pool[str(q["num"])] = q
    issues, stats, _ = vv.verify(d["ROUNDS"][0]["timeline"], pool)
    assert not [i for i in issues if i.severity == "FAIL"], [i.line() for i in issues]
    assert stats["spoken"] > 0


def _project(tmp, entries):
    root = Path(tmp)
    h = root / "handoffs" / "demo"
    (h / "edits" / "main").mkdir(parents=True)
    (h / "tagged-quotes-v1.json").write_text(json.dumps([{"num": 99, "segments": []}]))
    (h / "tagged-quotes-v2.json").write_text(json.dumps(POOL_LIST))      # newest wins
    (h / "edits" / "main" / "current.json").write_text(json.dumps({"edit": "main", "entries": entries}))
    return root, h


def run(script, *args):
    return subprocess.run([sys.executable, str(HERE / script), *args], capture_output=True, text=True)


def check_cli():
    with tempfile.TemporaryDirectory() as tmp:
        root, h = _project(tmp, [spoken("1", 1), spoken("2", 2)])
        pb = Path(tmp) / "playback.txt"
        r = run("verify_verbatim.py", "--root", str(root), "--slug", "demo", "--playback", str(pb))
        assert r.returncode == 0 and "VERBATIM CHECK: PASS" in r.stdout, r.stdout + r.stderr
        assert "tagged-quotes-v2.json" in r.stdout, "must resolve the newest source pool"
        assert pb.read_text().startswith("[1] Dana Reyes: It was"), pb.read_text()
        (h / "edits" / "main" / "current.json").write_text(json.dumps({"entries": [spoken("77", 77)]}))
        r = run("verify_verbatim.py", "--root", str(root), "--slug", "demo")
        assert r.returncode == 1 and "missing-source" in r.stdout and "entry 77" in r.stdout, r.stdout
        r = run("verify_verbatim.py", str(h / "nope.json"), "--source-pool", str(h / "tagged-quotes-v2.json"))
        assert r.returncode == 2, r.returncode
        r = run("verify_verbatim.py")
        assert r.returncode == 2


def check_propose_is_gated():
    with tempfile.TemporaryDirectory() as tmp:
        root, h = _project(tmp, [])
        steps = h / "edits" / "main" / "steps"
        bad = Path(tmp) / "bad.json"
        b = Q1.index("believe")
        bad.write_text(json.dumps([spoken("1", 1, [[b, b + 3]])]))
        r = run("edits_store.py", "propose", "--no-base-check", "--root", str(root), "--slug", "demo", "--entries", str(bad), "--label", "Act 1 proposal")
        assert r.returncode != 0 and "REFUSED" in r.stderr and "mid-word" in r.stdout, r.stdout + r.stderr
        assert not steps.exists() or not list(steps.iterdir()), "a refused proposal must write no step"
        assert json.loads((h / "edits" / "main" / "current.json").read_text())["entries"] == [], "current.json must be untouched"
        good = Path(tmp) / "good.json"
        good.write_text(json.dumps([spoken("1", 1), spoken("2", 2)]))
        r = run("edits_store.py", "propose", "--no-base-check", "--root", str(root), "--slug", "demo", "--entries", str(good), "--label", "Act 1 proposal")
        assert r.returncode == 0 and "VERBATIM CHECK: PASS" in r.stdout, r.stdout + r.stderr
        assert len(list(steps.iterdir())) == 1
        r = run("edits_store.py", "propose", "--no-base-check", "--root", str(root), "--slug", "demo", "--entries", str(bad), "--label", "Forced", "--no-verify")
        assert r.returncode == 0 and len(list(steps.iterdir())) == 2
    with tempfile.TemporaryDirectory() as tmp:               # no source pool on disk → warn, don't block
        root = Path(tmp)
        (root / "handoffs" / "demo" / "edits" / "main").mkdir(parents=True)
        e = Path(tmp) / "e.json"
        e.write_text(json.dumps([spoken("1", 1)]))
        r = run("edits_store.py", "propose", "--no-base-check", "--root", str(root), "--slug", "demo", "--entries", str(e), "--label", "X")
        assert r.returncode == 0 and "NOT verified" in r.stderr, r.stdout + r.stderr


def main():
    checks = [check_clean_cut, check_failures, check_segment_refs, check_warnings_do_not_fail,
              check_real_viewer_fixture, check_cli, check_propose_is_gated]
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
