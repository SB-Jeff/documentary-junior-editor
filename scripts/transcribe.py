#!/usr/bin/env python3
"""
Auto-transcription script for the documentary-junior-editor skill.

Scans a project's transcripts/audio/ folder for audio files, sends each to
AssemblyAI for transcription with speaker diarization, and saves formatted
.txt transcripts to transcripts/text/. Skips any audio file that already
has a matching .txt in the text folder.

Alongside each .txt it saves transcripts/words/<same name>.json: every
utterance with its start AND end time and a timestamp for every word, in
milliseconds from the start of the audio file. The .txt keeps only a
whole-second start time per utterance; scripts/fill_timecodes.py reads the
words file to give each tagged segment its exact timecodes.

Usage:
    python3 transcribe.py /path/to/project

    # Or set the API key explicitly:
    ASSEMBLYAI_API_KEY=your_key python3 transcribe.py /path/to/project

Requirements:
    pip install assemblyai python-dotenv
"""

import sys
import os
from pathlib import Path

# ---------------------------------------------------------------------------
# Load .env — checks multiple locations so the script works whether it's
# running from an SSD project copy, the Desktop repo, or anywhere else.
# ---------------------------------------------------------------------------
try:
    from dotenv import load_dotenv

    script_dir = Path(__file__).resolve().parent

    # Priority 1: .env in the documentary-junior-editor/ folder (SSD / standalone)
    skill_env = script_dir.parent / ".env"
    if skill_env.exists():
        load_dotenv(skill_env)

    # Priority 2: file-api/.env in the repo (when running from the repo directly)
    repo_env = script_dir.parents[2] / "file-api" / ".env"
    if repo_env.exists():
        load_dotenv(repo_env, override=False)
except ImportError:
    pass  # python-dotenv not installed — rely on env vars being set directly


# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------

AUDIO_EXTENSIONS = {".mp3", ".wav", ".m4a", ".aac", ".flac", ".ogg", ".wma"}


def ms_to_timestamp(ms: int) -> str:
    """Convert milliseconds to a MM:SS timestamp string."""
    total_seconds = ms // 1000
    minutes = total_seconds // 60
    seconds = total_seconds % 60
    return f"{minutes}:{seconds:02d}"


def format_transcript(filename: str, utterances: list) -> str:
    """Format AssemblyAI utterances into a readable transcript."""
    lines = [f"Transcript: {filename}\n"]
    for u in utterances:
        ts = ms_to_timestamp(u.start)
        lines.append(f"\n{ts} Speaker {u.speaker}: {u.text}")
    return "\n".join(lines) + "\n"


def words_payload(transcript_name: str, audio_name: str, utterances: list) -> dict:
    """Everything the .txt drops: per-utterance end times and per-word times.

    Times are integer milliseconds from the start of the audio file, exactly
    as AssemblyAI returns them. Read by scripts/fill_timecodes.py.
    """
    out = []
    for u in utterances:
        words = []
        for w in (getattr(u, "words", None) or []):
            words.append({
                "text": getattr(w, "text", ""),
                "start": int(getattr(w, "start", 0) or 0),
                "end": int(getattr(w, "end", 0) or 0),
            })
        out.append({
            "speaker": str(getattr(u, "speaker", "")),
            "start": int(getattr(u, "start", 0) or 0),
            "end": int(getattr(u, "end", 0) or 0),
            "text": getattr(u, "text", ""),
            "words": words,
        })
    return {
        "schema_version": 1,
        "kind": "transcript-words",
        "transcript": transcript_name,
        "audio_file": audio_name,
        "time_unit": "ms",
        "utterances": out,
    }


def main():
    import json
    import assemblyai as aai  # imported here so the helpers above load without the SDK

    # -----------------------------------------------------------------------
    # Parse arguments
    # -----------------------------------------------------------------------
    if len(sys.argv) < 2:
        print("Usage: python3 transcribe.py /path/to/project")
        print("\nTranscribes audio files in <project>/transcripts/audio/")
        print("and saves .txt transcripts to <project>/transcripts/text/")
        sys.exit(1)

    project_path = Path(sys.argv[1]).resolve()
    audio_dir = project_path / "transcripts" / "audio"
    text_dir = project_path / "transcripts" / "text"
    words_dir = project_path / "transcripts" / "words"

    # -----------------------------------------------------------------------
    # Validate paths
    # -----------------------------------------------------------------------
    if not project_path.is_dir():
        print(f"Error: Project folder not found: {project_path}")
        sys.exit(1)

    if not audio_dir.is_dir():
        print(f"Error: Audio folder not found: {audio_dir}")
        print("Expected folder structure: <project>/transcripts/audio/")
        sys.exit(1)

    # Create text output folder if it doesn't exist
    text_dir.mkdir(parents=True, exist_ok=True)
    words_dir.mkdir(parents=True, exist_ok=True)

    # -----------------------------------------------------------------------
    # Check API key
    # -----------------------------------------------------------------------
    api_key = os.environ.get("ASSEMBLYAI_API_KEY")
    if not api_key:
        print("Error: ASSEMBLYAI_API_KEY not set.")
        print("Set it as an environment variable or place it in a .env file")
        print("in the documentary-junior-editor/ folder.")
        sys.exit(1)

    aai.settings.api_key = api_key

    # -----------------------------------------------------------------------
    # Find audio files that need transcription
    # -----------------------------------------------------------------------
    # Optional speaker-name map (v5.16): transcripts/audio/names.json maps an
    # audio file stem to the CONFIRMED speaker name, e.g.
    #   {"Jess - Intro": "Jess", "Mia - Equity": "Mia Rosenquist-Snyder"}
    # so the .txt is named for the speaker (what every downstream agent keys
    # on) instead of the raw audio stem. Missing map or missing key → stem.
    names_map = {}
    names_path = audio_dir / "names.json"
    if names_path.is_file():
        try:
            import json as _json
            names_map = {str(k): str(v) for k, v in _json.loads(names_path.read_text()).items()}
            print(f"Using speaker-name map: {names_path} ({len(names_map)} entries)")
        except Exception as exc:  # noqa: BLE001
            print(f"Warning: could not read {names_path}: {exc}")
    def out_stem(af):
        return names_map.get(af.stem, af.stem)

    existing_transcripts = {
        f.stem for f in text_dir.iterdir() if f.suffix == ".txt"
    }

    audio_files = sorted([
        f for f in audio_dir.iterdir()
        if f.suffix.lower() in AUDIO_EXTENSIONS
    ])

    if not audio_files:
        print(f"No audio files found in {audio_dir}")
        sys.exit(0)

    to_transcribe = []
    skipped = []

    for af in audio_files:
        if out_stem(af) in existing_transcripts:
            skipped.append(af.name)
        else:
            to_transcribe.append(af)

    if skipped:
        print(f"Skipping {len(skipped)} already-transcribed file(s): {', '.join(skipped)}")

    if not to_transcribe:
        print("All audio files already have transcripts. Nothing to do.")
        sys.exit(0)

    print(f"\nTranscribing {len(to_transcribe)} file(s)...\n")

    # -----------------------------------------------------------------------
    # Transcribe each file
    # -----------------------------------------------------------------------
    config = aai.TranscriptionConfig(
        speaker_labels=True,
        language_detection=True,
        speech_models=["universal-3-pro", "universal-2"],
    )
    transcriber = aai.Transcriber()

    results = {"transcribed": [], "errors": []}

    for af in to_transcribe:
        print(f"  Transcribing: {af.name} ...")

        try:
            transcript = transcriber.transcribe(str(af), config=config)

            if transcript.status == aai.TranscriptStatus.error:
                print(f"    Error: {transcript.error}")
                results["errors"].append({"file": af.name, "error": transcript.error})
                continue

            utterances = transcript.utterances or []
            formatted = format_transcript(f"{out_stem(af)} ({af.name})", utterances)

            out_path = text_dir / f"{out_stem(af)}.txt"
            out_path.write_text(formatted, encoding="utf-8")

            payload = words_payload(out_stem(af), af.name, utterances)
            word_count = sum(len(u["words"]) for u in payload["utterances"])
            words_path = words_dir / f"{out_stem(af)}.json"
            words_path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")

            speakers = len({u.speaker for u in utterances})
            print(f"    Saved: {out_stem(af)}.txt ({len(utterances)} utterances, {speakers} speaker(s))")
            if word_count:
                print(f"    Saved: words/{out_stem(af)}.json ({word_count} word timings)")
            else:
                print(f"    Warning: words/{out_stem(af)}.json has NO word timings — "
                      "segment timecodes cannot be computed for this transcript")
            results["transcribed"].append(af.name)

        except Exception as e:
            print(f"    Failed: {e}")
            results["errors"].append({"file": af.name, "error": str(e)})

    # -----------------------------------------------------------------------
    # Summary
    # -----------------------------------------------------------------------
    print(f"\n--- Done ---")
    print(f"Transcribed: {len(results['transcribed'])}")
    print(f"Skipped:     {len(skipped)}")
    print(f"Errors:      {len(results['errors'])}")

    if results["errors"]:
        print("\nErrors:")
        for err in results["errors"]:
            print(f"  {err['file']}: {err['error']}")
        sys.exit(1)


if __name__ == "__main__":
    main()
