// ──────────────────────────── DOM refs ────────────────────────────
const dropzone = document.getElementById("dropzone");
const fileInput = document.getElementById("fileInput");
const fileInfo = document.getElementById("fileInfo");
const fileName = document.getElementById("fileName");
const removeFile = document.getElementById("removeFile");
const transcribeBtn = document.getElementById("transcribeBtn");
const loadingSection = document.getElementById("loading");
const errorBanner = document.getElementById("errorBanner");
const errorText = document.getElementById("errorText");
const dismissError = document.getElementById("dismissError");
const resultsSection = document.getElementById("results");
const transcriptDiv = document.getElementById("transcript");
const metaDuration = document.getElementById("metaDuration");
const metaSpeakers = document.getElementById("metaSpeakers");
const metaLanguage = document.getElementById("metaLanguage");
const savePath = document.getElementById("savePath");
const saveBtn = document.getElementById("saveBtn");
const saveStatus = document.getElementById("saveStatus");

const langSelect = document.getElementById("language");
const speakersSelect = document.getElementById("speakers");
const diarizationSelect = document.getElementById("diarization");
const speechModelSelect = document.getElementById("speechModel");

let selectedFile = null;
let currentMarkdown = "";

// Speaker colour map
const SPEAKER_COLOURS = ["A", "B", "C", "D", "E", "F"];

function speakerClass(speaker) {
    // Extract letter from "Speaker A", "Speaker B" etc.
    const letter = speaker.replace("Speaker ", "").trim();
    return SPEAKER_COLOURS.includes(letter) ? `speaker-${letter}` : "speaker-default";
}

// ──────────────────────────── File handling ────────────────────────────
dropzone.addEventListener("click", () => fileInput.click());

dropzone.addEventListener("dragover", (e) => {
    e.preventDefault();
    dropzone.classList.add("dragover");
});

dropzone.addEventListener("dragleave", () => {
    dropzone.classList.remove("dragover");
});

dropzone.addEventListener("drop", (e) => {
    e.preventDefault();
    dropzone.classList.remove("dragover");
    if (e.dataTransfer.files.length > 0) {
        setFile(e.dataTransfer.files[0]);
    }
});

fileInput.addEventListener("change", () => {
    if (fileInput.files.length > 0) {
        setFile(fileInput.files[0]);
    }
});

removeFile.addEventListener("click", () => {
    clearFile();
});

function setFile(file) {
    selectedFile = file;
    fileName.textContent = file.name;
    fileInfo.classList.remove("hidden");
    dropzone.classList.add("hidden");
    transcribeBtn.disabled = false;
}

function clearFile() {
    selectedFile = null;
    fileInput.value = "";
    fileInfo.classList.add("hidden");
    dropzone.classList.remove("hidden");
    transcribeBtn.disabled = true;
}

// ──────────────────────────── Transcribe ────────────────────────────
transcribeBtn.addEventListener("click", async () => {
    if (!selectedFile) return;

    // Hide previous results / errors
    resultsSection.classList.add("hidden");
    hideError();
    loadingSection.classList.remove("hidden");
    transcribeBtn.disabled = true;

    const formData = new FormData();
    formData.append("file", selectedFile);
    formData.append("language", langSelect.value);
    formData.append("speakers", speakersSelect.value);
    formData.append("diarization", diarizationSelect.value);
    formData.append("speech_model", speechModelSelect.value);

    try {
        const res = await fetch("/api/transcribe", {
            method: "POST",
            body: formData,
        });

        const data = await res.json();

        if (!res.ok || data.error) {
            showError(data.error || "An unknown error occurred.");
            return;
        }

        renderResults(data);
    } catch (err) {
        showError(`Network error: ${err.message}`);
    } finally {
        loadingSection.classList.add("hidden");
        transcribeBtn.disabled = false;
    }
});

// ──────────────────────────── Render results ────────────────────────────
function renderResults(data) {
    // Meta
    metaDuration.textContent = data.duration_formatted || "—";
    metaSpeakers.textContent = `${data.speaker_count} speaker${data.speaker_count !== 1 ? "s" : ""}`;
    metaLanguage.textContent = data.language || "—";

    // Utterances
    transcriptDiv.innerHTML = "";
    (data.utterances || []).forEach((u) => {
        const el = document.createElement("div");
        el.className = "utterance";
        el.innerHTML = `
            <div class="utterance-header">
                <span class="speaker-badge ${speakerClass(u.speaker)}">${u.speaker}</span>
                <span class="utterance-time">${u.start_formatted} – ${u.end_formatted}</span>
            </div>
            <p class="utterance-text">${escapeHtml(u.text)}</p>
        `;
        transcriptDiv.appendChild(el);
    });

    currentMarkdown = data.markdown || "";
    resultsSection.classList.remove("hidden");

    // Reset save status
    saveStatus.classList.add("hidden");
    saveStatus.classList.remove("success", "error");
}

function escapeHtml(text) {
    const div = document.createElement("div");
    div.textContent = text;
    return div.innerHTML;
}

// ──────────────────────────── Save ────────────────────────────
saveBtn.addEventListener("click", async () => {
    const path = savePath.value.trim();
    if (!path) {
        showSaveStatus("Please enter a file path.", false);
        return;
    }
    if (!currentMarkdown) {
        showSaveStatus("No transcript to save.", false);
        return;
    }

    saveBtn.disabled = true;

    try {
        const res = await fetch("/api/save", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ markdown: currentMarkdown, path }),
        });

        const data = await res.json();

        if (!res.ok || data.error) {
            showSaveStatus(data.error || "Failed to save.", false);
        } else {
            showSaveStatus(`Saved to ${data.path}`, true);
        }
    } catch (err) {
        showSaveStatus(`Network error: ${err.message}`, false);
    } finally {
        saveBtn.disabled = false;
    }
});

function showSaveStatus(msg, success) {
    saveStatus.textContent = msg;
    saveStatus.classList.remove("hidden", "success", "error");
    saveStatus.classList.add(success ? "success" : "error");
}

// ──────────────────────────── Error helpers ────────────────────────────
function showError(msg) {
    errorText.textContent = msg;
    errorBanner.classList.remove("hidden");
}

function hideError() {
    errorBanner.classList.add("hidden");
}

dismissError.addEventListener("click", hideError);
