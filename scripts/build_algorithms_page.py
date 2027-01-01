#!/usr/bin/env python3
"""Build algorithms.html — All Exam Algorithms with Official Lecture Slide Screenshots & 5-Second Memory Hooks."""
import base64
import html
import io
import json
import os
import sys
from PIL import Image

SCRATCH = "/home/goldest/.gemini/antigravity/brain/0672d645-24f1-4637-847d-eb076187428e/scratch"
sys.path.insert(0, SCRATCH)
import build_comp_exams as BCE

DATA_DIR = os.path.join(SCRATCH, "comp_exam_data")
OUT_HTML = os.path.join(BCE.BASE_OUT, "algorithms.html")

def crop_exam_q(exam_json_name: str, qid: str):
    fp = os.path.join(DATA_DIR, exam_json_name)
    if not os.path.exists(fp):
        return "", "", ""
    ex = json.load(open(fp, encoding="utf-8"))
    safe = ex["term"].replace(" ", "_").replace("(", "").replace(")", "")
    href = f"finals/{ex['order']:02d}_Final_{safe}.html"
    for pg in ex["pages"]:
        for q in pg["questions"]:
            if q["id"] == qid:
                img_path = os.path.normpath(os.path.join(BCE.BASE_OUT, "finals", pg["image"]))
                if not os.path.exists(img_path):
                    return "", "", ""
                im = Image.open(img_path).convert("RGB")
                W, H = im.size
                band = q.get("imgBand")
                if band and len(band) == 2:
                    y1 = max(0, int(((float(band[0]) - 1.5) / 100.0) * H))
                    y2 = min(H, int(((max(float(band[1]), float(band[0]) + 5.5) + 1.5) / 100.0) * H))
                else:
                    y1, y2 = 0, int(H * 0.25)
                crop = im.crop((int(W * 0.04), y1, int(W * 0.96), y2))
                if crop.width > 1100:
                    crop = crop.resize((1100, int(crop.height * 1100 / crop.width)), Image.LANCZOS)
                buf = io.BytesIO()
                crop.save(buf, format="JPEG", quality=84, optimize=True)
                b64 = "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode("ascii")
                lbl = f"{ex['term']} — Q{str(q.get('number', qid)).lstrip('Qq')}"
                return b64, lbl, href
    return "", "", ""

ALGORITHMS = [
    {
        "id": "left_recursion",
        "rank": 1,
        "examQ": ("final_fall_2025.json", "Q2c1"),
        "count": "Asked 6×",
        "chapter": "Ch 4 Part 1 · Slides 35–36",
        "title": "General Left Recursion Removal Algorithm",
        "hook": "Substitute Earlier (j < i), Clean Current (Ai — NOT Aj!)",
        "slides": [(4, 1, 35, "Ch 4 P1 · Slide 35"), (4, 1, 36, "Ch 4 P1 · Slide 36")],
        "code": """for i := 1 to n do
  for j := 1 to i - 1 do
    replace each grammar rule choice of the form
      Ai → Aj β
    by the rule
      Ai → α1 β | α2 β | ... | αk β
    where Aj → α1 | α2 | ... | αk is the current rule for Aj;
  end for;
  remove, if necessary, immediate left recursion involving Ai;
end for;""",
        "note": "Watch the order: β ALWAYS stays AFTER α (α1 β … αk β), and immediate left recursion is removed on Ai (not Aj).",
    },
    {
        "id": "ll1_ast",
        "rank": 2,
        "examQ": ("final_fall_2025.json", "Q2b"),
        "count": "Asked 5×",
        "chapter": "Ch 4 P1 Slide 25 + Ch 4 P2 Slides 11–14",
        "title": "Unified LL(1) Parsing Algorithm with Syntax-Tree Modifications",
        "hook": "Init Tree Stack · Match→Leaf · Gen→Push # · #→Pop Operands/Build Parent/Push",
        "slides": [
            (4, 1, 25, "Ch 4 P1 · Slide 25 (Base LL(1))"),
            (4, 2, 11, "Ch 4 P2 · Slide 11 (AST Idea)"),
            (4, 2, 14, "Ch 4 P2 · Slide 14 (# Action Marker)"),
        ],
        "code": """(* assumes $ marks bottom of parsing stack, bottom of tree stack, and end of input *)
(* grammar rules embed action markers # where each tree node is built, e.g. E' → + n # E' | ε *)
push the start symbol onto the top of the parsing stack;
initialize the tree stack with $ at the bottom;

while the top of the parsing stack ≠ $ and the next input token ≠ $ do
  if the top of the parsing stack is terminal a
     and the next input token = a
  then (* match *)
    pop the parsing stack;
    if a is a value-bearing terminal (e.g. number, identifier) then
      create a leaf node for a and push it onto the tree stack;
    advance the input;
  else if the top of the parsing stack is nonterminal A
     and the next input token is terminal a
     and parsing table entry M[A, a] contains production A → X1 X2 ... Xn
         (which may include action markers #)
  then (* generate *)
    pop the parsing stack;
    for i := n downto 1 do
      push Xi onto the parsing stack;
  else if the top of the parsing stack is an action marker #
  then (* build syntax-tree node *)
    pop # from the parsing stack;
    pop the operand subtree(s) for # from the tree stack
      (* e.g. right and left operands for +, or E, S1, S2 for if *);
    create a new operator/construct node (parent) with those popped operand(s) as its children;
    push this new node onto the tree stack;
  else
    error;
end while;

if the top of the parsing stack = $
   and the next input token = $
then accept  (* root of the completed syntax tree is on top of the tree stack *)
else error;""",
        "note": "ONLY match advances the input! Left-associative ops put # BEFORE E' (+ n # E'); right-associative ops put # AFTER P' (^ F P' #).",
    },
    {
        "id": "ll1_table",
        "rank": 3,
        "examQ": ("final_fall_2025.json", "Q3a"),
        "count": "Asked 5×",
        "chapter": "Ch 4 Part 2 · Slide 35 (Verbatim)",
        "title": "Algorithm for Constructing LL(1) Parsing Tables",
        "hook": "1: First(α) → A→α · 2: ε & Follow(A) → A→ε · 3: ε & $ → A→ε",
        "slides": [(4, 2, 35, "Ch 4 P2 · Slide 35 (Dr. Sahar Verbatim)"), (4, 2, 34, "Ch 4 P2 · Slide 34 (Louden)")],
        "code": """For each production A → α:

1. Find First(α) and for each terminal in First(α), make entry A → α in the table.

2. If First(α) contains ε as terminal, then find the Follow(A) and for each
   terminal in Follow(A), make entry A → ε in the table.

3. If the First(α) contains ε and Follow(A) contains $ as terminal, then
   make entry A → ε in the table for the $.""",
        "note": "Slide 35 vs. Slide 34: Dr. Sahar's Slide 35 & Moodle quizzes put A → ε in Steps 2–3 (e.g. M[D, z] = D → ε for D → EF when ε ∈ First(EF)); Louden's Slide 34 writes A → α.",
    },
    {
        "id": "slr1_conditions",
        "rank": 4,
        "examQ": ("final_fall_2025.json", "Q4d"),
        "count": "Asked 4×",
        "chapter": "Ch 5 Part 2 · Slide 6",
        "title": "Two Conditions for an SLR(1) Grammar",
        "hook": "Terminal ∉ Follow(B), and Follows Disjoint (∩ = ∅)",
        "slides": [(5, 2, 6, "Ch 5 P2 · Slide 6")],
        "code": """A grammar is an SLR(1) grammar if and only if, for any state s, the following two conditions are satisfied:

1. (No Shift-Reduce conflict):
   For any item A → α • X β in s with X a terminal,
   there is no complete item B → γ • in s with X ∈ Follow(B).

2. (No Reduce-Reduce conflict):
   For any two complete items A → α • and B → β • in s,
   Follow(A) ∩ Follow(B) = ∅.""",
        "note": "Violation of (1) = Shift–Reduce conflict. Violation of (2) = Reduce–Reduce conflict.",
    },
    {
        "id": "slr1_algo",
        "rank": 5,
        "examQ": ("final_fall_2024.json", "Q4a"),
        "count": "Asked 3×",
        "chapter": "Ch 5 Part 2 · Slides 4–5",
        "title": "The SLR(1) Parsing Algorithm",
        "hook": "1. Shift •X · 2. Reduce γ• on Follow(A) (Pop γ, Back up, Push A) · 3. Error",
        "slides": [(5, 2, 4, "Ch 5 P2 · Slide 4"), (5, 2, 5, "Ch 5 P2 · Slide 5")],
        "code": """Let s be the current state (at the top of the parsing stack). Then actions are defined as follows:

1. Shift:
   If state s contains any item A → α • X β, where X is a terminal, and X is the
   next token in the input string, then shift the current input token onto the stack,
   and push the new state containing the item A → α X • β onto the stack.

2. Reduce / Accept:
   If state s contains the complete item A → γ •, and the next token in the input
   string is in Follow(A), then reduce by the rule A → γ:
   • A reduction by S' → S (where S is the start symbol) is equivalent to acceptance;
     this happens only if the next input token is $.
   • In all other cases: remove γ and all of its corresponding states from the parsing
     stack, back up in the DFA to the state from which the construction of γ began,
     push A onto the stack, and push the new state.

3. Error:
   If the next input token is such that neither of the above two cases applies,
   an error is declared.""",
        "note": "Always check that X is a TERMINAL in Step 1, and that the next input token is in Follow(A) in Step 2!",
    },
    {
        "id": "first_set",
        "rank": 6,
        "examQ": ("final_fall_2022.json", "q3a"),
        "count": "Asked 3×",
        "chapter": "Ch 4 Part 2 · Slide 18",
        "title": "Algorithm for Computing First(X)",
        "hook": "Dominoes — ε knocks the next domino over; ε ∈ First(X) only if ALL vanish",
        "slides": [(4, 2, 18, "Ch 4 P2 · Slide 18")],
        "code": """Let X be a grammar symbol (a terminal or nonterminal) or ε.
Repeat until no new symbols can be added to any First set:

1. If X is a terminal or ε, then First(X) = { X }.

2. If X is a nonterminal, then for each production choice X → X1 X2 ... Xn:
   • Add First(X1) − { ε } to First(X).
   • If for some i < n, all the sets First(X1), ..., First(Xi) contain ε,
     then add First(Xi+1) − { ε } to First(X).
   • If all the sets First(X1), ..., First(Xn) contain ε,
     then add ε to First(X).""",
        "note": "Works directly on left-recursive grammars too — do NOT remove left recursion unless explicitly asked!",
    },
    {
        "id": "follow_set",
        "rank": 7,
        "examQ": ("final_fall_2022.json", "q3a"),
        "count": "Asked 3×",
        "chapter": "Ch 4 Part 2 · Slide 27",
        "title": "Algorithm for Computing Follow(A)",
        "hook": "$, Right Neighbor (γ), Parent (B)",
        "slides": [(4, 2, 27, "Ch 4 P2 · Slide 27")],
        "code": """Given a nonterminal A, the set Follow(A) (terminals and possibly $) is defined as follows.
Repeat until no new symbols can be added to any Follow set:

1. If A is the start symbol, then $ is in Follow(A).

2. If there is a production B → α A γ,
   then First(γ) − { ε } is in Follow(A).

3. If there is a production B → α A γ such that ε ∈ First(γ) (or γ is empty, i.e. B → α A),
   then Follow(A) contains Follow(B).""",
        "note": "Never write Follow(A) = First(γ) − {ε} (always use 'add / contains' so you don't overwrite $ or other rules!).",
    },
]


def main():
    cards_html = []
    nav_pills = []
    for a in ALGORITHMS:
        nav_pills.append(f'<a class="npill" href="#{a["id"]}">#{a["rank"]} {html.escape(a["title"].split(" (")[0])}</a>')
        slide_imgs = []
        for ch, part, sl, lbl in a["slides"]:
            b64 = BCE.get_slide_b64(ch, part, sl)
            if b64:
                slide_imgs.append(
                    f'<div class="sl-card"><div class="sl-cap">📖 {html.escape(lbl)}</div>'
                    f'<img src="{b64}" alt="{html.escape(lbl)}" loading="lazy" /></div>'
                )
        slides_grid = f'<div class="sl-grid">{"".join(slide_imgs)}</div>' if slide_imgs else ""
        eq_html = ""
        if a.get("examQ"):
            eb64, elbl, ehref = crop_exam_q(*a["examQ"])
            if eb64:
                eq_html = (
                    f'<div class="eq-box"><div class="eq-cap">'
                    f'<span>📝 Exam Question ({html.escape(elbl)})</span>'
                    f'<a href="{html.escape(ehref)}">Open Full Exam →</a></div>'
                    f'<img src="{eb64}" alt="{html.escape(elbl)}" loading="lazy" /></div>'
                )
        cards_html.append(f"""
        <article class="algo-card" id="{a['id']}">
          <div class="a-head">
            <div class="a-badges">
              <span class="rank-pill">#{a['rank']} · {html.escape(a['count'])}</span>
              <span class="ch-pill">📖 {html.escape(a['chapter'])}</span>
            </div>
          </div>
          <h2>{html.escape(a['title'])}</h2>
          {eq_html}
          <div class="hook-bar">⚡ 5-Second Hook: <span>{html.escape(a['hook'])}</span></div>
          {slides_grid}
          <div class="code-lbl">Exam-Ready Verbatim Algorithm</div>
          <pre class="code-blk">{html.escape(a['code'])}</pre>
          <div class="note-bar">💡 {html.escape(a['note'])}</div>
        </article>""")

    doc = HTML_TEMPLATE.replace("__NAV_PILLS__", "".join(nav_pills)).replace("__CARDS__", "\n".join(cards_html))
    with open(OUT_HTML, "w", encoding="utf-8") as f:
        f.write(doc)
    mb = os.path.getsize(OUT_HTML) / (1024 * 1024)
    print(f"Wrote {OUT_HTML} ({mb:.2f} MB, {len(ALGORITHMS)} algorithms with official slide screenshots)")


HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en" data-theme="dark">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>⚡ All Compilers Exam Algorithms — Official Slides &amp; Memory Hooks</title>
<style>
  :root {
    --bg: #07111f; --surface: #0f1b2e; --surface-2: #16253d; --code-bg: #050b14;
    --border: rgba(56,189,248,0.28); --text: #f1f5f9; --muted: #94a3b8;
    --accent: #38bdf8; --green: #10b981; --amber: #f59e0b;
  }
  * { box-sizing: border-box; }
  body {
    margin: 0; background: radial-gradient(circle at 20% 0%, #0f2942 0%, #07111f 55%, #040914 100%);
    color: var(--text); font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Inter, sans-serif;
    line-height: 1.55; min-height: 100vh;
  }
  .wrap { max-width: 1080px; margin: 0 auto; padding: 24px 18px 70px; }
  .top-nav { display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap; margin-bottom: 18px; }
  .nav-btn {
    text-decoration: none; color: #bae6fd; font-weight: 800; font-size: 13.5px;
    padding: 8px 15px; border-radius: 10px; background: rgba(56,189,248,0.14);
    border: 1px solid rgba(56,189,248,0.42); transition: all .16s ease;
  }
  .nav-btn:hover { background: var(--accent); color: #07111f; }
  .nav-btn.fire { color: #fed7aa; background: rgba(249,115,22,0.16); border-color: rgba(249,115,22,0.5); }
  .nav-btn.fire:hover { background: #f97316; color: #09070a; }

  .hero {
    border-radius: 20px; padding: 26px 26px; margin-bottom: 18px;
    background: linear-gradient(135deg, rgba(56,189,248,0.15), rgba(16,185,129,0.10) 55%, rgba(15,27,46,0.95));
    border: 1.5px solid rgba(56,189,248,0.48); box-shadow: 0 10px 36px rgba(0,0,0,0.45);
  }
  .hero h1 {
    margin: 0 0 8px; font-size: clamp(24px, 3.4vw, 34px); font-weight: 900;
    background: linear-gradient(90deg, #f8fafc, #38bdf8, #34d399);
    -webkit-background-clip: text; -webkit-text-fill-color: transparent;
  }
  .hero p { margin: 0; color: #cbd5e1; font-size: 14.5px; }

  .jump-bar { display: flex; gap: 7px; flex-wrap: wrap; margin-bottom: 22px; }
  .npill {
    text-decoration: none; font-size: 12px; font-weight: 800; padding: 6px 12px; border-radius: 999px;
    background: var(--surface); border: 1px solid var(--border); color: #bae6fd; transition: all .15s ease;
  }
  .npill:hover { background: var(--accent); color: #07111f; border-color: var(--accent); }

  .algo-card {
    background: var(--surface); border: 1.5px solid var(--border); border-radius: 18px;
    padding: 22px 24px; margin-bottom: 24px; box-shadow: 0 12px 34px rgba(0,0,0,0.42);
  }
  .a-head { display: flex; justify-content: space-between; align-items: center; gap: 10px; flex-wrap: wrap; }
  .a-badges { display: flex; gap: 8px; flex-wrap: wrap; }
  .rank-pill {
    font-size: 12px; font-weight: 900; padding: 4px 12px; border-radius: 999px;
    background: linear-gradient(90deg, #0284c7, #10b981); color: #fff;
  }
  .ch-pill {
    font-size: 12px; font-weight: 700; padding: 4px 11px; border-radius: 999px;
    background: rgba(56,189,248,0.12); color: #7dd3fc; border: 1px solid rgba(56,189,248,0.35);
  }
  .algo-card h2 { margin: 10px 0 10px; font-size: 21px; font-weight: 900; color: #f8fafc; }
  .hook-bar {
    padding: 10px 14px; border-radius: 10px; margin-bottom: 14px;
    background: rgba(245,158,11,0.14); border: 1px solid rgba(245,158,11,0.48);
    color: #fde68a; font-size: 14.5px; font-weight: 800;
  }
  .hook-bar span { color: #ffffff; }

  .sl-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); gap: 12px; margin-bottom: 16px; }
  .sl-card {
    border: 1px solid rgba(56,189,248,0.35); border-radius: 12px; overflow: hidden; background: #fff;
  }
  .sl-cap {
    background: #0b1628; color: #7dd3fc; font-size: 12px; font-weight: 800; padding: 6px 12px;
  }
  .sl-card img { display: block; width: 100%; height: auto; }
  .eq-box {
    border: 1.5px solid rgba(245,158,11,0.5); border-radius: 12px; overflow: hidden;
    background: #fff; margin-bottom: 14px;
  }
  .eq-cap {
    background: linear-gradient(90deg, #1b1610, #2a1f10); color: #fde68a;
    font-size: 12px; font-weight: 800; padding: 6px 12px;
    display: flex; justify-content: space-between; align-items: center;
  }
  .eq-cap a { color: #38bdf8; text-decoration: none; font-weight: 800; }
  .eq-cap a:hover { text-decoration: underline; }
  .eq-box img { display: block; width: 100%; height: auto; }

  .code-lbl { font-size: 12px; font-weight: 800; text-transform: uppercase; letter-spacing: 0.06em; color: #34d399; margin-bottom: 6px; }
  .code-blk {
    margin: 0; padding: 14px 16px; border-radius: 12px; background: var(--code-bg);
    border: 1px solid rgba(16,185,129,0.35); color: #e2e8f0;
    font-family: "JetBrains Mono", "DejaVu Sans Mono", ui-monospace, monospace;
    font-size: 13.5px; line-height: 1.55; overflow-x: auto; white-space: pre;
  }
  .note-bar {
    margin-top: 12px; padding: 9px 13px; border-radius: 10px;
    background: rgba(56,189,248,0.10); border-left: 4px solid var(--accent);
    color: #cbd5e1; font-size: 13.5px;
  }
</style>
</head>
<body>
<div class="wrap">
  <div class="top-nav">
    <a class="nav-btn" href="index.html">← Back to All 17 Final Exams</a>
    <a class="nav-btn fire" href="hot_questions.html">🔥 Inferno Ranking (Most Repeated Drill) →</a>
  </div>
  <div class="hero">
    <h1>⚡ All 7 Compilers Exam Algorithms — Official Slides</h1>
    <p>Every algorithm &amp; grammar condition asked across all 17 Dr. Sahar Finals — with the <strong>exact official lecture slide screenshots</strong>, verbatim exam-ready pseudocode, and 5-second memory hooks.</p>
  </div>
  <div class="jump-bar">__NAV_PILLS__</div>
  __CARDS__
</div>
</body>
</html>
"""

if __name__ == "__main__":
    main()
