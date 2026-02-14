# Voice Memo Transcriber

![Screenshot of the Voice Memo Transcriber app interface](image.png)


A simple web tool to transcribe voice memos with automatic speaker identification. Upload an audio file, and get a speaker-attributed transcript you can view in the browser or save as Markdown.

Powered by [AssemblyAI](https://www.assemblyai.com/) for transcription and speaker diarization.

## Setup

1. **Clone and install dependencies**

   ```bash
   uv sync
   ```

2. **Add your API key** — copy the example and fill it in:

   ```bash
   cp .env.example .env
   ```

   Then edit `.env`:

   ```
   ASSEMBLYAI_API_KEY=your_key_here
   ```

3. **Run the app:**

   ```bash
   uv run python app.py
   ```

4. Open **http://localhost:5000** in your browser.
