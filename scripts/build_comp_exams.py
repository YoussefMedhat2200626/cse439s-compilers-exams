#!/usr/bin/env python3
import json, glob, os, html, base64, copy, re, subprocess

BASE_COMP = "/media/goldest/DATA_273G/compfinals/Design of Compilers_CSE439s"
SLIDES_DIR = f"{BASE_COMP}/Lectures"
BASE_OUT = f"{BASE_COMP}/Interactive_Exams"
DATA_DIR = "/home/goldest/.gemini/antigravity/brain/0672d645-24f1-4637-847d-eb076187428e/scratch/comp_exam_data"
SLIDE_CACHE = "/home/goldest/.gemini/antigravity/brain/0672d645-24f1-4637-847d-eb076187428e/scratch/comp_rendered_slides"

SLIDE_PDF_MAP = {
    (1, 0): f"{SLIDES_DIR}/Compilers-Ch1.pdf",
    (1, 1): f"{SLIDES_DIR}/Compilers-Ch1.pdf",
    (2, 1): f"{SLIDES_DIR}/Compilers-Ch2-part1.pdf",
    (2, 2): f"{SLIDES_DIR}/Compilers-Ch2-part2.pdf",
    (3, 1): f"{SLIDES_DIR}/Compilers-Ch3 - part1.pdf",
    (3, 2): f"{SLIDES_DIR}/Compilers-Ch3 - part2.pdf",
    (4, 1): f"{SLIDES_DIR}/Compilers-Ch4 - part1.pdf",
    (4, 2): f"{SLIDES_DIR}/Compilers-Ch4 -part2.pdf",
    (5, 1): f"{SLIDES_DIR}/Compilers-Ch5-part1.pdf",
    (5, 2): f"{SLIDES_DIR}/Compilers-ch5-part2.pdf",
}

def parse_slide_refs(ref_str, max_per_range=6):
    """Return list of (ch, part, slide, label) for EVERY slide mentioned in a string."""
    results = []
    seen = set()
    pattern = re.compile(
        r"Ch(?:apter)?\s*(\d+)(?:\s*,?\s*\(?Part\s*(\d+)\)?)?[\s,–—-]*Slides?\s*([\d,\s–-]+)",
        re.I
    )
    for m in pattern.finditer(str(ref_str or "")):
        ch = int(m.group(1))
        part = int(m.group(2)) if m.group(2) else (0 if ch == 1 else 1)
        if (ch, part) not in SLIDE_PDF_MAP:
            continue
        nums_part = m.group(3)
        for tok in re.split(r"\s*,\s*", nums_part.strip()):
            rm = re.match(r"^(\d+)(?:\s*[-–]\s*(\d+))?$", tok.strip())
            if not rm:
                continue
            s1 = int(rm.group(1))
            s2 = int(rm.group(2)) if rm.group(2) else s1
            for sl in range(s1, min(s2, s1 + max_per_range - 1) + 1):
                key = (ch, part, sl)
                if key not in seen:
                    seen.add(key)
                    lbl = f"Ch {ch}" + (f" P{part}" if part else "") + f" · Slide {sl}"
                    results.append((ch, part, sl, lbl))
    return results

def get_slide_b64(ch, part, sl):
    os.makedirs(SLIDE_CACHE, exist_ok=True)
    prefix = os.path.join(SLIDE_CACHE, f"c{ch}_p{part}_s{sl:02d}")
    jpg = prefix + ".jpg"
    if not os.path.exists(jpg):
        pdf = SLIDE_PDF_MAP[(ch, part)]
        subprocess.run(
            ["pdftoppm", "-jpeg", "-jpegopt", "quality=78", "-r", "115", "-f", str(sl), "-l", str(sl), "-singlefile", pdf, prefix],
            check=False, stderr=subprocess.DEVNULL
        )
    if not os.path.exists(jpg):
        return None
    with open(jpg, "rb") as f:
        return "data:image/jpeg;base64," + base64.b64encode(f.read()).decode("ascii")

EXAM_HTML_TEMPLATE = r'''<!DOCTYPE html>
<html lang="en" data-theme="dark">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>__TITLE__ — CSE439s Interactive Exam</title>
  <style>
    :root {
      --bg: #0f172a; --surface: #1e293b; --surface-2: #273549;
      --border: #334155; --text: #f1f5f9; --muted: #94a3b8;
      --accent: #38bdf8; --accent-soft: rgba(56,189,248,0.14);
      --green: #22c55e; --green-soft: rgba(34,197,94,0.15);
      --red: #ef4444; --red-soft: rgba(239,68,68,0.15);
      --amber: #f59e0b; --amber-soft: rgba(245,158,11,0.16);
      --purple: #a855f7; --purple-soft: rgba(168,85,247,0.16);
      --code-bg: #0b1120;
      --shadow: 0 4px 20px rgba(0,0,0,0.35);
    }
    [data-theme="light"] {
      --bg: #f1f5f9; --surface: #ffffff; --surface-2: #f8fafc;
      --border: #cbd5e1; --text: #0f172a; --muted: #475569;
      --accent: #0284c7; --accent-soft: rgba(2,132,199,0.10);
      --green: #16a34a; --green-soft: rgba(22,163,74,0.12);
      --red: #dc2626; --red-soft: rgba(220,38,38,0.12);
      --amber: #d97706; --amber-soft: rgba(217,119,6,0.12);
      --purple: #7e22ce; --purple-soft: rgba(126,34,206,0.10);
      --code-bg: #f1f5f9;
      --shadow: 0 4px 16px rgba(15,23,42,0.08);
    }
    * { box-sizing: border-box; }
    html, body {
      margin: 0; padding: 0; height: 100%;
      background: var(--bg); color: var(--text);
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Inter, sans-serif;
      font-size: 14px; line-height: 1.55;
    }
    body { display: flex; flex-direction: column; overflow: hidden; }
    header {
      display: flex; align-items: center; justify-content: space-between;
      gap: 10px; flex-wrap: wrap; padding: 10px 16px;
      background: var(--surface); border-bottom: 1px solid var(--border); flex-shrink: 0;
    }
    .brand { display: flex; align-items: center; gap: 10px; min-width: 0; }
    .back-link {
      color: var(--accent); text-decoration: none; font-weight: 700;
      padding: 5px 10px; border-radius: 8px; background: var(--accent-soft); white-space: nowrap;
    }
    .badge-cat {
      font-size: 11px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em;
      padding: 3px 8px; border-radius: 999px; background: var(--accent-soft); color: var(--accent);
    }
    h1 { margin: 0; font-size: 15.5px; font-weight: 700; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
    .controls { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
    .score-pill, .timer-pill {
      font-weight: 700; font-variant-numeric: tabular-nums;
      padding: 5px 11px; border-radius: 999px;
      background: var(--surface-2); border: 1px solid var(--border);
    }
    .score-pill .ok { color: var(--green); }
    .score-pill .bad { color: var(--red); }
    .timer-pill { color: var(--accent); cursor: pointer; user-select: none; }
    .timer-pill.warn { color: var(--amber); border-color: var(--amber); }
    .timer-pill.over { color: var(--red); border-color: var(--red); background: var(--red-soft); }
    button.btn {
      background: var(--surface-2); color: var(--text);
      border: 1px solid var(--border); border-radius: 8px;
      padding: 6px 11px; font-size: 12.5px; font-weight: 600; cursor: pointer;
    }
    button.btn:hover:not(:disabled) { border-color: var(--accent); color: var(--accent); }
    button.btn:disabled { opacity: 0.45; cursor: default; }
    button.btn.primary { background: var(--accent); color: #fff; border-color: var(--accent); }
    button.btn.primary:hover:not(:disabled) { filter: brightness(1.08); color: #fff; }
    button.btn.ok-btn { border-color: rgba(34,197,94,0.45); color: var(--green); }
    button.btn.ok-btn.active { background: var(--green); color: #fff; border-color: var(--green); }
    button.btn.bad-btn { border-color: rgba(239,68,68,0.45); color: var(--red); }
    button.btn.bad-btn.active { background: var(--red); color: #fff; border-color: var(--red); }

    .page-bar {
      display: flex; align-items: center; justify-content: space-between; gap: 10px;
      padding: 7px 16px; background: var(--surface-2); border-bottom: 1px solid var(--border);
      flex-shrink: 0; overflow-x: auto;
    }
    .page-tabs { display: flex; align-items: center; gap: 6px; }
    .page-tab {
      padding: 5px 12px; border-radius: 7px; border: 1px solid var(--border);
      background: var(--surface); color: var(--muted); font-weight: 600; font-size: 13px;
      cursor: pointer; white-space: nowrap;
    }
    .page-tab.active { background: var(--accent); color: #fff; border-color: var(--accent); }
    .page-tab .dot {
      display: inline-block; width: 7px; height: 7px; border-radius: 50%;
      margin-left: 6px; background: var(--border); vertical-align: middle;
    }
    .page-tab.done .dot { background: var(--green); }
    .page-tab.active .dot { background: #fff; }
    .zoom-controls { display: flex; align-items: center; gap: 6px; flex-shrink: 0; }
    .zoom-label { font-size: 12px; color: var(--muted); min-width: 40px; text-align: center; }

    main { flex: 1; display: grid; grid-template-columns: 48% 52%; min-height: 0; overflow: hidden; }
    @media (max-width: 960px) {
      body { overflow: auto; }
      main { grid-template-columns: 1fr; overflow: visible; }
      .left-pane, .right-pane { height: auto !important; overflow: visible !important; }
    }
    .left-pane {
      background: #0b1120; border-right: 1px solid var(--border);
      overflow: auto; padding: 16px; display: flex; flex-direction: column; align-items: center;
    }
    [data-theme="light"] .left-pane { background: #e2e8f0; }
    .exam-img-wrap { width: 100%; display: flex; justify-content: center; }
    .exam-img-stage { position: relative; display: inline-block; width: 100%; max-width: 100%; }
    .exam-img { display: block; width: 100%; height: auto; border-radius: 8px; box-shadow: var(--shadow); background: #fff; }
    .img-zones { position: absolute; inset: 0; pointer-events: none; }
    .img-q-zone {
      position: absolute; left: 2.5%; right: 2.5%; pointer-events: auto;
      cursor: pointer; border-radius: 6px; border: 1.5px solid transparent;
      background: transparent; transition: background .14s ease, border-color .14s ease;
    }
    .img-q-zone:hover {
      background: rgba(56, 189, 248, 0.11);
      border-color: rgba(56, 189, 248, 0.85);
      z-index: 6;
    }
    .img-q-pill {
      position: absolute; top: 3px; right: 6px;
      background: var(--accent); color: #0b1120;
      font-size: 11px; font-weight: 800; padding: 2px 9px; border-radius: 999px;
      opacity: 0; transform: translateY(-2px); pointer-events: none;
      transition: opacity .14s ease, transform .14s ease;
      box-shadow: 0 3px 10px rgba(0,0,0,0.3); white-space: nowrap;
    }
    .img-q-zone:hover .img-q-pill { opacity: 1; transform: translateY(0); }

    .right-pane { overflow-y: auto; padding: 16px 18px 40px; display: flex; flex-direction: column; gap: 14px; }
    .empty-page { padding: 28px; text-align: center; color: var(--muted); background: var(--surface); border: 1px dashed var(--border); border-radius: 12px; }

    .hw-card {
      background: var(--surface); border: 1.5px solid var(--green);
      border-radius: 12px; padding: 13px 15px; box-shadow: var(--shadow);
    }
    .hw-head {
      display: flex; align-items: center; justify-content: space-between; gap: 8px;
      cursor: pointer; user-select: none; font-weight: 800; font-size: 13.5px; color: var(--green);
    }
    .hw-body { margin-top: 10px; display: block; }
    .hw-body.collapsed { display: none; }
    .hw-fixes {
      padding: 9px 12px; border-radius: 8px; background: var(--amber-soft);
      border: 1px solid rgba(245,158,11,0.4); color: var(--text); font-size: 12.5px;
      margin-bottom: 10px; white-space: pre-wrap;
    }
    .hw-img {
      display: block; width: 100%; height: auto; border-radius: 8px;
      border: 1px solid var(--border); background: #fff;
    }
    .q-vid-box {
      margin-top: 10px; border: 1px solid rgba(56,189,248,0.45);
      border-radius: 10px; padding: 10px 12px; background: rgba(15,23,42,0.72);
      display: none;
    }
    .q-vid-box.open { display: block; }
    .q-vid-title { font-size: 12.5px; font-weight: 800; color: var(--accent); margin-bottom: 8px; }
    .q-vid-box video { width: 100%; border-radius: 8px; background: #040914; border: 1px solid var(--border); aspect-ratio: 16/9; display: block; }
    .btn.vid-btn { border-color: rgba(56,189,248,0.55); color: var(--accent); }
    .q-card {
      position: relative;
      background: var(--surface); border: 1px solid var(--border);
      border-radius: 12px; padding: 15px 16px; box-shadow: var(--shadow);
      transition: border-color .15s ease;
    }
    .q-card:hover { border-color: var(--accent); }
    .jump-ans-btn {
      position: absolute; top: 10px; right: 12px; z-index: 5;
      background: var(--accent); color: #0b1120; border: none;
      border-radius: 999px; padding: 4px 11px; font-size: 11.5px; font-weight: 800;
      cursor: pointer; opacity: 0; pointer-events: none;
      transform: translateY(-2px); transition: opacity .15s ease, transform .15s ease;
      box-shadow: 0 4px 12px rgba(0,0,0,0.28);
    }
    .q-card:hover .jump-ans-btn, .jump-ans-btn:focus-visible {
      opacity: 1; pointer-events: auto; transform: translateY(0);
    }
    .jump-ans-btn:hover { filter: brightness(1.08); }
    @keyframes ansPulse {
      0% { box-shadow: 0 0 0 0 rgba(56,189,248,0.65); }
      100% { box-shadow: 0 0 0 12px rgba(56,189,248,0); }
    }
    .ans-flash { animation: ansPulse 0.9s ease-out; }
    .q-header { display: flex; align-items: flex-start; justify-content: space-between; gap: 10px; margin-bottom: 10px; }
    .q-num {
      font-size: 12px; font-weight: 800; padding: 2px 9px; border-radius: 6px;
      background: var(--accent-soft); color: var(--accent); flex-shrink: 0;
    }
    .q-prompt { font-weight: 600; font-size: 14.5px; color: var(--text); flex: 1; white-space: pre-wrap; }
    .skip-btn {
      display: inline-flex; align-items: center; gap: 4px;
      padding: 3px 9px; border-radius: 7px; flex-shrink: 0;
      border: 1px solid rgba(245,158,11,0.5); background: var(--amber-soft); color: var(--amber);
      font-size: 11.5px; font-weight: 700; cursor: pointer; white-space: nowrap;
    }
    .skip-btn:hover { background: var(--amber); color: #fff; }
    .skip-btn.skipped { background: var(--green-soft); color: var(--green); border-color: rgba(34,197,94,0.4); cursor: default; }

    .written-actions { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; margin-top: 8px; }
    .exp-box {
      margin-top: 12px; padding: 13px 14px; border-radius: 10px;
      border: 1px solid var(--border); background: var(--surface-2); display: none;
    }
    .exp-box.show { display: block; }
    .exp-top { display: flex; align-items: center; justify-content: space-between; gap: 8px; flex-wrap: wrap; margin-bottom: 10px; }
    .verdict { font-weight: 800; font-size: 13px; }
    .verdict.ok { color: var(--green); }
    .verdict.info { color: var(--accent); }
    .ref-badge {
      font-size: 11.5px; font-weight: 700; padding: 3px 9px; border-radius: 999px;
      display: inline-flex; align-items: center; gap: 5px;
    }
    .ref-badges { display: flex; align-items: center; gap: 5px; flex-wrap: wrap; }
    .ref-badge.in-slides { background: var(--green-soft); color: var(--green); border: 1px solid rgba(34,197,94,0.35); cursor: pointer; }
    .ref-badge.in-slides:hover { background: var(--green); color: #fff; }
    .inline-slide-btn {
      display: inline-flex; align-items: center; gap: 3px;
      margin: 0 2px; padding: 1px 7px; border-radius: 999px;
      background: var(--green-soft); color: var(--green);
      border: 1px solid rgba(34,197,94,0.4); font-size: 11px; font-weight: 700;
      cursor: pointer; vertical-align: middle; font-family: inherit;
    }
    .inline-slide-btn:hover { background: var(--green); color: #fff; }
    .ref-badge.not-in-slides { background: var(--amber-soft); color: var(--amber); border: 1px solid rgba(245,158,11,0.4); }

    /* Inline Slides Partition inside Right Pane (shown open by default, back-to-back!) */
    .slides-part {
      margin-top: 12px; border: 1px solid rgba(34,197,94,0.38); border-radius: 10px;
      background: var(--code-bg); overflow: hidden;
    }
    .slides-part-head {
      display: flex; align-items: center; justify-content: space-between; gap: 8px;
      padding: 8px 12px; background: var(--green-soft); border-bottom: 1px solid rgba(34,197,94,0.28);
      cursor: pointer; user-select: none; font-size: 12.5px; font-weight: 800; color: var(--green);
    }
    .slides-part-body {
      padding: 10px; display: flex; flex-direction: column; gap: 10px;
    }
    .slides-part-body.collapsed { display: none; }
    .slide-card {
      border: 1px solid var(--border); border-radius: 8px; overflow: hidden;
      background: var(--surface); transition: border-color .2s ease;
    }
    .slide-card-cap {
      padding: 5px 10px; font-size: 11.5px; font-weight: 800; color: var(--accent);
      background: var(--surface-2); border-bottom: 1px solid var(--border);
    }
    .slide-card img { display: block; width: 100%; height: auto; background: #fff; }

    /* Interactive Step Cards */
    .steps-wrap { display: flex; flex-direction: column; gap: 10px; }
    .step-item {
      background: var(--surface); border: 1px solid var(--border);
      border-left: 3px solid var(--accent); border-radius: 9px; padding: 10px 12px;
      animation: fadeStep 0.16s ease;
    }
    @keyframes fadeStep { from { opacity: 0; transform: translateY(-3px); } to { opacity: 1; transform: translateY(0); } }
    .step-badge {
      font-size: 11px; font-weight: 800; text-transform: uppercase; letter-spacing: 0.05em;
      color: var(--accent); margin-bottom: 5px;
    }
    .step-text { font-size: 13.5px; color: var(--text); white-space: pre-wrap; }
    .step-controls {
      display: flex; align-items: center; justify-content: space-between;
      gap: 8px; flex-wrap: wrap; margin-top: 10px; padding-top: 8px;
      border-top: 1px dashed var(--border);
    }
    .step-progress { font-size: 12px; color: var(--muted); font-weight: 600; }

    /* Real HTML Tables (replaces all ASCII tables!) */
    .tbl-wrap { width: 100%; overflow-x: auto; margin: 8px 0; border-radius: 8px; border: 1px solid var(--border); }
    table.sol-table {
      width: 100%; border-collapse: collapse; font-size: 12.5px;
      background: var(--code-bg);
    }
    table.sol-table th, table.sol-table td {
      padding: 6px 10px; border: 1px solid var(--border); text-align: left; white-space: nowrap;
    }
    table.sol-table th {
      background: var(--surface-2); color: var(--accent); font-weight: 700;
    }
    table.sol-table tbody tr:nth-child(even) { background: rgba(148,163,184,0.05); }
    table.sol-table tbody tr:hover { background: var(--accent-soft); }
    .cell-shift { color: var(--accent); font-weight: 700; }
    .cell-reduce { color: var(--amber); font-weight: 700; }
    .cell-accept { color: var(--green); font-weight: 800; }
    .cell-trick {
      background: rgba(245,158,11,0.24) !important;
      border: 2px solid #f59e0b !important;
      color: #fde68a !important;
      font-weight: 800;
      box-shadow: inset 0 0 10px rgba(245,158,11,0.25);
    }
    [data-theme="light"] .cell-trick {
      background: #fef3c7 !important;
      border: 2px solid #d97706 !important;
      color: #92400e !important;
    }
    .state-start { color: var(--accent); font-weight: 800; }
    .state-acc { color: var(--green); font-weight: 800; }

    /* Interactive SVG Automaton & Simulator */
    .auto-box {
      margin: 8px 0; background: var(--code-bg); border: 1px solid var(--border);
      border-radius: 10px; padding: 10px 12px;
    }
    .auto-head {
      display: flex; align-items: center; justify-content: space-between;
      gap: 8px; flex-wrap: wrap; margin-bottom: 8px; font-size: 12px;
    }
    .auto-title { font-weight: 800; color: var(--purple); text-transform: uppercase; letter-spacing: 0.04em; }
    .auto-svg-wrap { width: 100%; overflow-x: auto; display: flex; justify-content: center; }
    .auto-svg { max-width: 100%; height: auto; display: block; }
    .sim-bar {
      display: flex; align-items: center; gap: 6px; flex-wrap: wrap;
      margin-top: 8px; padding-top: 8px; border-top: 1px solid var(--border);
      font-size: 12px;
    }
    .sim-input {
      background: var(--surface); color: var(--text); border: 1px solid var(--border);
      border-radius: 6px; padding: 4px 8px; width: 110px; font-family: monospace; font-size: 13px;
    }
    .sim-status { font-weight: 700; margin-left: auto; }
    .sim-status.acc { color: var(--green); }
    .sim-status.rej { color: var(--red); }
    .sim-status.run { color: var(--accent); }

    .ans-summary {
      font-weight: 700; font-size: 13.5px; color: var(--text);
      padding: 9px 12px; border-radius: 8px; background: var(--code-bg);
      border-left: 3px solid var(--green); margin-top: 10px; white-space: pre-wrap;
    }
    .self-grade { display: flex; align-items: center; gap: 8px; margin-top: 10px; font-size: 12px; color: var(--muted); }
    .page-footer-nav { display: flex; justify-content: space-between; align-items: center; padding-top: 8px; border-top: 1px solid var(--border); margin-top: 6px; }
  </style>
</head>
<body>
  <header>
    <div class="brand">
      <a class="back-link" href="../index.html">← All Exams</a>
      <span class="badge-cat">CSE439s Final</span>
      <h1>__TITLE__</h1>
    </div>
    <div class="controls">
      <span class="timer-pill" id="timer-pill" title="Click to pause / resume 2-hour timer (persists across refresh)">02:00:00</span>
      <span class="score-pill" id="score-pill">Solved: <span class="ok">0</span> / 0</span>
      <button class="btn" id="btn-skip-oos" type="button" style="display:none;">Skip Out-of-Scope →</button>
      <button class="btn" id="btn-reveal-page" type="button">Reveal All on Page</button>
      <button class="btn" id="btn-reset" type="button">Reset</button>
      <button class="btn" id="btn-theme" type="button">Light / Dark</button>
    </div>
  </header>

  <div class="page-bar">
    <div class="page-tabs" id="page-tabs"></div>
    <div class="zoom-controls">
      <button class="btn" id="zoom-out" type="button">−</button>
      <span class="zoom-label" id="zoom-label">Fit</span>
      <button class="btn" id="zoom-in" type="button">+</button>
      <button class="btn" id="zoom-fit" type="button">Fit</button>
    </div>
  </div>

  <main>
    <section class="left-pane" id="left-pane">
      <div class="exam-img-wrap">
        <div class="exam-img-stage" id="exam-img-stage">
          <img id="exam-img" class="exam-img" src="" alt="Exam page as-is" />
          <div class="img-zones" id="img-zones"></div>
        </div>
      </div>
    </section>
    <section class="right-pane" id="right-pane"></section>
  </main>

  <div class="slide-modal" id="slide-modal">
    <div class="slide-modal-box">
      <div class="slide-modal-head">
        <span class="slide-modal-title" id="sm-title">Lecture Slide Reference</span>
        <button type="button" class="btn" id="sm-close">✕ Close</button>
      </div>
      <div class="slide-modal-body" id="sm-body"></div>
    </div>
  </div>

  <script>
    const EXAM = __EXAM_JSON__;
    const SLIDE_IMAGES = __SLIDES_JSON__;
    const STORAGE_KEY = "cse439s_compilers_v2_" + EXAM.slug;
    let state = { pageIdx: 0, stepCounts: {}, grades: {}, skipped: {}, remainingSec: 7200, timerPaused: false };
    let zoomPct = null;
    try {
      const saved = JSON.parse(localStorage.getItem(STORAGE_KEY) || "null");
      if (saved && typeof saved === "object") {
        state.stepCounts = saved.stepCounts || {};
        state.grades = saved.grades || {};
        state.skipped = saved.skipped || {};
        if (typeof saved.remainingSec === "number") state.remainingSec = saved.remainingSec;
        if (typeof saved.timerPaused === "boolean") state.timerPaused = saved.timerPaused;
      }
    } catch (_) {}
    function saveState() {
      try {
        localStorage.setItem(STORAGE_KEY, JSON.stringify({
          stepCounts: state.stepCounts,
          grades: state.grades,
          skipped: state.skipped,
          remainingSec: state.remainingSec,
          timerPaused: state.timerPaused
        }));
      } catch (_) {}
    }

    const leftPane = document.getElementById("left-pane");
    const rightPane = document.getElementById("right-pane");
    const examImgStage = document.getElementById("exam-img-stage");
    const examImg = document.getElementById("exam-img");
    const imgZones = document.getElementById("img-zones");
    const pageTabs = document.getElementById("page-tabs");
    const scorePill = document.getElementById("score-pill");
    const timerPill = document.getElementById("timer-pill");
    const zoomLabel = document.getElementById("zoom-label");

    function fmtHMS(totalSec) {
      const abs = Math.abs(totalSec);
      const h = String(Math.floor(abs / 3600)).padStart(2, "0");
      const m = String(Math.floor((abs % 3600) / 60)).padStart(2, "0");
      const s = String(abs % 60).padStart(2, "0");
      return `${h}:${m}:${s}`;
    }
    function renderTimer() {
      timerPill.classList.remove("warn", "over");
      const pfx = state.timerPaused ? "⏸ " : "";
      if (state.remainingSec < 0) {
        timerPill.textContent = `${pfx}+${fmtHMS(state.remainingSec)}`;
        timerPill.classList.add("over");
      } else {
        timerPill.textContent = `${pfx}${fmtHMS(state.remainingSec)}`;
        if (state.remainingSec <= 600) timerPill.classList.add("warn");
      }
    }
    timerPill.onclick = () => {
      state.timerPaused = !state.timerPaused;
      saveState();
      renderTimer();
    };
    setInterval(() => {
      if (!state.timerPaused) {
        state.remainingSec--;
        saveState();
        renderTimer();
      }
    }, 1000);
    renderTimer();

    function esc(s) { return String(s || "").replace(/[&<>"]/g, c => ({ "&":"&amp;", "<":"&lt;", ">":"&gt;", '"':"&quot;" }[c])); }
    function prettyText(s) {
      let out = esc(s).replace(/->/g, "→").replace(/\bEPS\b/g, "ε");
      // Turn any inline "Ch X (Part Y), Slides A–B" mentions into clickable Show Slide buttons!
      out = out.replace(/Ch(?:apter)?\s*(\d+)(?:\s*,?\s*\(?Part\s*(\d+)\)?)?[\s,–—-]*Slides?\s*(\d+(?:\s*[-–]\s*\d+)?(?:\s*,\s*\d+(?:\s*[-–]\s*\d+)?)*)/gi, (full, chStr, pStr, numsStr) => {
        const ch = parseInt(chStr, 10);
        const part = pStr ? parseInt(pStr, 10) : (ch === 1 ? 0 : 1);
        const btns = [];
        numsStr.split(/\s*,\s*/).forEach(tok => {
          const rm = tok.trim().match(/^(\d+)(?:\s*[-–]\s*(\d+))?$/);
          if (!rm) return;
          const s1 = parseInt(rm[1], 10);
          const s2 = rm[2] ? parseInt(rm[2], 10) : s1;
          for (let sl = s1; sl <= Math.min(s2, s1 + 5); sl++) {
            const key = `c${ch}_p${part}_s${String(sl).padStart(2, "0")}`;
            if (SLIDE_IMAGES[key]) {
              const lbl = `Ch ${ch}${part ? " P" + part : ""} · Slide ${sl}`;
              btns.push(`<button type="button" class="inline-slide-btn" data-slide-key="${key}" data-slide-lbl="${esc(lbl)}">📖 S${sl}</button>`);
            }
          }
        });
        return btns.length ? `${full} ${btns.join("")}` : full;
      });
      return out;
    }

    // Parse an explanation string into interactive steps (splitting on blank lines while keeping tables & [[...]] diagrams intact!)
    function parseIntoSteps(raw) {
      const lines = String(raw || "").split("\n");
      const blocks = [];
      let cur = [];
      let inTbl = false;

      function isTableLine(ln) {
        const t = ln.trim();
        if (!t) return false;
        if (/^(\+[-+=]+\+|\|.*\|)$/.test(t)) return true;
        // Borderless table separator: ---+---+--- or ---|---|---
        if (/^[-=]{2,}(\s*[+|]\s*[-=]{2,})+$/.test(t)) return true;
        return false;
      }

      function flush() {
        const txt = cur.join("\n").trim();
        if (txt) blocks.push(txt);
        cur = [];
      }

      for (let i = 0; i < lines.length; i++) {
        const ln = lines[i];
        const nextLn = i + 1 < lines.length ? lines[i + 1] : "";
        const isBorderlessHdr = !inTbl && /\|/.test(ln) && /^[-=]{2,}(\s*[+|]\s*[-=]{2,})+$/.test(nextLn.trim());
        const isTblLine = isTableLine(ln) || isBorderlessHdr || (inTbl && /\|/.test(ln) && !/^\s*\[\[/.test(ln));
        if (isTblLine) {
          if (!inTbl && cur.length && !/:\s*$/.test(cur[cur.length - 1].trim())) {
            flush();
          }
          inTbl = true;
          cur.push(ln);
        } else {
          if (inTbl) {
            inTbl = false;
            flush();
          }
          if (ln.trim() === "") {
            flush();
          } else {
            cur.push(ln);
          }
        }
      }
      flush();
      return blocks.length ? blocks : [String(raw || "")];
    }

    // Parse an ASCII table block (bordered | a | b | OR borderless a | b with ---+--- separator) into { headers, rows }
    function parseAsciiTable(block) {
      const lines = block.split("\n").map(l => l.trim()).filter(Boolean);
      const sepRe = /^[-=+:| ]+$/;
      const pipeLines = lines.filter(l => l.includes("|") && !sepRe.test(l));
      if (pipeLines.length < 2) return null;
      const splitRow = l => {
        let s = l;
        if (s.startsWith("|")) s = s.slice(1);
        if (s.endsWith("|")) s = s.slice(0, -1);
        return s.split("|").map(c => c.trim());
      };
      const headers = splitRow(pipeLines[0]);
      if (headers.length < 2) return null;
      const rows = pipeLines.slice(1).map(splitRow).filter(r => r.length >= 2 && r.some(c => c && !/^[-=]+$/.test(c)));
      if (!rows.length) return null;
      return { headers, rows };
    }

    // Detect if a parsed table is an NFA/DFA transition table (for interactive SVG rendering!)
    function extractAutomaton(tbl) {
      if (!tbl || tbl.headers.length < 2) return null;
      const h0 = tbl.headers[0].toLowerCase();
      if (!/(state|dfa|nfa)/.test(h0)) return null;
      // Exclude SLR/LR action tables (contain s1, r(...), accept) or LR(0) item tables
      if (tbl.headers.some(h => /items|action|rule|goto/i.test(h))) return null;
      for (const r of tbl.rows) {
        for (let c = 1; c < r.length; c++) {
          if (/\b(accept|r\(|s\d+)\b/i.test(r[c])) return null;
        }
      }
      const symCols = [];
      tbl.headers.slice(1).forEach((h, i) => {
        if (!/accept/i.test(h) && h.length <= 8) symCols.push({ sym: h, idx: i + 1 });
      });
      if (!symCols.length) return null;
      const syms = symCols.map(c => c.sym);
      const states = [];
      const stateSet = new Set();
      let startState = null;
      const acceptStates = new Set();
      const transitions = []; // { from, sym, to }

      tbl.rows.forEach((r, idx) => {
        let rawName = r[0] || "";
        const isAcc = /\*/.test(rawName);
        const name = rawName.replace(/->|→|\*/g, "").trim();
        if (!name) return;
        if (!stateSet.has(name)) { stateSet.add(name); states.push(name); }
        if (/->|→/.test(rawName) || (startState === null && idx === 0)) startState = name;
        if (isAcc) acceptStates.add(name);
      });
      if (states.length < 1 || states.length > 14) return null;

      tbl.rows.forEach(r => {
        const from = (r[0] || "").replace(/->|→|\*/g, "").trim();
        if (!from) return;
        symCols.forEach(({ sym, idx }) => {
          const cell = (r[idx] || "").trim();
          if (!cell || cell === "-" || cell === "∅" || cell === "{}") return;
          const cleaned = cell.replace(/^\{|\}$/g, "").trim();
          const targets = cleaned.split(",").map(t => t.replace(/->|→|\*/g, "").trim()).filter(Boolean);
          targets.forEach(to => {
            if (stateSet.has(to)) transitions.push({ from, sym, to });
          });
        });
      });
      if (!transitions.length && states.length > 1) return null;
      return { states, syms, startState, acceptStates, transitions };
    }

    // Build an interactive SVG diagram + live string simulator for an NFA/DFA!
    function createAutomatonWidget(auto) {
      const box = document.createElement("div");
      box.className = "auto-box";
      const isNFA = auto.transitions.some((t, i) =>
        t.sym === "ε" || t.sym === "eps" ||
        auto.transitions.some((u, j) => i !== j && u.from === t.from && u.sym === t.sym && u.to !== t.to)
      );

      const acceptStates = auto.acceptStates instanceof Set ? auto.acceptStates : new Set(auto.acceptStates || []);
      auto = { ...auto, acceptStates };

      // Group transitions by (from, to) first so we can optimize state order to minimize edge crossings!
      const edgeMap = new Map();
      auto.transitions.forEach(t => {
        const k = t.from + "||" + t.to;
        if (!edgeMap.has(k)) edgeMap.set(k, { from: t.from, to: t.to, syms: [] });
        const e = edgeMap.get(k);
        if (!e.syms.includes(t.sym)) e.syms.push(t.sym);
      });

      // Build undirected unique edge list (excluding self-loops) for crossing minimization
      const undirEdges = [];
      const uSeen = new Set();
      edgeMap.forEach(e => {
        if (e.from === e.to) return;
        const k = e.from < e.to ? e.from + "||" + e.to : e.to + "||" + e.from;
        if (!uSeen.has(k)) { uSeen.add(k); undirEdges.push([e.from, e.to]); }
      });

      function countCrossings(order) {
        const idx = Object.fromEntries(order.map((s, i) => [s, i]));
        let c = 0;
        for (let i = 0; i < undirEdges.length; i++) {
          let a = idx[undirEdges[i][0]], b = idx[undirEdges[i][1]];
          if (a > b) { const t = a; a = b; b = t; }
          for (let j = i + 1; j < undirEdges.length; j++) {
            let x = idx[undirEdges[j][0]], y = idx[undirEdges[j][1]];
            if (x > y) { const t = x; x = y; y = t; }
            if ((a < x && x < b && b < y) || (x < a && a < y && y < b)) c++;
          }
        }
        // Tie-breaker: prefer shorter chord distances (adjacent edges on perimeter)
        let distSum = 0;
        const m = order.length;
        for (const [u, v] of undirEdges) {
          const d = Math.abs(idx[u] - idx[v]);
          distSum += Math.min(d, m - d);
        }
        return c * 1000 + distSum;
      }

      // Keep startState at index 0, optimize order of remaining states to eliminate crossings!
      let orderedStates = [...auto.states];
      const stIdx = orderedStates.indexOf(auto.startState);
      if (stIdx > 0) {
        orderedStates.splice(stIdx, 1);
        orderedStates.unshift(auto.startState);
      }
      const n = orderedStates.length;
      if (n >= 4 && n <= 6) {
        // Exact exhaustive search over (n-1)! <= 120 permutations
        let bestOrder = [...orderedStates];
        let bestScore = countCrossings(bestOrder);
        const rest = orderedStates.slice(1);
        function permute(arr, l) {
          if (l === arr.length) {
            const cand = [orderedStates[0], ...arr];
            const sc = countCrossings(cand);
            if (sc < bestScore) { bestScore = sc; bestOrder = cand; }
            return;
          }
          for (let i = l; i < arr.length; i++) {
            [arr[l], arr[i]] = [arr[i], arr[l]];
            permute(arr, l + 1);
            [arr[l], arr[i]] = [arr[i], arr[l]];
          }
        }
        permute(rest, 0);
        orderedStates = bestOrder;
      } else if (n > 6) {
        // 2-opt hill climbing to reduce crossings on larger NFAs/DFAs
        let bestScore = countCrossings(orderedStates);
        let improved = true;
        for (let pass = 0; pass < 6 && improved; pass++) {
          improved = false;
          for (let i = 1; i < n; i++) {
            for (let j = i + 1; j < n; j++) {
              [orderedStates[i], orderedStates[j]] = [orderedStates[j], orderedStates[i]];
              const sc = countCrossings(orderedStates);
              if (sc < bestScore) { bestScore = sc; improved = true; }
              else [orderedStates[i], orderedStates[j]] = [orderedStates[j], orderedStates[i]];
            }
          }
        }
      }

      // Layout states cleanly (4-corner rectangle for n=4, wide ellipse for others)
      const W = n === 1 ? 320 : Math.max(500, Math.min(720, n * 96));
      const H = n <= 2 ? 190 : (n <= 4 ? 260 : (n <= 8 ? 310 : 380));
      const R = n > 10 ? 19 : 22;
      const pos = {};
      const cx = W / 2, cy = H / 2;
      const rx = W / 2 - 86, ry = H / 2 - 58;
      if (n === 1) {
        pos[orderedStates[0]] = { x: cx + 10, y: cy + 8 };
      } else if (n === 2) {
        orderedStates.forEach((s, i) => {
          pos[s] = { x: W * 0.3 + i * (W * 0.4), y: cy + 12 };
        });
      } else if (n === 4) {
        // Clean 2x2 rectangle corners: TL (start), TR, BR, BL -> zero diagonal crossings for parity/4-cycle DFAs!
        const dx = 140, dy = 72;
        const corners = [
          { x: cx - dx, y: cy - dy },
          { x: cx + dx, y: cy - dy },
          { x: cx + dx, y: cy + dy },
          { x: cx - dx, y: cy + dy }
        ];
        orderedStates.forEach((s, i) => { pos[s] = corners[i]; });
      } else {
        orderedStates.forEach((s, i) => {
          // Start at left (PI) and go clockwise
          const ang = Math.PI + (2 * Math.PI * i) / n;
          pos[s] = { x: cx + rx * Math.cos(ang), y: cy + ry * Math.sin(ang) };
        });
      }

      const uid = "m" + Math.random().toString(36).slice(2, 8);
      let activeSet = new Set([auto.startState]);
      let simStr = auto.syms.filter(s => s !== "ε" && s !== "eps").slice(0, 2).join("") || "01";
      let simIdx = 0;

      function epsClosure(set) {
        const res = new Set(set);
        const stack = [...set];
        while (stack.length) {
          const cur = stack.pop();
          auto.transitions.forEach(t => {
            if (t.from === cur && (t.sym === "ε" || t.sym === "eps") && !res.has(t.to)) {
              res.add(t.to); stack.push(t.to);
            }
          });
        }
        return res;
      }
      activeSet = epsClosure(activeSet);

      const head = document.createElement("div");
      head.className = "auto-head";
      head.innerHTML = `<span class="auto-title">Interactive ${isNFA ? "NFA" : "DFA"} Diagram (${n} states)</span><span style="color:var(--muted);">Double circle = Accepting · Arrow = Start</span>`;
      box.appendChild(head);

      const svgWrap = document.createElement("div");
      svgWrap.className = "auto-svg-wrap";
      box.appendChild(svgWrap);

      const simBar = document.createElement("div");
      simBar.className = "sim-bar";
      simBar.innerHTML = `
        <span style="color:var(--muted);font-weight:600;">Test input:</span>
        <input type="text" class="sim-input" value="${esc(simStr)}" />
        <button type="button" class="btn primary" data-sim-step>Step →</button>
        <button type="button" class="btn" data-sim-reset>Reset</button>
        <span class="sim-status run" data-sim-status></span>
      `;
      box.appendChild(simBar);

      const inp = simBar.querySelector(".sim-input");
      const statusEl = simBar.querySelector("[data-sim-status]");

      function drawSvg() {
        const edgesHtml = [];
        const labelsHtml = [];

        function pushLabel(x, y, txt) {
          const pw = Math.max(16, txt.length * 7.5 + 8);
          labelsHtml.push(
            `<rect x="${(x - pw/2).toFixed(1)}" y="${(y - 9).toFixed(1)}" width="${pw.toFixed(1)}" height="16" rx="4" fill="var(--code-bg)" stroke="var(--border)" stroke-width="0.8" />` +
            `<text x="${x.toFixed(1)}" y="${(y + 3).toFixed(1)}" text-anchor="middle" fill="var(--accent)" font-size="11.5" font-weight="800">${esc(txt)}</text>`
          );
        }

        edgeMap.forEach(e => {
          const p1 = pos[e.from], p2 = pos[e.to];
          const lbl = e.syms.join(",");
          if (e.from === e.to) {
            // Outward radial self-loop pointing away from center (cx, cy) so it never crosses inner edges
            let ox = p1.x - cx, oy = p1.y - cy;
            const od = Math.hypot(ox, oy);
            if (od < 1) { ox = 0; oy = -1; } else { ox /= od; oy /= od; }
            const tx = -oy, ty = ox;
            const sx = p1.x + (ox * 0.88 - tx * 0.45) * R;
            const sy = p1.y + (oy * 0.88 - ty * 0.45) * R;
            const ex = p1.x + (ox * 0.88 + tx * 0.45) * (R + 2);
            const ey = p1.y + (oy * 0.88 + ty * 0.45) * (R + 2);
            const c1x = p1.x + (ox * 2.55 - tx * 1.15) * R;
            const c1y = p1.y + (oy * 2.55 - ty * 1.15) * R;
            const c2x = p1.x + (ox * 2.55 + tx * 1.15) * R;
            const c2y = p1.y + (oy * 2.55 + ty * 1.15) * R;
            edgesHtml.push(`<path d="M ${sx.toFixed(1)} ${sy.toFixed(1)} C ${c1x.toFixed(1)} ${c1y.toFixed(1)}, ${c2x.toFixed(1)} ${c2y.toFixed(1)}, ${ex.toFixed(1)} ${ey.toFixed(1)}" fill="none" stroke="var(--muted)" stroke-width="1.6" marker-end="url(#${uid})" />`);
            pushLabel(p1.x + ox * (R * 2.35), p1.y + oy * (R * 2.35), lbl);
          } else {
            const dx = p2.x - p1.x, dy = p2.y - p1.y;
            const dist = Math.hypot(dx, dy) || 1;
            const ux = dx / dist, uy = dy / dist;
            const hasRev = edgeMap.has(e.to + "||" + e.from);
            const curve = hasRev ? Math.min(44, Math.max(26, dist * 0.16)) : Math.min(20, dist * 0.06);
            const nx = -uy, ny = ux;
            const mx = (p1.x + p2.x) / 2 + nx * curve;
            const my = (p1.y + p2.y) / 2 + ny * curve;
            // Compute tangent at start & end toward control point so arrow meets circle perimeter cleanly
            const sdx = mx - p1.x, sdy = my - p1.y, sd = Math.hypot(sdx, sdy) || 1;
            const edx = p2.x - mx, edy = p2.y - my, ed = Math.hypot(edx, edy) || 1;
            const sx = p1.x + (sdx / sd) * (R + 2), sy = p1.y + (sdy / sd) * (R + 2);
            const ex = p2.x - (edx / ed) * (R + 5), ey = p2.y - (edy / ed) * (R + 5);
            edgesHtml.push(`<path d="M ${sx.toFixed(1)} ${sy.toFixed(1)} Q ${mx.toFixed(1)} ${my.toFixed(1)} ${ex.toFixed(1)} ${ey.toFixed(1)}" fill="none" stroke="var(--muted)" stroke-width="1.6" marker-end="url(#${uid})" />`);
            const lx = 0.25 * sx + 0.5 * mx + 0.25 * ex;
            const ly = 0.25 * sy + 0.5 * my + 0.25 * ey;
            pushLabel(lx, ly, lbl);
          }
        });

        // Start arrow pointing radially inward to startState
        const sp = pos[auto.startState];
        const startArrow = sp ? `<line x1="${(sp.x - R - 30).toFixed(1)}" y1="${sp.y.toFixed(1)}" x2="${(sp.x - R - 5).toFixed(1)}" y2="${sp.y.toFixed(1)}" stroke="var(--accent)" stroke-width="2.4" marker-end="url(#${uid}-a)" />` : "";

        const nodesHtml = auto.states.map(s => {
          const p = pos[s];
          const isAct = activeSet.has(s);
          const isAcc = auto.acceptStates.has(s);
          const fill = isAct ? (isAcc ? "rgba(34,197,94,0.28)" : "rgba(56,189,248,0.28)") : "var(--surface)";
          const stroke = isAct ? (isAcc ? "var(--green)" : "var(--accent)") : (isAcc ? "var(--green)" : "var(--border)");
          return `
            <g>
              <circle cx="${p.x.toFixed(1)}" cy="${p.y.toFixed(1)}" r="${R}" fill="${fill}" stroke="${stroke}" stroke-width="${isAct ? 2.8 : 1.8}" />
              ${isAcc ? `<circle cx="${p.x.toFixed(1)}" cy="${p.y.toFixed(1)}" r="${R - 4.5}" fill="none" stroke="${stroke}" stroke-width="1.5" />` : ""}
              <text x="${p.x.toFixed(1)}" y="${(p.y + 4).toFixed(1)}" text-anchor="middle" fill="var(--text)" font-size="11.5" font-weight="800">${esc(s)}</text>
            </g>`;
        }).join("");

        svgWrap.innerHTML = `<svg class="auto-svg" viewBox="0 0 ${W} ${H}" width="${W}" height="${H}">
          <defs>
            <marker id="${uid}" markerWidth="8" markerHeight="8" refX="7" refY="3.5" orient="auto"><polygon points="0 0, 8 3.5, 0 7" fill="var(--muted)" /></marker>
            <marker id="${uid}-a" markerWidth="8" markerHeight="8" refX="7" refY="3.5" orient="auto"><polygon points="0 0, 8 3.5, 0 7" fill="var(--accent)" /></marker>
          </defs>
          ${startArrow}${edgesHtml.join("")}${nodesHtml}${labelsHtml.join("")}
        </svg>`;

        const statesTxt = activeSet.size ? `{${[...activeSet].join(", ")}}` : "∅ (Dead)";
        if (simIdx >= simStr.length) {
          const accepted = [...activeSet].some(s => auto.acceptStates.has(s));
          statusEl.className = "sim-status " + (accepted ? "acc" : "rej");
          statusEl.textContent = `${accepted ? "✓ ACCEPTED" : "✗ REJECTED"} at ${statesTxt}`;
        } else {
          statusEl.className = "sim-status run";
          statusEl.textContent = `Next: '${simStr[simIdx]}' (${simIdx}/${simStr.length}) · Active: ${statesTxt}`;
        }
      }

      simBar.querySelector("[data-sim-step]").onclick = () => {
        simStr = inp.value;
        if (simIdx >= simStr.length) return;
        const ch = simStr[simIdx++];
        const next = new Set();
        activeSet.forEach(s => {
          auto.transitions.forEach(t => {
            if (t.from === s && t.sym === ch) next.add(t.to);
          });
        });
        activeSet = epsClosure(next);
        drawSvg();
      };
      simBar.querySelector("[data-sim-reset]").onclick = () => {
        simStr = inp.value;
        simIdx = 0;
        activeSet = epsClosure(new Set([auto.startState]));
        drawSvg();
      };
      inp.oninput = () => {
        simStr = inp.value; simIdx = 0;
        activeSet = epsClosure(new Set([auto.startState]));
        drawSvg();
      };
      drawSvg();
      return box;
    }

    // Build an interactive LR(0) NFA SVG widget (with hover highlighting & toggleable ε-arrows)
    function createLr0NfaWidget(cfg) {
      const box = document.createElement("div");
      box.className = "auto-box";
      const uid = "lr" + Math.random().toString(36).slice(2, 8);
      const W = 94, H = 30;
      const pos = Object.fromEntries(cfg.nodes.map(n => [n.id, n]));
      let showEps = true;
      let hovered = null;

      const head = document.createElement("div");
      head.className = "auto-head";
      head.innerHTML = `<span class="auto-title">Interactive LR(0) NFA Diagram (${cfg.nodes.length} items)</span>
        <div style="display:flex;align-items:center;gap:8px;">
          <span style="color:var(--muted);font-size:11.5px;">Hover any item to highlight edges</span>
          <button type="button" class="btn primary" data-toggle-eps style="padding:3px 9px;font-size:11.5px;">Hide ε-arrows</button>
        </div>`;
      box.appendChild(head);

      const svgWrap = document.createElement("div");
      svgWrap.className = "auto-svg-wrap";
      box.appendChild(svgWrap);

      const legend = document.createElement("div");
      legend.style.cssText = "font-size:11.5px;color:var(--muted);margin-top:6px;";
      legend.textContent = "Green boxes = complete/reduce items (dot at end) · Blue solid = symbol shift · Dashed amber = ε-transitions";
      box.appendChild(legend);

      function boxBorderPt(b, tx, ty) {
        const dx = tx - b.x, dy = ty - b.y;
        if (dx === 0 && dy === 0) return { x: b.x, y: b.y };
        const s = Math.min((W/2 + 2) / Math.max(Math.abs(dx), 0.001), (H/2 + 2) / Math.max(Math.abs(dy), 0.001));
        return { x: b.x + dx * s, y: b.y + dy * s };
      }

      function draw() {
        const symHtml = cfg.symEdges.map(e => {
          const a = pos[e.from], b = pos[e.to];
          const dim = hovered && hovered !== e.from && hovered !== e.to;
          const x1 = a.x + W/2, y1 = a.y, x2 = b.x - W/2 - 4, y2 = b.y;
          return `<g opacity="${dim ? 0.2 : 1}">
            <line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="var(--accent)" stroke-width="2" marker-end="url(#${uid}-s)" />
            <text x="${(x1+x2)/2}" y="${y1 - 6}" text-anchor="middle" fill="var(--accent)" font-size="12" font-weight="800">${esc(e.lbl)}</text>
          </g>`;
        });

        const epsHtml = showEps ? cfg.epsEdges.map(e => {
          const a = pos[e.from], b = pos[e.to];
          const isHi = hovered === e.from;
          const dim = hovered && !isHi;
          const p1 = boxBorderPt(a, e.cx, e.cy), p2 = boxBorderPt(b, e.cx, e.cy);
          const lx = 0.25*p1.x + 0.5*e.cx + 0.25*p2.x, ly = 0.25*p1.y + 0.5*e.cy + 0.25*p2.y;
          return `<g opacity="${dim ? 0.12 : (isHi ? 1 : 0.72)}">
            <path d="M ${p1.x.toFixed(1)} ${p1.y.toFixed(1)} Q ${e.cx} ${e.cy} ${p2.x.toFixed(1)} ${p2.y.toFixed(1)}" fill="none" stroke="var(--amber)" stroke-width="${isHi ? 2.2 : 1.4}" stroke-dasharray="4,3" marker-end="url(#${uid}-e)" />
            <text x="${lx.toFixed(1)}" y="${(ly+3).toFixed(1)}" text-anchor="middle" fill="var(--amber)" font-size="11.5" font-weight="700">ε</text>
          </g>`;
        }) : [];

        const startNode = cfg.nodes.find(n => n.start);
        const startArrow = startNode ? `<text x="26" y="${startNode.y + 4}" text-anchor="middle" fill="var(--accent)" font-size="11.5" font-weight="700">start</text>
          <line x1="44" y1="${startNode.y}" x2="${startNode.x - W/2 - 4}" y2="${startNode.y}" stroke="var(--accent)" stroke-width="2" marker-end="url(#${uid}-s)" />` : "";

        const nodeHtml = cfg.nodes.map(n => {
          const isH = hovered === n.id;
          const stroke = isH ? "var(--accent)" : (n.reduce ? "var(--green)" : "var(--border)");
          const fill = isH ? "rgba(56,189,248,0.18)" : (n.reduce ? "rgba(34,197,94,0.14)" : "var(--surface)");
          return `<g class="lr-node" data-id="${n.id}" style="cursor:pointer;">
            <rect x="${n.x - W/2}" y="${n.y - H/2}" width="${W}" height="${H}" rx="7" fill="${fill}" stroke="${stroke}" stroke-width="${isH ? 2.4 : 1.6}" />
            <text x="${n.x}" y="${n.y + 4}" text-anchor="middle" fill="var(--text)" font-size="11.5" font-weight="700" font-family="ui-monospace, SFMono-Regular, Menlo, monospace">${esc(n.label)}</text>
          </g>`;
        });

        svgWrap.innerHTML = `<svg class="auto-svg" viewBox="0 0 680 355" width="680" height="355">
          <defs>
            <marker id="${uid}-s" markerWidth="8" markerHeight="8" refX="7" refY="3.5" orient="auto"><polygon points="0 0, 8 3.5, 0 7" fill="var(--accent)" /></marker>
            <marker id="${uid}-e" markerWidth="7" markerHeight="7" refX="6" refY="3.5" orient="auto"><polygon points="0 0, 7 3.5, 0 7" fill="var(--amber)" /></marker>
          </defs>
          ${startArrow}${epsHtml.join("")}${symHtml.join("")}${nodeHtml.join("")}
        </svg>`;

        svgWrap.querySelectorAll(".lr-node").forEach(g => {
          g.onmouseenter = () => { hovered = g.getAttribute("data-id"); draw(); };
          g.onmouseleave = () => { hovered = null; draw(); };
        });
      }

      const tBtn = head.querySelector("[data-toggle-eps]");
      tBtn.onclick = () => { showEps = !showEps; tBtn.textContent = showEps ? "Hide ε-arrows" : "Show ε-arrows"; draw(); };
      draw();
      return box;
    }

    // Build an interactive LR(0) DFA SVG widget (item-set state boxes I0..In with hover highlighting)
    function createLr0DfaWidget(cfg) {
      const box = document.createElement("div");
      box.className = "auto-box";
      const uid = "lrd" + Math.random().toString(36).slice(2, 8);
      const pos = Object.fromEntries(cfg.states.map(s => [s.id, s]));
      let hovered = null;

      const head = document.createElement("div");
      head.className = "auto-head";
      head.innerHTML = `<span class="auto-title">Interactive LR(0) DFA Diagram (${cfg.states.length} states)</span>
        <span style="color:var(--muted);font-size:11.5px;">Hover any state I0–I${cfg.states.length - 1} to highlight transitions</span>`;
      box.appendChild(head);

      const svgWrap = document.createElement("div");
      svgWrap.className = "auto-svg-wrap";
      box.appendChild(svgWrap);

      const legend = document.createElement("div");
      legend.style.cssText = "font-size:11.5px;color:var(--muted);margin-top:6px;";
      legend.textContent = "Blue = Start · Green = Accept/Reduce · Amber = LR(0) Shift/Reduce (resolved by SLR(1) FOLLOW)";
      box.appendChild(legend);

      function borderPt(b, tx, ty) {
        const dx = tx - b.x, dy = ty - b.y;
        if (dx === 0 && dy === 0) return { x: b.x, y: b.y };
        const s = Math.min((b.w/2 + 2) / Math.max(Math.abs(dx), 0.001), (b.h/2 + 2) / Math.max(Math.abs(dy), 0.001));
        return { x: b.x + dx * s, y: b.y + dy * s };
      }

      function draw() {
        const edgeSvg = [], labelSvg = [];
        cfg.edges.forEach(e => {
          const a = pos[e.from], b = pos[e.to];
          const isHi = hovered === e.from;
          const dim = hovered && !isHi;
          const stroke = isHi ? "var(--accent)" : "var(--muted)";
          const marker = isHi ? `${uid}-hi` : `${uid}-m`;
          if (e.loop) {
            const x = a.x, y = a.y - a.h/2;
            edgeSvg.push(`<path opacity="${dim ? 0.16 : 1}" d="M ${x-14} ${y} C ${x-32} ${y-42}, ${x+32} ${y-42}, ${x+14} ${y-2}" fill="none" stroke="${stroke}" stroke-width="${isHi ? 2.4 : 1.7}" marker-end="url(#${marker})" />`);
            labelSvg.push(`<g opacity="${dim ? 0.2 : 1}"><rect x="${x-10}" y="${y-39}" width="20" height="16" rx="4" fill="var(--code-bg)" stroke="var(--border)" /><text x="${x}" y="${y-27}" text-anchor="middle" fill="var(--accent)" font-size="11.5" font-weight="800">${esc(e.lbl)}</text></g>`);
          } else {
            const p1 = borderPt(a, e.cx, e.cy), p2 = borderPt(b, e.cx, e.cy);
            const dx = p2.x - e.cx, dy = p2.y - e.cy, d = Math.hypot(dx, dy) || 1;
            const ex = p2.x - (dx / d) * 3, ey = p2.y - (dy / d) * 3;
            edgeSvg.push(`<path opacity="${dim ? 0.16 : 1}" d="M ${p1.x.toFixed(1)} ${p1.y.toFixed(1)} Q ${e.cx} ${e.cy} ${ex.toFixed(1)} ${ey.toFixed(1)}" fill="none" stroke="${stroke}" stroke-width="${isHi ? 2.4 : 1.7}" marker-end="url(#${marker})" />`);
            const lx = 0.25*p1.x + 0.5*e.cx + 0.25*ex, ly = 0.25*p1.y + 0.5*e.cy + 0.25*ey;
            const pw = Math.max(20, String(e.lbl).length * 7.5 + 10);
            labelSvg.push(`<g opacity="${dim ? 0.2 : 1}"><rect x="${(lx-pw/2).toFixed(1)}" y="${(ly-9).toFixed(1)}" width="${pw.toFixed(1)}" height="16" rx="4" fill="var(--code-bg)" stroke="var(--border)" /><text x="${lx.toFixed(1)}" y="${(ly+3).toFixed(1)}" text-anchor="middle" fill="var(--accent)" font-size="11.5" font-weight="800">${esc(e.lbl)}</text></g>`);
          }
        });

        const st0 = cfg.states[0];
        const startLine = `<line x1="12" y1="${st0.y - 20}" x2="${st0.x - st0.w/2 - 4}" y2="${st0.y - 7}" stroke="var(--accent)" stroke-width="2.2" marker-end="url(#${uid}-hi)" />
                           <text x="18" y="${st0.y - 27}" text-anchor="middle" fill="var(--accent)" font-size="11.5" font-weight="700">start</text>`;

        const nodeSvg = cfg.states.map(s => {
          const isH = hovered === s.id;
          const borderCol = isH ? "var(--accent)" : (s.kind === "reduce" ? "var(--green)" : (s.kind === "sr" ? "var(--amber)" : (s.kind === "start" ? "var(--accent)" : "var(--border)")));
          const headerFill = s.kind === "reduce" ? "rgba(34,197,94,0.2)" : (s.kind === "sr" ? "rgba(245,158,11,0.22)" : "rgba(56,189,248,0.18)");
          const x0 = s.x - s.w/2, y0 = s.y - s.h/2;
          const itemsHtml = s.items.map((it, idx) =>
            `<text x="${s.x}" y="${y0 + 31 + idx * 15}" text-anchor="middle" fill="var(--text)" font-size="11.5" font-family="ui-monospace, SFMono-Regular, Menlo, monospace">${esc(it)}</text>`
          ).join("");
          return `<g class="lrd-st" data-id="${s.id}" style="cursor:pointer;">
            <rect x="${x0}" y="${y0}" width="${s.w}" height="${s.h}" rx="8" fill="var(--surface)" stroke="${borderCol}" stroke-width="${isH ? 2.6 : 1.7}" />
            <rect x="${x0}" y="${y0}" width="${s.w}" height="18" rx="8" fill="${headerFill}" />
            <text x="${s.x}" y="${y0 + 13}" text-anchor="middle" fill="${borderCol}" font-size="11.5" font-weight="800">${esc(s.id)}</text>
            ${itemsHtml}
          </g>`;
        });

        const VW = cfg.W || 700, VH = cfg.H || 390;
        svgWrap.innerHTML = `<svg class="auto-svg" viewBox="0 0 ${VW} ${VH}" width="${VW}" height="${VH}">
          <defs>
            <marker id="${uid}-m" markerWidth="8" markerHeight="8" refX="7" refY="3.5" orient="auto"><polygon points="0 0, 8 3.5, 0 7" fill="var(--muted)" /></marker>
            <marker id="${uid}-hi" markerWidth="8" markerHeight="8" refX="7" refY="3.5" orient="auto"><polygon points="0 0, 8 3.5, 0 7" fill="var(--accent)" /></marker>
          </defs>
          ${startLine}${edgeSvg.join("")}${nodeSvg.join("")}${labelSvg.join("")}
        </svg>`;

        svgWrap.querySelectorAll(".lrd-st").forEach(g => {
          g.onmouseenter = () => { hovered = g.getAttribute("data-id"); draw(); };
          g.onmouseleave = () => { hovered = null; draw(); };
        });
      }
      draw();
      return box;
    }

    // Build a crisp SVG Syntax (Railroad) Diagram widget for EBNF rules!
    function createRailroadWidget(cfg) {
      const box = document.createElement("div");
      box.className = "auto-box";
      const uid = "rr" + Math.random().toString(36).slice(2, 8);
      const head = document.createElement("div");
      head.className = "auto-head";
      head.innerHTML = `<span class="auto-title">${esc(cfg.title || "Syntax (Railroad) Diagram")}</span>
        <span style="color:var(--muted);font-size:11.5px;">Blue box = Nonterminal · Green oval = Terminal</span>`;
      box.appendChild(head);

      const GAP = 18, PAD_Y = 12, BOX_H = 30;
      function measure(n) {
        if (n.t === "nt" || n.t === "tm") {
          const w = Math.max(46, String(n.v).length * 8.6 + 24);
          return { w, up: BOX_H / 2, down: BOX_H / 2 };
        }
        if (n.t === "seq") {
          const ms = n.items.map(measure);
          const w = ms.reduce((a, m) => a + m.w, 0) + GAP * Math.max(0, ms.length - 1);
          const up = Math.max(BOX_H / 2, ...ms.map(m => m.up));
          const down = Math.max(BOX_H / 2, ...ms.map(m => m.down));
          return { w, up, down, ms };
        }
        if (n.t === "choice") {
          const ms = n.items.map(measure);
          const innerW = Math.max(...ms.map(m => m.w));
          const w = innerW + 44;
          const totalH = ms.reduce((a, m) => a + m.up + m.down, 0) + PAD_Y * (ms.length - 1);
          const up = ms[0].up;
          const down = totalH - up;
          return { w, up, down, ms, innerW };
        }
        if (n.t === "opt") {
          const m = measure(n.item);
          return { w: m.w + 48, up: Math.max(m.up, 26) + 18, down: m.down, m };
        }
        if (n.t === "loop") {
          const mb = measure(n.body);
          const ms = n.sep ? measure(n.sep) : { w: 28, up: 6, down: 6 };
          const innerW = Math.max(mb.w, ms.w);
          const w = innerW + 48;
          const up = mb.up;
          const down = mb.down + 16 + ms.up + ms.down;
          return { w, up, down, mb, ms, innerW };
        }
        return { w: 40, up: 15, down: 15 };
      }

      function drawNode(n, x, y, m, parts) {
        const S = `stroke="var(--muted)" stroke-width="1.8" fill="none"`;
        if (n.t === "nt") {
          parts.push(`<rect x="${x.toFixed(1)}" y="${(y - BOX_H/2).toFixed(1)}" width="${m.w.toFixed(1)}" height="${BOX_H}" rx="6" fill="rgba(56,189,248,0.14)" stroke="var(--accent)" stroke-width="1.8" />`);
          parts.push(`<text x="${(x + m.w/2).toFixed(1)}" y="${(y + 4.5).toFixed(1)}" text-anchor="middle" fill="var(--text)" font-size="12.5" font-weight="700" font-family="ui-monospace, SFMono-Regular, Menlo, monospace">${esc(n.v)}</text>`);
          return;
        }
        if (n.t === "tm") {
          parts.push(`<rect x="${x.toFixed(1)}" y="${(y - BOX_H/2).toFixed(1)}" width="${m.w.toFixed(1)}" height="${BOX_H}" rx="${BOX_H/2}" fill="rgba(34,197,94,0.16)" stroke="var(--green)" stroke-width="1.8" />`);
          parts.push(`<text x="${(x + m.w/2).toFixed(1)}" y="${(y + 4.5).toFixed(1)}" text-anchor="middle" fill="var(--text)" font-size="12.5" font-weight="800" font-family="ui-monospace, SFMono-Regular, Menlo, monospace">${esc(n.v)}</text>`);
          return;
        }
        if (n.t === "seq") {
          let cx = x;
          n.items.forEach((it, i) => {
            const im = m.ms[i];
            drawNode(it, cx, y, im, parts);
            if (i < n.items.length - 1) {
              parts.push(`<line x1="${(cx + im.w).toFixed(1)}" y1="${y.toFixed(1)}" x2="${(cx + im.w + GAP - 2).toFixed(1)}" y2="${y.toFixed(1)}" ${S} marker-end="url(#${uid})" />`);
            }
            cx += im.w + GAP;
          });
          return;
        }
        if (n.t === "choice") {
          let cy = y;
          const xL = x, xR = x + m.w, xIn = x + 22, xOut = x + m.w - 22;
          n.items.forEach((it, i) => {
            const im = m.ms[i];
            if (i > 0) cy += m.ms[i - 1].down + PAD_Y + im.up;
            const pad = (m.innerW - im.w) / 2;
            const ix = xIn + pad;
            if (i === 0) {
              parts.push(`<line x1="${xL}" y1="${y}" x2="${ix - 2}" y2="${y}" ${S} marker-end="url(#${uid})" />`);
              parts.push(`<line x1="${ix + im.w}" y1="${y}" x2="${xR}" y2="${y}" ${S} />`);
            } else {
              parts.push(`<path d="M ${xL} ${y} C ${xL + 12} ${y}, ${xL + 8} ${cy}, ${xIn} ${cy} L ${ix - 2} ${cy}" ${S} marker-end="url(#${uid})" />`);
              parts.push(`<path d="M ${ix + im.w} ${cy} L ${xOut} ${cy} C ${xR - 8} ${cy}, ${xR - 12} ${y}, ${xR} ${y}" ${S} />`);
            }
            drawNode(it, ix, cy, im, parts);
          });
          return;
        }
        if (n.t === "opt") {
          const im = m.m;
          const xL = x, xR = x + m.w, ix = x + 24;
          const skipY = y - m.up + 8;
          // Main path through item
          parts.push(`<line x1="${xL}" y1="${y}" x2="${ix - 2}" y2="${y}" ${S} marker-end="url(#${uid})" />`);
          parts.push(`<line x1="${ix + im.w}" y1="${y}" x2="${xR}" y2="${y}" ${S} />`);
          drawNode(n.item, ix, y, im, parts);
          // Skip arc above
          parts.push(`<path d="M ${xL + 4} ${y} C ${xL + 14} ${y}, ${xL + 10} ${skipY}, ${xL + 24} ${skipY} L ${xR - 24} ${skipY} C ${xR - 10} ${skipY}, ${xR - 14} ${y}, ${xR - 4} ${y}" ${S} stroke-dasharray="4,3" />`);
          return;
        }
        if (n.t === "loop") {
          const mb = m.mb, ms = m.ms;
          const xL = x, xR = x + m.w, xIn = x + 24, xOut = x + m.w - 24;
          const bx = xIn + (m.innerW - mb.w) / 2;
          parts.push(`<line x1="${xL}" y1="${y}" x2="${bx - 2}" y2="${y}" ${S} marker-end="url(#${uid})" />`);
          parts.push(`<line x1="${bx + mb.w}" y1="${y}" x2="${xR}" y2="${y}" ${S} />`);
          drawNode(n.body, bx, y, mb, parts);
          const ly = y + mb.down + 16 + ms.up;
          if (n.sep) {
            const sx = xIn + (m.innerW - ms.w) / 2;
            parts.push(`<path d="M ${xOut + 8} ${y} C ${xOut + 20} ${y}, ${xOut + 20} ${ly}, ${xOut} ${ly} L ${sx + ms.w + 2} ${ly}" ${S} marker-end="url(#${uid})" />`);
            drawNode(n.sep, sx, ly, ms, parts);
            parts.push(`<path d="M ${sx} ${ly} L ${xIn} ${ly} C ${xIn - 20} ${ly}, ${xIn - 20} ${y}, ${xIn - 8} ${y}" ${S} />`);
          } else {
            parts.push(`<path d="M ${xOut + 8} ${y} C ${xOut + 20} ${y}, ${xOut + 20} ${ly}, ${xOut} ${ly} L ${(xIn + xOut)/2 + 4} ${ly}" ${S} marker-end="url(#${uid})" />`);
            parts.push(`<path d="M ${(xIn + xOut)/2 + 4} ${ly} L ${xIn} ${ly} C ${xIn - 20} ${ly}, ${xIn - 20} ${y}, ${xIn - 8} ${y}" ${S} />`);
          }
        }
      }

      const rules = cfg.rules || [];
      const wrap = document.createElement("div");
      wrap.style.cssText = "display:flex;flex-direction:column;gap:8px;";
      rules.forEach(rule => {
        const m = measure(rule.node);
        const startX = 28, endPad = 32;
        const W = Math.max(260, startX + m.w + endPad);
        const H = m.up + m.down + 20;
        const y = m.up + 10;
        const parts = [];
        parts.push(`<circle cx="10" cy="${y.toFixed(1)}" r="4" fill="var(--accent)" />`);
        parts.push(`<line x1="14" y1="${y.toFixed(1)}" x2="${startX - 2}" y2="${y.toFixed(1)}" stroke="var(--muted)" stroke-width="1.8" marker-end="url(#${uid})" />`);
        drawNode(rule.node, startX, y, m, parts);
        parts.push(`<line x1="${(startX + m.w).toFixed(1)}" y1="${y.toFixed(1)}" x2="${(W - 10).toFixed(1)}" y2="${y.toFixed(1)}" stroke="var(--muted)" stroke-width="1.8" marker-end="url(#${uid})" />`);

        const row = document.createElement("div");
        row.style.cssText = "background:var(--surface);border:1px solid var(--border);border-radius:8px;padding:8px 10px;overflow-x:auto;";
        row.innerHTML = `<div style="font-size:12px;font-weight:800;color:var(--accent);margin-bottom:4px;font-family:ui-monospace,SFMono-Regular,Menlo,monospace;">${esc(rule.name)}</div>
          <svg class="auto-svg" viewBox="0 0 ${W.toFixed(0)} ${H.toFixed(0)}" width="${W.toFixed(0)}" height="${H.toFixed(0)}">
            <defs><marker id="${uid}" markerWidth="7" markerHeight="7" refX="6" refY="3.5" orient="auto"><polygon points="0 0, 7 3.5, 0 7" fill="var(--muted)" /></marker></defs>
            ${parts.join("")}
          </svg>`;
        wrap.appendChild(row);
      });
      box.appendChild(wrap);
      return box;
    }

    // Build a crisp SVG Parse Tree / Abstract Syntax Tree widget!
    function createTreeWidget(cfg) {
      const box = document.createElement("div");
      box.className = "auto-box";
      const head = document.createElement("div");
      head.className = "auto-head";
      head.innerHTML = `<span class="auto-title">${esc(cfg.title || "Parse Tree / AST")}</span>
        <span style="color:var(--muted);font-size:11.5px;">Blue = Nonterminal / Internal · Green = Leaf / Terminal</span>`;
      box.appendChild(head);

      const grid = document.createElement("div");
      grid.style.cssText = "display:flex;flex-wrap:wrap;gap:10px;justify-content:center;";
      const LEVEL_H = 54, NODE_H = 26, H_GAP = 12;

      function renderOne(tObj) {
        function layout(node, depth) {
          const nw = Math.max(30, String(node.v).length * 7.8 + 16);
          const children = (node.c || []).map(ch => layout(ch, depth + 1));
          const chW = children.length ? children.reduce((a, c) => a + c.sw, 0) + H_GAP * (children.length - 1) : 0;
          return { v: node.v, nw, sw: Math.max(nw, chW), depth, children, isLeaf: !children.length };
        }
        const root = layout(tObj.root, 0);
        let maxD = 0;
        const nodes = [], edges = [];
        function assign(n, leftX) {
          maxD = Math.max(maxD, n.depth);
          const cx = leftX + n.sw / 2;
          const cy = 24 + n.depth * LEVEL_H;
          nodes.push({ v: n.v, cx, cy, nw: n.nw, isLeaf: n.isLeaf });
          const chTotal = n.children.reduce((a, c) => a + c.sw, 0) + H_GAP * Math.max(0, n.children.length - 1);
          let curX = cx - chTotal / 2;
          n.children.forEach(c => {
            const ccx = curX + c.sw / 2;
            const ccy = 24 + c.depth * LEVEL_H;
            edges.push(`<line x1="${cx.toFixed(1)}" y1="${(cy + NODE_H/2).toFixed(1)}" x2="${ccx.toFixed(1)}" y2="${(ccy - NODE_H/2).toFixed(1)}" stroke="var(--muted)" stroke-width="1.6" />`);
            assign(c, curX);
            curX += c.sw + H_GAP;
          });
        }
        assign(root, 16);
        const W = Math.max(180, root.sw + 32);
        const H = 24 + maxD * LEVEL_H + NODE_H + 14;
        const nodesSvg = nodes.map(n => {
          const isOp = /^[+\-*/=<>!&|]+$/.test(n.v);
          const rx = n.isLeaf ? NODE_H / 2 : (isOp ? NODE_H / 2 : 6);
          const fill = n.isLeaf ? "rgba(34,197,94,0.16)" : (isOp ? "rgba(245,158,11,0.18)" : "rgba(56,189,248,0.14)");
          const stroke = n.isLeaf ? "var(--green)" : (isOp ? "var(--amber)" : "var(--accent)");
          return `<rect x="${(n.cx - n.nw/2).toFixed(1)}" y="${(n.cy - NODE_H/2).toFixed(1)}" width="${n.nw.toFixed(1)}" height="${NODE_H}" rx="${rx}" fill="${fill}" stroke="${stroke}" stroke-width="1.7" />
            <text x="${n.cx.toFixed(1)}" y="${(n.cy + 4).toFixed(1)}" text-anchor="middle" fill="var(--text)" font-size="12" font-weight="700" font-family="ui-monospace,SFMono-Regular,Menlo,monospace">${esc(n.v)}</text>`;
        }).join("");

        const card = document.createElement("div");
        card.style.cssText = "background:var(--surface);border:1px solid var(--border);border-radius:8px;padding:8px 10px;overflow-x:auto;max-width:100%;";
        card.innerHTML = (tObj.title ? `<div style="font-size:12px;font-weight:700;color:var(--accent);margin-bottom:4px;text-align:center;">${esc(tObj.title)}</div>` : "") +
          `<svg class="auto-svg" viewBox="0 0 ${W.toFixed(0)} ${H.toFixed(0)}" width="${W.toFixed(0)}" height="${H.toFixed(0)}">${edges.join("")}${nodesSvg}</svg>`;
        grid.appendChild(card);
      }

      (cfg.trees || []).forEach(renderOne);
      box.appendChild(grid);
      return box;
    }

    // Render a single step block into rich HTML (real HTML tables + interactive SVG automata/railroad/trees + clean prose!)
    function renderStepBlock(block, skipAuto = false) {
      const wrap = document.createElement("div");
      const trimmed = block.trim();
      const diagM = trimmed.match(/^\[\[(AUTO|RAILROAD|TREE):([\s\S]+)\]\]$/);
      if (diagM) {
        try {
          const kind = diagM[1], cfg = JSON.parse(diagM[2]);
          if (kind === "AUTO") wrap.appendChild(createAutomatonWidget(cfg));
          else if (kind === "RAILROAD") wrap.appendChild(createRailroadWidget(cfg));
          else if (kind === "TREE") wrap.appendChild(createTreeWidget(cfg));
          return wrap;
        } catch (e) { /* fall through */ }
      }
      const lines = block.split("\n");
      const preLines = [], tblLines = [], postLines = [];
      let seenTbl = false, afterTbl = false;
      const isSepLine = l => /^[-=]{2,}(\s*[+|]\s*[-=]{2,})+$/.test(l.trim());
      lines.forEach((l, idx) => {
        const nextL = idx + 1 < lines.length ? lines[idx + 1] : "";
        const isBordered = /^\s*(\+[-+=]+\+|\|.*\|)\s*$/.test(l);
        const isBorderlessHdr = !seenTbl && l.includes("|") && isSepLine(nextL);
        const isT = isBordered || isSepLine(l) || isBorderlessHdr || (seenTbl && !afterTbl && l.includes("|"));
        if (isT && !afterTbl) { seenTbl = true; tblLines.push(l); }
        else if (!seenTbl) preLines.push(l);
        else { afterTbl = true; postLines.push(l); }
      });

      if (preLines.length) {
        const d = document.createElement("div");
        d.className = "step-text";
        d.innerHTML = prettyText(preLines.join("\n"));
        wrap.appendChild(d);
      }

      if (tblLines.length) {
        const parsed = parseAsciiTable(tblLines.join("\n"));
        if (parsed) {
          const auto = skipAuto ? null : extractAutomaton(parsed);
          if (auto) wrap.appendChild(createAutomatonWidget(auto));

          const tw = document.createElement("div");
          tw.className = "tbl-wrap";
          const ths = parsed.headers.map(h => `<th>${prettyText(h)}</th>`).join("");
          const trs = parsed.rows.map(r => {
            const tds = r.map((c, ci) => {
              let cls = "";
              let cellTxt = c;
              let titleAttr = "";
              if (/^★\s*/.test(cellTxt)) {
                cls = "cell-trick";
                cellTxt = cellTxt.replace(/^★\s*/, "");
                titleAttr = ` title="Slide 35 Trick: ε ∈ First(α) ⇒ A → ε under Follow(A)"`;
              } else if (ci === 0) {
                if (/->|→/.test(cellTxt)) cls = "state-start";
                if (/\*/.test(cellTxt)) cls += " state-acc";
              } else {
                if (/^accept$/i.test(cellTxt)) cls = "cell-accept";
                else if (/^r\(/i.test(cellTxt)) cls = "cell-reduce";
                else if (/^s\d+$/i.test(cellTxt)) cls = "cell-shift";
              }
              return `<td class="${cls.trim()}"${titleAttr}>${prettyText(cellTxt)}</td>`;
            }).join("");
            return `<tr>${tds}</tr>`;
          }).join("");
          tw.innerHTML = `<table class="sol-table"><thead><tr>${ths}</tr></thead><tbody>${trs}</tbody></table>`;
          wrap.appendChild(tw);
        } else {
          const d = document.createElement("div");
          d.className = "step-text";
          d.innerHTML = prettyText(tblLines.join("\n"));
          wrap.appendChild(d);
        }
      }

      if (postLines.length) {
        const d = document.createElement("div");
        d.className = "step-text";
        d.innerHTML = prettyText(postLines.join("\n"));
        wrap.appendChild(d);
      }
      return wrap;
    }

    function applyZoom() {
      if (zoomPct === null) { examImgStage.style.width = "100%"; examImgStage.style.maxWidth = "100%"; zoomLabel.textContent = "Fit"; }
      else { examImgStage.style.maxWidth = "none"; examImgStage.style.width = zoomPct + "%"; zoomLabel.textContent = zoomPct + "%"; }
    }

    function renderImgZones(page) {
      imgZones.innerHTML = "";
      (page.questions || []).forEach(q => {
        if (!q.imgBand || q.imgBand.length !== 2) return;
        const [y1, y2] = q.imgBand;
        const z = document.createElement("div");
        z.className = "img-q-zone";
        z.style.top = y1 + "%";
        z.style.height = Math.max(2.5, y2 - y1) + "%";
        z.title = `Click to reveal all steps & jump to Q${q.number} answer`;
        z.innerHTML = `<span class="img-q-pill">⚡ Q${esc(q.number)} · Jump to Answer</span>`;
        z.onclick = () => {
          const steps = parseIntoSteps(q.explanation);
          state.stepCounts[q.id] = steps.length;
          saveState();
          render(false, "ans:" + q.id);
        };
        imgZones.appendChild(z);
      });
    }

    function updateScore() {
      let total = 0, ok = 0, review = 0;
      EXAM.pages.forEach(p => p.questions.forEach(q => {
        total++;
        if (state.grades[q.id] === "ok" || state.skipped[q.id]) ok++;
        else if (state.grades[q.id] === "bad") review++;
      }));
      scorePill.innerHTML = `Solved: <span class="ok">${ok}</span> / ${total}` + (review ? ` <span class="bad">(${review} review)</span>` : "");
    }

    function renderTabs() {
      pageTabs.innerHTML = "";
      EXAM.pages.forEach((p, idx) => {
        const btn = document.createElement("button");
        btn.type = "button";
        const allDone = p.questions.length > 0 && p.questions.every(q => (state.stepCounts[q.id] || 0) > 0 || !!state.skipped[q.id]);
        btn.className = "page-tab" + (idx === state.pageIdx ? " active" : "") + (allDone ? " done" : "");
        btn.innerHTML = `Page ${p.page} (${p.questions.length})<span class="dot"></span>`;
        btn.onclick = () => { state.pageIdx = idx; render(true); };
        pageTabs.appendChild(btn);
      });
    }

    let lastRenderedPage = -1;
    function render(resetScroll = false, focusQid = null) {
      const page = EXAM.pages[state.pageIdx];
      const pageChanged = state.pageIdx !== lastRenderedPage;
      const prevRight = rightPane.scrollTop;
      if (pageChanged) {
        examImg.src = page.image;
        examImg.alt = `${EXAM.title} — Page ${page.page}`;
        lastRenderedPage = state.pageIdx;
        applyZoom();
        renderImgZones(page);
      }
      if (resetScroll || pageChanged) { leftPane.scrollTop = 0; rightPane.scrollTop = 0; }
      renderTabs();
      updateScore();

      rightPane.innerHTML = "";
      if (page.handwrittenNotes && page.handwrittenNotes.length) {
        page.handwrittenNotes.forEach(hw => {
          const hwCard = document.createElement("div");
          hwCard.className = "hw-card";
          hwCard.innerHTML = `
            <div class="hw-head" data-hw-toggle>
              <span>✍️ ${esc(hw.title)}</span>
              <span style="font-size:12px;color:var(--accent);" data-hw-arrow>Show ▾</span>
            </div>
            <div class="hw-body collapsed">
              ${hw.fixes ? `<div class="hw-fixes">${prettyText(hw.fixes)}</div>` : ""}
              <img class="hw-img" src="${hw.image}" alt="${esc(hw.title)}" />
            </div>`;
          const body = hwCard.querySelector(".hw-body");
          const arr = hwCard.querySelector("[data-hw-arrow]");
          hwCard.querySelector("[data-hw-toggle]").onclick = () => {
            const c = body.classList.toggle("collapsed");
            arr.textContent = c ? "Show ▾" : "Hide ▴";
          };
          rightPane.appendChild(hwCard);
        });
      }
      if (!page.questions.length) {
        rightPane.innerHTML = `<div class="empty-page">No new questions on Page ${page.page} (instructions / evaluation matrix / footer).</div>`;
      } else {
        page.questions.forEach(q => {
          const steps = parseIntoSteps(q.explanation);
          const shown = state.skipped[q.id] ? steps.length : (state.stepCounts[q.id] || 0);
          const isOpen = shown > 0;

          const card = document.createElement("div");
          card.className = "q-card";
          card.id = "card-" + q.id;

          const refCls = q.inSlides ? "in-slides" : "not-in-slides";
          const refIcon = q.inSlides ? "📖" : "⚠️";
          const refText = q.inSlides ? q.slideRef : "Not in the slides";
          const skipHtml = !q.inSlides
            ? (state.skipped[q.id]
                ? `<span class="skip-btn skipped">✓ Skipped</span>`
                : `<button type="button" class="skip-btn" data-skip>Skip →</button>`)
            : "";

          const refBadgesHtml = (q.inSlides && q.slideKeys && q.slideKeys.length)
            ? `<div class="ref-badges">` + q.slideKeys.map(sk =>
                `<button type="button" class="ref-badge in-slides" data-slide-key="${esc(sk.key)}" data-slide-lbl="${esc(sk.label)}" title="Click to view ${esc(sk.label)}">📖 ${esc(sk.label)}</button>`
              ).join("") + `</div>`
            : `<span class="ref-badge ${refCls}">${refIcon} ${esc(refText)}</span>`;

          card.innerHTML = `
            <button type="button" class="jump-ans-btn" data-jump-ans title="Reveal all steps and jump straight to the answer">⚡ Jump to Answer</button>
            <div class="q-header">
              <span class="q-num">Q${esc(q.number)}</span>
              <div class="q-prompt">${prettyText(q.prompt)}</div>
              ${skipHtml}
            </div>
            <div class="written-actions">
              <button type="button" class="btn primary" data-start-steps>
                ${isOpen ? "Hide Solution" : (steps.length > 1 ? `Step-by-Step Solution (${steps.length} steps)` : "Show Solution")}
              </button>
              ${!isOpen && steps.length > 1 ? `<button type="button" class="btn" data-show-all>Show All Steps</button>` : ""}
              ${q.video ? `<button type="button" class="btn vid-btn" data-vid-toggle>🎬 Watch Video ▾</button>` : ""}
            </div>
            ${q.video ? `<div class="q-vid-box" data-vid-box><div class="q-vid-title">🎬 ${esc(q.video.title)}</div><video controls preload="metadata"><source src="${esc(q.video.src)}" type="video/mp4" /><track kind="subtitles" src="${esc(q.video.vtt)}" srclang="en" label="English" default /></video></div>` : ""}
            <div class="exp-box ${isOpen ? "show" : ""}" id="exp-${esc(q.id)}">
              <div class="exp-top">
                <span class="verdict ${state.skipped[q.id] ? "ok" : "info"}">
                  ${state.skipped[q.id] ? "⏭ Skipped (Out of scope · marked done)" : `Interactive Walkthrough (${Math.min(shown, steps.length)} / ${steps.length} steps)`}
                </span>
                ${refBadgesHtml}
              </div>
              <div class="steps-wrap" data-steps-container></div>
              <div class="step-controls" data-step-ctrl></div>
              ${shown >= steps.length && q.answer ? `<div class="ans-summary" id="ans-${esc(q.id)}">Final Answer: ${prettyText(q.answer)}</div>` : ""}
              <div class="slides-part-slot" data-slides-slot></div>
              <div class="self-grade">
                <span>Self-check:</span>
                <button type="button" class="btn ok-btn ${state.grades[q.id]==="ok"?"active":""}" data-grade="ok">✓ Got it</button>
                <button type="button" class="btn bad-btn ${state.grades[q.id]==="bad"?"active":""}" data-grade="bad">✗ Review again</button>
              </div>
            </div>
          `;

          const vidBtn = card.querySelector("[data-vid-toggle]");
          if (vidBtn && q.video) {
            const vidBox = card.querySelector("[data-vid-box]");
            const vidEl = vidBox.querySelector("video");
            let jumped = false;
            vidBtn.onclick = () => {
              const open = vidBox.classList.toggle("open");
              vidBtn.textContent = open ? "🎬 Hide Video ▴" : "🎬 Watch Video ▾";
              if (open && !jumped && q.video.start) {
                jumped = true;
                const seek = () => { try { vidEl.currentTime = q.video.start; } catch(e){} };
                if (vidEl.readyState >= 1) seek(); else vidEl.addEventListener("loadedmetadata", seek, { once: true });
              } else if (!open) {
                vidEl.pause();
              }
            };
          }

          if (isOpen) {
            const container = card.querySelector("[data-steps-container]");
            if (q.lr0Nfa && shown >= 1) {
              container.appendChild(createLr0NfaWidget(q.lr0Nfa));
            }
            if (q.lr0Dfa && shown >= 1) {
              container.appendChild(createLr0DfaWidget(q.lr0Dfa));
            }
            for (let i = 0; i < Math.min(shown, steps.length); i++) {
              const sEl = document.createElement("div");
              sEl.className = "step-item";
              if (steps.length > 1) {
                const sb = document.createElement("div");
                sb.className = "step-badge";
                sb.textContent = `Step ${i + 1} of ${steps.length}`;
                sEl.appendChild(sb);
              }
              sEl.appendChild(renderStepBlock(steps[i], !!q.lr0Dfa));
              container.appendChild(sEl);
            }
            const ctrl = card.querySelector("[data-step-ctrl]");
            if (shown < steps.length) {
              ctrl.innerHTML = `
                <span class="step-progress">Revealed ${shown} of ${steps.length} steps</span>
                <div style="display:flex;gap:6px;">
                  <button type="button" class="btn primary" data-next-step>Next Step (${shown + 1}/${steps.length}) →</button>
                  <button type="button" class="btn" data-all-steps>Show All</button>
                </div>`;
              ctrl.querySelector("[data-next-step]").onclick = () => { state.stepCounts[q.id] = shown + 1; saveState(); render(false); };
              ctrl.querySelector("[data-all-steps]").onclick = () => { state.stepCounts[q.id] = steps.length; saveState(); render(false); };
            } else {
              ctrl.style.display = "none";
            }
          }

          // Render inline Slides Partition inside the right pane (open by default, back-to-back!)
          const slidesSlot = card.querySelector("[data-slides-slot]");
          let slidePartBody = null;
          let slidePartArrow = null;
          function ensureSlideCard(key, lbl) {
            const src = SLIDE_IMAGES[key];
            if (!src) return null;
            if (!slidePartBody) {
              const sp = document.createElement("div");
              sp.className = "slides-part";
              sp.innerHTML = `
                <div class="slides-part-head" data-sp-toggle>
                  <span>📖 Reference Lecture Slides</span>
                  <span data-sp-arrow>Hide Slides ▴</span>
                </div>
                <div class="slides-part-body" data-sp-body></div>`;
              slidePartBody = sp.querySelector("[data-sp-body]");
              slidePartArrow = sp.querySelector("[data-sp-arrow]");
              sp.querySelector("[data-sp-toggle]").onclick = () => {
                const c = slidePartBody.classList.toggle("collapsed");
                slidePartArrow.textContent = c ? "Show Slides ▾" : "Hide Slides ▴";
              };
              slidesSlot.appendChild(sp);
            }
            let sc = slidePartBody.querySelector(`[data-sc-key="${key}"]`);
            if (!sc) {
              sc = document.createElement("div");
              sc.className = "slide-card";
              sc.setAttribute("data-sc-key", key);
              sc.innerHTML = `<div class="slide-card-cap">📖 ${esc(lbl)}</div><img src="${src}" alt="${esc(lbl)}" loading="lazy" />`;
              slidePartBody.appendChild(sc);
            }
            return sc;
          }
          if (isOpen && q.inSlides && q.slideKeys && q.slideKeys.length) {
            const validKeys = q.slideKeys.filter(sk => SLIDE_IMAGES[sk.key]);
            validKeys.forEach(sk => ensureSlideCard(sk.key, sk.label));
            if (slidePartBody && validKeys.length) {
              const hdrSpan = slidesSlot.querySelector(".slides-part-head span");
              if (hdrSpan) hdrSpan.textContent = `📖 Reference Lecture Slides (${validKeys.length} ${validKeys.length === 1 ? "slide" : "slides"} · back-to-back)`;
            }
          }

          card.querySelectorAll("[data-slide-key]").forEach(btn => {
            btn.onclick = () => {
              const key = btn.getAttribute("data-slide-key");
              const lbl = btn.getAttribute("data-slide-lbl");
              const sc = ensureSlideCard(key, lbl);
              if (sc && slidePartBody) {
                slidePartBody.classList.remove("collapsed");
                if (slidePartArrow) slidePartArrow.textContent = "Hide Slides ▴";
                sc.scrollIntoView({ behavior: "smooth", block: "center" });
                sc.classList.add("ans-flash");
                setTimeout(() => sc.classList.remove("ans-flash"), 950);
              }
            };
          });
          card.querySelector("[data-jump-ans]").onclick = () => {
            state.stepCounts[q.id] = steps.length;
            saveState();
            render(false, "ans:" + q.id);
          };
          card.querySelector("[data-start-steps]").onclick = () => {
            state.stepCounts[q.id] = isOpen ? 0 : 1;
            saveState(); render(false);
          };
          const saBtn = card.querySelector("[data-show-all]");
          if (saBtn) saBtn.onclick = () => { state.stepCounts[q.id] = steps.length; saveState(); render(false); };
          card.querySelectorAll("[data-grade]").forEach(gb => {
            gb.onclick = () => { state.grades[q.id] = gb.getAttribute("data-grade"); saveState(); render(false); };
          });
          const sBtn = card.querySelector("[data-skip]");
          if (sBtn) {
            sBtn.onclick = () => {
              state.skipped[q.id] = true; state.stepCounts[q.id] = steps.length; saveState();
              const qs = page.questions;
              const ci = qs.findIndex(x => x.id === q.id);
              const nq = qs.slice(ci + 1).find(x => !(state.stepCounts[x.id] > 0) && !state.skipped[x.id]);
              if (nq) render(false, nq.id);
              else if (state.pageIdx < EXAM.pages.length - 1) { state.pageIdx++; render(true); }
              else render(false);
            };
          }
          rightPane.appendChild(card);
        });
      }

      const nav = document.createElement("div");
      nav.className = "page-footer-nav";
      nav.innerHTML = `
        <button type="button" class="btn" id="prev-p" ${state.pageIdx === 0 ? "disabled" : ""}>← Previous Page</button>
        <span style="color:var(--muted);font-size:12.5px;">Page ${page.page} of ${EXAM.pages.length}</span>
        <button type="button" class="btn primary" id="next-p" ${state.pageIdx === EXAM.pages.length - 1 ? "disabled" : ""}>Next Page →</button>
      `;
      rightPane.appendChild(nav);
      nav.querySelector("#prev-p").onclick = () => { if (state.pageIdx > 0) { state.pageIdx--; render(true); } };
      nav.querySelector("#next-p").onclick = () => { if (state.pageIdx < EXAM.pages.length - 1) { state.pageIdx++; render(true); } };

      if (!resetScroll && !pageChanged) rightPane.scrollTop = prevRight;
      if (focusQid) {
        if (focusQid.startsWith("ans:")) {
          const qid = focusQid.slice(4);
          const target = document.getElementById("ans-" + qid) || document.getElementById("exp-" + qid) || document.getElementById("card-" + qid);
          if (target) {
            target.scrollIntoView({ behavior: "smooth", block: "center" });
            target.classList.add("ans-flash");
            setTimeout(() => target.classList.remove("ans-flash"), 950);
          }
        } else {
          const el = document.getElementById("card-" + focusQid);
          if (el) el.scrollIntoView({ behavior: "smooth", block: "nearest" });
        }
      }
    }

    const btnSkipOos = document.getElementById("btn-skip-oos");
    if (EXAM.pages.some(p => p.questions.some(q => !q.inSlides))) {
      btnSkipOos.style.display = "";
      btnSkipOos.onclick = () => {
        EXAM.pages.forEach(p => p.questions.forEach(q => {
          if (!q.inSlides) { state.skipped[q.id] = true; state.stepCounts[q.id] = 999; }
        }));
        saveState(); render(false);
      };
    }

    document.getElementById("zoom-in").onclick = () => { zoomPct = (zoomPct === null ? 115 : Math.min(240, zoomPct + 20)); applyZoom(); };
    document.getElementById("zoom-out").onclick = () => { zoomPct = (zoomPct === null ? 85 : Math.max(50, zoomPct - 20)); applyZoom(); };
    document.getElementById("zoom-fit").onclick = () => { zoomPct = null; applyZoom(); };
    document.getElementById("btn-reveal-page").onclick = () => {
      EXAM.pages[state.pageIdx].questions.forEach(q => { state.stepCounts[q.id] = 999; });
      saveState(); render(false);
    };
    document.getElementById("btn-reset").onclick = () => {
      if (confirm("Reset progress and 2-hour timer for this exam?")) {
        state.stepCounts = {}; state.grades = {}; state.skipped = {};
        state.remainingSec = 7200; state.timerPaused = false; renderTimer(); saveState(); render(false);
      }
    };
    document.getElementById("btn-theme").onclick = () => {
      const c = document.documentElement.getAttribute("data-theme");
      document.documentElement.setAttribute("data-theme", c === "dark" ? "light" : "dark");
    };
    const slideModal = document.getElementById("slide-modal");
    const smTitle = document.getElementById("sm-title");
    const smBody = document.getElementById("sm-body");
    function openSlideModal(title, items) {
      smTitle.textContent = "📖 " + title;
      smBody.innerHTML = "";
      (items || []).forEach(it => {
        const src = SLIDE_IMAGES[it.key];
        if (!src) return;
        const cap = document.createElement("div");
        cap.className = "slide-caption";
        cap.textContent = it.label;
        const im = document.createElement("img");
        im.src = src; im.alt = it.label;
        smBody.appendChild(cap);
        smBody.appendChild(im);
      });
      slideModal.classList.add("open");
    }
    document.getElementById("sm-close").onclick = () => slideModal.classList.remove("open");
    slideModal.onclick = (e) => { if (e.target === slideModal) slideModal.classList.remove("open"); };

    document.addEventListener("keydown", e => {
      if (e.key === "Escape") { slideModal.classList.remove("open"); return; }
      if (document.activeElement && document.activeElement.tagName === "INPUT") return;
      if (e.key === "ArrowRight" && state.pageIdx < EXAM.pages.length - 1) { state.pageIdx++; render(true); }
      if (e.key === "ArrowLeft" && state.pageIdx > 0) { state.pageIdx--; render(true); }
    });
    render(true);
  </script>
</body>
</html>
'''

INDEX_TEMPLATE = r'''<!DOCTYPE html>
<html lang="en" data-theme="dark">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Design of Compilers (CSE439s) — Dr. Sahar Final Exams</title>
  <style>
    :root {
      --bg: #0f172a; --surface: #1e293b; --border: #334155;
      --text: #f1f5f9; --muted: #94a3b8; --accent: #38bdf8;
      --accent-soft: rgba(56,189,248,0.14);
    }
    * { box-sizing: border-box; }
    body {
      margin: 0; padding: 32px 20px 60px; background: var(--bg); color: var(--text);
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Inter, sans-serif;
    }
    .wrap { max-width: 980px; margin: 0 auto; }
    h1 { margin: 0 0 6px; font-size: 25px; }
    .sub { color: var(--muted); margin: 0 0 26px; font-size: 14px; }
    h2 {
      font-size: 15px; text-transform: uppercase; letter-spacing: 0.06em;
      color: var(--accent); margin: 24px 0 12px;
      border-bottom: 1px solid var(--border); padding-bottom: 6px;
    }
    .grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(260px, 1fr)); gap: 14px; }
    a.card {
      display: block; text-decoration: none; color: inherit;
      background: var(--surface); border: 1px solid var(--border);
      border-radius: 12px; padding: 15px 17px;
      transition: transform 0.14s ease, border-color 0.14s ease;
    }
    a.card:hover { transform: translateY(-2px); border-color: var(--accent); }
    .card-top { display: flex; justify-content: space-between; align-items: center; margin-bottom: 7px; }
    .order-tag { font-size: 11px; font-weight: 800; padding: 2px 8px; border-radius: 999px; background: var(--accent-soft); color: var(--accent); }
    .card-title { font-size: 15.5px; font-weight: 700; margin: 0 0 5px; }
    .card-meta { font-size: 12.5px; color: var(--muted); }
    .vid-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(290px, 1fr)); gap: 14px; margin-bottom: 24px; }
    .vid-card {
      background: var(--surface); border: 1px solid rgba(56,189,248,0.35);
      border-radius: 12px; padding: 14px; display: flex; flex-direction: column; gap: 8px;
    }
    .vid-card video { width: 100%; border-radius: 8px; background: #040914; border: 1px solid var(--border); aspect-ratio: 16/9; }
    @keyframes fireGlow {
      0%, 100% { box-shadow: 0 0 18px rgba(249,115,22,0.35), inset 0 0 14px rgba(251,191,36,0.08); border-color: rgba(249,115,22,0.75); }
      50% { box-shadow: 0 0 32px rgba(255,69,0,0.6), inset 0 0 22px rgba(251,191,36,0.16); border-color: #fbbf24; }
    }
    @keyframes fireBob { 0%, 100% { transform: scale(1) rotate(-3deg); } 50% { transform: scale(1.16) rotate(4deg); } }
    .fire-banner {
      display: block; text-decoration: none; color: inherit; margin-bottom: 22px;
      border-radius: 14px; padding: 17px 20px; border: 1.5px solid rgba(249,115,22,0.75);
      background: linear-gradient(135deg, rgba(220,38,38,0.22), rgba(249,115,22,0.15) 55%, rgba(251,191,36,0.12));
      animation: fireGlow 2.4s ease-in-out infinite; transition: transform .16s ease;
    }
    .fire-banner:hover { transform: translateY(-2px); }
    .fire-ico { display: inline-block; animation: fireBob 1.5s ease-in-out infinite; }
  </style>
</head>
<body>
  <div class="wrap">
    <h1>Design of Compilers (CSE439s) — Final Exams</h1>
    <p class="sub">All 17 Dr. Sahar Final Exams (newest → oldest). Original exam pages on the left; interactive step-by-step solutions, HTML tables, and live SVG NFA/DFA simulators on the right.</p>
    <a class="card" href="algorithms.html" style="margin-bottom:14px;border-color:rgba(56,189,248,0.65);background:linear-gradient(135deg,rgba(56,189,248,0.18),rgba(16,185,129,0.14));box-shadow:0 0 22px rgba(56,189,248,0.22);">
      <div class="card-top">
        <span class="order-tag" style="background:linear-gradient(90deg,#0284c7,#10b981);color:#fff;">⚡ OFFICIAL SLIDE SCREENSHOTS · 7 ALGORITHMS</span>
        <span style="font-size:13px;font-weight:900;color:#38bdf8;">Open Algorithms Sheet →</span>
      </div>
      <div class="card-title" style="font-size:17.5px;color:#f8fafc;">⚡ All Compilers Exam Algorithms (Slide Screenshots + 5-Sec Hooks)</div>
      <div class="card-meta" style="color:#bae6fd;">Left Recursion Removal, Unified LL(1) + AST, LL(1) Table (Slide 35), SLR(1) Conditions &amp; Algorithm, FIRST &amp; FOLLOW — exact lecture slide images + verbatim pseudocode.</div>
    </a>
    <a class="fire-banner" href="hot_questions.html">
      <div class="card-top">
        <span class="order-tag" style="background:linear-gradient(90deg,#dc2626,#f97316);color:#fff;">🔥 INFERNO RANKING · MOST → LEAST REPEATED</span>
        <span style="font-size:13px;font-weight:900;color:#fbbf24;">Open Fire Index →</span>
      </div>
      <div class="card-title" style="font-size:17.5px;color:#fff7ed;"><span class="fire-ico">🔥</span> Most Repeated Final Exam Questions (15× down to 2×)</div>
      <div class="card-meta" style="color:#fed7aa;">Ranked across all 17 Dr. Sahar Finals with exact repeat counts, real exam screenshots, and slide-verified answers directly below every question.</div>
    </a>
    <h2>🎬 English Video Explanations (1080p · Animated)</h2>
    <div class="vid-grid">
      <div class="vid-card">
        <div class="card-top"><span class="order-tag">VIDEO 1 · 6:58</span><span class="card-meta">Ch 5 · LR(0) NFA → DFA</span></div>
        <div class="card-title">Fast LR(0) Item NFA &amp; Direct LR(0) DFA</div>
        <div class="card-meta">Applied live to Fall 2023 Final Q4(b): A → (S)|(B]</div>
        <video controls preload="metadata">
          <source src="videos/LR0_NFA_to_DFA_Fall2023_Q4_Explainer.mp4" type="video/mp4" />
          <track kind="subtitles" src="videos/LR0_NFA_to_DFA_Fall2023_Q4_Explainer.vtt" srclang="en" label="English" default />
        </video>
      </div>
      <div class="vid-card">
        <div class="card-top"><span class="order-tag">VIDEO 2 · 6:28</span><span class="card-meta">Ch 5 · Fall 25, 24 &amp; 22</span></div>
        <div class="card-title">Fast LR(0) NFA &amp; DFA: Fall 25, 24 &amp; 22</div>
        <div class="card-meta">All 3 newest finals solved step-by-step (8, 12 &amp; 5 DFA states)</div>
        <video controls preload="metadata">
          <source src="videos/LR0_NFA_to_DFA_Fall25_24_22_Explainer.mp4" type="video/mp4" />
          <track kind="subtitles" src="videos/LR0_NFA_to_DFA_Fall25_24_22_Explainer.vtt" srclang="en" label="English" default />
        </video>
      </div>
      <div class="vid-card">
        <div class="card-top"><span class="order-tag">VIDEO 3 · 5:53</span><span class="card-meta">Ch 4–5 · 5-Sec Hooks</span></div>
        <div class="card-title">All 5 High-Yield Compilers Exam Algorithms</div>
        <div class="card-meta">Left Recursion, FIRST/FOLLOW, LL(1) Table, SLR(1) &amp; AST Mod</div>
        <video controls preload="metadata">
          <source src="videos/Compilers_Exam_Algorithms_Explainer.mp4" type="video/mp4" />
          <track kind="subtitles" src="videos/Compilers_Exam_Algorithms_Explainer.vtt" srclang="en" label="English" default />
        </video>
      </div>
    </div>
    <h2>Dr. Sahar Final Exams (Newest → Oldest)</h2>
    <div class="grid">__CARDS__</div>
    <h2>📝 Previous Student Exam Solutions</h2>
    <div style="margin-top:12px;">
      <a class="card" href="student_solutions.html" style="border-color:rgba(34,197,94,0.55);background:linear-gradient(135deg,rgba(34,197,94,0.12),rgba(56,189,248,0.10));">
        <div class="card-top">
          <span class="order-tag" style="background:rgba(34,197,94,0.2);color:#22c55e;">SEPARATE INDEX · AUDITED &amp; CORRECTED</span>
          <span style="font-size:12.5px;font-weight:800;color:var(--accent);">Open Portal →</span>
        </div>
        <div class="card-title">📝 Previous Student Exam Solutions (11 PDFs · 93 Pages Audited)</div>
        <div class="card-meta">Every page of all previous Dr. Sahar student solutions (Fall 2024 → Fall 2012) visually audited against official lecture slides, with every mistake flagged &amp; corrected on paper.</div>
      </a>
    </div>
  </div>
</body>
</html>
'''

def match_question_video(slug: str, q: dict):
    qid = str(q.get("id", "")).lower()
    pr = (q.get("prompt", "") or "").lower()
    ex = (q.get("explanation", "") or "").lower()
    # 1. Exact exam LR(0) NFA / DFA videos
    if slug == "final_fall_2025" and qid in ("q4b", "q4c"):
        return {"src": "../videos/LR0_NFA_to_DFA_Fall25_24_22_Explainer.mp4", "vtt": "../videos/LR0_NFA_to_DFA_Fall25_24_22_Explainer.vtt", "title": "Fall 2025 Q4(b)–(c): Fast LR(0) NFA & Direct 8-State DFA", "start": 38}
    if slug == "final_fall_2024" and qid in ("q4b1", "q4b2"):
        st = 129 if qid == "q4b1" else 192
        return {"src": "../videos/LR0_NFA_to_DFA_Fall25_24_22_Explainer.mp4", "vtt": "../videos/LR0_NFA_to_DFA_Fall25_24_22_Explainer.vtt", "title": "Fall 2024 Q4(b)(1)–(2): Expression LR(0) NFA & 12-State DFA", "start": st}
    if slug == "final_fall_2023" and ("lr(0)" in pr and ("nfa" in pr or "dfa" in pr)):
        return {"src": "../videos/LR0_NFA_to_DFA_Fall2023_Q4_Explainer.mp4", "vtt": "../videos/LR0_NFA_to_DFA_Fall2023_Q4_Explainer.vtt", "title": "Fall 2023 Q4(b): Fast LR(0) NFA & Direct LR(0) DFA", "start": 0}
    if slug == "final_fall_2022" and qid in ("q4b_1", "q4b_2"):
        return {"src": "../videos/LR0_NFA_to_DFA_Fall25_24_22_Explainer.mp4", "vtt": "../videos/LR0_NFA_to_DFA_Fall25_24_22_Explainer.vtt", "title": "Fall 2022 Q4(b)(1)–(2): A → bAc|ε LR(0) NFA & 5-State DFA", "start": 271}
    # 2. Other exams LR(0) NFA/DFA
    if "lr(0)" in pr and ("nfa" in pr or "dfa" in pr):
        return {"src": "../videos/LR0_NFA_to_DFA_Fall2023_Q4_Explainer.mp4", "vtt": "../videos/LR0_NFA_to_DFA_Fall2023_Q4_Explainer.vtt", "title": "Fast LR(0) NFA & Direct LR(0) DFA Method", "start": 0}
    # 3. High-Yield Exam Algorithms
    if "left recursion" in pr and ("algorithm" in pr or "general" in pr or "eliminat" in pr):
        return {"src": "../videos/Compilers_Exam_Algorithms_Explainer.mp4", "vtt": "../videos/Compilers_Exam_Algorithms_Explainer.vtt", "title": "Algorithm #1: General Left Recursion Removal (Slide Hook)", "start": 32}
    if ("algorithm" in pr or "rules" in pr) and ("first" in pr or "follow" in pr):
        return {"src": "../videos/Compilers_Exam_Algorithms_Explainer.mp4", "vtt": "../videos/Compilers_Exam_Algorithms_Explainer.vtt", "title": "Algorithms #2 & #3: FIRST ('Dominoes') & FOLLOW Sets", "start": 116}
    if ("algorithm" in pr or "construct" in pr) and "ll(1)" in pr and "table" in pr and "m[" in (pr + ex):
        return {"src": "../videos/Compilers_Exam_Algorithms_Explainer.mp4", "vtt": "../videos/Compilers_Exam_Algorithms_Explainer.vtt", "title": "Algorithm #4: LL(1) Parsing Table Construction M[N, T]", "start": 185}
    if ("two conditions" in pr and "slr(1)" in pr) or ("syntax tree" in pr and "ll(1)" in pr and "modif" in pr):
        return {"src": "../videos/Compilers_Exam_Algorithms_Explainer.mp4", "vtt": "../videos/Compilers_Exam_Algorithms_Explainer.vtt", "title": "Algorithm #5: Two SLR(1) Conditions & Bonus LL(1) AST Mod", "start": 243}
    return None

def main():
    os.makedirs(os.path.join(BASE_OUT, "finals"), exist_ok=True)
    exams = [json.load(open(p, encoding="utf-8")) for p in sorted(glob.glob(os.path.join(DATA_DIR, "*.json")))]
    exams.sort(key=lambda x: x["order"])

    cards = []
    for e in exams:
        safe = e["term"].replace(" ", "_").replace("(", "").replace(")", "")
        fname = f"{e['order']:02d}_Final_{safe}.html"
        out_path = os.path.join(BASE_OUT, "finals", fname)

        emb = copy.deepcopy(e)
        exam_slides = {}
        for pg in emb["pages"]:
            img_path = os.path.normpath(os.path.join(BASE_OUT, "finals", pg["image"]))
            with open(img_path, "rb") as f:
                pg["image"] = "data:image/jpeg;base64," + base64.b64encode(f.read()).decode("ascii")
            for hw in pg.get("handwrittenNotes", []):
                hw_path = os.path.normpath(os.path.join(BASE_OUT, "finals", hw["image"]))
                with open(hw_path, "rb") as hf:
                    hw["image"] = "data:image/jpeg;base64," + base64.b64encode(hf.read()).decode("ascii")
            for q in pg.get("questions", []):
                # Extract slides from BOTH slideRef AND inline mentions in explanation!
                parsed = parse_slide_refs(q.get("slideRef", ""))
                inline_parsed = parse_slide_refs(q.get("explanation", ""))
                seen_k = set()
                skeys = []
                for ch, part, sl, lbl in parsed:
                    key = f"c{ch}_p{part}_s{sl:02d}"
                    if key not in exam_slides:
                        b64 = get_slide_b64(ch, part, sl)
                        if b64:
                            exam_slides[key] = b64
                    if key in exam_slides and key not in seen_k:
                        seen_k.add(key)
                        skeys.append({"key": key, "label": lbl})
                for ch, part, sl, lbl in inline_parsed:
                    key = f"c{ch}_p{part}_s{sl:02d}"
                    if key not in exam_slides:
                        b64 = get_slide_b64(ch, part, sl)
                        if b64:
                            exam_slides[key] = b64
                q["slideKeys"] = skeys
                vid = match_question_video(emb["slug"], q)
                if vid:
                    q["video"] = vid

        page_html = (
            EXAM_HTML_TEMPLATE
            .replace("__TITLE__", html.escape(e["title"]))
            .replace("__EXAM_JSON__", json.dumps(emb, ensure_ascii=False))
            .replace("__SLIDES_JSON__", json.dumps(exam_slides, ensure_ascii=False))
        )
        open(out_path, "w", encoding="utf-8").write(page_html)
        mb = os.path.getsize(out_path) / (1024 * 1024)
        q_cnt = sum(len(p["questions"]) for p in e["pages"])
        not_in = sum(1 for p in e["pages"] for q in p["questions"] if not q.get("inSlides", True))
        print(f"Wrote {fname} ({mb:.2f} MB, {len(e['pages'])}p, {q_cnt} Qs)")
        cards.append(f'''<a class="card" href="finals/{fname}">
          <div class="card-top"><span class="order-tag">#{e["order"]}</span><span class="card-meta">{len(e["pages"])} pages</span></div>
          <div class="card-title">{html.escape(e["title"])}</div>
          <div class="card-meta">{q_cnt} questions · {q_cnt - not_in} in slides{f" · {not_in} outside slides" if not_in else ""}</div>
        </a>''')

    idx_path = os.path.join(BASE_OUT, "index.html")
    open(idx_path, "w", encoding="utf-8").write(INDEX_TEMPLATE.replace("__CARDS__", "\n".join(cards)))
    print(f"Wrote {idx_path} ({len(exams)} exams)")

if __name__ == "__main__":
    main()
