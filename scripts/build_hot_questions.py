#!/usr/bin/env python3
"""Build hot_questions.html — Animated Fire Ranking of the Most Repeated Dr. Sahar Final Exam Questions."""
import base64
import glob
import html
import io
import json
import os
import re
from collections import defaultdict
from PIL import Image

DATA_DIR = "/home/goldest/.gemini/antigravity/brain/0672d645-24f1-4637-847d-eb076187428e/scratch/comp_exam_data"
BASE_OUT = "/media/goldest/DATA_273G/compfinals/Design of Compilers_CSE439s/Interactive_Exams"
OUT_HTML = os.path.join(BASE_OUT, "hot_questions.html")

RULES = [
    ("SLR(1) Parsing Algorithm", "Ch 5", lambda p, e: "slr(1)" in p and "parsing algorithm" in p),
    ("Construct SLR(1) Parsing Table & Verify SLR(1)", "Ch 5", lambda p, e: "slr(1)" in p and "parsing table" in p and "algorithm" not in p),
    ("Construct LR(0) DFA (Subset Construction)", "Ch 5", lambda p, e: "dfa" in p and "lr(0)" in p),
    ("Draw NFA of LR(0) Items", "Ch 5", lambda p, e: "nfa" in p and "lr(0)" in p),
    ("SLR(1) Parsing Stack & Actions Trace", "Ch 5", lambda p, e: ("slr(1)" in p or "slr" in p) and ("parsing stack" in p or "actions of" in p)),
    ("DFA State Minimization (Partition Refinement)", "Ch 2", lambda p, e: "minimal dfa" in p or "minimize" in p),
    ("Construct LL(1) Parsing Table", "Ch 4", lambda p, e: "ll(1)" in p and "parsing table" in p and "algorithm" not in p and "modify" not in p and "change" not in p),
    ("LL(1) Parsing Stack & Actions Trace", "Ch 4", lambda p, e: "ll(1)" in p and ("actions of" in p or "trace" in p or "recognize" in p) and "syntax tree" not in p and "algorithm" not in p),
    ("Compute FIRST & FOLLOW Sets", "Ch 4", lambda p, e: "first" in p and "follow" in p and "algorithm" not in p),
    ("General Left Recursion Removal Algorithm", "Ch 4", lambda p, e: "left recursion" in p and "algorithm" in p),
    ("Eliminate Left Recursion (Apply to Grammar)", "Ch 4", lambda p, e: "left recursion" in p and "algorithm" not in p),
    ("LL(1) Parsing Algorithm + Syntax-Tree Modifications", "Ch 4", lambda p, e: "ll(1)" in p and "syntax tree" in p and ("algorithm" in p or "modif" in p)),
    ("Algorithm for Constructing LL(1) Parsing Table (Slide 35)", "Ch 4", lambda p, e: "ll(1)" in p and "table" in p and "algorithm" in p),
    ("Translate Grammar to EBNF", "Ch 3", lambda p, e: "ebnf" in p and ("translate" in p or "rewrite" in p or "convert" in p) and "syntax diagram" not in p),
    ("Draw Syntax Diagrams for EBNF", "Ch 3", lambda p, e: "syntax diagram" in p),
    ("Write Recursive-Descent Parser Pseudocode", "Ch 3", lambda p, e: "recursive-descent" in p or "recursive descent" in p),
    ("Two Conditions for an SLR(1) Grammar", "Ch 5", lambda p, e: "two conditions" in p and "slr(1)" in p),
    ("Write LR(0) Items of a Grammar", "Ch 5", lambda p, e: "write the lr(0) items" in p or ("lr(0) items" in p and "nfa" not in p and "dfa" not in p)),
    ("Regular Expression Grammar: Leftmost Derivation", "Ch 3", lambda p, e: "leftmost derivation" in p and ("rexp" in p or "regular expression" in p)),
    ("Regular Expression Grammar: Prove Ambiguity", "Ch 3", lambda p, e: "ambiguous" in p and ("rexp" in p or "regular expression" in p or "this grammar" in p)),
    ("Regular Expression Grammar: Precedence & Parse Tree", "Ch 3", lambda p, e: "precedence" in p and ("rexp" in p or "regular expression" in p or "rewrite this grammar" in p)),
    ("Check if Grammar is LL(1) & Fix (Left Factor / Disambiguate)", "Ch 4", lambda p, e: ("is this grammar ll(1)" in p or "resulting grammar is ll(1)" in p or "make an ll(1)" in p or "make this grammar ll(1)" in p or "not ll(1)" in p)),
    ("Convert NFA to Regular Expression", "Ch 2", lambda p, e: ("nfa" in p and "regular expression" in p) or "write the shown nfa" in p),
    ("Write Regular Expression from Grammar / Language", "Ch 2", lambda p, e: "write a regular expression" in p),
    ("Write CFG from Regular Expression / Language", "Ch 2–3", lambda p, e: ("write a grammar" in p or "write cfg" in p) and ("regular expression" in p or "language" in p)),
    ("Algorithms for FIRST & FOLLOW Sets", "Ch 4", lambda p, e: "algorithm" in p and "first" in p and "follow" in p),
    ("LL(1) Syntax Tree Trace (3+4+5 with # Action Marker)", "Ch 4", lambda p, e: "syntax tree" in p and ("3+4+5" in p or "left associativity" in p or "actions of the ll(1)" in p)),
    ("Compare Top-Down (LL) vs Bottom-Up (LR) Parsing", "Ch 4–5", lambda p, e: "compare" in p or ("difference" in p and ("ll" in p or "lr" in p or "top-down" in p))),
    ("Dangling-Else Grammar (Ambiguity / LL(1) Fix)", "Ch 3–4", lambda p, e: "if-stmt" in p or "else" in p or "ietss" in p),
    ("Construct DFA / NFA from Language Description", "Ch 2", lambda p, e: ("draw a dfa" in p or "give an nfa" in p or "construct a dfa" in p or "construct an nfa" in p) and "lr(0)" not in p),
]


def group_prefix(num_str: str) -> str:
    """Return parent question group key: 'Q2a.3' -> '2a', '1f.2' -> '1f', 'Q3f' -> '3', 'q4b_1' -> '4b'."""
    s = re.sub(r"^q+", "", str(num_str or "").strip().lower())
    m = re.match(r"^(\d+[a-z]?)(?:\.\d+|_[0-9]+)$", s)
    if m:
        return m.group(1)
    m2 = re.match(r"^(\d+)[a-z]$", s)
    if m2:
        return m2.group(1)
    return s


def crop_full_question_b64(exam: dict, target_page: int, target_q: dict):
    """Crop the FULL parent question (including its grammar/stem, even if split across subparts or previous page)."""
    pages_by_no = {p["page"]: p for p in exam["pages"]}
    pg = pages_by_no.get(target_page)
    if not pg:
        return ""
    pref = group_prefix(target_q.get("number", target_q["id"]))
    same_grp = [q for q in pg["questions"] if group_prefix(q.get("number", q["id"])) == pref and q.get("imgBand")]
    band = target_q.get("imgBand")

    crops = []
    # Always prepend parent grammar/stem from previous page if the same question group started there (e.g. Q4a on P3 for Q4b..Q4f on P4)
    prev_pg = pages_by_no.get(target_page - 1)
    if prev_pg:
        prev_grp = [q for q in prev_pg["questions"] if group_prefix(q.get("number", q["id"])) == pref and q.get("imgBand")]
        if prev_grp:
            p_path = os.path.normpath(os.path.join(BASE_OUT, "finals", prev_pg["image"]))
            if os.path.exists(p_path):
                pim = Image.open(p_path).convert("RGB")
                pW, pH = pim.size
                py1 = max(0, int(((min(q["imgBand"][0] for q in prev_grp) - 1.5) / 100.0) * pH))
                py2 = min(pH, int(((max(q["imgBand"][1] for q in prev_grp) + 1.5) / 100.0) * pH))
                crops.append(pim.crop((int(pW * 0.04), py1, int(pW * 0.96), py2)))

    img_path = os.path.normpath(os.path.join(BASE_OUT, "finals", pg["image"]))
    if os.path.exists(img_path):
        im = Image.open(img_path).convert("RGB")
        W, H = im.size
        if same_grp and band:
            y1_pct = min(q["imgBand"][0] for q in same_grp)
            y2_pct = max(band[1], y1_pct + 10.0)
        elif band:
            y1_pct, y2_pct = float(band[0]), max(float(band[1]), float(band[0]) + 10.0)
        else:
            y1_pct, y2_pct = 0.0, 50.0
        y1 = max(0, int(((y1_pct - 1.5) / 100.0) * H))
        y2 = min(H, int(((y2_pct + 1.5) / 100.0) * H))
        crops.append(im.crop((int(W * 0.04), y1, int(W * 0.96), y2)))

    if not crops:
        return ""
    if len(crops) == 1:
        final_im = crops[0]
    else:
        tw = max(c.width for c in crops)
        resized = [c if c.width == tw else c.resize((tw, int(c.height * tw / c.width)), Image.LANCZOS) for c in crops]
        gap = 6
        th = sum(c.height for c in resized) + gap * (len(resized) - 1)
        final_im = Image.new("RGB", (tw, th), (249, 115, 22))
        y = 0
        for c in resized:
            final_im.paste(c, (0, y))
            y += c.height + gap

    if final_im.width > 1100:
        nh = int(final_im.height * (1100 / final_im.width))
        final_im = final_im.resize((1100, nh), Image.LANCZOS)
    buf = io.BytesIO()
    final_im.save(buf, format="JPEG", quality=82, optimize=True)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def extract_exam_renderer():
    src = open("/home/goldest/.gemini/antigravity/brain/0672d645-24f1-4637-847d-eb076187428e/scratch/build_comp_exams.py", encoding="utf-8").read()
    # Extract CSS from /* Real HTML Tables ... */ to </style> inside EXAM_HTML_TEMPLATE
    c1 = src.index("/* Real HTML Tables (replaces all ASCII tables!) */")
    c2 = src.index("</style>", c1)
    rich_css = src[c1:c2]
    # Extract JS from function esc(s) to just before function applyZoom()
    j1 = src.index("    function esc(s) {")
    j2 = src.index("    function applyZoom() {", j1)
    rich_js = "    const SLIDE_IMAGES = {};\n" + src[j1:j2]
    return rich_css, rich_js


def exam_filename(e: dict) -> str:
    safe = e["term"].replace(" ", "_").replace("(", "").replace(")", "")
    return f"finals/{e['order']:02d}_Final_{safe}.html"


def main():
    exams = [json.load(open(p, encoding="utf-8")) for p in sorted(glob.glob(os.path.join(DATA_DIR, "*.json")))]
    exams.sort(key=lambda x: x["order"])

    buckets = defaultdict(list)
    chapter_map = {}
    for ex in exams:
        ef = exam_filename(ex)
        for pg in ex["pages"]:
            for q in pg["questions"]:
                pr = (q.get("prompt", "") or "").lower()
                ep = (q.get("explanation", "") or "").lower()
                for name, ch, fn in RULES:
                    if fn(pr, ep):
                        chapter_map[name] = ch
                        buckets[name].append({
                            "order": ex["order"],
                            "examObj": ex,
                            "qObj": q,
                            "term": ex["term"],
                            "examFile": ef,
                            "page": pg["page"],
                            "pageImage": pg["image"],
                            "id": q["id"],
                            "number": q.get("number", q["id"]),
                            "prompt": q.get("prompt", ""),
                            "explanation": q.get("explanation", ""),
                            "lr0Nfa": q.get("lr0Nfa"),
                            "lr0Dfa": q.get("lr0Dfa"),
                            "answer": q.get("answer", ""),
                            "slideRef": q.get("slideRef", ""),
                            "imgBand": q.get("imgBand"),
                        })
                        break

    ranked = sorted(buckets.items(), key=lambda kv: (-len(kv[1]), kv[1][0]["order"]))
    max_cnt = len(ranked[0][1]) if ranked else 1

    items_payload = []
    for rank, (name, entries) in enumerate(ranked, 1):
        # Pick the newest entry that has an imgBand (or newest overall)
        rep = next((x for x in entries if x.get("imgBand")), entries[0])
        shot_b64 = crop_full_question_b64(rep["examObj"], rep["page"], rep["qObj"])
        seen_terms = []
        term_links = []
        for x in entries:
            if x["term"] not in seen_terms:
                seen_terms.append(x["term"])
                term_links.append({"term": x["term"], "href": x["examFile"]})
        cnt = len(entries)
        tier = "inferno" if cnt >= 10 else ("ultrahot" if cnt >= 5 else "high")
        items_payload.append({
            "rank": rank,
            "title": name,
            "chapter": chapter_map[name],
            "count": cnt,
            "pct": round(cnt / max_cnt * 100),
            "tier": tier,
            "repTerm": rep["term"],
            "repNum": re.sub(r"^[Qq]+", "", str(rep["number"])),
            "repHref": rep["examFile"],
            "slideRef": rep["slideRef"],
            "screenshot": shot_b64,
            "prompt": rep["prompt"],
            "explanation": rep["explanation"],
            "lr0Nfa": rep.get("lr0Nfa"),
            "lr0Dfa": rep.get("lr0Dfa"),
            "answer": rep["answer"],
            "exams": term_links,
        })

    rich_css, rich_js = extract_exam_renderer()
    html_doc = (
        HTML_TEMPLATE
        .replace("__RICH_CSS__", rich_css)
        .replace("__RICH_JS__", rich_js)
        .replace("__ITEMS_JSON__", json.dumps(items_payload, ensure_ascii=False))
    )
    with open(OUT_HTML, "w", encoding="utf-8") as f:
        f.write(html_doc)
    mb = os.path.getsize(OUT_HTML) / (1024 * 1024)
    print(f"Wrote {OUT_HTML} ({mb:.2f} MB, {len(items_payload)} ranked hot questions)")


HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en" data-theme="dark">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>🔥 Inferno Ranking — Most Repeated Compilers Final Questions</title>
<style>
  :root {
    --bg: #09070a; --surface: #141016; --surface-2: #1d151e; --code-bg: #0d0a10;
    --border: rgba(249,115,22,0.28); --text: #f8fafc; --muted: #b8a59e;
    --accent: #38bdf8; --accent-soft: rgba(56,189,248,0.14);
    --amber: #f59e0b; --amber-soft: rgba(245,158,11,0.15);
    --red: #ef4444; --red-soft: rgba(239,68,68,0.15);
    --green: #22c55e; --green-soft: rgba(34,197,94,0.15);
    --fire-1: #ff4500; --fire-2: #f97316; --fire-3: #fbbf24; --fire-glow: rgba(249,115,22,0.45);
    --cyan: #38bdf8;
  }
  * { box-sizing: border-box; }
  body {
    margin: 0; background: radial-gradient(circle at 50% 0%, #2a1008 0%, #0d070a 45%, #070508 100%);
    color: var(--text); font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Inter, sans-serif;
    line-height: 1.55; min-height: 100vh; overflow-x: hidden;
  }
  #emberCanvas {
    position: fixed; inset: 0; width: 100%; height: 100%; pointer-events: none; z-index: 0; opacity: 0.72;
  }
  .wrap { position: relative; z-index: 2; max-width: 1080px; margin: 0 auto; padding: 24px 18px 80px; }

  .top-nav {
    display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap;
    margin-bottom: 18px;
  }
  .back-btn {
    text-decoration: none; color: #fed7aa; font-weight: 800; font-size: 13.5px;
    padding: 8px 15px; border-radius: 10px; background: rgba(249,115,22,0.16);
    border: 1px solid rgba(249,115,22,0.45); transition: all .18s ease;
  }
  .back-btn:hover { background: var(--fire-2); color: #09070a; transform: translateY(-1px); }

  /* Floating Bottom Fire Timer */
  .fire-timer-bar {
    position: fixed; bottom: 14px; left: 50%; transform: translateX(-50%);
    width: min(620px, calc(100% - 28px)); z-index: 60;
    display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap;
    padding: 9px 16px; border-radius: 14px;
    background: linear-gradient(90deg, rgba(28,12,10,0.96), rgba(45,17,8,0.96), rgba(24,14,18,0.96));
    border: 1.5px solid rgba(249,115,22,0.72);
    box-shadow: 0 8px 30px rgba(0,0,0,0.7), 0 0 24px rgba(255,69,0,0.34);
    backdrop-filter: blur(10px);
  }
  .ft-left { display: flex; align-items: center; gap: 10px; }
  .ft-clock {
    font-family: "JetBrains Mono", "DejaVu Sans Mono", ui-monospace, monospace;
    font-size: 22px; font-weight: 900; letter-spacing: 1px;
    background: linear-gradient(90deg, #fff7ed, #fbbf24, #f97316);
    -webkit-background-clip: text; -webkit-text-fill-color: transparent;
    text-shadow: 0 0 18px rgba(249,115,22,0.45);
  }
  .ft-clock.overtime {
    background: linear-gradient(90deg, #fecaca, #ef4444, #f97316);
    -webkit-background-clip: text; -webkit-text-fill-color: transparent;
    animation: pulseOver 1s ease-in-out infinite;
  }
  @keyframes pulseOver { 0%, 100% { opacity: 1; } 50% { opacity: 0.6; } }
  .ft-tag {
    font-size: 11px; font-weight: 900; text-transform: uppercase; letter-spacing: 0.6px;
    padding: 3px 9px; border-radius: 999px;
    background: rgba(249,115,22,0.18); color: #fdba74; border: 1px solid rgba(249,115,22,0.45);
  }
  .ft-tag.overtime { background: rgba(239,68,68,0.22); color: #fca5a5; border-color: #ef4444; }
  .ft-btns { display: flex; gap: 7px; align-items: center; }
  .ft-btn {
    border: 1px solid rgba(249,115,22,0.5); background: rgba(249,115,22,0.14); color: #fed7aa;
    padding: 6px 12px; border-radius: 9px; font-size: 12px; font-weight: 800; cursor: pointer;
    transition: all .15s ease;
  }
  .ft-btn:hover { background: var(--fire-2); color: #09070a; border-color: #fbbf24; }
  .ft-bar-wrap { width: 100%; height: 4px; border-radius: 999px; background: rgba(255,255,255,0.08); overflow: hidden; margin-top: 2px; }
  .ft-bar-fill { height: 100%; background: linear-gradient(90deg, #dc2626, #f97316, #fbbf24); transition: width 0.8s linear; }

  .hero {
    position: relative; border-radius: 20px; padding: 28px 26px; margin-bottom: 22px;
    background: linear-gradient(135deg, rgba(255,69,0,0.16), rgba(249,115,22,0.09) 48%, rgba(20,16,22,0.94));
    border: 1.5px solid rgba(249,115,22,0.5);
    box-shadow: 0 0 42px rgba(255,69,0,0.22), inset 0 0 28px rgba(251,191,36,0.08);
    overflow: hidden;
  }
  .hero::after {
    content: ""; position: absolute; left: 0; right: 0; bottom: 0; height: 3px;
    background: linear-gradient(90deg, #ef4444, #f97316, #fbbf24, #f97316, #ef4444);
    background-size: 200% 100%; animation: flameFlow 3.2s linear infinite;
  }
  @keyframes flameFlow { 0% { background-position: 0% 0%; } 100% { background-position: 200% 0%; } }
  @keyframes flicker {
    0%, 100% { transform: scale(1) rotate(-2deg); filter: drop-shadow(0 0 10px #f97316); }
    50% { transform: scale(1.12) rotate(3deg); filter: drop-shadow(0 0 18px #fbbf24); }
  }
  .flame-icon { display: inline-block; animation: flicker 1.6s ease-in-out infinite; }
  .hero h1 {
    margin: 0 0 8px; font-size: clamp(24px, 3.6vw, 36px); font-weight: 900; letter-spacing: -0.5px;
    background: linear-gradient(90deg, #fff7ed, #fdba74, #fbbf24, #f97316);
    -webkit-background-clip: text; -webkit-text-fill-color: transparent;
  }
  .hero p { margin: 0; color: #e2d5cf; font-size: 14.5px; max-width: 820px; }

  .toolbar {
    display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap;
    margin-bottom: 20px; padding: 12px 14px; border-radius: 14px;
    background: rgba(20,16,22,0.9); border: 1px solid var(--border);
  }
  .filters { display: flex; gap: 7px; flex-wrap: wrap; }
  .fbtn {
    border: 1px solid var(--border); background: var(--surface-2); color: #fed7aa;
    padding: 7px 13px; border-radius: 999px; font-size: 12.5px; font-weight: 800; cursor: pointer;
    transition: all .16s ease;
  }
  .fbtn:hover { border-color: var(--fire-3); transform: translateY(-1px); }
  .fbtn.active {
    background: linear-gradient(90deg, #ea580c, #f59e0b); color: #09070a; border-color: #fbbf24;
    box-shadow: 0 0 16px rgba(249,115,22,0.45);
  }
  .search-in {
    background: var(--code-bg); border: 1px solid var(--border); color: var(--text);
    padding: 7px 13px; border-radius: 10px; font-size: 13px; min-width: 230px; outline: none;
  }
  .search-in:focus { border-color: var(--fire-3); box-shadow: 0 0 12px rgba(251,191,36,0.28); }

  .hot-list { display: flex; flex-direction: column; gap: 22px; }
  .hot-card {
    background: linear-gradient(180deg, rgba(26,18,22,0.96), rgba(15,11,17,0.98));
    border: 1.5px solid var(--border); border-radius: 18px; padding: 20px 22px;
    box-shadow: 0 10px 32px rgba(0,0,0,0.55);
    opacity: 0; transform: translateY(18px); animation: riseIn 0.45s ease forwards;
    transition: border-color .2s ease, box-shadow .2s ease;
  }
  .hot-card.inferno { border-color: rgba(255,69,0,0.62); box-shadow: 0 10px 34px rgba(255,69,0,0.16); }
  .hot-card:hover { border-color: #fbbf24; box-shadow: 0 12px 38px rgba(249,115,22,0.26); }
  @keyframes riseIn { to { opacity: 1; transform: translateY(0); } }

  .card-head { display: flex; align-items: flex-start; justify-content: space-between; gap: 12px; flex-wrap: wrap; }
  .rank-wrap { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
  .rank-badge {
    font-size: 13px; font-weight: 900; padding: 5px 12px; border-radius: 999px;
    background: linear-gradient(90deg, #dc2626, #f97316); color: #fff;
    box-shadow: 0 0 14px rgba(249,115,22,0.5); letter-spacing: 0.4px;
  }
  .rank-badge.ultrahot { background: linear-gradient(90deg, #ea580c, #f59e0b); color: #09070a; }
  .rank-badge.high { background: rgba(56,189,248,0.18); color: #7dd3fc; border: 1px solid rgba(56,189,248,0.45); box-shadow: none; }
  .ch-pill {
    font-size: 11.5px; font-weight: 800; padding: 4px 10px; border-radius: 999px;
    background: rgba(251,191,36,0.12); color: #fde68a; border: 1px solid rgba(251,191,36,0.35);
  }
  .q-title { font-size: 19px; font-weight: 900; color: #fff7ed; margin: 10px 0 6px; }

  .heat-track { width: 100%; height: 7px; border-radius: 999px; background: rgba(255,255,255,0.07); overflow: hidden; margin: 8px 0 12px; }
  .heat-fill {
    height: 100%; border-radius: 999px;
    background: linear-gradient(90deg, #dc2626, #f97316, #fbbf24);
    box-shadow: 0 0 12px rgba(249,115,22,0.7);
  }

  .exam-chips { display: flex; gap: 6px; flex-wrap: wrap; margin-bottom: 14px; }
  .echip {
    text-decoration: none; font-size: 11.5px; font-weight: 700; padding: 3px 9px; border-radius: 7px;
    background: rgba(255,255,255,0.05); border: 1px solid rgba(249,115,22,0.25); color: #fed7aa;
  }
  .echip:hover { background: var(--fire-2); color: #09070a; border-color: var(--fire-3); }

  .shot-box {
    border: 1.5px solid rgba(249,115,22,0.38); border-radius: 12px; overflow: hidden;
    background: #ffffff; margin-bottom: 14px;
  }
  .shot-cap {
    background: linear-gradient(90deg, #1f1419, #2b1812); color: #fdba74;
    font-size: 12px; font-weight: 800; padding: 6px 12px; display: flex; justify-content: space-between; align-items: center;
  }
  .shot-cap a { color: #38bdf8; text-decoration: none; font-weight: 800; }
  .shot-cap a:hover { text-decoration: underline; }
  .shot-box img { display: block; width: 100%; height: auto; }

  .ans-box {
    background: rgba(12,18,30,0.92); border: 1px solid rgba(34,197,94,0.38);
    border-left: 4px solid var(--green); border-radius: 12px; padding: 14px 16px;
  }
  .ans-head {
    display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap;
    margin-bottom: 10px; cursor: pointer; user-select: none;
  }
  .ans-lbl { font-size: 13px; font-weight: 900; color: #4ade80; letter-spacing: 0.4px; text-transform: uppercase; }
  .slide-ref { font-size: 12px; font-weight: 700; color: #7dd3fc; background: rgba(56,189,248,0.12); padding: 3px 10px; border-radius: 999px; border: 1px solid rgba(56,189,248,0.3); }
  .ans-body { font-size: 13.5px; color: #e2e8f0; display: flex; flex-direction: column; gap: 10px; overflow-x: auto; }
  .ans-body.collapsed { display: none; }
  .step-item { background: rgba(15,23,42,0.68); border: 1px solid rgba(56,189,248,0.2); border-radius: 10px; padding: 10px 13px; }
  .step-badge { font-size: 11px; font-weight: 800; color: var(--accent); text-transform: uppercase; letter-spacing: 0.05em; margin-bottom: 5px; }
  .step-text { white-space: pre-wrap; font-family: "JetBrains Mono", "DejaVu Sans Mono", ui-monospace, monospace; font-size: 13px; line-height: 1.5; }
  .btn { border: 1px solid var(--border); background: var(--surface-2); color: var(--text); padding: 5px 10px; border-radius: 7px; font-size: 12px; font-weight: 700; cursor: pointer; }
  .btn:hover { border-color: var(--accent); color: var(--accent); }
  .btn.primary { background: var(--accent); color: #0b1120; border-color: var(--accent); }
  __RICH_CSS__
  .ans-final {
    margin-top: 10px; padding: 9px 12px; border-radius: 8px;
    background: rgba(34,197,94,0.14); border: 1px solid rgba(34,197,94,0.4);
    color: #bbf7d0; font-family: system-ui, sans-serif; font-size: 13.5px; font-weight: 700;
  }
</style>
</head>
<body>
<canvas id="emberCanvas"></canvas>
<div class="wrap">
  <div class="top-nav">
    <a class="back-btn" href="index.html">← Back to All 17 Final Exams</a>
    <a class="back-btn" href="student_solutions.html" style="border-color:rgba(34,197,94,0.45);color:#86efac;background:rgba(34,197,94,0.12);">📝 Audited Student Solutions</a>
  </div>

  <div class="fire-timer-bar" id="fireTimerBar">
    <div class="ft-left">
      <span class="flame-icon" style="font-size:22px;">🔥</span>
      <span class="ft-clock" id="ftClock">02:00:00</span>
      <span class="ft-tag" id="ftTag">2H EXAM DRILL</span>
    </div>
    <div class="ft-btns">
      <button class="ft-btn" id="ftToggle" type="button">⏸ Pause</button>
      <button class="ft-btn" id="ftReset" type="button">↺ Reset 2h</button>
    </div>
    <div class="ft-bar-wrap"><div class="ft-bar-fill" id="ftFill" style="width:100%"></div></div>
  </div>

  <div class="hero">
    <h1><span class="flame-icon">🔥</span> INFERNO RANKING — Most Repeated Exam Questions</h1>
    <p>All <strong>313 questions</strong> across <strong>17 Dr. Sahar Final Exams (Fall 2025 → Fall 2012)</strong> ranked from <strong>Most Repeated → Least Repeated</strong>. Every card shows the exact repeat count, a real screenshot from the newest exam, and the slide-verified answer directly below it.</p>
  </div>

  <div class="toolbar">
    <div class="filters">
      <button class="fbtn active" data-tier="all">🔥 All (30)</button>
      <button class="fbtn" data-tier="inferno">🌋 Inferno (10×+)</button>
      <button class="fbtn" data-tier="ultrahot">🔥 Ultra-Hot (5–9×)</button>
      <button class="fbtn" data-tier="high">⚡ Repeated (2–4×)</button>
    </div>
    <input class="search-in" id="qSearch" type="search" placeholder="Search topic (e.g. SLR, FIRST, EBNF)..." />
  </div>

  <div class="hot-list" id="hotList"></div>
</div>

<script>
// Live animated floating fire embers
(function initEmbers() {
  const c = document.getElementById("emberCanvas");
  const ctx = c.getContext("2d");
  let W = c.width = window.innerWidth, H = c.height = window.innerHeight;
  window.addEventListener("resize", () => { W = c.width = window.innerWidth; H = c.height = window.innerHeight; });
  const embers = Array.from({ length: 48 }, () => ({
    x: Math.random() * W, y: Math.random() * H,
    r: 1.2 + Math.random() * 2.6,
    vy: 0.45 + Math.random() * 1.15,
    vx: (Math.random() - 0.5) * 0.55,
    a: 0.25 + Math.random() * 0.65,
    hue: 12 + Math.random() * 34
  }));
  function tick() {
    ctx.clearRect(0, 0, W, H);
    for (const e of embers) {
      e.y -= e.vy; e.x += e.vx + Math.sin(e.y * 0.015) * 0.35;
      if (e.y < -10) { e.y = H + 10; e.x = Math.random() * W; }
      ctx.beginPath();
      ctx.arc(e.x, e.y, e.r, 0, Math.PI * 2);
      ctx.fillStyle = `hsla(${e.hue}, 100%, 60%, ${e.a})`;
      ctx.shadowBlur = 10; ctx.shadowColor = `hsla(${e.hue}, 100%, 55%, 0.8)`;
      ctx.fill();
    }
    requestAnimationFrame(tick);
  }
  tick();
})();

const ITEMS = __ITEMS_JSON__;
__RICH_JS__

let activeTier = "all", query = "";
function render() {
  const list = document.getElementById("hotList");
  list.innerHTML = "";
  const filtered = ITEMS.filter(it => {
    if (activeTier !== "all" && it.tier !== activeTier) return false;
    if (query) {
      const hay = (it.title + " " + it.chapter + " " + it.prompt + " " + it.slideRef).toLowerCase();
      if (!hay.includes(query)) return false;
    }
    return true;
  });
  filtered.forEach((it, idx) => {
    const card = document.createElement("div");
    card.className = "hot-card " + (it.tier === "inferno" ? "inferno" : "");
    card.style.animationDelay = Math.min(idx * 0.04, 0.45) + "s";
    const flame = it.tier === "inferno" ? "🌋" : (it.tier === "ultrahot" ? "🔥" : "⚡");
    const chips = it.exams.map(e => `<a class="echip" href="${esc(e.href)}">${esc(e.term)}</a>`).join("");
    card.innerHTML = `
      <div class="card-head">
        <div class="rank-wrap">
          <span class="rank-badge ${it.tier}">${flame} #${it.rank} · REPEATED ${it.count}×</span>
          <span class="ch-pill">${esc(it.chapter)}</span>
        </div>
        ${it.slideRef ? `<span class="slide-ref">📖 ${esc(it.slideRef)}</span>` : ""}
      </div>
      <div class="q-title">${esc(it.title)}</div>
      <div class="heat-track"><div class="heat-fill" style="width:${it.pct}%"></div></div>
      <div class="exam-chips">${chips}</div>
      ${it.screenshot ? `
      <div class="shot-box">
        <div class="shot-cap">
          <span>📸 Screenshot from ${esc(it.repTerm)} (Q${esc(it.repNum)})</span>
          <a href="${esc(it.repHref)}">Open Full Exam →</a>
        </div>
        <img src="${it.screenshot}" alt="${esc(it.title)}" loading="lazy" />
      </div>` : ""}
      <div class="ans-box">
        <div class="ans-head" data-toggle>
          <span class="ans-lbl">✓ Exact Reference Exam Answer (${esc(it.repTerm)} Q${esc(it.repNum)})</span>
          <span style="font-size:12px;color:#94a3b8;font-weight:700;" data-arr>Hide ▴</span>
        </div>
        <div class="ans-body" data-ans-body></div>
      </div>
    `;
    const body = card.querySelector("[data-ans-body]");
    if (it.lr0Nfa) body.appendChild(createLr0NfaWidget(it.lr0Nfa));
    if (it.lr0Dfa) body.appendChild(createLr0DfaWidget(it.lr0Dfa));
    const steps = parseIntoSteps(it.explanation);
    steps.forEach((st, si) => {
      const sEl = document.createElement("div");
      sEl.className = "step-item";
      if (steps.length > 1) {
        const sb = document.createElement("div");
        sb.className = "step-badge";
        sb.textContent = `Step ${si + 1} of ${steps.length}`;
        sEl.appendChild(sb);
      }
      sEl.appendChild(renderStepBlock(st, !!it.lr0Dfa));
      body.appendChild(sEl);
    });
    if (it.answer) {
      const fin = document.createElement("div");
      fin.className = "ans-final";
      fin.innerHTML = "Final Answer: " + prettyText(it.answer);
      body.appendChild(fin);
    }
    const arr = card.querySelector("[data-arr]");
    card.querySelector("[data-toggle]").onclick = () => {
      const c = body.classList.toggle("collapsed");
      arr.textContent = c ? "Show ▾" : "Hide ▴";
    };
    list.appendChild(card);
  });
}

document.querySelectorAll(".fbtn").forEach(btn => {
  btn.onclick = () => {
    document.querySelectorAll(".fbtn").forEach(b => b.classList.remove("active"));
    btn.classList.add("active");
    activeTier = btn.dataset.tier;
    render();
  };
});
document.getElementById("qSearch").oninput = e => { query = e.target.value.trim().toLowerCase(); render(); };
render();

// Persistent 2-Hour Fire Timer (counts down + tracks overtime, survives reload!)
(function initFireTimer() {
  const KEY = "cse439s_fire_timer_v1";
  const TOTAL = 7200;
  let st = { rem: TOTAL, paused: false };
  try {
    const saved = JSON.parse(localStorage.getItem(KEY) || "null");
    if (saved && typeof saved.rem === "number") st = saved;
  } catch (e) {}
  const clk = document.getElementById("ftClock");
  const tag = document.getElementById("ftTag");
  const fill = document.getElementById("ftFill");
  const tBtn = document.getElementById("ftToggle");
  const rBtn = document.getElementById("ftReset");

  function fmt(sec) {
    const neg = sec < 0;
    const a = Math.abs(sec);
    const h = String(Math.floor(a / 3600)).padStart(2, "0");
    const m = String(Math.floor((a % 3600) / 60)).padStart(2, "0");
    const s = String(a % 60).padStart(2, "0");
    return (neg ? "+" : "") + `${h}:${m}:${s}`;
  }
  function save() { try { localStorage.setItem(KEY, JSON.stringify(st)); } catch(e) {} }
  function draw() {
    clk.textContent = fmt(st.rem);
    const over = st.rem < 0;
    clk.classList.toggle("overtime", over);
    tag.classList.toggle("overtime", over);
    tag.textContent = over ? "🔥 OVERTIME" : (st.paused ? "PAUSED" : "2H EXAM DRILL");
    tBtn.textContent = st.paused ? "▶ Resume" : "⏸ Pause";
    const pct = over ? 100 : Math.max(0, Math.min(100, (st.rem / TOTAL) * 100));
    fill.style.width = pct.toFixed(2) + "%";
  }
  tBtn.onclick = () => { st.paused = !st.paused; save(); draw(); };
  rBtn.onclick = () => { st = { rem: TOTAL, paused: false }; save(); draw(); };
  setInterval(() => {
    if (!st.paused) { st.rem--; save(); draw(); }
  }, 1000);
  draw();
})();
</script>
</body>
</html>
"""

if __name__ == "__main__":
    main()
