import os
import tempfile

from dotenv import load_dotenv
from flask import Flask, render_template, request, jsonify

from transcriber import transcribe_audio, format_as_markdown

load_dotenv()

app = Flask(__name__)

# Remove default upload size limit so large voice memos are accepted
app.config["MAX_CONTENT_LENGTH"] = None


@app.route("/")
def index():
    """Serve the web UI."""
    return render_template("index.html")


@app.route("/api/transcribe", methods=["POST"])
def api_transcribe():
    """
    Upload an audio file and transcribe it.

    Form fields:
        file          – the audio file (m4a, wav, mp3, etc.)
        language      – ISO language code or "auto"
        speakers      – expected number of speakers (0 = auto)
        diarization   – "true" / "false"
    """
    if "file" not in request.files:
        return jsonify({"error": "No file uploaded."}), 400

    audio_file = request.files["file"]
    if audio_file.filename == "":
        return jsonify({"error": "Empty filename."}), 400

    # Read parameters
    language = request.form.get("language", "auto")
    speakers = request.form.get("speakers", "0")
    diarization = request.form.get("diarization", "true").lower() == "true"
    speech_model = request.form.get("speech_model", "best")

    try:
        speakers_expected = int(speakers) if int(speakers) > 0 else None
    except (ValueError, TypeError):
        speakers_expected = None

    # Save uploaded file to a temp location
    suffix = os.path.splitext(audio_file.filename)[1] or ".m4a"
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
    try:
        audio_file.save(tmp.name)
        tmp.close()

        # Transcribe
        result = transcribe_audio(
            file_path=tmp.name,
            language_code=language if language != "auto" else None,
            speakers_expected=speakers_expected,
            speaker_labels=diarization,
            speech_model=speech_model,
        )
    finally:
        # Clean up temp file
        if os.path.exists(tmp.name):
            os.unlink(tmp.name)

    if "error" in result:
        return jsonify(result), 500

    # Attach markdown for convenience
    result["markdown"] = format_as_markdown(result, filename=audio_file.filename)

    return jsonify(result)


@app.route("/api/save", methods=["POST"])
def api_save():
    """
    Save a transcript as a Markdown file.

    JSON body:
        markdown  – the markdown content to save
        path      – absolute file path to write to (e.g. /Users/me/transcript.md)
    """
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "Invalid JSON body."}), 400

    markdown = data.get("markdown", "")
    save_path = data.get("path", "")

    if not markdown:
        return jsonify({"error": "No markdown content provided."}), 400
    if not save_path:
        return jsonify({"error": "No save path provided."}), 400

    # Expand ~ in path
    save_path = os.path.expanduser(save_path)

    # Ensure parent directory exists
    parent = os.path.dirname(save_path)
    if parent and not os.path.isdir(parent):
        try:
            os.makedirs(parent, exist_ok=True)
        except OSError as e:
            return jsonify({"error": f"Cannot create directory: {e}"}), 400

    try:
        with open(save_path, "w", encoding="utf-8") as f:
            f.write(markdown)
    except OSError as e:
        return jsonify({"error": f"Failed to write file: {e}"}), 500

    return jsonify({"success": True, "path": save_path})


if __name__ == "__main__":
    # HOST/PORT are set by meta/run_project.sh (defaults to localhost-only).
    # Debug is OFF by default: the Werkzeug debugger is an RCE risk on any
    # network-reachable interface. Set FLASK_DEBUG=1 for local dev only.
    host = os.environ.get("HOST", "127.0.0.1")
    port = int(os.environ.get("PORT", "5002"))
    debug = os.environ.get("FLASK_DEBUG", "0") == "1"
    app.run(host=host, port=port, debug=debug)
