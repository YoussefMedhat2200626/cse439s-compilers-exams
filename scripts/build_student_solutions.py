#!/usr/bin/env python3
"""Build standalone audited Student Solutions HTML pages + dedicated student_solutions.html portal."""
import base64
import glob
import io
import json
import os
import textwrap
from PIL import Image, ImageDraw, ImageFont

AUDIT_DIR = "/home/goldest/.gemini/antigravity/brain/0672d645-24f1-4637-847d-eb076187428e/scratch/student_sol_audits"
OUT_ROOT = "/media/goldest/DATA_273G/compfinals/Design of Compilers_CSE439s/Interactive_Exams"
SOL_OUT = os.path.join(OUT_ROOT, "student_solutions")
ASSETS_DIR = os.path.join(SOL_OUT, "assets")
os.makedirs(SOL_OUT, exist_ok=True)

PAGE_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en" data-theme="dark">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>__TITLE__ — Audited Student Solution</title>
  <style>
    :root {
      --bg: #0f172a; --surface: #1e293b; --surface-2: #263348; --code-bg: #0b1120;
      --border: #334155; --text: #f1f5f9; --muted: #94a3b8;
      --accent: #38bdf8; --accent-soft: rgba(56,189,248,0.14);
      --green: #22c55e; --green-soft: rgba(34,197,94,0.15);
      --red: #ef4444; --red-soft: rgba(239,68,68,0.15);
      --amber: #f59e0b; --amber-soft: rgba(245,158,11,0.16);
      --shadow: 0 4px 20px rgba(0,0,0,0.35);
    }
    [data-theme="light"] {
      --bg: #f1f5f9; --surface: #ffffff; --surface-2: #f8fafc; --code-bg: #f1f5f9;
      --border: #cbd5e1; --text: #0f172a; --muted: #475569;
      --accent: #0284c7; --accent-soft: rgba(2,132,199,0.12);
      --green: #16a34a; --green-soft: rgba(22,163,74,0.12);
      --red: #dc2626; --red-soft: rgba(220,38,38,0.12);
      --amber: #d97706; --amber-soft: rgba(217,119,6,0.14);
      --shadow: 0 2px 12px rgba(15,23,42,0.08);
    }
    * { box-sizing: border-box; }
    html, body { margin: 0; padding: 0; height: 100%; background: var(--bg); color: var(--text);
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; line-height: 1.5; }
    body { display: flex; flex-direction: column; overflow: hidden; }
    header {
      display: flex; align-items: center; justify-content: space-between; gap: 10px;
      padding: 10px 16px; background: var(--surface); border-bottom: 1px solid var(--border);
      flex-shrink: 0; flex-wrap: wrap;
    }
    .brand { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
    .nav-link {
      text-decoration: none; color: var(--accent); font-weight: 700; font-size: 12.5px;
      padding: 5px 10px; border-radius: 8px; background: var(--accent-soft); border: 1px solid transparent;
    }
    .nav-link:hover { border-color: var(--accent); }
    .nav-link.green { color: var(--green); background: var(--green-soft); }
    .nav-link.green:hover { border-color: var(--green); }
    h1 { margin: 0; font-size: 15.5px; font-weight: 800; }
    .controls { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
    .pill {
      font-size: 12px; font-weight: 700; padding: 4px 10px; border-radius: 999px;
      border: 1px solid var(--border); background: var(--surface-2);
    }
    .pill.ok { color: var(--green); border-color: rgba(34,197,94,0.4); background: var(--green-soft); }
    .pill.bad { color: var(--red); border-color: rgba(239,68,68,0.45); background: var(--red-soft); }
    .btn {
      border: 1px solid var(--border); background: var(--surface-2); color: var(--text);
      padding: 6px 11px; border-radius: 8px; font-size: 12.5px; font-weight: 600; cursor: pointer;
    }
    .btn:hover { border-color: var(--accent); color: var(--accent); }
    .btn.primary { background: var(--accent); color: #0b1120; border-color: var(--accent); font-weight: 800; }
    .btn:disabled { opacity: 0.4; cursor: not-allowed; }
    .page-bar {
      display: flex; align-items: center; justify-content: space-between; gap: 10px;
      padding: 8px 16px; background: var(--surface-2); border-bottom: 1px solid var(--border);
      flex-shrink: 0; flex-wrap: wrap;
    }
    .page-tabs { display: flex; align-items: center; gap: 6px; flex-wrap: wrap; }
    .page-tab {
      border: 1px solid var(--border); background: var(--surface); color: var(--muted);
      padding: 5px 11px; border-radius: 8px; font-size: 12.5px; font-weight: 700; cursor: pointer;
      display: inline-flex; align-items: center; gap: 6px;
    }
    .page-tab.active { background: var(--accent); color: #0b1120; border-color: var(--accent); }
    .dot { width: 8px; height: 8px; border-radius: 50%; display: inline-block; }
    .dot.correct { background: var(--green); }
    .dot.minor_fixes { background: var(--amber); }
    .dot.has_mistakes { background: var(--red); }
    .page-tab.active .dot { outline: 2px solid #0b1120; }
    .zoom-controls { display: flex; align-items: center; gap: 6px; }
    main { flex: 1; min-height: 0; display: grid; grid-template-columns: 1.08fr 0.92fr; overflow: hidden; }
    @media (max-width: 960px) {
      body { overflow: auto; }
      main { grid-template-columns: 1fr; overflow: visible; }
      .left-pane, .right-pane { overflow: visible; height: auto; }
    }
    .left-pane {
      background: #0b1120; border-right: 1px solid var(--border);
      overflow: auto; padding: 16px; display: flex; flex-direction: column; align-items: center;
    }
    [data-theme="light"] .left-pane { background: #e2e8f0; }
    .page-img { display: block; max-width: 100%; height: auto; border-radius: 8px; box-shadow: var(--shadow); background: #fff; }
    .right-pane { overflow-y: auto; padding: 16px 18px 40px; display: flex; flex-direction: column; gap: 12px; }
    .verdict-card {
      border-radius: 12px; padding: 14px 16px; border: 1.5px solid var(--border);
      background: var(--surface); box-shadow: var(--shadow);
    }
    .verdict-card.correct { border-color: var(--green); }
    .verdict-card.minor_fixes { border-color: var(--amber); }
    .verdict-card.has_mistakes { border-color: var(--red); }
    .v-top { display: flex; align-items: center; justify-content: space-between; gap: 8px; flex-wrap: wrap; margin-bottom: 6px; }
    .v-badge { font-size: 12.5px; font-weight: 800; padding: 3px 10px; border-radius: 999px; }
    .v-badge.correct { background: var(--green-soft); color: var(--green); }
    .v-badge.minor_fixes { background: var(--amber-soft); color: var(--amber); }
    .v-badge.has_mistakes { background: var(--red-soft); color: var(--red); }
    .v-qs { font-size: 12.5px; font-weight: 700; color: var(--accent); }
    .v-sum { font-size: 13.5px; color: var(--text); margin: 4px 0 0; }
    .item-card {
      background: var(--surface); border: 1px solid var(--border); border-radius: 11px;
      padding: 13px 15px; box-shadow: var(--shadow);
    }
    .item-card.ok { border-left: 4px solid var(--green); }
    .item-card.bad { border-left: 4px solid var(--red); }
    .item-head { display: flex; align-items: center; justify-content: space-between; gap: 8px; margin-bottom: 6px; }
    .item-q { font-weight: 800; font-size: 14px; color: var(--accent); }
    .item-st { font-size: 11.5px; font-weight: 800; padding: 2px 9px; border-radius: 999px; }
    .item-st.ok { background: var(--green-soft); color: var(--green); }
    .item-st.bad { background: var(--red-soft); color: var(--red); }
    .item-note { font-size: 13.5px; color: var(--text); white-space: pre-wrap; }
    .mistake-box {
      margin-top: 6px; padding: 8px 11px; border-radius: 8px;
      background: var(--red-soft); border: 1px solid rgba(239,68,68,0.35);
      font-size: 13px; color: var(--text); white-space: pre-wrap;
    }
    .corr-box {
      margin-top: 8px; padding: 8px 11px; border-radius: 8px;
      background: var(--green-soft); border: 1px solid rgba(34,197,94,0.38);
      font-size: 13px; color: var(--text); white-space: pre-wrap;
    }
    .lbl-bad { font-weight: 800; color: var(--red); display: block; margin-bottom: 2px; font-size: 11.5px; text-transform: uppercase; }
    .lbl-ok { font-weight: 800; color: var(--green); display: block; margin-bottom: 2px; font-size: 11.5px; text-transform: uppercase; }
    .page-footer { display: flex; justify-content: space-between; align-items: center; padding-top: 8px; border-top: 1px solid var(--border); margin-top: 6px; }
  </style>
</head>
<body>
  <header>
    <div class="brand">
      <a class="nav-link" href="../student_solutions.html">← Student Solutions</a>
      <a class="nav-link" href="../index.html">All Exams</a>
      <a class="nav-link green" href="../finals/__EXAM_FILE__">📖 Official Slide-Based Solution</a>
      <h1>__TITLE__</h1>
    </div>
    <div class="controls">
      <span class="pill" id="summary-pill"></span>
      <button class="btn" id="btn-mistakes-only" type="button">Filter: All Pages</button>
      <button class="btn" id="btn-theme" type="button">Light / Dark</button>
    </div>
  </header>
  <div class="page-bar">
    <div class="page-tabs" id="page-tabs"></div>
    <div class="zoom-controls">
      <button class="btn" id="zoom-out" type="button">−</button>
      <span style="font-size:12px;color:var(--muted);min-width:36px;text-align:center;" id="zoom-label">Fit</span>
      <button class="btn" id="zoom-in" type="button">+</button>
      <button class="btn" id="zoom-fit" type="button">Fit</button>
    </div>
  </div>
  <main>
    <section class="left-pane" id="left-pane">
      <img id="sol-img" class="page-img" src="" alt="Student solution page" />
    </section>
    <section class="right-pane" id="right-pane"></section>
  </main>
  <script>
    const DATA = __DATA_JSON__;
    let pageIdx = 0;
    let zoomPct = null;
    let onlyIssues = false;
    const leftPane = document.getElementById("left-pane");
    const rightPane = document.getElementById("right-pane");
    const solImg = document.getElementById("sol-img");
    const pageTabs = document.getElementById("page-tabs");
    const zoomLabel = document.getElementById("zoom-label");
    const sumPill = document.getElementById("summary-pill");

    function esc(s) { return String(s || "").replace(/[&<>"]/g, c => ({ "&":"&amp;", "<":"&lt;", ">":"&gt;", '"':"&quot;" }[c])); }
    function applyZoom() {
      if (zoomPct === null) { solImg.style.width = "100%"; solImg.style.maxWidth = "100%"; zoomLabel.textContent = "Fit"; }
      else { solImg.style.maxWidth = "none"; solImg.style.width = zoomPct + "%"; zoomLabel.textContent = zoomPct + "%"; }
    }
    const mistakeItems = DATA.pages.reduce((a, p) => a + (p.items || []).filter(i => !i.ok).length, 0);
    sumPill.className = "pill " + (mistakeItems ? "bad" : "ok");
    sumPill.textContent = mistakeItems ? `🔧 ${mistakeItems} mistake${mistakeItems === 1 ? "" : "s"} / fix${mistakeItems === 1 ? "" : "es"} found` : "✓ All pages verified correct";

    function render() {
      const p = DATA.pages[pageIdx];
      solImg.src = p.image;
      solImg.alt = `${DATA.title} — Page ${p.page}`;
      leftPane.scrollTop = 0; rightPane.scrollTop = 0;
      applyZoom();

      pageTabs.innerHTML = "";
      DATA.pages.forEach((pg, idx) => {
        if (onlyIssues && pg.status === "correct") return;
        const b = document.createElement("button");
        b.type = "button";
        b.className = "page-tab" + (idx === pageIdx ? " active" : "");
        b.innerHTML = `Page ${pg.page} <span class="dot ${pg.status}"></span>`;
        b.onclick = () => { pageIdx = idx; render(); };
        pageTabs.appendChild(b);
      });

      const vText = p.status === "correct" ? "✓ Verified Correct" : (p.status === "minor_fixes" ? "⚠️ Minor Fixes / Polish" : "✗ Mistakes Found — Corrected Below");
      rightPane.innerHTML = `
        <div class="verdict-card ${p.status}">
          <div class="v-top">
            <span class="v-badge ${p.status}">${vText}</span>
            <span class="v-qs">Covers: ${esc(p.questionsCovered || "—")}</span>
          </div>
          <p class="v-sum">${esc(p.summary || "")}</p>
        </div>
      `;

      (p.items || []).forEach(it => {
        const card = document.createElement("div");
        card.className = "item-card " + (it.ok ? "ok" : "bad");
        if (it.ok) {
          card.innerHTML = `
            <div class="item-head"><span class="item-q">${esc(it.q)}</span><span class="item-st ok">✓ Correct</span></div>
            <div class="item-note">${esc(it.note || "Verified against official lecture slides.")}</div>`;
        } else {
          card.innerHTML = `
            <div class="item-head"><span class="item-q">${esc(it.q)}</span><span class="item-st bad">✗ Needs Correction</span></div>
            <div class="mistake-box"><span class="lbl-bad">Student Mistake</span>${esc(it.mistake || "")}</div>
            <div class="corr-box"><span class="lbl-ok">Slide-Verified Correction</span>${esc(it.correction || "")}</div>`;
        }
        rightPane.appendChild(card);
      });

      const nav = document.createElement("div");
      nav.className = "page-footer";
      nav.innerHTML = `
        <button type="button" class="btn" id="prev-p" ${pageIdx === 0 ? "disabled" : ""}>← Previous Page</button>
        <span style="font-size:12.5px;color:var(--muted);">Page ${p.page} of ${DATA.pages.length}</span>
        <button type="button" class="btn primary" id="next-p" ${pageIdx === DATA.pages.length - 1 ? "disabled" : ""}>Next Page →</button>`;
      rightPane.appendChild(nav);
      nav.querySelector("#prev-p").onclick = () => { if (pageIdx > 0) { pageIdx--; render(); } };
      nav.querySelector("#next-p").onclick = () => { if (pageIdx < DATA.pages.length - 1) { pageIdx++; render(); } };
    }

    document.getElementById("btn-mistakes-only").onclick = (e) => {
      onlyIssues = !onlyIssues;
      e.target.textContent = onlyIssues ? "Filter: Issues Only" : "Filter: All Pages";
      if (onlyIssues && DATA.pages[pageIdx].status === "correct") {
        const idx = DATA.pages.findIndex(p => p.status !== "correct");
        if (idx >= 0) pageIdx = idx;
      }
      render();
    };
    document.getElementById("zoom-in").onclick = () => { zoomPct = (zoomPct === null ? 120 : Math.min(240, zoomPct + 20)); applyZoom(); };
    document.getElementById("zoom-out").onclick = () => { zoomPct = (zoomPct === null ? 85 : Math.max(50, zoomPct - 20)); applyZoom(); };
    document.getElementById("zoom-fit").onclick = () => { zoomPct = null; applyZoom(); };
    document.getElementById("btn-theme").onclick = () => {
      const c = document.documentElement.getAttribute("data-theme");
      document.documentElement.setAttribute("data-theme", c === "dark" ? "light" : "dark");
    };
    document.addEventListener("keydown", e => {
      if (e.key === "ArrowRight" && pageIdx < DATA.pages.length - 1) { pageIdx++; render(); }
      else if (e.key === "ArrowLeft" && pageIdx > 0) { pageIdx--; render(); }
    });
    render();
  </script>
</body>
</html>
"""

INDEX_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en" data-theme="dark">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>CSE439s — Audited Student Solutions Index</title>
  <style>
    :root {
      --bg: #0f172a; --surface: #1e293b; --surface-2: #263348; --border: #334155;
      --text: #f1f5f9; --muted: #94a3b8; --accent: #38bdf8; --accent-soft: rgba(56,189,248,0.14);
      --green: #22c55e; --green-soft: rgba(34,197,94,0.15);
      --red: #ef4444; --red-soft: rgba(239,68,68,0.15);
      --amber: #f59e0b; --amber-soft: rgba(245,158,11,0.15);
    }
    * { box-sizing: border-box; }
    body { margin: 0; padding: 28px 18px 50px; background: var(--bg); color: var(--text);
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }
    .wrap { max-width: 980px; margin: 0 auto; }
    .top-nav { display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap; margin-bottom: 18px; }
    .back { text-decoration: none; color: var(--accent); font-weight: 800; font-size: 13.5px;
      padding: 7px 14px; border-radius: 10px; background: var(--accent-soft); border: 1px solid rgba(56,189,248,0.35); }
    .back:hover { background: var(--accent); color: #0b1120; }
    h1 { margin: 0 0 6px; font-size: 26px; font-weight: 900; }
    .sub { color: var(--muted); font-size: 14px; margin: 0 0 22px; }
    .grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(290px, 1fr)); gap: 14px; }
    .card {
      background: var(--surface); border: 1px solid var(--border); border-radius: 14px;
      padding: 16px 18px; display: flex; flex-direction: column; gap: 10px;
      transition: transform .14s ease, border-color .14s ease;
    }
    .card:hover { transform: translateY(-2px); border-color: var(--accent); }
    .card-title { font-weight: 800; font-size: 15.5px; color: var(--text); }
    .meta { display: flex; gap: 7px; flex-wrap: wrap; font-size: 12px; font-weight: 700; }
    .tag { padding: 3px 9px; border-radius: 999px; background: var(--surface-2); color: var(--muted); border: 1px solid var(--border); }
    .tag.ok { background: var(--green-soft); color: var(--green); border-color: rgba(34,197,94,0.35); }
    .tag.bad { background: var(--red-soft); color: var(--red); border-color: rgba(239,68,68,0.4); }
    .actions { display: flex; gap: 8px; margin-top: auto; padding-top: 4px; }
    .btn-a {
      flex: 1; text-align: center; text-decoration: none; padding: 8px 10px; border-radius: 9px;
      font-size: 12.5px; font-weight: 800;
    }
    .btn-a.pri { background: var(--accent); color: #0b1120; }
    .btn-a.sec { background: var(--surface-2); color: var(--text); border: 1px solid var(--border); }
    .btn-a.sec:hover { border-color: var(--accent); color: var(--accent); }
  </style>
</head>
<body>
  <div class="wrap">
    <div class="top-nav">
      <a class="back" href="index.html">← Back to Official Slide-Based Exams (17 Finals)</a>
      <span class="tag">__TOTAL_SUMMARY__</span>
    </div>
    <h1>📝 Student Exam Solutions — Audited &amp; Corrected</h1>
    <p class="sub">Every page of all 11 previous Dr. Sahar Final Exam student solutions (Fall 2024 → Fall 2012) visually audited against the official lecture slides. Every mistake is flagged with its exact slide-verified correction.</p>
    <div class="grid">__CARDS__</div>
  </div>
</body>
</html>
"""

FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

def _wrap_px(draw, text, font, max_w):
    words = text.replace("\n", " \n ").split(" ")
    lines, cur = [], ""
    for w in words:
        if w == "\n":
            if cur: lines.append(cur)
            cur = ""
            continue
        if not w:
            continue
        cand = (cur + " " + w).strip() if cur else w
        if draw.textlength(cand, font=font) <= max_w:
            cur = cand
        else:
            if cur: lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines or [""]

def annotate_page_to_b64(path, mistakes):
    im = Image.open(path).convert("RGB")
    W, H = im.size
    scale = max(0.75, min(1.5, W / 1200.0))
    f_hdr = ImageFont.truetype(FONT_BOLD, int(22 * scale))
    f_b = ImageFont.truetype(FONT_BOLD, int(18 * scale))
    f_r = ImageFont.truetype(FONT_REG, int(17 * scale))
    pad = int(18 * scale)
    lh = int(24 * scale)

    if not mistakes:
        draw = ImageDraw.Draw(im)
        badge = "✓ VERIFIED CORRECT"
        tw = draw.textlength(badge, font=f_b)
        bx2 = W - pad
        bx1 = int(bx2 - tw - pad * 1.4)
        by1 = pad
        by2 = int(by1 + lh * 1.5)
        draw.rounded_rectangle([bx1, by1, bx2, by2], radius=int(10 * scale), fill=(22, 163, 74), outline=(255, 255, 255), width=max(2, int(2 * scale)))
        draw.text((bx1 + int(pad * 0.7), by1 + int(lh * 0.25)), badge, fill=(255, 255, 255), font=f_b)
        out_im = im
    else:
        tmp_draw = ImageDraw.Draw(im)
        max_w = W - pad * 3
        blocks = []
        hdr_h = int(42 * scale)
        body_h = pad
        for idx, m in enumerate(mistakes, 1):
            q_lbl = m.get("q", f"Fix {idx}")
            m_txt = (m.get("mistake") or "").strip()
            c_txt = (m.get("correction") or "").strip()
            m_lines = _wrap_px(tmp_draw, f"✗ [{q_lbl}] {m_txt}", f_b, max_w)
            c_lines = _wrap_px(tmp_draw, f"✓ Fix: {c_txt}", f_r, max_w) if c_txt else []
            blocks.append((m_lines, c_lines))
            body_h += (len(m_lines) + len(c_lines)) * lh + int(12 * scale)
        banner_h = hdr_h + body_h + int(8 * scale)
        out_im = Image.new("RGB", (W, banner_h + H), (255, 245, 245))
        out_im.paste(im, (0, banner_h))
        d = ImageDraw.Draw(out_im)
        # Red header bar
        d.rectangle([0, 0, W, hdr_h], fill=(220, 38, 38))
        n = len(mistakes)
        d.text((pad, int(9 * scale)), f"FIXES ON THIS PAGE ({n} mistake{'s' if n != 1 else ''} — Slide-Verified Corrections)", fill=(255, 255, 255), font=f_hdr)
        # Red bottom border separating banner from scan
        d.rectangle([0, banner_h - max(3, int(4 * scale)), W, banner_h], fill=(220, 38, 38))
        y = hdr_h + int(10 * scale)
        for m_lines, c_lines in blocks:
            for ln in m_lines:
                d.text((pad, y), ln, fill=(185, 28, 28), font=f_b)
                y += lh
            for ln in c_lines:
                d.text((pad + int(12 * scale), y), ln, fill=(21, 128, 61), font=f_r)
                y += lh
            y += int(10 * scale)

    buf = io.BytesIO()
    out_im.save(buf, format="JPEG", quality=86, optimize=True)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode("ascii")

def main():
    audit_files = sorted(glob.glob(os.path.join(AUDIT_DIR, "*.json")))
    if not audit_files:
        raise SystemExit("No audit JSON files found!")
    cards_html = []
    tot_pages = 0
    tot_mistakes = 0
    for af in audit_files:
        data = json.load(open(af))
        slug = data["slug"]
        pages_out = []
        sol_mistakes = 0
        for p in data["pages"]:
            img_path = os.path.join(ASSETS_DIR, slug, f"page-{p['page']}.jpg")
            p_copy = dict(p)
            page_mistakes = [it for it in p.get("items", []) if not it.get("ok", True)]
            p_copy["image"] = annotate_page_to_b64(img_path, page_mistakes)
            sol_mistakes += len(page_mistakes)
            pages_out.append(p_copy)
        tot_pages += len(pages_out)
        tot_mistakes += sol_mistakes
        payload = {
            "slug": slug,
            "title": data["title"],
            "examFile": data["examFile"],
            "pages": pages_out,
        }
        html = (
            PAGE_TEMPLATE
            .replace("__TITLE__", data["title"])
            .replace("__EXAM_FILE__", data["examFile"])
            .replace("__DATA_JSON__", json.dumps(payload, ensure_ascii=False))
        )
        out_fp = os.path.join(SOL_OUT, f"{slug}.html")
        with open(out_fp, "w", encoding="utf-8") as f:
            f.write(html)
        mb = os.path.getsize(out_fp) / (1024 * 1024)
        print(f"Wrote {slug}.html ({mb:.2f} MB, {len(pages_out)}p, {sol_mistakes} fixes)")

        badge = (f'<span class="tag bad">🔧 {sol_mistakes} mistake{"s" if sol_mistakes != 1 else ""} corrected</span>'
                 if sol_mistakes else '<span class="tag ok">✓ 100% verified correct</span>')
        cards_html.append(f"""
          <div class="card">
            <div class="card-title">{data['title']}</div>
            <div class="meta">
              <span class="tag">{len(pages_out)} pages</span>
              {badge}
            </div>
            <div class="actions">
              <a class="btn-a pri" href="student_solutions/{slug}.html">Open Audited PDF →</a>
              <a class="btn-a sec" href="finals/{data['examFile']}">Official Exam</a>
            </div>
          </div>""")

    idx_html = (
        INDEX_TEMPLATE
        .replace("__TOTAL_SUMMARY__", f"{len(audit_files)} Solutions · {tot_pages} Audited Pages · {tot_mistakes} Mistakes Corrected")
        .replace("__CARDS__", "\n".join(cards_html))
    )
    idx_path = os.path.join(OUT_ROOT, "student_solutions.html")
    with open(idx_path, "w", encoding="utf-8") as f:
        f.write(idx_html)
    print(f"Wrote {idx_path} ({len(audit_files)} solutions, {tot_pages} pages, {tot_mistakes} mistakes corrected)")

if __name__ == "__main__":
    main()
