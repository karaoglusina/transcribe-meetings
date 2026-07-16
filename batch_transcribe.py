"""
Batch-transcribe every audio file in a folder using the same logic as the web UI.

Reads the AssemblyAI key from .env (never hard-coded), transcribes each audio
file one by one, and writes a Markdown transcript alongside the source file
(same base name, .md extension).

Usage:
    python batch_transcribe.py /path/to/folder
    python batch_transcribe.py /path/to/folder --lang en --model best
"""

import argparse
import os
import sys

from dotenv import load_dotenv

from transcriber import transcribe_audio, format_as_markdown

load_dotenv()

AUDIO_EXTENSIONS = {".m4a", ".mp3", ".wav", ".aac", ".flac", ".ogg", ".mp4", ".mov"}


def find_audio_files(folder: str) -> list[str]:
    """Return sorted absolute paths of audio files directly inside folder."""
    files = []
    for name in os.listdir(folder):
        path = os.path.join(folder, name)
        if not os.path.isfile(path):
            continue
        if os.path.splitext(name)[1].lower() in AUDIO_EXTENSIONS:
            files.append(path)
    return sorted(files)


def main() -> int:
    parser = argparse.ArgumentParser(description="Batch transcribe audio files.")
    parser.add_argument("folder", help="Folder containing the audio files.")
    parser.add_argument("--lang", default="en", help="Language code (default: en).")
    parser.add_argument("--model", default="best", help="Speech model (default: best).")
    parser.add_argument(
        "--speakers", type=int, default=0,
        help="Expected number of speakers (0 = auto, default).",
    )
    parser.add_argument(
        "--no-diarization", action="store_true",
        help="Disable speaker diarization.",
    )
    parser.add_argument(
        "--overwrite", action="store_true",
        help="Re-transcribe even if a .md output already exists.",
    )
    args = parser.parse_args()

    folder = os.path.expanduser(args.folder)
    if not os.path.isdir(folder):
        print(f"Error: not a directory: {folder}", file=sys.stderr)
        return 1

    if not os.getenv("ASSEMBLYAI_API_KEY"):
        print("Error: ASSEMBLYAI_API_KEY not found (check .env).", file=sys.stderr)
        return 1

    audio_files = find_audio_files(folder)
    if not audio_files:
        print(f"No audio files found in {folder}", file=sys.stderr)
        return 1

    speakers_expected = args.speakers if args.speakers > 0 else None
    diarization = not args.no_diarization

    total = len(audio_files)
    failures = []
    print(f"Found {total} audio file(s) in {folder}\n")

    for i, path in enumerate(audio_files, 1):
        filename = os.path.basename(path)
        base = os.path.splitext(filename)[0]
        out_path = os.path.join(folder, base + ".md")

        print(f"[{i}/{total}] {filename}")

        if os.path.exists(out_path) and not args.overwrite:
            print("  -> skipped (output exists; use --overwrite to redo)\n")
            continue

        result = transcribe_audio(
            file_path=path,
            language_code=args.lang,
            speakers_expected=speakers_expected,
            speaker_labels=diarization,
            speech_model=args.model,
        )

        if "error" in result:
            print(f"  -> FAILED: {result['error']}\n")
            failures.append((filename, result["error"]))
            continue

        markdown = format_as_markdown(result, filename=filename)
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(markdown)

        print(
            f"  -> saved {base}.md "
            f"({result['speaker_count']} speaker(s), "
            f"{result['duration_formatted']}, {result['language']})\n"
        )

    done = total - len(failures)
    print(f"Done. {done}/{total} succeeded.")
    if failures:
        print("Failures:")
        for name, err in failures:
            print(f"  - {name}: {err}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
