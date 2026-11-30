# Skill design review — the other nine agent files — 2026-11-30

Close read of every agent file except the Edit Agent's (reviewed and consolidated earlier
the same day — see the top CHANGELOG entry). Four read-only reviewers, each checking
instructions against the scripts where possible; the lead findings of each were then
confirmed against the files. Line numbers are as of branch `skill-edit-consolidation`,
commit `2b15e7d` (they have moved since the fixes). **All 37 A-items and all 10 B-decisions were closed on 2026-11-30. The C-items (noticed along the way) are open.**

Status key: `[ ]` open · `[x]` fixed · `[J]` needs Jeff's decision first.

## A. Fixes that follow from decisions already made, or are plain errors

### FCPXML Agent (`SKILL-fcpxml.md`) — written for the pre-Export-button workflow
- [x] A1. Says title cards / interstitials / context beats are dropped (451, 593-599, 673, 697, 761); `build_fcpxml.py` renders them (`_load_v5`, "rendered as title gaps"). Contradicts 273-277 of the same file.
- [x] A2. Told to read `handoffs/trimmed-quotes-v[N].json` (101, 231, 504, 558); it is handed the converted `.segments.json` of `trimmed-quotes-<edit>[-tight].json`. The viewer no longer writes the `v[N]` name.
- [x] A3. Output name `[slug]_rough_cut_v[N].fcpxml` (306, 563, 659, 692, 721) vs the request's `out_fcpxml` (`XML/imports/[slug]_<edit>_<window>_cut.fcpxml`). Same stale name in SKILL.md 133, SKILL-edit.md Phase 6 table, SKILL-edit-ref-export-handoff.md 134, SKILL-fcpxml-params.md 580.
- [x] A4. §1.6 "Confirm which cut to generate (REQUIRED)" asks Jeff tight/loose/both (335-352); as a subagent there is nobody to ask, the window is fixed by the request, and `build_fcpxml.py` has no membership flag.
- [x] A5. Other steps that block on Jeff or assume a standalone session: "Wait for Jeff's confirmation" (146) vs "rather than blocking" (88-90); requires `edit-handoff-v[N].md` to exist (103, 128, 304); `run_script(...)` tool call (555); Phase 4 "Instruct Jeff to import" (687-700); launch prompt for Skill Review (747-753).
- [x] A6. Both the FCPXML Agent (90-91, 712-721) and the Edit Agent (export-handoff 63-64) are told to set `status: "built"` and update pipeline-state. Name one owner (the Edit Agent, after it has checked the file).
- [x] A7. Phase 3 divider check "count matches the act count" (671-672) is the wrong test; read `act_dividers.ok` from the verify report.
- [x] A8. Small code mismatches: speaker-file matching described as "substring" (624; params 324) but is word-boundary token matching; act-label parsing order (455-458); "verify the segment's TC against the source audio" (510-517) — no audio tool; never mentions export fidelity notes; retired `e_003` id (405).

### FCPXML Params Agent (`SKILL-fcpxml-params.md`)
- [x] A9. Says the Edit Agent hand-patches the event name "until `build_fcpxml.py` grows an `--event-name` option" (152-155); the build already sets event name/UID from the params file, and no patch step exists. 30 lines labelled "superseded … kept for context" (127-158).
- [x] A10. "You always work with extracted `.fcpxml` files" (80-83) vs "parsed `Info.fcpxml` directly from inside each package" (493-496; orchestrator 243-246).

### Synthesis Agent (`SKILL-synthesis.md`)
- [x] A11. Told to embed orphans in the merged file (305-309), then to stop if the merged quote count ≠ the per-speaker sum (436-439; segment count 443-445). The check fails by the orphan count on every run.
- [x] A12. Launch prompt for the Edit Agent describes the retired flow: "new Cowork session", "Rough Cut → Discussion → Reduction loops", flat `handoffs/` paths (531-541). Should point at `EDIT-SESSION-KICKOFF.md`.
- [x] A13. "No Pause Point… triggers the Edit Agent" (473-479) and items "flagged for Jeff" with no moment he sees them (383, 396), while the guide says Jeff reviews the narrative assessment.

### Creative Context Agent (`SKILL-creative-context.md`)
- [x] A14. Roadmap rules "No quotes… no speaker references" (480-481) vs the checklist beneath: "Speaker assignments… Key moments: specific quotes… that must appear" (507-512), "Jeff may… reorder speakers" (519); handoff template keeps a per-act description (547) beside "no one-line summary" (476).
- [x] A15. Separate Intro is opt-in (350) but treated as standard at 371, 431, 456, 546; listed first at 546 and last at 574 (the viewer keeps bullet order).
- [x] A16. Opening questions are batched and one is asked twice (155, 238, 256-264, 459); reads `handoffs/[slug]/pipeline-state.json` (121) before the slug is set (250-266).
- [x] A17. "never hardcode" MCP tool names (149-150), then hardcodes four (167, 173, 198, 200); "the v5.0 conventions doc" (597) does not exist — the schema is in SKILL.md.
- [x] A18. Reads all 18 reference examples (277-282); switch to `INDEX.md` + same-type, as the Edit Agent now does. Same in the guide's Step 1 prompt.

### Transcription Agent (`SKILL-transcription.md`)
- [x] A19. Three answers for where the handoff and pipeline-state live: slugged (136-138), flat-or-slugged (383-384), flat (460, 495).
- [x] A20. Handoff template has no "Subject label" line though 349-352 says the Transcript Agent reads it from there; template requires audio duration / processing time / retries (407-411) that `transcribe.py` never reports — a model will invent them.
- [x] A21. Told to save the transcript itself (370) — the script saves it; `names.json` step placed after the run it must precede (363-366) and conditioned on "extra tokens" only; "force-retranscribe" offered (169) with no such option; expects bracketed `[mm:ss]` (344), actual is `0:05 Speaker A:`.

### Transcript Agent (`SKILL-transcript.md`)
- [x] A22. Every example shows `"00:12:34"` while 395-397 bans that format ("shorthand", 399); `validate_timecodes.py` accepts both, so nothing enforces the rule.
- [x] A23. Orphans: 380 can be read as "tag in the JSON with part: Orphan" or "leave out"; the orphan file needs no timecode (491-494) though Synthesis embeds orphans "with TCs when known" and never sees transcripts.
- [x] A24. Manual mode reads all 18 reference examples (203-208) and says they are "NOT a guide to selection taste" (213) while SKILL.md says the opposite (387).

### Orchestrator (`SKILL-orchestrator.md`)
- [x] A25. Sub-agent prompt says read the reference examples (206-208); SKILL-transcript.md says orchestrated mode skips them (161, 199). N sub-agents × ~60k tokens.
- [x] A26. Speaker slug = transcript filename minus `.txt` (139-140) vs lowercase-hyphenated everywhere else (transcript 241; synthesis 154). "Alice Mupenzi" ≠ `alice-mupenzi`.
- [x] A27. One placeholder `[N]` for both the Creative Context version and the output version (206, 214, 231, 312); they differ on any re-run.

### Editing Coach, Skill Review, session guide
- [x] A28. Coach and Skill Review never read `drafts/edit-session-corrections.md` (0 mentions in either), which the Edit Agent now writes for them; Coach's primary input is `tweak-log.json` (117), which misses notes the agent carries out. Neither reads `edits/<edit>/steps/`. Leftover in SKILL-edit.md 486-488 ("captured in the tweak log").
- [x] A29. Nobody is permitted to update the four `SKILL-edit-ref-*.md` files (coach 174-179; review 197-206, 517-528).
- [x] A30. Skill Review edits content that no longer exists: SKILL.md "Current version" line and "version highlights" (519, 549-552, 257); contradicts itself on editing SKILL-edit.md (534-537 vs 721-722).
- [x] A31. Skill Review's bug tracker "Current as of v5.9" (263-303) lists the divider-offset bug as "ESCALATED… ships broken on every multi-act cut" (277); the guide says fixed in v5.10 (559).
- [x] A32. `Final_Edit.txt` is rebuilt by hand from `segments[]` + word trims (593-595) — the wrong representation; `verify_verbatim.py --playback` produces it. Also unclear which file is "the final cut" now that exports are `trimmed-quotes-<edit>[-tight].json`.
- [x] A33. Push path: `commit-skill-changes` is hard-wired to `/Volumes/TCCS_2026/…` (line 15) and excludes `reference-examples/`; the guide's manual `git add` (497) omits `reference-examples/INDEX.md`.
- [x] A34. Skill Review batches four questions (429-437) and all proposed diffs in one message (503-507).
- [x] A35. Guide starter prompts override the skill files: Edit prompt says read "the reference examples" and "Start with the Intro act" (361), omits the rubric-check / agent-edits clauses the kickoff carries; Skill Review prompt says "all versions" (444).
- [x] A36. Coach describes shipped features as pending ("Persistence… may not exist" 126; roadmap "to be established" 176, 370), repeats one resolved pattern four times, and its between-rounds trigger ("after rough cut, before tight cut") no longer matches the cadence; `coach-briefing` (399) is not mentioned in SKILL-edit.md.
- [x] A37. History and retired-feature text in instruction bodies and frontmatter across all nine files ("new in v5.0", "supersedes v5.9's…", version footers of "no changes for this agent" lines, Cardinal Rule 2 blocks in agents that produce no cuts).

## B. Decisions for Jeff (one at a time)

- [x] B1. **Transcript timecodes.** *(Built 2026-11-30: `transcribe.py` saves `transcripts/words/<name>.json`; `scripts/fill_timecodes.py` writes segment and quote timecodes from it and reports any segment whose words are not in the transcript. Tested on synthetic data only.)* `transcribe.py` writes one line per utterance with a start time in whole seconds and discards AssemblyAI's end times and word-level times. So the Transcript Agent can never "read" segment timecodes: it estimates `HH:MM:SS:FF` per segment by word count, by hand (transcript 321, 397-399), and 586-588 says to stop if the transcript "lacks usable timecodes" — which describes every transcript. This is the stage named as the source of the collapsed-timecode failures. Fix is code: keep word-level times and compute segment timecodes by script.
- [x] B2. *(Done 2026-11-30: the brief summary ends with a `## Fixed requirements` section — only what Jeff or the client stated as non-negotiable, each with its source; the Edit Agent treats it as a hard constraint.)* **Hard requirements have no route to the Edit Agent.** Creative Context must never write "must stay / locked / permanent" (589-591); the Edit Agent treats all brief language as advisory but obeys "anything Jeff marks permanent". A real client or legal must-include has no slot.
- [x] B3. *(Done with B2: a client-set runtime is recorded under Fixed requirements, and "None stated." is written when there are none.)* **Client runtime.** The Edit Agent looks in the brief for a runtime the client set; the brief has no such field, so "none set" and "not recorded" look the same.
- [x] B4. *(Done 2026-11-30: Creative Context counts them in the brief and gives each a beat on its own judgment; Synthesis maps them to quotes and asks nothing; the Edit Agent is the one place Jeff is asked, before pruning.)* **Recurring ideas are raised three times** — Creative Context (445-447, before beats exist, as a batch of questions, and not written to any handoff), Synthesis (380, from the already-filtered pool, so it cannot count), and the Edit Agent. Pick where it lives.
- [x] B5. *(Done 2026-11-30, Jeff's wording: the agent asks him whether a lesson is a universal rule. The Edit Agent asks as it states each lesson and logs the scope — universal / this film / not answered; only universal lessons are proposed as skill rules; occurrence counting is gone.)* **When a lesson becomes a rule.** Stated four ways in the Coach (first occurrence → rule at 289-293; second → ask, 414-421; third+; "once is an observation", 437), and the Edit Agent's in-session sighting count is a different count from the Coach's across-project one.
- [x] B6. *(Done 2026-11-30: the linter's per-file version check is switched off; the version lives in the SKILL.md header and history in CHANGELOG.md; Coach and Skill Review no longer add version notes to skill files.)* **Version footers.** Coach (362) and Skill Review (549) still add version notes to skill files, and `lint_skill_drift.py` requires every SKILL file's last 12 lines to mention the current version — which forces a "no changes for this agent" line into every file on every release.
- [x] B7. *(Done 2026-11-30: Jeff retired the Editing Coach. Its file is in `archive/`; Skill Review is the single closing agent and owns editorial lessons — new Phase 0. The pipeline is nine agents.)* **The Coach's role now.** Coach is optional, Skill Review may not analyze the edit or change SKILL-edit.md, so when the Coach is skipped editorial lessons have no route into the skill or the reference example (review 118, 210, 457, 610, 718). With "Jeff teaches; the agent edits", decide who carries lessons forward.
- [x] B8. *(Done 2026-11-30. Jeff: he imports directly, does not use the Wash routine, and switches angles — so multicam clips stay. The files now say duplicates on direct import are expected and cannot be prevented by the build; the Wash routine is optional; the false "build prevents duplicates" claim and the superseded/historical blocks are gone.)* **Multicam import.** Three incompatible accounts: the build prevents duplicate multicams (fcpxml 490-495); Final Cut always duplicates them (params 128-131); never import pipeline XML into the master library (params 110-113) vs "File → Import → XML" (fcpxml 693). Only Jeff knows which matches Final Cut today.
- [x] B9. *(Done 2026-11-30. Jeff: Claude Code only. The Transcription Agent confirms the file list, runs `transcribe.py` itself and reads its output; the Terminal command is the fallback only when the run is blocked.)* **Transcription in Claude Code.** SKILL-transcription.md is written entirely for the Cowork sandbox (hand Jeff a Terminal command and wait); the guide says Claude Code runs the script directly (183) but then describes the launcher as the procedure (185, 201).
- [x] B10. *(Done 2026-11-30: one Claude Code session by default — the newer rule already in the guide — with stated conditions for starting a fresh one; the three-session grouping and every Cowork reference are gone from the guide, SKILL.md, the kickoff and the README.)* **One session or three.** The guide says both: "Recommended… three sessions… keep the Edit session separate always" (17-20) and "One Claude Code session by default… worked better" (155-158). Models differ too (Opus at 18, Sonnet at 182).

## C. Noticed while fixing — not on the original list, not fixed

- [ ] C1. `start-editing` decides QUEUED/SKIP by raw audio stem and ignores `names.json`, so with a name map it reports already-transcribed files as queued (transcribe.py then skips them correctly). It also globs mp3/wav/m4a/aac/flac while `transcribe.py` accepts ogg/wma too, and SKILL-transcription.md lists mp3/wav/m4a/mov/mp4.
- [ ] C2. `SKILL-fcpxml-params.md` tells the Params Agent to write `pipeline-state.json`; the Orchestrator's prompt tells it not to. Its "No Pause Point" section still describes a standalone Cowork session.
- [ ] C3. `SKILL-fcpxml.md` §2.1 "Multi-speaker resource-ID collision" says the agent "MUST perform" a remap the build does automatically.
- [ ] C4. `build_quotes_viewer.py`'s orphan parse expects `### Orphan …` headings under `## Speaker`; SKILL-transcript.md prescribes no heading format for the orphan file. `parse_act_roadmaps_md` still falls back to a `### Structure` section that Creative Context no longer writes (harmless; fixtures still use it).
- [ ] C5. SKILL-synthesis.md embeds orphans with timecodes "when known"; now that the orphan file carries them, it could require them.
- [ ] C6. `commit-skill-changes`: hard-wired SSD path, and header comments that describe v5.1 and `secrets/`.
- [ ] C7. Skill Review now reads the corrections log and step history but is still forbidden to analyze the edit (part of B7). Its Phase 1 heading "Phase 3 follow-up tracking" is misnamed.
- [ ] C8. Guide: the re-entry prompt and "When to launch the viewer" still assume Cowork and flat `handoffs/` paths (part of B10); SKILL.md "Pipeline State Tracking" and "Running in Cowork vs n8n" still say "In Cowork today".
- [ ] C9. The Orchestrator's own `current_version` `[N]` in its Phase 4 JSON, and the Synthesis output version in its hand-off prompt, are not defined.
- [ ] C10. Cardinal Rule 2 blocks remain in agents that produce no cuts (Transcription, Transcript, Orchestrator, Creative Context, Synthesis, Coach, Skill Review).
- [ ] C11. The drift linter catches none of the 37 defects fixed here; it only checks footers, counts, retired symbols and file references.

- [ ] C12. Multicam duplicates: two export-side ideas are untested — putting several cuts in one import file (one set of copies per import instead of one per cut), and a controlled import test on Jeff's machine of whether anything other than the Wash routine avoids the copies. The August notes were internally inconsistent (one passage said clips relink when the event matches; a later one said four tests showed they never do).

- [ ] C13. `start-editing` launcher: its skip check ignores `names.json`, it globs only lowercase mp3/wav/m4a/aac/flac (the script also takes ogg/wma, any case), it pip-installs packages unasked, and its messages assume Jeff is running it for a waiting agent. The Transcription Agent now runs `transcribe.py` directly, so the launcher is only the fallback — fix or retire it. `transcribe.py`: a missing `python-dotenv` silently skips `.env`; its second `.env` location (`…/file-api/.env`) looks like a leftover.

- [ ] C14. Housekeeping found while rewriting the README: `SKILL.md`'s project tree shows `xml/` while setup says `XML/exports/` and exports land in `XML/imports/`; `commit-skill-changes` lists a file that does not exist and needs a hand-edited path (candidate for `archive/`); `scripts/_gen_ibew_act1.py` / `_gen_ibew_act2.py` are one-off single-project scripts with hard-coded paths; `.gitattributes` still has a git-crypt filter for a `secrets/` folder that is gone; `scripts/vendor/README.md` and two script docstrings still mention Cowork.

- [ ] C15. Agent frontmatter still pins models by old version names (`model: opus-4.7` / `sonnet-4.6`), and handoff footers repeat them ("Next agent's model"). In the one-session flow the main session's model is whatever Jeff picked; only sub-agents are launched on a different one. Decide whether frontmatter should name a class (Opus / Sonnet) and whether the footers are still needed.
- [ ] C16. Single-project drives may still use flat `handoffs/` while every prompt now says `handoffs/[project-slug]/`; `handoffs/review-notes.md` is referenced flat. Pick one layout.

## Checked and found correct
`build_fcpxml.py` flags, exit codes and verify report; `extract_fcpxml.py` behaviour; the params parser format; `editcuts_to_segments.py` arguments; `validate_timecodes.py` flags and exit codes; the single-writer rule for `pipeline-state.json`; the four-file Transcript output contract; orphan fields consumed by the viewer build; section names the guide cites in SKILL-edit.md; the guide's Step 4a cadence text; Skill Review's index-row step; every script named exists. The drift linter reports clean and catches none of the above.
