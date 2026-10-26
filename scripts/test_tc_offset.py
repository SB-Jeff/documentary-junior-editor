#!/usr/bin/env python3
"""Regression tests for the v5.17 per-speaker TC offset (Valley Community Response).

Run:  python3 scripts/test_tc_offset.py
"""
import os, sys
import xml.etree.ElementTree as ET
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generate_fcpxml as gf

checks = []
def check(name, cond, detail=""):
    checks.append((name, bool(cond), detail)); print(("  ✓ " if cond else "  ✗ ") + name + (f" — {detail}" if detail and not cond else ""))

WORDS = ("river stone maple copper lantern orchard falcon meadow harbor canyon velvet "
         "summit willow ember thistle garnet prairie cobalt juniper beacon").split()

def make_captions(shift_secs, n=200, step=3):
    caps, sents = [], []
    for i in range(n):
        text = " ".join(WORDS[(i * 7 + k) % len(WORDS)] for k in range(8)) + f" number {i}."
        el = ET.Element("caption", offset=f"{int((shift_secs + i * step) * 24000)}/24000s",
                        duration="60000/24000s", name=text)
        ET.SubElement(el, "text-style").text = text
        caps.append(gf.Caption(el)); sents.append(text)
    return caps, sents

def tc(secs):
    h, m, s = int(secs // 3600), int(secs % 3600 // 60), int(secs % 60)
    return f"{h:02d}:{m:02d}:{s:02d}:00"

# 1. A constant +156 s offset is recovered from the samples
caps, sents = make_captions(156)
samples = [(sents[i], tc(i * 3)) for i in range(0, 200, 20)]
shift, agree, n = gf.estimate_tc_offset(samples, caps)
check("constant offset recovered (+156 s)", shift is not None and abs(shift - 156) < 1, f"{shift}")

# 2. Camera-clock (time-of-day) offsets are recovered too
caps, sents = make_captions(55668)
shift, agree, n = gf.estimate_tc_offset([(sents[i], tc(i * 3)) for i in range(0, 200, 20)], caps)
check("camera-clock offset recovered (+55668 s)", shift is not None and abs(shift - 55668) < 1, f"{shift}")

# 3. Too few matching samples -> None (caller keeps transcript TCs as-is)
shift, agree, n = gf.estimate_tc_offset([(sents[0], tc(0)), ("no such words anywhere here at all", tc(5))], caps)
check("fewer than 3 matches returns None", shift is None, f"{shift}")

# 4. The narrowing window honors the shift: TC 00:05:00 + 156 s = caption #100 (456 s)
caps, sents = make_captions(156)
lo, hi = gf._narrow_caption_search_window(caps, tc(300), tc(300), tc_shift_secs=156)
check("shifted window narrows around the right caption", lo <= 100 <= hi and (lo, hi) != (0, len(caps)), f"{lo}-{hi}")
lo0, hi0 = gf._narrow_caption_search_window(caps, tc(300), tc(300))
check("without the shift the window misses it (the original bug)", not (lo0 <= 100 <= hi0), f"{lo0}-{hi0}")

failed = [c for c in checks if not c[1]]
print(f"\n{len(checks) - len(failed)}/{len(checks)} passed")
sys.exit(1 if failed else 0)
