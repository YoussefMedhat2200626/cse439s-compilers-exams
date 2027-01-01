# Interactive University Exam Portal — AI Replication Blueprint

This repository (`CSE439s — Design of Compilers`) is a **self-contained, GitHub-Pages-ready interactive study portal** built from official lecture slides, past final exams, audited student solutions, and 1080p animated explainer videos.

> **For AI Agents:** Follow this README and inspect [`scripts/`](scripts/) to recreate this exact system for **any other university course** (written or MCQ).

---

## Live Portal Features

1. **Interactive Final Exams (`finals/*.html`)**
   - **Split-screen layout:** Original exam page image on the left; interactive step-by-step solutions on the right.
   - **Hover-to-Jump (`⚡ Jump to Answer`):** Hovering any question band on the exam page image (`imgBand: [y1%, y2%]`) jumps straight to that question's solution and reveals all steps.
   - **Slide-Only Grounding + Inline Slide Partition:** Every answer cites official lecture slides and renders the referenced slides back-to-back inside the right pane (open by default). Out-of-scope questions are clearly tagged and skippable.
   - **Rich Visual Renderers (Zero ASCII Art):**
     - Bordered/borderless ASCII tables automatically render as styled HTML `<table>`s with color-coded shifts, reduces, accepts, and **`★` amber trick-cell highlighting** (e.g., `★ D → ε`).
     - Live interactive SVG NFA/DFA automata, LR(0) item-set box DFAs, railroad syntax diagrams, and parse/AST trees.
   - **Exam Simulator UX:** Persistent 2-hour countdown timer (survives page reload and counts overtime in red), self-grading (`✓ Got it` / `✗ Review again`), light/dark theme toggle, and collapsible handwritten-solution cards (`Show ▾` hidden by default).
   - **Embedded Chapter-Seeking Videos:** Matching questions include a collapsible `🎬 Watch Video ▾` player that auto-seeks to that exam/topic's exact timestamp (`video.start`).

2. **Audited Student Solutions Portal (`student_solutions.html` + `student_solutions/*.html`)**
   - Separate portal auditing every page of previous student solution PDFs against the official slides.
   - **On-Paper Red-Ink Fixes:** `scripts/build_student_solutions.py` stamps slide-verified red/green correction banners directly on top of pages with mistakes (without covering handwriting) and stamps green `✓ VERIFIED CORRECT` badges on clean pages.

3. **1080p Animated Explainer Videos (`videos/*.mp4` + `*.vtt`)**
   - Dark-mode (`#07111f` / `#0f172a`) live progressive HTML/SVG animations recorded via Headless Chromium CDP (`1920×1080`, `30 fps`, H.264 `yuv420p`) + studio English TTS (`Qwen3-TTS-12Hz-1.7B-CustomVoice`, speaker `aiden`, `48 kHz` AAC, zero background music) + embedded `mov_text` soft subtitles + `.vtt`/`.srt`.

---

## Repository Structure

```text
.
├── index.html                  # Main portal: video shelf + all exams (newest -> oldest) + student solutions link
├── student_solutions.html      # Separate index for audited student solution PDFs
├── finals/                     # Self-contained exam HTMLs (base64 exam pages + slides + solutions)
├── student_solutions/          # Self-contained audited student solution HTMLs (on-paper annotated scans)
├── videos/                     # 1080p animated MP4 explainers + WebVTT subtitles
├── scripts/                    # Reusable Python builders & 1080p video pipeline templates
│   ├── build_comp_exams.py
│   ├── build_student_solutions.py
│   ├── gen_video_tts_template.py
│   └── record_video_cdp_template.py
├── requirements.txt            # Python dependencies (core + optional large GPU/TTS stack)
└── .nojekyll                   # Required for GitHub Pages static hosting
```

---

## Requirements & Setup

### 1. System Tools (Linux / Ubuntu)
```bash
sudo apt-get update && sudo apt-get install -y poppler-utils ffmpeg
# Headless Chromium (for 1080p video recording):
# Either /snap/bin/chromium or google-chrome / chromium-browser
```

### 2. Core Python Dependencies (Portal Builder + On-Paper Annotator)
```bash
pip install -r requirements.txt
```

### 3. Large / GPU Dependencies (Optional — Only for 1080p Animated Videos)
Large ML models and CUDA wheels are **not** stored in this git repository. Install them into a dedicated virtualenv (e.g. `tts_venv`) when generating studio voiceovers:

```bash
# PyTorch with CUDA (large ~2.5 GB download — match your CUDA version):
pip install torch torchaudio --index-url https://download.pytorch.org/whl/cu124

# Studio TTS model (~3.5 GB HuggingFace download on first run):
pip install qwen-tts soundfile numpy websockets
```
- **Model ID:** `Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice` (`speaker="aiden"`, `dtype=torch.bfloat16`, `device_map="cuda:0"`)
- **Env vars to keep HuggingFace cache on a large data drive:**
  ```bash
  export HF_HOME=/path/to/large_disk/hf_cache
  export XDG_CACHE_HOME=/path/to/large_disk/xdg_cache
  ```
- **Lightweight CPU fallback:** `kokoro-onnx` or `edge-tts` if no NVIDIA GPU is available.
- **Snap Chromium note:** `/snap/bin/chromium` cannot read hidden paths like `~/.gemini/`. Always serve video HTML scenes over `127.0.0.1` via Python `ThreadingHTTPServer` and keep Chromium temp profiles in a non-hidden folder (e.g. `/home/$USER/video_work`).

---

## Step-by-Step Blueprint for Another AI

To build this exact portal for a **new course**, execute these 5 phases:

1. **Ingest Course Materials**
   - Render each exam PDF to JPEG pages (`pdftoppm -jpeg -r 150`) and extract exact question heading `y%` coordinates via `pdftotext -bbox` to populate `imgBand: [y1, y2]` (always cap `Q(k)`'s band cleanly above `Question k+1:`).
   - Render official lecture slide PDFs to JPEG pages for inline slide citations.

2. **Author Slide-Grounded Exam JSONs (`comp_exam_data/*.json`)**
   - Order exams **newest → oldest** (`order: 1..N`).
   - Ground every answer strictly in the official lecture slides (`inSlides: true/false`, `slideRef: "Ch X (Part Y) — Slides A–B"`).
   - Use `★` prefix inside table cells to highlight tricky exam rules in amber/gold.
   - Attach optional `handwrittenNotes` (collapsed by default) and `video` chapter metadata (`{ src, vtt, title, start }`).

3. **Build Interactive Exam HTMLs**
   - Adapt `scripts/build_comp_exams.py` (`DATA_DIR`, `BASE_OUT`, `SLIDE_DIRS`, `match_question_video`, course title) and run:
     ```bash
     python3 scripts/build_comp_exams.py
     ```

4. **Audit & Annotate Previous Student Solutions (Optional)**
   - Visually inspect each student solution PDF page against the official slides and record `{ page, status, items: [{ q, ok, mistake, correction }] }` JSONs.
   - Run `scripts/build_student_solutions.py` to stamp red/green on-paper correction banners (or green `✓ VERIFIED CORRECT` badges) and generate `student_solutions.html` + `student_solutions/*.html`.

5. **Generate 1080p Animated Explainer Videos (Optional)**
   - Author dark-mode `1920×1080` HTML/SVG scenes (chapter pill at `top: 20px; right: 24px`, caption bar at `bottom: 16px; left: 24px`, zero overlap, zero background music).
   - Synthesize scene WAVs with `scripts/gen_video_tts_template.py`.
   - Record synced 30fps segments + mux `mov_text` soft subtitles + `.srt`/`.vtt` with `scripts/record_video_cdp_template.py`.
   - **Mandatory verification:** Run `ffprobe` and visually inspect 1 extracted PNG frame per scene before publishing.

6. **Publish to GitHub Pages**
   - Ensure `.nojekyll` exists at repo root, keep individual files `< 100 MB` (GitHub limit), push to `main`, and enable GitHub Pages (`Deploy from a branch` → `main` / `/ (root)`).

---

## Copy-Paste Prompt for Another AI

```text
Clone or inspect https://github.com/YoussefMedhat2200626/cse439s-compilers-exams (especially README.md and scripts/) and build the exact same interactive exam portal for my new course located at: <PATH_TO_COURSE_FOLDER>.

Requirements:
1. Order all final exams newest -> oldest, keeping original exam page images on the left and step-by-step slide-grounded solutions on the right (cite exact slide numbers and show referenced slides inline; mark out-of-scope questions).
2. Add hover-to-jump imgBand zones on exam pages (capping each band cleanly before the next Question heading), real HTML tables (with ★ amber highlight for trick cells), interactive SVG diagrams where applicable, persistent 2-hour countdown + overtime timer, and hidden-by-default handwritten solution cards.
3. If student solution PDFs exist, audit every page against the official slides and build a separate student_solutions.html portal (linked below the main exam grid) with on-paper red-ink correction banners.
4. Keep the repo GitHub-Pages-ready (.nojekyll, all files < 100 MB) and push to a new GitHub repo.
```
