import os
import assemblyai as aai
from datetime import datetime


def _format_timestamp(ms: int) -> str:
    """Convert milliseconds to a human-readable timestamp (H:MM:SS or M:SS)."""
    total_seconds = ms // 1000
    hours = total_seconds // 3600
    minutes = (total_seconds % 3600) // 60
    seconds = total_seconds % 60
    if hours > 0:
        return f"{hours}:{minutes:02d}:{seconds:02d}"
    return f"{minutes}:{seconds:02d}"


def _format_duration(ms: int) -> str:
    """Convert milliseconds to a human-readable duration string."""
    total_seconds = ms // 1000
    hours = total_seconds // 3600
    minutes = (total_seconds % 3600) // 60
    seconds = total_seconds % 60
    parts = []
    if hours > 0:
        parts.append(f"{hours}h")
    if minutes > 0:
        parts.append(f"{minutes}m")
    if seconds > 0 or not parts:
        parts.append(f"{seconds}s")
    return " ".join(parts)


def transcribe_audio(
    file_path: str,
    language_code: str | None = None,
    speakers_expected: int | None = None,
    speaker_labels: bool = True,
    speech_model: str = "best",
) -> dict:
    """
    Transcribe an audio file using AssemblyAI with optional speaker diarization.

    Args:
        file_path: Path to the audio file.
        language_code: ISO language code (e.g. 'en', 'es'). None for auto-detect.
        speakers_expected: Expected number of speakers. None for auto-detect.
        speaker_labels: Whether to enable speaker diarization.
        speech_model: AssemblyAI speech model — "best" or "nano".

    Returns:
        Dictionary with transcript data including utterances, full text,
        duration, speaker count, and any error information.
    """
    api_key = os.getenv("ASSEMBLYAI_API_KEY")
    if not api_key:
        return {"error": "ASSEMBLYAI_API_KEY not found in environment variables."}

    aai.settings.api_key = api_key

    # Map friendly name to AssemblyAI speech_models list values.
    # "best" uses universal-3-pro with universal-2 as a fallback so that
    # languages not supported by universal-3-pro (e.g. Turkish) are handled.
    model_map = {
        "best": ["universal-3-pro", "universal-2"],
        "nano": ["universal-2"],
    }
    selected_models = model_map.get(speech_model, ["universal-3-pro"])

    # Build config kwargs — the SDK requires all options at construction time
    config_kwargs = {
        "speaker_labels": speaker_labels,
        "speech_models": selected_models,
    }

    if language_code and language_code != "auto":
        config_kwargs["language_code"] = language_code
    else:
        config_kwargs["language_detection"] = True

    if speakers_expected and speakers_expected > 0:
        config_kwargs["speakers_expected"] = speakers_expected

    config = aai.TranscriptionConfig(**config_kwargs)

    try:
        transcriber = aai.Transcriber()
        transcript = transcriber.transcribe(file_path, config=config)
    except Exception as e:
        return {"error": f"Transcription request failed: {e}"}

    if transcript.status == aai.TranscriptStatus.error:
        return {"error": f"Transcription failed: {transcript.error}"}

    # Build structured result
    utterances = []
    speakers = set()

    if speaker_labels and transcript.utterances:
        for utterance in transcript.utterances:
            speaker = utterance.speaker
            speakers.add(speaker)
            utterances.append({
                "speaker": f"Speaker {speaker}",
                "text": utterance.text,
                "start": utterance.start,
                "end": utterance.end,
                "start_formatted": _format_timestamp(utterance.start),
                "end_formatted": _format_timestamp(utterance.end),
            })
    else:
        # No diarization — return full text as a single block
        utterances.append({
            "speaker": "Speaker",
            "text": transcript.text,
            "start": 0,
            "end": transcript.audio_duration * 1000 if transcript.audio_duration else 0,
            "start_formatted": "0:00",
            "end_formatted": _format_timestamp(
                int(transcript.audio_duration * 1000) if transcript.audio_duration else 0
            ),
        })

    duration_ms = int(transcript.audio_duration * 1000) if transcript.audio_duration else 0

    return {
        "utterances": utterances,
        "full_text": transcript.text,
        "duration_ms": duration_ms,
        "duration_formatted": _format_duration(duration_ms),
        "speaker_count": len(speakers) if speakers else 1,
        "language": transcript.language_code or language_code or "auto",
    }


def format_as_markdown(
    transcript_data: dict,
    filename: str = "audio",
) -> str:
    """
    Format transcript data as a Markdown string.

    Args:
        transcript_data: The dictionary returned by transcribe_audio().
        filename: Original filename for the header.

    Returns:
        A formatted Markdown string.
    """
    if "error" in transcript_data:
        return f"# Transcription Error\n\n{transcript_data['error']}"

    lines = []
    lines.append(f"# Transcription — {filename}")
    lines.append("")
    lines.append(f"**Date:** {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    lines.append(f"**Duration:** {transcript_data['duration_formatted']}")
    lines.append(f"**Speakers detected:** {transcript_data['speaker_count']}")
    lines.append(f"**Language:** {transcript_data.get('language', 'auto')}")
    lines.append("")
    lines.append("---")
    lines.append("")

    for utt in transcript_data["utterances"]:
        lines.append(
            f"**{utt['speaker']}** ({utt['start_formatted']} – {utt['end_formatted']})"
        )
        lines.append(f"{utt['text']}")
        lines.append("")

    return "\n".join(lines)
